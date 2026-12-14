import { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { chamar, ErroApi, videoPath } from "../api.js";
import { EditorApresentacao, EditorCenas, EditorRoteiro, SeletorNarrador } from "../editores.jsx";
import { Materiais } from "../materiais.jsx";
import { useApi } from "../useApi.js";
import { Carregando, Erro, StageRail, StatusBadge } from "../componentes.jsx";
import { ETAPA_NOME } from "../rotulos.js";

export default function Video() {
  const { serie, parte } = useParams();
  const id = `${serie}/p${parte}`;
  const video = useApi(videoPath(id));
  const [etapaEscolhida, setEtapaEscolhida] = useState(null);
  const [erroAcao, setErroAcao] = useState(null);
  const [ocupado, setOcupado] = useState(false);

  if (video.carregando) return <Carregando />;
  if (video.erro) return <Erro mensagem={video.erro} />;

  const d = video.dados;
  const etapa = d.etapas.find((e) => e.etapa === (etapaEscolhida ?? d.etapa_atual)) ?? d.etapas[0];

  // `avancar`: depois de aprovar ou pular, a tela acompanha a próxima etapa.
  async function executar(acao, avancar = false) {
    setErroAcao(null);
    setOcupado(true);
    try {
      await acao();
      await video.recarregar();
      if (avancar) setEtapaEscolhida(null);
    } catch (e) {
      setErroAcao(e instanceof ErroApi ? e.message : "Falha na ação");
    } finally {
      setOcupado(false);
    }
  }

  const caminho = (resto) => `${videoPath(id)}/etapas/${etapa.etapa}/${resto}`;
  const podeGerar = etapa.motor && ["pronta_para_iniciar", "erro", "travada"].includes(etapa.status);
  const podeRefazerTudo = etapa.motor && etapa.status === "aguardando_aprovacao";
  const podeReabrir = ["aprovada", "pulada"].includes(etapa.status);
  const jaTemParte = d.materiais[etapa.etapa]?.some((i) => i.escolhido && !i.desatualizado);
  const podeAprovar =
    etapa.status === "aguardando_aprovacao" || (etapa.status === "pronta_para_iniciar" && !etapa.motor);
  const podeCancelar = etapa.ultima_geracao_id && ["gerando", "na_fila"].includes(etapa.status);
  const podePular = etapa.opcional && !["aprovada", "pulada"].includes(etapa.status);

  return (
    <div className="pagina">
      <p>
        <Link to="/videos">← Vídeos</Link>
      </p>
      <h1>{d.titulo}</h1>
      <p className="mudo">
        {d.id} · formatos {d.formatos.join(", ")} · etapa atual:{" "}
        <strong>{d.etapa_atual ? ETAPA_NOME(d.etapa_atual) : "concluído"}</strong> ·{" "}
        <StatusBadge status={d.status_atual} />
      </p>

      <StageRail etapas={d.etapas} etapaSelecionada={etapa.etapa} onEscolher={setEtapaEscolhida} />

      <section className="painel-etapa" aria-label={`Etapa ${ETAPA_NOME(etapa.etapa)}`}>
        <h2>{ETAPA_NOME(etapa.etapa)}</h2>
        <p>
          Situação: <StatusBadge status={etapa.status} />
        </p>
        {etapa.motivo && <p className="mudo">{etapa.motivo}</p>}
        <p className="mudo">
          {etapa.motor ? `Motor: ${etapa.motor}` : "Etapa manual (sem motor automático)"}
          {etapa.acao && ` · Ação sugerida: ${etapa.acao}`}
        </p>

        <div className="acoes">
          {podeGerar && (
            <button disabled={ocupado} onClick={() => executar(() => chamar(caminho("gerar"), { metodo: "POST" }))}>
              {etapa.status === "erro" || etapa.status === "travada" ? "Repetir" : jaTemParte ? "Gerar o que falta" : "Gerar"}
            </button>
          )}
          {podeAprovar && (
            <button disabled={ocupado} onClick={() => executar(() => chamar(caminho("aprovar"), { metodo: "POST" }), true)}>
              Aprovar
            </button>
          )}
          {podeRefazerTudo && (
            <button disabled={ocupado} className="secundario" onClick={() => executar(() => chamar(caminho("gerar"), { metodo: "POST" }))}>
              Nova tomada de tudo
            </button>
          )}
          {podeReabrir && (
            <button
              disabled={ocupado}
              className="secundario"
              title="Desfaz a aprovação desta etapa e das seguintes. Nenhum arquivo é apagado."
              onClick={() => executar(() => chamar(caminho("reabrir"), { metodo: "POST" }))}
            >
              Reabrir etapa
            </button>
          )}
          {podeCancelar && (
            <button
              disabled={ocupado}
              className="secundario"
              onClick={() => executar(() => chamar(`/api/geracoes/${etapa.ultima_geracao_id}/cancelar`, { metodo: "POST" }))}
            >
              Cancelar geração
            </button>
          )}
          {podePular && (
            <button disabled={ocupado} className="secundario" onClick={() => executar(() => chamar(caminho("pular"), { metodo: "POST" }), true)}>
              Pular etapa
            </button>
          )}
        </div>
        <Erro mensagem={erroAcao} />
      </section>

      {etapa.etapa === "narracao" && <SeletorNarrador video={d} aoSalvar={video.recarregar} />}
      <Materiais key={etapa.etapa} video={d} etapa={etapa} executar={executar} ocupado={ocupado} />

      {/* Sempre montados: trocar de etapa não descarta um rascunho ainda não salvo. */}
      <div hidden={!["roteiro", "narracao"].includes(etapa.etapa)}>
        <EditorRoteiro key={d.id} video={d} aoSalvar={video.recarregar} />
      </div>
      <div hidden={!["cenas", "imagens", "animacao"].includes(etapa.etapa)}>
        <EditorCenas key={d.id} video={d} aoSalvar={video.recarregar} />
      </div>
      <div hidden={etapa.etapa !== "montagem"}>
        <EditorApresentacao key={d.id} video={d} aoSalvar={video.recarregar} />
      </div>
    </div>
  );
}
