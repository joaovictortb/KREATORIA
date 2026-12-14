// Escolha e aplicação de estilos, usadas na página do vídeo e no lote.
import { useState } from "react";
import { chamar } from "./api.js";
import { Erro } from "./componentes.jsx";
import { useApi } from "./useApi.js";

// Aplicar um estilo publica `video.atualizado`, e isso muda a contagem de uso.
export const useEstilos = () =>
  useApi("/api/estilos", { quando: (tipo) => tipo === "estilo.atualizado" || tipo === "video.atualizado" });

export function OpcoesDeEstilo({ estilos }) {
  return estilos?.map((e) => (
    <option key={e.id} value={e.id}>
      {e.nome}
    </option>
  ));
}

export const aplicarEstilo = (id, videos) =>
  chamar(`/api/estilos/${id}/aplicar`, { metodo: "POST", corpo: { videos } });

export function EstiloDoVideo({ video, aoAplicar }) {
  const estilos = useEstilos();
  const [escolha, setEscolha] = useState(null);
  const [ocupado, setOcupado] = useState(false);
  const [retorno, setRetorno] = useState(null);
  const atual = estilos.dados?.find((e) => e.id === video.estilo_id);
  const diferente = atual?.diferentes.includes(video.id);
  const id = escolha ?? atual?.id ?? "";

  async function aplicar() {
    setRetorno(null);
    setOcupado(true);
    try {
      const r = await aplicarEstilo(id, [video.id]);
      setRetorno({ avisos: r.avisos });
      setEscolha(null);
      await aoAplicar();
    } catch (e) {
      setRetorno({ erro: e.message });
    } finally {
      setOcupado(false);
    }
  }

  if (!estilos.dados) return <Erro mensagem={estilos.erro} />;
  return (
    <div>
      <div className="estilo-do-video">
        <label>
          Estilo{" "}
          <select value={id} onChange={(e) => setEscolha(e.target.value)}>
            {!atual && <option value="">{video.estilo_id ? "Estilo apagado (visual mantido)" : "Nenhum escolhido"}</option>}
            <OpcoesDeEstilo estilos={estilos.dados} />
          </select>
        </label>
        {id && (id !== atual?.id || diferente) && (
          <button type="button" disabled={ocupado} onClick={aplicar}>
            {id === atual?.id ? "Aplicar de novo" : "Aplicar estilo"}
          </button>
        )}
        {diferente && id === atual?.id && <span className="mudo">Este vídeo está diferente do estilo salvo.</span>}
      </div>
      <Erro mensagem={retorno?.erro} />
      {retorno?.avisos?.map((a) => (
        <p key={a} className="aviso" role="status">
          {a}
        </p>
      ))}
    </div>
  );
}
