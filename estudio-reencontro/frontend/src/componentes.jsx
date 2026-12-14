import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { videoLink } from "./api.js";
import { useProgresso } from "./eventos.jsx";
import { ETAPA_NOME, GRUPOS, STATUS_NOME, STATUS_TOM } from "./rotulos.js";

export function StatusBadge({ status }) {
  const tom = STATUS_TOM[status] ?? "neutro";
  return <span className={`badge badge-${tom}`}>{STATUS_NOME(status)}</span>;
}

// Os ramos de imagem e de voz andam ao mesmo tempo e se juntam no final.
export function StageRail({ etapas, onEscolher, etapaSelecionada }) {
  const porNome = new Map(etapas.map((e) => [e.etapa, e]));
  return (
    <div className="trilho" aria-label="Etapas do vídeo">
      {GRUPOS.map((g) => (
        <section key={g.nome} className={`trilho-grupo trilho-${g.area}`} aria-label={g.nome}>
          <small>{g.nome}</small>
          <ol>
            {g.etapas.map((nome) => {
              const e = porNome.get(nome);
              return (
                <li key={nome}>
                  <button
                    type="button"
                    className={`pilula pilula-${STATUS_TOM[e.status] ?? "neutro"}`}
                    aria-current={etapaSelecionada === nome ? "step" : undefined}
                    onClick={() => onEscolher(nome)}
                    title={e.motivo || STATUS_NOME(e.status)}
                  >
                    <span>{ETAPA_NOME(nome)}</span>
                    <small>{STATUS_NOME(e.status)}</small>
                  </button>
                </li>
              );
            })}
          </ol>
        </section>
      ))}
    </div>
  );
}

// Uma linha por etapa aberta: o vídeo pode estar em mais de uma ao mesmo tempo.
export function Frentes({ video }) {
  if (!video.frentes.length) return <StatusBadge status="concluido" />;
  return (
    <ul className="frentes">
      {video.frentes.map((f) => (
        <li key={f.etapa}>
          <Link to={videoLink(video.id, f.etapa)}>{ETAPA_NOME(f.etapa)}</Link> <StatusBadge status={f.status} />
          {f.rodando ? (
            <Progresso id={f.rodando.id} inicial={f.rodando.progresso_pct} rotulo={ETAPA_NOME(f.etapa)} />
          ) : (
            f.motivo && f.status !== "aguardando_aprovacao" && <small> {f.motivo}</small>
          )}
        </li>
      ))}
    </ul>
  );
}

export function Progresso({ id, inicial, rotulo }) {
  const { pct } = useProgresso(id, inicial);
  return (
    <span className="progresso">
      <progress max="100" value={pct} aria-label={`Progresso: ${rotulo}`} />
      <small>{pct.toFixed(0)}%</small>
    </span>
  );
}

export function tempo(segundos) {
  const s = Math.max(0, Math.round(segundos));
  if (s < 60) return `${s} s`;
  if (s < 3600) return `${Math.floor(s / 60)} min ${s % 60} s`;
  return `${Math.floor(s / 3600)} h ${Math.floor((s % 3600) / 60)} min`;
}

// Tempo desde `inicio` (segundos do relógio deste PC, o mesmo do backend).
export function Decorrido({ inicio }) {
  const [agora, setAgora] = useState(() => Date.now() / 1000);
  useEffect(() => {
    const relogio = setInterval(() => setAgora(Date.now() / 1000), 1000);
    return () => clearInterval(relogio);
  }, []);
  return <>{tempo(agora - inicio)}</>;
}

export function Carregando() {
  return (
    <p className="vazio" role="status">
      Carregando…
    </p>
  );
}

export function Vazio({ children }) {
  return <p className="vazio">{children}</p>;
}

export function Erro({ mensagem }) {
  if (!mensagem) return null;
  return (
    <p className="erro" role="alert">
      {mensagem}
    </p>
  );
}
