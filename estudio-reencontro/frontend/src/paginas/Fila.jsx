import { Link } from "react-router-dom";
import { videoLink } from "../api.js";
import { useApi } from "../useApi.js";
import { Carregando, Erro, Vazio } from "../componentes.jsx";
import { ETAPA_NOME } from "../rotulos.js";

export default function Fila() {
  const fila = useApi("/api/fila-aprovacao");

  return (
    <div className="pagina">
      <h1>Fila de aprovação</h1>
      <p className="mudo">Itens que esperam o seu OK. Some daqui quando aprovado.</p>
      {fila.carregando && <Carregando />}
      <Erro mensagem={fila.erro} />
      {fila.dados?.length === 0 && <Vazio>Nada aguardando você.</Vazio>}
      {fila.dados?.length > 0 && (
        <ul className="lista">
          {fila.dados.map((item) => (
            <li key={`${item.video_id}-${item.etapa}`} className="linha">
              <Link to={videoLink(item.video_id, item.etapa)}>{item.titulo}</Link>
              <span>{ETAPA_NOME(item.etapa)}</span>
              <span className="mudo">{item.motivo}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
