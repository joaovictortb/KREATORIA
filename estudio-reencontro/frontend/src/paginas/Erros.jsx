import { Link } from "react-router-dom";
import { videoLink } from "../api.js";
import { useApi } from "../useApi.js";
import { Carregando, Erro, Vazio } from "../componentes.jsx";
import { ETAPA_NOME } from "../rotulos.js";

export default function Erros() {
  const erros = useApi("/api/erros");

  return (
    <div className="pagina">
      <h1>Erros</h1>
      <p className="mudo">Gerações que falharam. A mensagem vem direto do motor ou do backend.</p>
      {erros.carregando && <Carregando />}
      <Erro mensagem={erros.erro} />
      {erros.dados?.length === 0 && <Vazio>Nenhum erro registrado.</Vazio>}
      {erros.dados?.length > 0 && (
        <ul className="lista">
          {erros.dados.map((g) => (
            <li key={g.id} className="linha linha-erro">
              <Link to={videoLink(g.video_id, g.etapa)}>{g.video_id}</Link>
              <span>{ETAPA_NOME(g.etapa)} · {g.motor}</span>
              <span className="erro-texto">{g.erro}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
