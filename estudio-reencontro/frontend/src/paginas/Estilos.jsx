import { useEffect, useRef, useState } from "react";
import { chamar } from "../api.js";
import { Carregando, Erro } from "../componentes.jsx";
import { aplicarEstilo, useEstilos } from "../estilos.jsx";
import { useApi } from "../useApi.js";

const FONTES = {
  padrao: "Cinzel no gancho, Georgia nos títulos",
  cinzel: "Cinzel em tudo",
  georgia: "Georgia em tudo",
  segoe: "Segoe, sem serifa",
};
const LEGENDAS = { 0.85: "Menor", 1: "Padrão", 1.15: "Maior" };
const FUSOES = { 0.2: "Rápida", 0.45: "Padrão", 0.8: "Suave" };
const MUSICAS = { "-34": "Mais baixa", "-30": "Padrão", "-26": "Mais presente" };
const CAMERAS = { pan: "Panorâmica (passa de lado)", profundidade: "Profundidade (perto e longe)" };
const QUADROS = ["Gancho", "Título do bloco", "Placa final"];

// Um de cada vez: o backend faz uma amostra por vez, e a primeira de cada visual leva alguns segundos.
let fila = Promise.resolve();
const pedirAmostra = (visual, desistiu) => {
  const pedido = fila.then(() => (desistiu() ? null : chamar("/api/amostras", { metodo: "POST", corpo: visual })));
  fila = pedido.catch(() => {});
  return pedido;
};

function Amostra({ visual, nome }) {
  const [estado, setEstado] = useState({});
  const texto = JSON.stringify(visual);
  useEffect(() => {
    let saiu = false;
    setEstado({});
    pedirAmostra(JSON.parse(texto), () => saiu)
      .then((r) => !saiu && setEstado({ quadros: r.quadros }))
      .catch((e) => !saiu && setEstado({ erro: e.message }));
    return () => {
      saiu = true;
    };
  }, [texto]);

  if (estado.erro) return <Erro mensagem={estado.erro} />;
  return (
    <div className="amostra" aria-busy={!estado.quadros}>
      {QUADROS.map((q, i) =>
        estado.quadros ? (
          <img key={q} src={estado.quadros[i]} alt={`${nome}: ${q}`} title={q} />
        ) : (
          <div key={q} className="amostra-vazia">
            {i === 1 && "Montando amostra…"}
          </div>
        ),
      )}
    </div>
  );
}

function Opcoes({ rotulo, valor, opcoes, mudar, numero }) {
  const conhecidas = Object.entries(opcoes);
  return (
    <label className="campo">
      <span>{rotulo}</span>
      <select value={String(valor)} onChange={(e) => mudar(numero ? Number(e.target.value) : e.target.value)}>
        {!(String(valor) in opcoes) && <option value={String(valor)}>{String(valor)}</option>}
        {conhecidas.map(([v, nome]) => (
          <option key={v} value={v}>
            {nome}
          </option>
        ))}
      </select>
    </label>
  );
}

const campos = ({ nome, visual, camera, intervalo_blocos, narrador_id }) => ({
  nome,
  visual,
  camera,
  intervalo_blocos,
  narrador_id,
});

function Editor({ inicial, aoFechar }) {
  const vozes = useApi("/api/narradores", { quando: () => false });
  const [form, setForm] = useState(campos(inicial));
  const [amostra, setAmostra] = useState(inicial.visual);
  const [erro, setErro] = useState(null);
  const [salvando, setSalvando] = useState(false);
  const topo = useRef(null);
  const alterado = JSON.stringify(form) !== JSON.stringify(campos(inicial));
  const mudar = (parte) => setForm((f) => ({ ...f, ...parte }));
  const visual = (parte) => setForm((f) => ({ ...f, visual: { ...f.visual, ...parte } }));
  const amostraVelha = JSON.stringify(amostra) !== JSON.stringify(form.visual);

  useEffect(() => {
    topo.current.focus();
    topo.current.scrollIntoView({ block: "center" });
  }, []);

  async function salvar(evento) {
    evento.preventDefault();
    setErro(null);
    setSalvando(true);
    try {
      await chamar(inicial.id ? `/api/estilos/${inicial.id}` : "/api/estilos", {
        metodo: inicial.id ? "PUT" : "POST",
        corpo: form,
      });
      aoFechar();
    } catch (e) {
      setErro(e.message);
      setSalvando(false);
    }
  }

  return (
    <form className="painel-etapa" onSubmit={salvar} aria-label={inicial.id ? "Editar estilo" : "Novo estilo"}>
      <h2>{inicial.id ? "Editar estilo" : "Novo estilo"}</h2>
      <div className="editor-estilo">
        <div className="campos">
          <label className="campo campo-largo">
            <span>Nome</span>
            <input ref={topo} required maxLength={60} value={form.nome} onChange={(e) => mudar({ nome: e.target.value })} />
          </label>
          <label className="campo campo-largo">
            <span>Estilo da pintura, em inglês (vazio = o que está no prompt de cada cena)</span>
            <textarea
              rows={3}
              maxLength={600}
              value={form.visual.imagem}
              placeholder="delicate watercolor on textured paper, soft pastel colors"
              onChange={(e) => visual({ imagem: e.target.value })}
            />
            <small>Entra no lugar de “epic biblical oil painting…” do fim dos prompts. Só vale para imagens novas.</small>
          </label>
          <label className="campo">
            <span>Cor de destaque</span>
            <input type="color" value={form.visual.cor_destaque} onChange={(e) => visual({ cor_destaque: e.target.value })} />
          </label>
          <label className="campo">
            <span>Cor do texto</span>
            <input type="color" value={form.visual.cor_texto} onChange={(e) => visual({ cor_texto: e.target.value })} />
          </label>
          <Opcoes rotulo="Letra" valor={form.visual.fonte} opcoes={FONTES} mudar={(fonte) => visual({ fonte })} />
          <Opcoes rotulo="Legenda" numero valor={form.visual.legenda} opcoes={LEGENDAS} mudar={(legenda) => visual({ legenda })} />
          <Opcoes rotulo="Passagem entre cenas" numero valor={form.visual.fusao} opcoes={FUSOES} mudar={(fusao) => visual({ fusao })} />
          <Opcoes rotulo="Música" numero valor={form.visual.musica_lufs} opcoes={MUSICAS} mudar={(musica_lufs) => visual({ musica_lufs })} />
          <Opcoes rotulo="Câmera nas imagens paradas" valor={form.camera} opcoes={CAMERAS} mudar={(camera) => mudar({ camera })} />
          <label className="campo">
            <span>Pausa entre blocos (segundos)</span>
            <input
              type="number"
              required
              min="0"
              max="5"
              step="any"
              value={form.intervalo_blocos}
              onChange={(e) => mudar({ intervalo_blocos: e.target.value === "" ? "" : Number(e.target.value) })}
            />
          </label>
          <label className="campo">
            <span>Voz</span>
            <select value={form.narrador_id ?? ""} onChange={(e) => mudar({ narrador_id: e.target.value || null })}>
              <option value="">Manter a de cada vídeo</option>
              {form.narrador_id && !vozes.dados?.some((v) => v.id === form.narrador_id) && (
                <option value={form.narrador_id}>{form.narrador_id}</option>
              )}
              {vozes.dados?.map((v) => (
                <option key={v.id} value={v.id} disabled={!v.disponivel && v.id !== form.narrador_id}>
                  {v.nome}
                  {v.disponivel ? "" : " (falta o áudio de referência)"}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div>
          <Amostra visual={amostra} nome={form.nome} />
          <div className="acoes">
            <button type="button" className="secundario" disabled={!amostraVelha} onClick={() => setAmostra(form.visual)}>
              Atualizar amostra
            </button>
            {amostraVelha && <span className="mudo">A amostra mostra a versão anterior.</span>}
          </div>
        </div>
      </div>
      <Erro mensagem={erro} />
      <div className="acoes">
        <button type="submit" disabled={salvando || (Boolean(inicial.id) && !alterado)}>
          {salvando ? "Salvando…" : "Salvar estilo"}
        </button>
        <button type="button" className="secundario" onClick={aoFechar}>
          Cancelar
        </button>
        {inicial.em_uso > 0 && <span className="mudo">Os vídeos que já usam só mudam quando você aplicar de novo.</span>}
      </div>
    </form>
  );
}

function Cartao({ estilo, editar, duplicar }) {
  const [retorno, setRetorno] = useState(null);
  const [ocupado, setOcupado] = useState(false);
  const [confirmar, setConfirmar] = useState(false);
  const n = estilo.diferentes.length;

  async function executar(acao) {
    setRetorno(null);
    setOcupado(true);
    try {
      setRetorno(await acao());
    } catch (e) {
      setRetorno({ erro: e.message });
    } finally {
      setOcupado(false);
    }
  }

  return (
    <li className="cartao">
      <div className="item-topo">
        <strong>{estilo.nome}</strong>
        <span className="mudo">
          {estilo.em_uso ? `${estilo.em_uso} ${estilo.em_uso === 1 ? "vídeo" : "vídeos"}` : "Sem uso"}
        </span>
      </div>
      <Amostra visual={estilo.visual} nome={estilo.nome} />
      <p className="mudo estilo-pintura">{estilo.visual.imagem || "Pintura: a que está no prompt de cada cena."}</p>
      <div className="acoes">
        {!estilo.pronto && (
          <button type="button" className="secundario" onClick={editar}>
            Editar
          </button>
        )}
        <button type="button" className="secundario" onClick={duplicar}>
          Duplicar
        </button>
        {!estilo.pronto && !confirmar && (
          <button type="button" className="secundario" onClick={() => setConfirmar(true)}>
            Apagar
          </button>
        )}
      </div>
      {confirmar && (
        <div className="acoes" role="alert">
          <span>Apagar o estilo? Os vídeos mantêm o visual.</span>
          <button
            type="button"
            disabled={ocupado}
            onClick={() => executar(() => chamar(`/api/estilos/${estilo.id}`, { metodo: "DELETE" }))}
          >
            Apagar
          </button>
          <button type="button" className="secundario" onClick={() => setConfirmar(false)}>
            Manter
          </button>
        </div>
      )}
      {n > 0 && (
        <div className="aviso">
          <p>{n === 1 ? "1 vídeo está diferente deste estilo." : `${n} vídeos estão diferentes deste estilo.`}</p>
          <button type="button" disabled={ocupado} onClick={() => executar(() => aplicarEstilo(estilo.id, estilo.diferentes))}>
            Aplicar de novo
          </button>
        </div>
      )}
      <Erro mensagem={retorno?.erro} />
      {retorno?.avisos?.length > 0 && (
        <ul className="conferencia" role="status">
          {retorno.avisos.map((a) => (
            <li key={a}>{a}</li>
          ))}
        </ul>
      )}
    </li>
  );
}

export default function Estilos() {
  const estilos = useEstilos();
  const [editando, setEditando] = useState(null);
  // Cópia sem id: salvar cria outro estilo.
  const duplicar = (e) => setEditando({ ...campos(e), nome: `${e.nome} (cópia)`.slice(0, 60), chave: Math.random() });

  return (
    <div className="pagina">
      <h1>Estilos</h1>
      <p className="mudo">
        As amostras são quadros do render de verdade. O estilo da pintura não aparece nelas: só em imagens geradas.
      </p>
      {estilos.carregando && <Carregando />}
      <Erro mensagem={estilos.erro} />
      {editando && <Editor key={editando.id ?? editando.chave} inicial={editando} aoFechar={() => setEditando(null)} />}
      <ul className="estilos">
        {estilos.dados?.map((e) => (
          <Cartao key={e.id} estilo={e} editar={() => setEditando(e)} duplicar={() => duplicar(e)} />
        ))}
      </ul>
    </div>
  );
}
