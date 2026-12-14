// Editores de conteúdo do vídeo: texto da narração (roteiro) e cenas com prompt de imagem.
// O rascunho é local: um evento do SSE recarrega o vídeo, mas nunca apaga o que está sendo digitado.
import { useEffect, useState } from "react";
import { chamar, videoPath } from "./api.js";
import { Erro } from "./componentes.jsx";
import { useApi } from "./useApi.js";

const MAX_CARACTERES = 2000;

// Rascunho que acompanha o valor salvo enquanto não houver edição pendente.
function useRascunho(salvo, salvar) {
  const [texto, setTexto] = useState(null);
  const [erro, setErro] = useState(null);
  const [salvando, setSalvando] = useState(false);
  const alterado = texto !== null && JSON.stringify(texto) !== JSON.stringify(salvo);

  useEffect(() => {
    if (!alterado) return undefined;
    const avisar = (e) => e.preventDefault();
    window.addEventListener("beforeunload", avisar);
    return () => window.removeEventListener("beforeunload", avisar);
  }, [alterado]);

  async function enviar() {
    setErro(null);
    setSalvando(true);
    try {
      await salvar(texto);
      setTexto(null);
    } catch (e) {
      setErro(e.message);
    } finally {
      setSalvando(false);
    }
  }

  return { valor: texto ?? salvo, setValor: setTexto, alterado, erro, salvando, enviar };
}

function Rodape({ rascunho, rotulo, invalido }) {
  return (
    <>
      <div className="acoes">
        <button type="button" disabled={!rascunho.alterado || rascunho.salvando || Boolean(invalido)} onClick={rascunho.enviar}>
          {rascunho.salvando ? "Salvando…" : rotulo}
        </button>
        {rascunho.alterado && (
          <button type="button" className="secundario" disabled={rascunho.salvando} onClick={() => rascunho.setValor(null)}>
            Descartar mudanças
          </button>
        )}
        <span className="mudo" role="status">{rascunho.alterado ? "Mudanças não salvas" : "Tudo salvo"}</span>
      </div>
      <Erro mensagem={invalido || rascunho.erro} />
    </>
  );
}

const separarBlocos = (texto) =>
  texto
    .split(/\n\s*\n/)
    .map((b) => b.trim())
    .filter(Boolean);

export function EditorRoteiro({ video, aoSalvar }) {
  const rascunho = useRascunho(video.blocos.join("\n\n"), async (texto) => {
    await chamar(videoPath(video.id), { metodo: "PATCH", corpo: { blocos: separarBlocos(texto) } });
    await aoSalvar();
  });
  const blocos = separarBlocos(rascunho.valor);
  const palavras = blocos.join(" ").split(/\s+/).filter(Boolean).length;
  const longo = blocos.findIndex((b) => b.length > MAX_CARACTERES);

  return (
    <section className="painel-etapa">
      <h2>
        <label htmlFor="texto-narracao">Texto da narração</label>
      </h2>
      <p className="mudo">Deixe uma linha em branco entre os blocos. Cada bloco vira um áudio.</p>
      <textarea
        id="texto-narracao"
        rows={10}
        value={rascunho.valor}
        onChange={(e) => rascunho.setValor(e.target.value)}
        placeholder={"Veio a palavra do Senhor a Jonas.\n\nMas Jonas se levantou para fugir."}
      />
      <p className="mudo">
        {blocos.length} bloco(s) · {palavras} palavra(s)
      </p>
      <Rodape
        rascunho={rascunho}
        rotulo="Salvar texto"
        invalido={longo >= 0 ? `O bloco ${longo + 1} passa de ${MAX_CARACTERES} caracteres. Divida em dois.` : null}
      />
    </section>
  );
}

// Voz da narração. Salva na hora: é uma escolha só, sem rascunho.
export function SeletorNarrador({ video, aoSalvar }) {
  const vozes = useApi("/api/narradores");
  const [erro, setErro] = useState(null);
  const atual = video.narrador_id ?? "";
  const conhecida = !atual || vozes.dados?.some((v) => v.id === atual);

  async function trocar(id) {
    setErro(null);
    try {
      await chamar(videoPath(video.id), { metodo: "PATCH", corpo: { narrador_id: id } });
      await aoSalvar();
    } catch (e) {
      setErro(e.message);
    }
  }

  return (
    <section className="painel-etapa">
      <label className="campo">
        <span>Voz da narração</span>
        <select value={atual} onChange={(e) => trocar(e.target.value)}>
          <option value="">Padrão do Voice Studio</option>
          {!conhecida && <option value={atual}>{atual}</option>}
          {vozes.dados?.map((v) => (
            <option key={v.id} value={v.id} disabled={!v.disponivel && v.id !== atual}>
              {v.nome}
              {v.disponivel ? "" : " (falta o áudio de referência)"}
            </option>
          ))}
        </select>
      </label>
      <p className="mudo">As vozes da lista usam a receita do pipeline: conferência da fala, timbre e pausas. Trocar de voz pede nova narração.</p>
      <Erro mensagem={erro || vozes.erro} />
    </section>
  );
}

const CAMPOS_APRESENTACAO = [
  ["titulo_serie", "Título da série no vídeo", 80],
  ["gancho", "Gancho (frase do primeiro quadro; palavra em MAIÚSCULA sai dourada)", 120],
  ["referencia", "Referência bíblica padrão", 60],
  ["chamada_final", "Chamada da placa final", 120],
  ["linha_final", "Linha de baixo da placa final", 80],
  ["comenta", "Palavra do “Comenta …” (vazio desliga)", 20],
];
const PADROES = {
  titulo_serie: "Título do vídeo",
  chamada_final: "Manda para quem precisa ouvir isso hoje.",
  linha_final: "Continua na próxima parte, ou o título na última",
};

export function EditorApresentacao({ video, aoSalvar }) {
  const rascunho = useRascunho(video.apresentacao, async (apresentacao) => {
    const { velocidade, pausa_frase, pausa_virgula, ...editaveis } = apresentacao; // o ritmo da fala vem da série
    await chamar(videoPath(video.id), { metodo: "PATCH", corpo: { apresentacao: editaveis } });
    await aoSalvar();
  });
  const a = rascunho.valor;
  const mudar = (campo, valor) => rascunho.setValor({ ...a, [campo]: valor });
  return (
    <section className="painel-etapa">
      <h2>Textos e câmera do vídeo</h2>
      <div className="campos">
        {CAMPOS_APRESENTACAO.map(([campo, rotulo, limite]) => (
          <label className="campo" key={campo}>
            <span>{rotulo}</span>
            <input
              maxLength={limite}
              value={a[campo]}
              placeholder={PADROES[campo] ?? ""}
              onChange={(e) => mudar(campo, e.target.value)}
            />
          </label>
        ))}
        <label className="campo">
          <span>Total de partes da série</span>
          <input
            type="number"
            min="1"
            max="999"
            value={a.total_partes ?? ""}
            onChange={(e) => mudar("total_partes", e.target.value ? Number(e.target.value) : null)}
          />
        </label>
        <label className="campo">
          <span>Pausa entre blocos (segundos)</span>
          <input
            type="number"
            min="0"
            max="5"
            step="0.1"
            value={a.intervalo_blocos}
            onChange={(e) => mudar("intervalo_blocos", Number(e.target.value))}
          />
        </label>
        <label className="campo">
          <span>Câmera nas imagens paradas</span>
          <select value={a.camera} onChange={(e) => mudar("camera", e.target.value)}>
            <option value="pan">Panorâmica (passa de lado)</option>
            <option value="profundidade">Profundidade (perto e longe)</option>
          </select>
        </label>
      </div>
      <Rodape rascunho={rascunho} rotulo="Salvar textos" />
    </section>
  );
}

const CENA_VAZIA = { id: "", frase: "", prompt: "", movimento: "", ref: "", titulo: "" };
const separarFrases = (bloco) => bloco.split(/(?<=[.!?…]["”’)]*)\s+/).filter(Boolean);

export function EditorCenas({ video, aoSalvar }) {
  const salvas = video.cenas.map(({ pronta, ...cena }) => cena);
  const rascunho = useRascunho(salvas, async (cenas) => {
    await chamar(`${videoPath(video.id)}/cenas`, { metodo: "PUT", corpo: cenas });
    await aoSalvar();
  });
  const cenas = rascunho.valor;
  const numerar = (lista) => lista.map((c, i) => ({ ...c, n: i + 1 }));
  const mudar = (i, campo, valor) =>
    rascunho.setValor(cenas.map((c, j) => (j === i ? { ...c, [campo]: valor } : c)));

  return (
    <section className="painel-etapa">
      <h2>Cenas</h2>
      <p className="mudo">Uma imagem por cena com prompt. O modelo de imagem entende melhor prompts em inglês.</p>
      {cenas.length === 0 && <p className="vazio">Nenhuma cena ainda.</p>}
      {video.conferencia_frases && !rascunho.alterado && (
        <p className="alerta-precisa" role="status">
          As cenas ainda não casam com a narração, e a montagem precisa disso. {video.conferencia_frases}.
        </p>
      )}
      <ol className="cenas">
        {cenas.map((c, i) => (
          <li key={c.id || `nova-${i}`} className="cena">
            <strong>Cena {c.n}</strong>
            <textarea
              rows={2}
              maxLength={2000}
              aria-label={`Frase da cena ${c.n}`}
              placeholder="Frase narrada"
              value={c.frase}
              onChange={(e) => mudar(i, "frase", e.target.value)}
            />
            <textarea
              rows={2}
              maxLength={3000}
              aria-label={`Prompt da imagem da cena ${c.n}`}
              placeholder="Prompt da imagem"
              value={c.prompt}
              onChange={(e) => mudar(i, "prompt", e.target.value)}
            />
            <button
              type="button"
              className="secundario"
              aria-label={`Remover cena ${c.n}`}
              onClick={() => rascunho.setValor(numerar(cenas.filter((_, j) => j !== i)))}
            >
              Remover
            </button>
            <details className="cena-extras">
              <summary>
                Movimento, referência e título
                {c.movimento && " · animada"}
              </summary>
              <div className="campos">
                <label className="campo">
                  <span>Movimento da animação (vazio = imagem parada)</span>
                  <input
                    maxLength={1000}
                    value={c.movimento}
                    placeholder="waves moving slowly, camera still"
                    onChange={(e) => mudar(i, "movimento", e.target.value)}
                  />
                </label>
                <label className="campo">
                  <span>Referência</span>
                  <input maxLength={60} value={c.ref} placeholder="Jonas 1:3" onChange={(e) => mudar(i, "ref", e.target.value)} />
                </label>
                <label className="campo">
                  <span>Título na tela (só na primeira cena de um bloco)</span>
                  <input maxLength={120} value={c.titulo} onChange={(e) => mudar(i, "titulo", e.target.value)} />
                </label>
              </div>
            </details>
          </li>
        ))}
      </ol>
      <div className="acoes">
        <button
          type="button"
          className="secundario"
          onClick={() => rascunho.setValor(numerar([...cenas, CENA_VAZIA]))}
        >
          Adicionar cena
        </button>
        {cenas.length === 0 && video.blocos.length > 0 && (
          <button
            type="button"
            className="secundario"
            onClick={() =>
              rascunho.setValor(numerar(video.blocos.flatMap(separarFrases).map((frase) => ({ ...CENA_VAZIA, frase }))))
            }
          >
            Criar uma cena por frase da narração
          </button>
        )}
      </div>
      <Rodape rascunho={rascunho} rotulo="Salvar cenas" />
    </section>
  );
}
