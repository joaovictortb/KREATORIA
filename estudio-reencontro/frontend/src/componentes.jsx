import { STATUS_NOME, STATUS_TOM, ETAPA_NOME } from "./rotulos.js";

export function StatusBadge({ status }) {
  const tom = STATUS_TOM[status] ?? "neutro";
  return <span className={`badge badge-${tom}`}>{STATUS_NOME(status)}</span>;
}

export function StageRail({ etapas, onEscolher, etapaSelecionada }) {
  return (
    <ol className="trilho" aria-label="Etapas do vídeo">
      {etapas.map((e) => (
        <li key={e.etapa}>
          <button
            type="button"
            className={`pilula pilula-${STATUS_TOM[e.status] ?? "neutro"}${
              etapaSelecionada === e.etapa ? " pilula-selecionada" : ""
            }`}
            onClick={() => onEscolher?.(e.etapa)}
            title={e.motivo || STATUS_NOME(e.status)}
          >
            <span>{ETAPA_NOME(e.etapa)}</span>
            <small>{STATUS_NOME(e.status)}</small>
          </button>
        </li>
      ))}
    </ol>
  );
}

export function Carregando() {
  return <p className="vazio" role="status">Carregando…</p>;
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
