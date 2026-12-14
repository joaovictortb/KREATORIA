import { useState } from "react";
import { Link } from "react-router-dom";
import { chamar, ErroApi, videoLink } from "../api.js";
import { useApi } from "../useApi.js";
import { Carregando, Erro, Frentes, Vazio } from "../componentes.jsx";
import { aplicarEstilo, OpcoesDeEstilo, useEstilos } from "../estilos.jsx";

const CHAVE_MODO = "videos-modo";
const FORM_VAZIO = { serie: "", parte: 1, titulo: "", estilo: "" };

// Séries já feitas no pipeline, para trazer com imagens, áudios e textos.
function Importar({ aoImportar }) {
  const series = useApi("/api/importacao");
  const [serie, setSerie] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const [resultado, setResultado] = useState(null);
  const [erro, setErro] = useState(null);
  const novas = series.dados?.filter((s) => s.importadas.length < s.partes.length) ?? [];

  async function importar(evento) {
    evento.preventDefault();
    setErro(null);
    setResultado(null);
    setOcupado(true);
    try {
      setResultado(await chamar("/api/importacao", { metodo: "POST", corpo: { serie } }));
      setSerie("");
      series.recarregar();
      aoImportar();
    } catch (e) {
      setErro(e.message);
    } finally {
      setOcupado(false);
    }
  }

  if (!novas.length && !resultado) return null;
  return (
    <details>
      <summary>Importar série do pipeline ({novas.length})</summary>
      <form className="form-linha" onSubmit={importar}>
        <select value={serie} onChange={(e) => setSerie(e.target.value)} required aria-label="Série do pipeline">
          <option value="">Escolha a série</option>
          {novas.map((s) => (
            <option key={s.serie} value={s.serie}>
              {s.titulo} ({s.partes.length - s.importadas.length} parte(s))
            </option>
          ))}
        </select>
        <button type="submit" disabled={ocupado || !serie}>
          {ocupado ? "Importando…" : "Importar"}
        </button>
      </form>
      <p className="mudo">Copia para o painel. Os originais e os vídeos que já estão aqui não mudam.</p>
      <Erro mensagem={erro} />
      {resultado && (
        <div role="status">
          <p>{resultado.importados.length ? `Importado: ${resultado.importados.join(", ")}` : "Nada novo para importar."}</p>
          <ul className="conferencia">
            {resultado.avisos.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </div>
      )}
    </details>
  );
}

const PRECISA = ["aguardando_aprovacao", "erro", "travada"];
const ANDANDO = ["gerando", "na_fila"];
const COLUNAS = [
  { nome: "Precisa de você", cabe: (v) => PRECISA.includes(v.status_geral) },
  { nome: "Em produção", cabe: (v) => ANDANDO.includes(v.status_geral) },
  { nome: "Pronto para seguir", cabe: (v) => v.status_geral === "pronta_para_iniciar" },
  { nome: "Concluído", cabe: (v) => v.status_geral === "concluido" },
];

function Miniatura({ video }) {
  return video.miniatura ? (
    <img className="miniatura" src={`/api/materiais/${video.miniatura}`} alt="" loading="lazy" />
  ) : (
    <span className="miniatura" />
  );
}

function Marcar({ video, marcados, marcar }) {
  return (
    <input
      type="checkbox"
      aria-label={`Marcar ${video.titulo}`}
      checked={marcados.has(video.id)}
      onChange={(e) => marcar([video.id], e.target.checked)}
    />
  );
}

function Quadro({ videos, marcados, marcar }) {
  return (
    <div className="quadro">
      {COLUNAS.map((c) => {
        const daqui = videos.filter(c.cabe);
        return (
          <section key={c.nome} aria-label={c.nome}>
            <h2>
              {c.nome} <small>{daqui.length}</small>
            </h2>
            <ul>
              {daqui.map((v) => (
                <li key={v.id} className="cartao">
                  <div className="cartao-topo">
                    <Miniatura video={v} />
                    <div>
                      <Link to={videoLink(v.id)}>{v.titulo}</Link>
                      <small>{v.id}</small>
                    </div>
                    <Marcar video={v} marcados={marcados} marcar={marcar} />
                  </div>
                  {v.frentes.length > 0 && <Frentes video={v} />}
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </div>
  );
}

export default function Videos() {
  const [modo, setModo] = useState(() => localStorage.getItem(CHAVE_MODO) ?? "quadro");
  const [filtroStatus, setFiltroStatus] = useState("");
  const [busca, setBusca] = useState("");
  const [form, setForm] = useState(FORM_VAZIO);
  const [erroForm, setErroForm] = useState(null);
  const [enviando, setEnviando] = useState(false);

  const params = new URLSearchParams();
  if (filtroStatus) params.set("status", filtroStatus);
  if (busca) params.set("busca", busca);
  const lista = useApi(`/api/videos?${params.toString()}`);
  const [marcados, setMarcados] = useState(() => new Set());
  const [lote, setLote] = useState(null);
  const estilos = useEstilos();
  const [estilo, setEstilo] = useState("");
  const [produzindo, setProduzindo] = useState(false);
  // Só conta quem está à vista: um filtro não pode esconder um vídeo marcado.
  const visiveis = lista.dados?.map((v) => v.id) ?? [];
  const escolhidos = visiveis.filter((id) => marcados.has(id));

  function trocarModo(novo) {
    localStorage.setItem(CHAVE_MODO, novo);
    setModo(novo);
  }

  function marcar(ids, sim) {
    const novo = new Set(marcados);
    ids.forEach((id) => (sim ? novo.add(id) : novo.delete(id)));
    setMarcados(novo);
  }

  async function noLote(acao) {
    setLote(null);
    setProduzindo(true);
    try {
      setLote(await acao());
      setMarcados(new Set());
      lista.recarregar();
    } catch (e) {
      setLote({ resumo: "Não deu certo.", avisos: [e.message] });
    } finally {
      setProduzindo(false);
    }
  }

  async function produzir() {
    const r = await chamar("/api/producao", { metodo: "POST", corpo: { videos: escolhidos } });
    const n = r.iniciadas.length;
    return { resumo: n ? `${n} etapa(s) na fila. Acompanhe em Ao vivo.` : "Nada novo entrou na fila.", avisos: r.avisos };
  }

  async function trocarEstilo() {
    const r = await aplicarEstilo(estilo, escolhidos);
    return { resumo: `Estilo aplicado em ${r.aplicados.length} vídeo(s).`, avisos: r.avisos };
  }

  async function criar(evento) {
    evento.preventDefault();
    setErroForm(null);
    setEnviando(true);
    try {
      await chamar("/api/videos", {
        metodo: "POST",
        corpo: { serie: form.serie.trim(), parte: Number(form.parte), titulo: form.titulo.trim(), estilo_id: form.estilo || null },
      });
      setForm(FORM_VAZIO);
      lista.recarregar();
    } catch (e) {
      setErroForm(e instanceof ErroApi ? e.message : "Falha ao criar o vídeo");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="pagina">
      <h1>Vídeos</h1>

      <form className="form-linha" onSubmit={criar} aria-label="Novo vídeo">
        <input
          placeholder="Série (ex.: abraao)"
          value={form.serie}
          onChange={(e) => setForm({ ...form, serie: e.target.value.toLowerCase() })}
          required
          pattern="[a-z0-9][a-z0-9\-]{1,40}"
          title="Letras minúsculas, números e hífen"
        />
        <input
          type="number"
          min="1"
          aria-label="Parte"
          value={form.parte}
          onChange={(e) => setForm({ ...form, parte: e.target.value })}
          required
        />
        <input
          placeholder="Título"
          value={form.titulo}
          onChange={(e) => setForm({ ...form, titulo: e.target.value })}
          required
          maxLength={200}
        />
        <select
          aria-label="Estilo"
          title="Sem escolher, uma parte nova usa o estilo e a voz da parte anterior da série"
          value={form.estilo}
          onChange={(e) => setForm({ ...form, estilo: e.target.value })}
        >
          <option value="">Estilo: igual ao da série</option>
          <OpcoesDeEstilo estilos={estilos.dados} />
        </select>
        <button type="submit" disabled={enviando}>
          {enviando ? "Criando…" : "Novo vídeo"}
        </button>
      </form>
      <Erro mensagem={erroForm} />
      <Importar aoImportar={lista.recarregar} />

      <div className="form-linha">
        <div className="alternar" role="group" aria-label="Modo de exibição">
          {["quadro", "lista"].map((m) => (
            <button key={m} type="button" className="secundario" aria-pressed={modo === m} onClick={() => trocarModo(m)}>
              {m === "quadro" ? "Quadro" : "Lista"}
            </button>
          ))}
        </div>
        <input aria-label="Buscar" placeholder="Buscar por título ou id" value={busca} onChange={(e) => setBusca(e.target.value)} />
        <select value={filtroStatus} onChange={(e) => setFiltroStatus(e.target.value)} aria-label="Filtrar por status">
          <option value="">Todos os status</option>
          <option value="aguardando_aprovacao">Aguarda você</option>
          <option value="gerando">Gerando</option>
          <option value="na_fila">Na fila</option>
          <option value="travada">Travada</option>
          <option value="erro">Erro</option>
          <option value="pronta_para_iniciar">Pronta</option>
          <option value="concluido">Concluído</option>
        </select>
      </div>

      {lista.carregando && <Carregando />}
      <Erro mensagem={lista.erro} />
      {lista.dados && lista.dados.length === 0 && <Vazio>Nenhum vídeo com esses filtros.</Vazio>}
      {lista.dados && lista.dados.length > 0 && (
        <div className="acoes">
          <button type="button" disabled={!escolhidos.length || produzindo} onClick={() => noLote(produzir)}>
            Gerar o que falta{escolhidos.length > 0 && ` (${escolhidos.length})`}
          </button>
          <select aria-label="Estilo para os marcados" value={estilo} onChange={(e) => setEstilo(e.target.value)}>
            <option value="">Escolha um estilo</option>
            <OpcoesDeEstilo estilos={estilos.dados} />
          </select>
          <button
            type="button"
            className="secundario"
            disabled={!escolhidos.length || !estilo || produzindo}
            onClick={() => noLote(trocarEstilo)}
          >
            Aplicar estilo
          </button>
          <span className="mudo">Marque os vídeos. Entra na fila tudo o que já está liberado; as aprovações continuam suas.</span>
        </div>
      )}
      {lote && (
        <div role="status">
          <p>{lote.resumo}</p>
          <ul className="conferencia">
            {lote.avisos.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </div>
      )}
      {lista.dados?.length > 0 && modo === "quadro" && (
        <Quadro videos={lista.dados} marcados={marcados} marcar={marcar} />
      )}
      {lista.dados?.length > 0 && modo === "lista" && (
        <table className="tabela">
          <thead>
            <tr>
              <th className="marcar">
                <input
                  type="checkbox"
                  aria-label="Marcar todos"
                  checked={escolhidos.length === visiveis.length}
                  onChange={(e) => marcar(visiveis, e.target.checked)}
                />
              </th>
              <th>Vídeo</th>
              <th>Etapas abertas</th>
            </tr>
          </thead>
          <tbody>
            {lista.dados.map((v) => (
              <tr key={v.id}>
                <td className="marcar">
                  <Marcar video={v} marcados={marcados} marcar={marcar} />
                </td>
                <td>
                  <Miniatura video={v} />
                  <Link to={`/videos/${v.serie}/${v.parte}`}>{v.titulo}</Link>
                  <small className="mudo"> {v.id}</small>
                </td>
                <td>
                  <Frentes video={v} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
