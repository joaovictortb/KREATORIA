import { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { chamar, ErroApi, videoPath } from "../api.js";
import { useApi } from "../useApi.js";
import { Carregando, Erro, StageRail, StatusBadge } from "../componentes.jsx";
import { ETAPA_NOME, STATUS_NOME } from "../rotulos.js";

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

  async function executar(acao) {
    setErroAcao(null);
    setOcupado(true);
    try {
      await acao();
      video.recarregar();
    } catch (e) {
      setErroAcao(e instanceof ErroApi ? e.message : "Falha na ação");
    } finally {
      setOcupado(false);
    }
  }

  const caminho = (resto) => `${videoPath(id)}/etapas/${etapa.etapa}/${resto}`;
  const podeGerar = etapa.motor && ["pronta_para_iniciar", "erro", "travada"].includes(etapa.status);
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
              {etapa.status === "erro" || etapa.status === "travada" ? "Repetir" : "Gerar"}
            </button>
          )}
          {podeAprovar && (
            <button disabled={ocupado} onClick={() => executar(() => chamar(caminho("aprovar"), { metodo: "POST" }))}>
              Aprovar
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
            <button disabled={ocupado} className="secundario" onClick={() => executar(() => chamar(caminho("pular"), { metodo: "POST" }))}>
              Pular etapa
            </button>
          )}
        </div>
        <Erro mensagem={erroAcao} />
      </section>

      <section>
        <h2>Cenas</h2>
        {d.cenas.length === 0 ? (
          <p className="mudo">Nenhuma cena cadastrada. Sem cenas, a etapa de imagens não fica "aguardando você".</p>
        ) : (
          <ul className="lista">
            {d.cenas.map((c) => (
              <li key={c.n} className="linha">
                <span>Cena {c.n}</span>
                <span>{c.frase}</span>
                <span>{c.pronta ? "pronta" : "pendente"}</span>
              </li>
            ))}
          </ul>
        )}
        <p className="mudo">Status da etapa selecionada: {STATUS_NOME(etapa.status)}</p>
      </section>
    </div>
  );
}
