// Estado que o painel inteiro mostra: contadores, produção e avisos de "ficou pronto".
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { videoLink } from "./api.js";
import { useOuvir } from "./eventos.jsx";
import { ETAPA_NOME } from "./rotulos.js";
import { useApi } from "./useApi.js";

const PainelContext = createContext(null);
const MAX_AVISOS = 4;
const DURACAO_MS = 8000;
const CHAVE_WINDOWS = "avisar-no-windows";
const temNotificacao = "Notification" in window;
let proximo = 1;

export function PainelProvider({ children }) {
  const resumo = useApi("/api/resumo");
  const producao = useApi("/api/producao");
  const [avisos, setAvisos] = useState([]);
  const [noWindows, setNoWindows] = useState(
    () => temNotificacao && Notification.permission === "granted" && localStorage.getItem(CHAVE_WINDOWS) === "1",
  );

  const fechar = useCallback((id) => setAvisos((l) => l.filter((a) => a.id !== id)), []);
  const avisar = useCallback(
    (aviso) => {
      const id = proximo++;
      setAvisos((l) => [...l, { ...aviso, id }].slice(-MAX_AVISOS));
      if (aviso.tom !== "falha") setTimeout(() => fechar(id), DURACAO_MS); // erro fica até ser visto
    },
    [fechar],
  );

  useOuvir((tipo, g) => {
    const pronto = tipo === "geracao.fim" && g.status === "ok";
    if (!pronto && tipo !== "erro.novo") return;
    const texto = `${ETAPA_NOME(g.etapa)} ${pronto ? "para aprovar" : "com erro"}`;
    avisar({ tom: pronto ? "ok" : "falha", titulo: g.titulo, texto, detalhe: g.erro, link: videoLink(g.video_id, g.etapa) });
    if (noWindows && document.visibilityState === "hidden") {
      const nota = new Notification(g.titulo, { body: texto, tag: g.id });
      nota.onclick = () => window.focus();
    }
  });

  const aguardando = resumo.dados?.aguardando ?? 0;
  useEffect(() => {
    document.title = aguardando ? `(${aguardando}) Estúdio Reencontro` : "Estúdio Reencontro";
  }, [aguardando]);

  async function alternarWindows() {
    const ligar = !noWindows && (await Notification.requestPermission()) === "granted";
    if (!noWindows && !ligar) avisar({ tom: "falha", titulo: "Avisos bloqueados", texto: "Libere as notificações deste endereço no navegador." });
    localStorage.setItem(CHAVE_WINDOWS, ligar ? "1" : "0");
    setNoWindows(ligar);
  }

  return (
    <PainelContext.Provider
      value={{ resumo, producao, avisar, noWindows, alternarWindows: temNotificacao ? alternarWindows : null }}
    >
      {children}
      <div className="avisos" role="status" aria-live="polite">
        {avisos.map((a) => (
          <div key={a.id} className={`aviso-flutuante tom-${a.tom}`}>
            <div>
              <strong>{a.titulo}</strong>
              <p>{a.texto}</p>
              {a.detalhe && <p className="mudo">{a.detalhe}</p>}
              {a.link && (
                <Link to={a.link} onClick={() => fechar(a.id)}>
                  Abrir
                </Link>
              )}
            </div>
            <button type="button" className="fechar" aria-label={`Fechar aviso: ${a.titulo}`} onClick={() => fechar(a.id)}>
              ×
            </button>
          </div>
        ))}
      </div>
    </PainelContext.Provider>
  );
}

export const usePainel = () => useContext(PainelContext);
