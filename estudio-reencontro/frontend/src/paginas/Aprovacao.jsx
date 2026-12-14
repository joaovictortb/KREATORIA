// Tudo o que espera o seu OK, um atrás do outro, sem abrir vídeo por vídeo.
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { videoLink, videoPath } from "../api.js";
import { Carregando, Erro, Vazio } from "../componentes.jsx";
import { PainelEtapa, useAtalhos } from "../etapa.jsx";
import { usePainel } from "../painel.jsx";
import { ETAPA_NOME } from "../rotulos.js";
import { useApi } from "../useApi.js";

const chave = (item) => `${item.video_id}|${item.etapa}`;

function Conferir({ item, aoAvancar }) {
  const video = useApi(videoPath(item.video_id), {
    quando: (tipo, dados) => tipo === "video.atualizado" && dados.id === item.video_id,
  });
  if (video.carregando) return <Carregando />;
  if (!video.dados) return <Erro mensagem={video.erro} />;
  const etapa = video.dados.etapas.find((e) => e.etapa === item.etapa);
  return (
    <>
      <div className="etapa-topo">
        <h2>{item.titulo}</h2>
        <Link to={videoLink(item.video_id, item.etapa)}>Abrir o vídeo</Link>
      </div>
      <PainelEtapa video={video.dados} etapa={etapa} recarregar={video.recarregar} aoAvancar={aoAvancar} atalho />
    </>
  );
}

export default function Aprovacao() {
  const fila = useApi("/api/fila-aprovacao");
  const { avisar } = usePainel();
  const [escolhida, setEscolhida] = useState(null);
  const lugar = useRef(0);
  const itens = fila.dados ?? [];
  const achado = itens.findIndex((i) => chave(i) === escolhida);
  // O item saiu da fila (aprovado ou refeito): mostra o que ficou no lugar dele.
  const indice = achado >= 0 ? achado : Math.min(lugar.current, itens.length - 1);
  const atual = itens[indice];
  const chaveAtual = atual ? chave(atual) : null;

  useEffect(() => {
    if (!chaveAtual) return;
    lugar.current = indice;
    setEscolhida(chaveAtual);
    document.getElementById(`item-${chaveAtual}`)?.scrollIntoView({ block: "nearest" });
  }, [chaveAtual, indice]);

  const ir = (passo) => itens[indice + passo] && setEscolhida(chave(itens[indice + passo]));
  useAtalhos({ j: () => ir(1), k: () => ir(-1) });

  function aoAvancar(resposta) {
    resposta.avisos.forEach((a) => avisar({ tom: "espera", titulo: atual.titulo, texto: `Não começou sozinho. ${a}` }));
    fila.recarregar();
  }

  return (
    <div className="pagina">
      <h1>Aprovar</h1>
      {fila.carregando && <Carregando />}
      <Erro mensagem={fila.erro} />
      {fila.dados && !atual && <Vazio>Nada aguardando você.</Vazio>}
      {atual && (
        <div className="conferir">
          <aside aria-label="Fila de aprovação">
            <p className="mudo">
              {indice + 1} de {itens.length}
              <span className="dica-teclas">
                {" · "}
                <kbd>J</kbd> próximo <kbd>K</kbd> anterior
              </span>
            </p>
            <ol className="conferir-lista">
              {itens.map((item) => (
                <li key={chave(item)} id={`item-${chave(item)}`}>
                  <button
                    type="button"
                    className="conferir-item"
                    aria-current={item === atual ? "true" : undefined}
                    onClick={() => setEscolhida(chave(item))}
                  >
                    <strong>{ETAPA_NOME(item.etapa)}</strong>
                    <small>{item.titulo}</small>
                  </button>
                </li>
              ))}
            </ol>
          </aside>
          <div className="conferir-material">
            <Conferir key={chaveAtual} item={atual} aoAvancar={aoAvancar} />
          </div>
        </div>
      )}
    </div>
  );
}
