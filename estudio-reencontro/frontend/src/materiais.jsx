// Material de uma etapa: prévia de cada item, tomadas para escolher e botão de refazer só aquele item.
import { useEffect, useRef, useState } from "react";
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

const ehImagem = (etapa) => etapa === "imagens" || etapa === "capa";

function Previa({ etapa, id, titulo, ampliar }) {
  if (ehImagem(etapa))
    return (
      <button type="button" className="abrir-imagem" onClick={ampliar} aria-label={`Ampliar: ${titulo}`}>
        <img className="previa" src={arquivo(id)} alt="" loading="lazy" />
      </button>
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

const nomeDoItem = (etapa, item) =>
  etapa === "montagem" ? `Vídeo ${item.alvo}` : etapa === "capa" ? "Capa" : `${ITEM[etapa]} ${item.n}`;

function Tomadas({ etapa, item, aberta, ocupado, agir }) {
  if (item.tomadas.length < 2) return null;
  return (
    <div className="tomadas" role="group" aria-label={`Tomadas: ${nomeDoItem(etapa, item)}`}>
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
          {ehImagem(etapa) ? <img src={arquivo(t.id)} alt="" loading="lazy" /> : i + 1}
        </button>
      ))}
    </div>
  );
}

function Refazer({ etapa, item, ocupado, agir }) {
  return (
    <div className="acoes">
      <button type="button" className="secundario" disabled={ocupado} onClick={() => agir("gerar", { itens: [item.alvo] })}>
        {item.escolhido ? "Refazer" : "Gerar"}
      </button>
      {etapa === "imagens" && (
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
  );
}

// Imagem grande, com setas para andar entre as cenas e as tomadas logo abaixo.
function Ampliada({ etapa, itens, alvo, trocar, texto, espera, aberta, ocupado, agir }) {
  const janela = useRef(null);
  const indice = itens.findIndex((i) => i.alvo === alvo);
  const item = itens[indice];
  useEffect(() => {
    janela.current?.showModal();
  }, []);
  useEffect(() => {
    if (!item) trocar(null); // a cena foi removida com a janela aberta
  }, [item, trocar]);
  if (!item) return null;
  const ir = (passo) => itens[indice + passo] && trocar(itens[indice + passo].alvo);
  const aoTeclar = (e) => {
    if (e.key === "ArrowRight") ir(1);
    if (e.key === "ArrowLeft") ir(-1);
  };
  const nome = nomeDoItem(etapa, item);
  return (
    <dialog
      ref={janela}
      className="ampliada"
      aria-label={nome}
      onClose={() => trocar(null)}
      onKeyDown={aoTeclar}
      onClick={(e) => e.target === janela.current && janela.current.close()}
    >
      <div className="ampliada-corpo">
        {item.escolhido ? <img src={arquivo(item.escolhido)} alt={nome} /> : <div className="previa-vazia">Sem arquivo ainda</div>}
        <div className="ampliada-lado">
          <div className="etapa-topo">
            <h2>{nome}</h2>
            {itens.length > 1 && (
              <span className="mudo">
                {indice + 1} de {itens.length}
              </span>
            )}
            {espera(alvo) && <span className="badge badge-ativo">{espera(alvo)}</span>}
          </div>
          {texto(item) && <p>{texto(item)}</p>}
          <Tomadas {...{ etapa, item, aberta, ocupado, agir }} />
          {aberta && !espera(alvo) && etapa !== "capa" && <Refazer {...{ etapa, item, ocupado, agir }} />}
          {item.escolhido && (
            <a href={arquivo(item.escolhido)} target="_blank" rel="noreferrer">
              Abrir arquivo original
            </a>
          )}
          <div className="acoes">
            {itens.length > 1 && (
              <>
                <button type="button" className="secundario" disabled={indice === 0} onClick={() => ir(-1)}>
                  ← Anterior
                </button>
                <button type="button" className="secundario" disabled={indice === itens.length - 1} onClick={() => ir(1)}>
                  Próxima →
                </button>
              </>
            )}
            <button type="button" onClick={() => janela.current.close()}>
              Fechar
            </button>
          </div>
        </div>
      </div>
    </dialog>
  );
}

function Item({ etapa, item, texto, espera, aberta, ocupado, agir, ampliar }) {
  const nome = nomeDoItem(etapa, item);
  const escolhida = item.tomadas.find((t) => t.id === item.escolhido);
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
        <Previa key={escolhida.id} etapa={etapa} id={escolhida.id} titulo={nome} ampliar={ampliar} />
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

      <Tomadas {...{ etapa, item, aberta, ocupado, agir }} />
      {aberta && !espera && etapa !== "capa" && <Refazer {...{ etapa, item, ocupado, agir }} />}
      {escolhida && ["montagem", "capa"].includes(etapa) && (
        <a href={arquivo(escolhida.id)} download={etapa === "capa" ? "capa.png" : `video-${item.alvo.replace(":", "x")}.mp4`}>
          Baixar
        </a>
      )}
    </li>
  );
}

export function Materiais({ video, etapa, executar, ocupado }) {
  const [ampliado, setAmpliado] = useState(null);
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
            ampliar={() => setAmpliado(item.alvo)}
          />
        ))}
      </ul>
      {ampliado && (
        <Ampliada
          etapa={etapa.etapa}
          itens={itens}
          alvo={ampliado}
          trocar={setAmpliado}
          texto={texto}
          espera={espera}
          aberta={ABERTA.includes(etapa.status)}
          ocupado={ocupado}
          agir={agir}
        />
      )}
    </section>
  );
}
