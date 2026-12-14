// Carrega um recurso da API e recarrega sempre que chega um evento do SSE.
import { useCallback, useEffect, useState } from "react";
import { chamar } from "./api.js";
import { useEventos } from "./eventos.jsx";

export function useApi(caminho) {
  const { versao } = useEventos();
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState(null);
  const [carregando, setCarregando] = useState(true);

  const recarregar = useCallback(async () => {
    if (!caminho) return;
    try {
      setDados(await chamar(caminho));
      setErro(null);
    } catch (e) {
      setErro(e.message);
    } finally {
      setCarregando(false);
    }
  }, [caminho]);

  useEffect(() => {
    recarregar();
  }, [recarregar, versao]);

  return { dados, erro, carregando, recarregar };
}
