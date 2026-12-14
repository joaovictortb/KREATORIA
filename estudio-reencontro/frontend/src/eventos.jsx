// Conexão SSE única (/eventos). Expõe o estado real da conexão e um contador de versão
// que as páginas usam para recarregar seus dados. Eventos em rajada são agrupados.
import { createContext, useContext, useEffect, useRef, useState } from "react";

const EventosContext = createContext({ conexao: "conectando", versao: 0 });
const TYPES = ["video.atualizado", "geracao.criada", "geracao.progresso", "geracao.fim", "erro.novo", "ressincronizar"];

export function EventosProvider({ children }) {
  const [conexao, setConexao] = useState("conectando");
  const [versao, setVersao] = useState(0);
  const pendente = useRef(null);

  useEffect(() => {
    let fonte;
    let fechado = false;

    const agendarAtualizacao = () => {
      if (pendente.current) return;
      pendente.current = setTimeout(() => {
        pendente.current = null;
        setVersao((v) => v + 1);
      }, 300);
    };

    const conectar = () => {
      fonte = new EventSource("/eventos");
      fonte.onopen = () => setConexao("ao vivo");
      fonte.onerror = () => {
        setConexao("reconectando");
        if (fonte.readyState === EventSource.CLOSED && !fechado) {
          setTimeout(conectar, 3000);
        }
      };
      TYPES.forEach((tipo) => fonte.addEventListener(tipo, agendarAtualizacao));
    };

    conectar();
    return () => {
      fechado = true;
      clearTimeout(pendente.current);
      fonte?.close();
    };
  }, []);

  return <EventosContext.Provider value={{ conexao, versao }}>{children}</EventosContext.Provider>;
}

export function useEventos() {
  return useContext(EventosContext);
}
