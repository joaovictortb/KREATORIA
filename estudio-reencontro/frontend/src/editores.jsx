// Editores de conteúdo do vídeo: texto da narração (roteiro) e cenas com prompt de imagem.
// O rascunho é local: um evento do SSE recarrega o vídeo, mas nunca apaga o que está sendo digitado.
import { useEffect, useState } from "react";
import { chamar, videoPath } from "./api.js";
import { Erro } from "./componentes.jsx";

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

export function EditorCenas({ video, aoSalvar }) {
  const salvas = video.cenas.map(({ n, frase, prompt }) => ({ n, frase, prompt }));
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
      <ol className="cenas">
        {cenas.map((c, i) => (
          <li key={i} className="cena">
            <strong>Cena {c.n}</strong>
            <textarea
              rows={2}
              maxLength={500}
              aria-label={`Frase da cena ${c.n}`}
              placeholder="Frase narrada"
              value={c.frase}
              onChange={(e) => mudar(i, "frase", e.target.value)}
            />
            <textarea
              rows={2}
              maxLength={1000}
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
          </li>
        ))}
      </ol>
      <div className="acoes">
        <button
          type="button"
          className="secundario"
          onClick={() => rascunho.setValor(numerar([...cenas, { frase: "", prompt: "" }]))}
        >
          Adicionar cena
        </button>
        {cenas.length === 0 && video.blocos.length > 0 && (
          <button
            type="button"
            className="secundario"
            onClick={() => rascunho.setValor(numerar(video.blocos.map((b) => ({ frase: b.slice(0, 500), prompt: "" }))))}
          >
            Criar uma cena por bloco
          </button>
        )}
      </div>
      <Rodape rascunho={rascunho} rotulo="Salvar cenas" />
    </section>
  );
}
