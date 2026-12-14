import { useState } from "react";
import { useParams, useSearchParams, Link } from "react-router-dom";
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
  const [params, setParams] = useSearchParams();
  const [erroAcao, setErroAcao] = useState(null);
  const [avisos, setAvisos] = useState([]);
  const [ocupado, setOcupado] = useState(false);

  if (video.carregando) return <Carregando />;
  if (video.erro) return <Erro mensagem={video.erro} />;

  const d = video.dados;
  // A etapa aberta fica no endereço: sobrevive ao F5 e pode ser aberta direto pela fila.
  const etapa =
    d.etapas.find((e) => e.etapa === params.get("etapa")) ?? d.etapas.find((e) => e.etapa === d.etapa_atual) ?? d.etapas[0];
  const abrirEtapa = (nome) => {
    setAvisos([]);
    setErroAcao(null);
    setParams(nome ? { etapa: nome } : {}, { replace: true });
  };

  // `avancar`: depois de aprovar ou pular, a tela acompanha a etapa que foi liberada.
  async function executar(acao, avancar = false) {
    setErroAcao(null);
    setAvisos([]);
    setOcupado(true);
    try {
      const resposta = await acao();
      await video.recarregar();
      if (avancar) {
        abrirEtapa(resposta.proxima);
        setAvisos(resposta.avisos);
      }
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
  const ativas = d.gerando[etapa.etapa] ?? [];
  const podeContinuar = d.etapas.some((e) => e.motor && e.depende_de.includes(etapa.etapa));
  const podePular = etapa.opcional && !["aprovada", "pulada"].includes(etapa.status);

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

      <StageRail etapas={d.etapas} etapaSelecionada={etapa.etapa} onEscolher={abrirEtapa} />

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
          {podeAprovar && podeContinuar && (
            <button
              disabled={ocupado}
              title="Aprova e já põe na fila o que esta etapa libera"
              onClick={() => executar(() => chamar(caminho("aprovar"), { metodo: "POST", corpo: { continuar: true } }), true)}
            >
              Aprovar e continuar
            </button>
          )}
          {podeAprovar && (
            <button
              disabled={ocupado}
              className={podeContinuar ? "secundario" : undefined}
              onClick={() => executar(() => chamar(caminho("aprovar"), { metodo: "POST" }), true)}
            >
              {podeContinuar ? "Só aprovar" : "Aprovar"}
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
          {ativas.length > 0 && (
            <button
              disabled={ocupado}
              className="secundario"
              onClick={() =>
                executar(() => Promise.all(ativas.map((g) => chamar(`/api/geracoes/${g.id}/cancelar`, { metodo: "POST" }))))
              }
            >
              {ativas.length > 1 ? `Cancelar as ${ativas.length} gerações` : "Cancelar geração"}
            </button>
          )}
          {podePular && (
            <button disabled={ocupado} className="secundario" onClick={() => executar(() => chamar(caminho("pular"), { metodo: "POST" }), true)}>
              Pular etapa
            </button>
          )}
        </div>
        <Erro mensagem={erroAcao} />
        {avisos.length > 0 && (
          <div className="aviso" role="status">
            {avisos.map((a) => (
              <p key={a}>Não começou sozinho. {a}</p>
            ))}
          </div>
        )}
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
