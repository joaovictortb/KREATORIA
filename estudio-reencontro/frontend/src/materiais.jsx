// Material de uma etapa: prévia de cada item, tomadas para escolher e botão de refazer só aquele item.
import { useEffect, useState } from "react";
import { chamar, videoPath } from "./api.js";

const arquivo = (id) => `/api/materiais/${id}`;
const ITEM = { imagens: "Cena", animacao: "Cena", narracao: "Bloco", legendas: "Bloco", montagem: "Vídeo", capa: "Capa" };
// Dá para refazer um item enquanto os outros ainda saem.
const ABERTA = ["pronta_para_iniciar", "aguardando_aprovacao", "erro", "travada", "gerando", "na_fila"];
const VARIACOES = 3;

const duracao = (s) => (s == null ? "Não medido" : `${s.toFixed(1).replace(".", ",")} s`);

function Legenda({ id }) {
  const [texto, setTexto] = useState("Carregando…");
  useEffect(() => {
    let vivo = true;
    fetch(arquivo(id))
      .then((r) => (r.ok ? r.text() : Promise.reject()))
      .then((t) => vivo && setTexto(t))
      .catch(() => vivo && setTexto("Não consegui abrir a legenda."));
    return () => {
      vivo = false;
    };
  }, [id]);
  return (
    <pre className="legenda" tabIndex={0}>
      {texto}
    </pre>
  );
}

function Previa({ etapa, id, titulo }) {
  if (etapa === "imagens" || etapa === "capa")
    return (
      <a href={arquivo(id)} target="_blank" rel="noreferrer" title="Abrir em tamanho real">
        <img className="previa" src={arquivo(id)} alt={titulo} loading="lazy" />
      </a>
    );
  if (etapa === "narracao") return <audio controls preload="metadata" src={arquivo(id)} aria-label={titulo} />;
  if (etapa === "legendas") return <Legenda id={id} />;
  return <video className="previa" controls loop={etapa === "animacao"} preload="metadata" src={arquivo(id)} aria-label={titulo} />;
}

function Conferencia({ meta }) {
  const graves = [...(meta.revisao?.graves ?? []), ...(meta.problemas ?? [])];
  const avisos = meta.revisao?.avisos ?? [];
  return (
    <>
      {graves.length + avisos.length > 0 && (
        <ul className="conferencia">
          {graves.map((g) => (
            <li key={g} className="grave">
              {g}
            </li>
          ))}
          {avisos.map((a) => (
            <li key={a}>{a}</li>
          ))}
        </ul>
      )}
      {meta.ouvido && <p className="mudo">Ouvido: {meta.ouvido}</p>}
    </>
  );
}

function detalhe(etapa, meta) {
  if (etapa === "narracao") {
    if (meta.importado) return "Importado do pipeline";
    if (!meta.revisao) return "Qualidade da voz: não medida";
    const ok = meta.revisao.graves.length + meta.revisao.avisos.length === 0;
    return `${duracao(meta.revisao.duracao)}${ok ? " · nada a apontar" : ""}`;
  }
  if (etapa === "montagem" && meta.duracao != null)
    return `${duracao(meta.duracao)}${meta.problemas?.length === 0 ? " · conferido: sem problemas" : ""}`;
  if (etapa === "capa" && meta.segundo != null) return `Quadro aos ${duracao(meta.segundo)}`;
  return null;
}

function Item({ etapa, item, texto, espera, aberta, ocupado, agir }) {
  const nome = etapa === "montagem" ? `Vídeo ${item.alvo}` : etapa === "capa" ? "Capa" : `${ITEM[etapa]} ${item.n}`;
  const escolhida = item.tomadas.find((t) => t.id === item.escolhido);
  const variaveis = etapa === "imagens";
  return (
    <li className={`item item-${etapa}`}>
      <div className="item-topo">
        <strong>{nome}</strong>
        {espera && <span className={`badge badge-${espera === "Gerando" ? "ativo" : "neutro"}`}>{espera}</span>}
        {item.desatualizado && (
          <span className="badge badge-espera" title="O texto ou o material de origem mudou depois desta tomada">
            Desatualizado
          </span>
        )}
      </div>
      {escolhida ? (
        <Previa key={escolhida.id} etapa={etapa} id={escolhida.id} titulo={nome} />
      ) : (
        <div className="previa previa-vazia">{espera ? `${espera}…` : "Sem arquivo ainda"}</div>
      )}
      {escolhida && detalhe(etapa, escolhida.meta) && <p className="mudo">{detalhe(etapa, escolhida.meta)}</p>}
      {escolhida && <Conferencia meta={escolhida.meta} />}
      {texto && (
        <p className="item-texto" title={texto}>
          {texto}
        </p>
      )}

      {item.tomadas.length > 1 && (
        <div className="tomadas" role="group" aria-label={`Tomadas: ${nome}`}>
          {[...item.tomadas].reverse().map((t, i) => (
            <button
              key={t.id}
              type="button"
              className="tomada"
              aria-pressed={t.id === item.escolhido}
              aria-label={`Usar a tomada ${i + 1}`}
              disabled={!aberta || ocupado}
              onClick={() => agir("escolher", { alvo: item.alvo, material_id: t.id })}
            >
              {etapa === "imagens" || etapa === "capa" ? <img src={arquivo(t.id)} alt="" loading="lazy" /> : i + 1}
            </button>
          ))}
        </div>
      )}

      {aberta && !espera && etapa !== "capa" && (
        <div className="acoes">
          <button type="button" className="secundario" disabled={ocupado} onClick={() => agir("gerar", { itens: [item.alvo] })}>
            {escolhida ? "Refazer" : "Gerar"}
          </button>
          {variaveis && (
            <button
              type="button"
              className="secundario"
              disabled={ocupado}
              onClick={() => agir("gerar", { itens: [item.alvo], variacoes: VARIACOES })}
            >
              {VARIACOES} variações
            </button>
          )}
        </div>
      )}
      {escolhida && ["montagem", "capa"].includes(etapa) && (
        <a href={arquivo(escolhida.id)} download={etapa === "capa" ? "capa.png" : `video-${item.alvo.replace(":", "x")}.mp4`}>
          Baixar
        </a>
      )}
    </li>
  );
}

export function Materiais({ video, etapa, executar, ocupado }) {
  const itens = video.materiais[etapa.etapa];
  if (!itens?.length) return null;
  const ativas = video.gerando[etapa.etapa] ?? [];
  const espera = (alvo) => {
    const dona = ativas.find((g) => g.faltam.includes(alvo));
    if (!dona) return null;
    return dona.status === "rodando" && dona.faltam[0] === alvo ? "Gerando" : "Na fila";
  };
  const cenas = new Map(video.cenas.map((c) => [c.id, c]));
  const texto = (item) =>
    ({ imagens: cenas.get(item.alvo)?.frase, animacao: cenas.get(item.alvo)?.movimento, narracao: video.blocos[item.n - 1] })[
      etapa.etapa
    ];
  const agir = (acao, corpo) =>
    executar(() => chamar(`${videoPath(video.id)}/etapas/${etapa.etapa}/${acao}`, { metodo: "POST", corpo }));

  return (
    <section className="painel-etapa" aria-label="Material gerado">
      <ul className={`grade grade-${etapa.etapa}`}>
        {itens.map((item) => (
          <Item
            key={item.alvo}
            etapa={etapa.etapa}
            item={item}
            texto={texto(item)}
            espera={espera(item.alvo)}
            aberta={ABERTA.includes(etapa.status)}
            ocupado={ocupado}
            agir={agir}
          />
        ))}
      </ul>
    </section>
  );
}
