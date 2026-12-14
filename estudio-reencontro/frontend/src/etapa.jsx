// Situação, ações e material de uma etapa. Usado na página do vídeo e na tela de aprovação.
import { useEffect, useRef, useState } from "react";
import { chamar, ErroApi, videoPath } from "./api.js";
import { Erro, Progresso, StatusBadge } from "./componentes.jsx";
import { Materiais } from "./materiais.jsx";
import { ETAPA_NOME } from "./rotulos.js";

// Atalho de uma tecla não pode disparar enquanto a pessoa digita, mexe no player ou vê uma imagem ampliada.
export function useAtalhos(teclas) {
  const atual = useRef(teclas);
  atual.current = teclas;
  useEffect(() => {
    const aoTeclar = (e) => {
      if (e.repeat || e.ctrlKey || e.altKey || e.metaKey || document.querySelector("dialog[open]")) return;
      if (e.target.closest?.("input, textarea, select, audio, video, [contenteditable]")) return;
      const acao = atual.current[e.key.toLowerCase()];
      if (!acao) return;
      e.preventDefault();
      acao();
    };
    window.addEventListener("keydown", aoTeclar);
    return () => window.removeEventListener("keydown", aoTeclar);
  }, []);
}

// `aoAvancar(resposta)`: depois de aprovar ou pular. `atalho`: tecla A aprova e continua.
export function PainelEtapa({ video, etapa, recarregar, aoAvancar, atalho = false, children }) {
  const [retorno, setRetorno] = useState(null); // { etapa, erro, avisos }: some ao trocar de etapa
  const [ocupado, setOcupado] = useState(false);

  async function executar(acao, avancar = false) {
    setRetorno(null);
    setOcupado(true);
    try {
      const resposta = await acao();
      await recarregar();
      if (avancar) {
        setRetorno({ etapa: resposta.proxima, avisos: resposta.avisos });
        aoAvancar(resposta);
      }
    } catch (e) {
      setRetorno({ etapa: etapa.etapa, erro: e instanceof ErroApi ? e.message : "Falha na ação" });
    } finally {
      setOcupado(false);
    }
  }

  const acao = (nome, corpo) => () =>
    chamar(`${videoPath(video.id)}/etapas/${etapa.etapa}/${nome}`, { metodo: "POST", corpo });
  const podeGerar = etapa.motor && ["pronta_para_iniciar", "erro", "travada"].includes(etapa.status);
  const jaTemParte = video.materiais[etapa.etapa]?.some((i) => i.escolhido && !i.desatualizado);
  const podeAprovar =
    etapa.status === "aguardando_aprovacao" || (etapa.status === "pronta_para_iniciar" && !etapa.motor);
  const ativas = video.gerando[etapa.etapa] ?? [];
  const podeContinuar = video.etapas.some((e) => e.motor && e.depende_de.includes(etapa.etapa));
  const aprovar = () => executar(acao("aprovar", { continuar: podeContinuar }), true);
  const daqui = retorno?.etapa === etapa.etapa ? retorno : null;

  useAtalhos(atalho && podeAprovar && !ocupado ? { a: aprovar } : {});

  return (
    <>
      <section className="painel-etapa" aria-label={`Etapa ${ETAPA_NOME(etapa.etapa)}`}>
        <div className="etapa-topo">
          <h2>{ETAPA_NOME(etapa.etapa)}</h2>
          <StatusBadge status={etapa.status} />
          <span className="mudo">{etapa.motor ? `Motor: ${etapa.motor}` : "Feita à mão"}</span>
        </div>
        {ativas.length === 0 && etapa.motivo && <p className="mudo">{etapa.motivo}</p>}
        {ativas.map((g) =>
          g.status === "rodando" ? (
            <Progresso key={g.id} id={g.id} inicial={g.progresso_pct} rotulo={ETAPA_NOME(etapa.etapa)} />
          ) : (
            <p key={g.id} className="mudo">
              {etapa.status === "na_fila" ? etapa.motivo : `Mais ${g.faltam.length} na fila`}
            </p>
          ),
        )}

        <div className="acoes">
          {podeGerar && (
            <button type="button" disabled={ocupado} onClick={() => executar(acao("gerar"))}>
              {etapa.status === "erro" || etapa.status === "travada" ? "Repetir" : jaTemParte ? "Gerar o que falta" : "Gerar"}
            </button>
          )}
          {podeAprovar && (
            <button
              type="button"
              disabled={ocupado}
              title={podeContinuar ? "Aprova e já põe na fila o que esta etapa libera" : undefined}
              onClick={aprovar}
            >
              {podeContinuar ? "Aprovar e continuar" : "Aprovar"}
              {atalho && <kbd>A</kbd>}
            </button>
          )}
          {podeAprovar && podeContinuar && (
            <button type="button" disabled={ocupado} className="secundario" onClick={() => executar(acao("aprovar"), true)}>
              Só aprovar
            </button>
          )}
          {etapa.motor && etapa.status === "aguardando_aprovacao" && (
            <button type="button" disabled={ocupado} className="secundario" onClick={() => executar(acao("gerar"))}>
              Nova tomada de tudo
            </button>
          )}
          {["aprovada", "pulada"].includes(etapa.status) && (
            <button
              type="button"
              disabled={ocupado}
              className="secundario"
              title="Desfaz a aprovação desta etapa e das que dependem dela. Nenhum arquivo é apagado."
              onClick={() => executar(acao("reabrir"))}
            >
              Reabrir etapa
            </button>
          )}
          {ativas.length > 0 && (
            <button
              type="button"
              disabled={ocupado}
              className="secundario"
              onClick={() =>
                executar(() => Promise.all(ativas.map((g) => chamar(`/api/geracoes/${g.id}/cancelar`, { metodo: "POST" }))))
              }
            >
              {ativas.length > 1 ? `Cancelar as ${ativas.length} gerações` : "Cancelar geração"}
            </button>
          )}
          {etapa.opcional && !["aprovada", "pulada", "bloqueada"].includes(etapa.status) && (
            <button
              type="button"
              disabled={ocupado}
              className="secundario"
              onClick={() => executar(acao("pular", { continuar: true }), true)}
            >
              Pular etapa
            </button>
          )}
        </div>
        <Erro mensagem={daqui?.erro} />
        {daqui?.avisos?.length > 0 && (
          <div className="aviso" role="status">
            {daqui.avisos.map((a) => (
              <p key={a}>Não começou sozinho. {a}</p>
            ))}
          </div>
        )}
      </section>
      {children}
      <Materiais key={etapa.etapa} video={video} etapa={etapa} executar={executar} ocupado={ocupado} />
    </>
  );
}
