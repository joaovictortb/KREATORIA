import { useState } from "react";
import { Link } from "react-router-dom";
import { chamar, videoLink, videoPath } from "../api.js";
import { Carregando, Erro, Vazio } from "../componentes.jsx";
import { ETAPA_NOME } from "../rotulos.js";
import { useApi } from "../useApi.js";

const data = (s) => new Date(s * 1000).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });

function Linha({ g, children }) {
  return (
    <li className="linha linha-erro">
      <div>
        <Link to={videoLink(g.video_id, g.etapa)}>{g.titulo}</Link>
        <p className="mudo">
          {ETAPA_NOME(g.etapa)} · {g.motor} · {data(g.criada_em)}
        </p>
      </div>
      <span className="erro-texto">{g.erro}</span>
      {children}
    </li>
  );
}

function Historico() {
  const erros = useApi("/api/erros?todos=true");
  if (erros.carregando) return <Carregando />;
  if (!erros.dados?.length) return <Vazio>Nenhum erro registrado.</Vazio>;
  return (
    <ul className="lista">
      {erros.dados.map((g) => (
        <Linha key={g.id} g={g} />
      ))}
    </ul>
  );
}

export default function Erros() {
  const erros = useApi("/api/erros");
  const [falha, setFalha] = useState(null);
  const [ocupado, setOcupado] = useState(null);
  const [historico, setHistorico] = useState(false);

  async function repetir(g) {
    setFalha(null);
    setOcupado(g.id);
    try {
      await chamar(`${videoPath(g.video_id)}/etapas/${g.etapa}/gerar`, { metodo: "POST" });
      await erros.recarregar();
    } catch (e) {
      setFalha(e.message);
    } finally {
      setOcupado(null);
    }
  }

  return (
    <div className="pagina">
      <h1>Erros</h1>
      <p className="mudo">Etapas paradas por falha. “Repetir” faz só o que falta.</p>
      {erros.carregando && <Carregando />}
      <Erro mensagem={falha ?? erros.erro} />
      {erros.dados?.length === 0 && <Vazio>Nenhum erro pendente.</Vazio>}
      {erros.dados?.length > 0 && (
        <ul className="lista">
          {erros.dados.map((g) => (
            <Linha key={g.id} g={g}>
              <button type="button" disabled={ocupado === g.id} onClick={() => repetir(g)} aria-label={`Repetir ${ETAPA_NOME(g.etapa)} de ${g.titulo}`}>
                Repetir
              </button>
            </Linha>
          ))}
        </ul>
      )}
      <details onToggle={(e) => setHistorico(e.currentTarget.open)}>
        <summary>Histórico completo</summary>
        {historico && <Historico />}
      </details>
    </div>
  );
}
