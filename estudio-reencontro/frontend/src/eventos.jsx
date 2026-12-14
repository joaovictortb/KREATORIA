// Conexão SSE única (/eventos). Cada componente ouve só o que lhe interessa:
// o progresso é aplicado direto na tela, sem nova leitura da API.
import { createContext, useContext, useEffect, useMemo, useRef, useState } from "react";

const EventosContext = createContext({ conexao: "conectando", ouvir: () => () => {} });
const TIPOS = ["video.atualizado", "geracao.criada", "geracao.progresso", "geracao.fim", "erro.novo", "estilo.atualizado", "ressincronizar"];

export function EventosProvider({ children }) {
  const [conexao, setConexao] = useState("conectando");
  const ouvintes = useRef(new Set());

  useEffect(() => {
    let fonte;
    let espera;
    let fechado = false;
    const avisar = (tipo, dados) => ouvintes.current.forEach((fn) => fn(tipo, dados));

    const conectar = (retomada) => {
      fonte = new EventSource("/eventos");
      fonte.onopen = () => {
        setConexao("ao vivo");
        if (retomada) avisar("ressincronizar", {}); // conexão nova não sabe o que se perdeu
      };
      fonte.onerror = () => {
        setConexao("reconectando");
        if (fonte.readyState === EventSource.CLOSED && !fechado) espera = setTimeout(() => conectar(true), 3000);
      };
      TIPOS.forEach((tipo) => fonte.addEventListener(tipo, (e) => avisar(tipo, JSON.parse(e.data))));
    };

    conectar(false);
    return () => {
      fechado = true;
      clearTimeout(espera);
      fonte.close();
    };
  }, []);

  const valor = useMemo(
    () => ({
      conexao,
      ouvir: (fn) => {
        ouvintes.current.add(fn);
        return () => ouvintes.current.delete(fn);
      },
    }),
    [conexao],
  );
  return <EventosContext.Provider value={valor}>{children}</EventosContext.Provider>;
}

export const useEventos = () => useContext(EventosContext);

// `fn` pode mudar a cada desenho: vale sempre a mais nova.
export function useOuvir(fn) {
  const { ouvir } = useEventos();
  const atual = useRef(fn);
  atual.current = fn;
  useEffect(() => ouvir((tipo, dados) => atual.current(tipo, dados)), [ouvir]);
}

// Progresso ao vivo de uma geração, a partir do valor lido da API.
export function useProgresso(id, inicial) {
  const [vivo, setVivo] = useState({});
  useOuvir((tipo, dados) => {
    if (tipo === "geracao.progresso" && dados.id === id) setVivo(dados);
  });
  const daqui = vivo.id === id ? vivo : null;
  return { pct: Math.max(inicial ?? 0, daqui?.pct ?? 0), entregues: daqui?.entregues };
}
