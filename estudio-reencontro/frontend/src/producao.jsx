// O que cada recurso do computador está fazendo agora e o que vem depois.
import { useState } from "react";
import { Link } from "react-router-dom";
import { chamar, videoLink } from "./api.js";
import { useApi } from "./useApi.js";
import { Carregando, Erro } from "./componentes.jsx";
import { ETAPA_NOME } from "./rotulos.js";

const RECURSO = {
  placa: { nome: "Placa de vídeo", dica: "Imagens, animação e narração. Um trabalho por vez." },
  processador: { nome: "Processador", dica: "Legendas, montagem e capa. Rodam junto com a placa." },
};

function situacao(g) {
  if (g.status === "cancelada") return "Parando…";
  if (g.status === "na_fila") return "Começando…";
  return g.total > 1 ? `${g.progresso_pct.toFixed(0)}% · ${g.entregues} de ${g.total}` : `${g.progresso_pct.toFixed(0)}%`;
}

function Trabalho({ g, lugar, agir, ocupado }) {
  const nome = `${ETAPA_NOME(g.etapa)} de ${g.titulo}`;
  return (
    <li className="trabalho">
      <div>
        <Link to={videoLink(g.video_id, g.etapa)}>{g.titulo}</Link>
        <p className="mudo">
          {ETAPA_NOME(g.etapa)} · {lugar ? `${lugar}º da fila` : situacao(g)}
        </p>
      </div>
      <div className="acoes">
        {lugar > 1 && (
          <button
            type="button"
            className="secundario"
            disabled={ocupado}
            aria-label={`Passar na frente: ${nome}`}
            onClick={() => agir(`/api/geracoes/${g.id}/priorizar`)}
          >
            Passar na frente
          </button>
        )}
        {g.status !== "cancelada" && (
          <button
            type="button"
            className="secundario"
            disabled={ocupado}
            aria-label={`Cancelar: ${nome}`}
            onClick={() => agir(`/api/geracoes/${g.id}/cancelar`)}
          >
            Cancelar
          </button>
        )}
      </div>
      {!lugar && <progress max="100" value={g.progresso_pct} aria-label={`Progresso: ${nome}`} />}
    </li>
  );
}

export function Producao() {
  const producao = useApi("/api/producao");
  const [erro, setErro] = useState(null);
  const [ocupado, setOcupado] = useState(false);

  async function agir(caminho) {
    setErro(null);
    setOcupado(true);
    try {
      await chamar(caminho, { metodo: "POST" });
      await producao.recarregar();
    } catch (e) {
      setErro(e.message);
    } finally {
      setOcupado(false);
    }
  }

  if (producao.carregando) return <Carregando />;
  return (
    <section>
      <h2>Produção</h2>
      <Erro mensagem={erro ?? producao.erro} />
      <div className="recursos">
        {producao.dados?.map((r) => (
          <section key={r.recurso} className="painel-etapa" aria-label={RECURSO[r.recurso].nome}>
            <div className="item-topo">
              <strong>{RECURSO[r.recurso].nome}</strong>
              <span className="mudo">
                {r.rodando.length} de {r.capacidade} em uso · {r.esperando.length} na fila
              </span>
            </div>
            <p className="mudo">{RECURSO[r.recurso].dica}</p>
            {r.ocupado_por && <p className="aviso">Placa em uso por: {r.ocupado_por}</p>}
            {r.rodando.length + r.esperando.length === 0 ? (
              <p className="vazio">Livre.</p>
            ) : (
              <ul className="lista">
                {r.rodando.map((g) => (
                  <Trabalho key={g.id} g={g} agir={agir} ocupado={ocupado} />
                ))}
                {r.esperando.map((g, i) => (
                  <Trabalho key={g.id} g={g} lugar={i + 1} agir={agir} ocupado={ocupado} />
                ))}
              </ul>
            )}
          </section>
        ))}
      </div>
    </section>
  );
}
