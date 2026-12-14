// Carrega um recurso da API e recarrega quando chega um evento que o afeta.
import { useCallback, useEffect, useRef, useState } from "react";
import { chamar } from "./api.js";
import { useOuvir } from "./eventos.jsx";

const AGRUPAR_MS = 150; // eventos em rajada viram uma leitura só
const semProgresso = (tipo) => tipo !== "geracao.progresso";

// `quando(tipo, dados)`: quais eventos pedem nova leitura. `aCada`: leitura periódica em ms, com a aba visível.
export function useApi(caminho, { quando = semProgresso, aCada } = {}) {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState(null);
  const [carregando, setCarregando] = useState(true);
  const pedido = useRef(0);
  const pendente = useRef(null);

  const recarregar = useCallback(async () => {
    if (!caminho) return;
    const meu = ++pedido.current;
    try {
      const novos = await chamar(caminho);
      if (meu !== pedido.current) return; // uma leitura mais nova já foi pedida
      setDados(novos);
      setErro(null);
    } catch (e) {
      if (meu === pedido.current) setErro(e.message);
    } finally {
      if (meu === pedido.current) setCarregando(false);
    }
  }, [caminho]);

  useEffect(() => {
    recarregar();
    return () => {
      pedido.current++;
      clearTimeout(pendente.current);
      pendente.current = null;
    };
  }, [recarregar]);

  useEffect(() => {
    if (!aCada) return undefined;
    const relogio = setInterval(() => document.visibilityState === "visible" && recarregar(), aCada);
    return () => clearInterval(relogio);
  }, [aCada, recarregar]);

  useOuvir((tipo, corpo) => {
    if (pendente.current || (tipo !== "ressincronizar" && !quando(tipo, corpo))) return;
    pendente.current = setTimeout(() => {
      pendente.current = null;
      recarregar();
    }, AGRUPAR_MS);
  });

  return { dados, erro, carregando, recarregar };
}
