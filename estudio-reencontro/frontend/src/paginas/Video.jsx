import { Link, useParams, useSearchParams } from "react-router-dom";
import { videoPath } from "../api.js";
import { Carregando, Erro, StageRail } from "../componentes.jsx";
import { EditorApresentacao, EditorCenas, EditorRoteiro, SeletorNarrador } from "../editores.jsx";
import { EstiloDoVideo } from "../estilos.jsx";
import { PainelEtapa } from "../etapa.jsx";
import { ETAPA_NOME } from "../rotulos.js";
import { useApi } from "../useApi.js";

export default function Video() {
  const { serie, parte } = useParams();
  const id = `${serie}/p${parte}`;
  return <Pagina key={id} id={id} />; // outro vídeo é outra página: nada do anterior pode sobrar na tela
}

function Pagina({ id }) {
  const video = useApi(videoPath(id), {
    // Geração de outro vídeo só importa porque muda o lugar deste na fila.
    quando: (tipo, dados) => tipo !== "geracao.progresso" && (tipo !== "video.atualizado" || dados.id === id),
  });
  const [params, setParams] = useSearchParams();

  if (video.carregando) return <Carregando />;
  if (!video.dados) return <Erro mensagem={video.erro} />;

  const d = video.dados;
  // A etapa aberta fica no endereço: sobrevive ao F5 e pode ser aberta direto pela fila.
  const etapa =
    d.etapas.find((e) => e.etapa === params.get("etapa")) ?? d.etapas.find((e) => e.etapa === d.etapa_atual) ?? d.etapas[0];
  const abrirEtapa = (nome) => setParams(nome ? { etapa: nome } : {}, { replace: true });

  return (
    <div className="pagina">
      <p>
        <Link to="/videos">← Vídeos</Link>
      </p>
      <h1>{d.titulo}</h1>
      <p className="mudo">
        {d.id} · formatos {d.formatos.join(", ")} ·{" "}
        {d.frentes.length ? `em aberto: ${d.frentes.map((f) => ETAPA_NOME(f.etapa)).join(", ")}` : "concluído"}
      </p>
      <Erro mensagem={video.erro} />
      <EstiloDoVideo video={d} aoAplicar={video.recarregar} />

      <StageRail etapas={d.etapas} etapaSelecionada={etapa.etapa} onEscolher={abrirEtapa} />

      <PainelEtapa
        video={d}
        etapa={etapa}
        recarregar={video.recarregar}
        aoAvancar={(resposta) => abrirEtapa(resposta.proxima)}
      >
        {etapa.etapa === "narracao" && <SeletorNarrador video={d} aoSalvar={video.recarregar} />}
      </PainelEtapa>

      {/* Sempre montados: trocar de etapa não descarta um rascunho ainda não salvo. */}
      <div hidden={!["roteiro", "narracao"].includes(etapa.etapa)}>
        <EditorRoteiro video={d} aoSalvar={video.recarregar} />
      </div>
      <div hidden={!["cenas", "imagens", "animacao"].includes(etapa.etapa)}>
        <EditorCenas video={d} aoSalvar={video.recarregar} />
      </div>
      <div hidden={etapa.etapa !== "montagem"}>
        <EditorApresentacao video={d} aoSalvar={video.recarregar} />
      </div>
    </div>
  );
}
