import { useEffect, useState } from "react";
import { Link, NavLink, Route, Routes } from "react-router-dom";
import { chamar, videoLink } from "./api.js";
import { Progresso } from "./componentes.jsx";
import { useEventos } from "./eventos.jsx";
import { usePainel } from "./painel.jsx";
import { ETAPA_NOME } from "./rotulos.js";
import Aprovacao from "./paginas/Aprovacao.jsx";
import Erros from "./paginas/Erros.jsx";
import Estilos from "./paginas/Estilos.jsx";
import Inicio from "./paginas/Inicio.jsx";
import Video from "./paginas/Video.jsx";
import Videos from "./paginas/Videos.jsx";

const MENU = [
  { to: "/", rotulo: "Ao vivo", fim: true },
  { to: "/fila", rotulo: "Aprovar", conta: "aguardando" },
  { to: "/videos", rotulo: "Vídeos" },
  { to: "/estilos", rotulo: "Estilos" },
  { to: "/erros", rotulo: "Erros", conta: "erros" },
];

// O que está rodando, visível em qualquer página.
function Rodando() {
  const { resumo, producao } = usePainel();
  const rodando = producao.dados?.flatMap((r) => r.rodando) ?? [];
  if (!rodando.length) return null;
  const naFila = resumo.dados?.na_fila ?? 0;
  return (
    <div className="rodando">
      {rodando.map((g) => (
        <Link key={g.id} to={videoLink(g.video_id, g.etapa)}>
          <span>{ETAPA_NOME(g.etapa)}</span>
          <small>{g.titulo}</small>
          <Progresso id={g.id} inicial={g.progresso_pct} rotulo={`${ETAPA_NOME(g.etapa)} de ${g.titulo}`} />
        </Link>
      ))}
      {naFila > 0 && <small>Mais {naFila} na fila</small>}
    </div>
  );
}

export default function App() {
  const { conexao } = useEventos();
  const { resumo, noWindows, alternarWindows } = usePainel();
  const [demo, setDemo] = useState(false);
  useEffect(() => {
    chamar("/api/config")
      .then((c) => setDemo(c.demo))
      .catch(() => {}); // sem resposta, o próprio indicador de conexão já avisa
  }, []);
  return (
    <div className="app">
      <aside className="menu" aria-label="Navegação principal">
        <div className="marca">Estúdio Reencontro</div>
        <nav>
          {MENU.map((item) => {
            const n = item.conta ? (resumo.dados?.[item.conta] ?? 0) : 0;
            return (
              <NavLink key={item.to} to={item.to} end={item.fim}>
                {item.rotulo}
                {n > 0 && <span className={`conta conta-${item.conta}`}>{n}</span>}
              </NavLink>
            );
          })}
        </nav>
        <div className="menu-pe">
          <Rodando />
          {alternarWindows && (
            <label className="opcao" title="Aparece quando o painel está em segundo plano">
              <input type="checkbox" checked={noWindows} onChange={alternarWindows} /> Avisar no Windows
            </label>
          )}
          <div className={`conexao conexao-${conexao.replace(" ", "-")}`} aria-live="polite">
            ● {conexao}
          </div>
        </div>
      </aside>
      <main className="conteudo">
        {demo && (
          <p className="aviso-demo" role="note">
            <strong>Modo demonstração.</strong> Imagens, vozes, legendas e vídeos daqui são falsos.
          </p>
        )}
        <Routes>
          <Route path="/" element={<Inicio />} />
          <Route path="/fila" element={<Aprovacao />} />
          <Route path="/videos" element={<Videos />} />
          <Route path="/videos/:serie/:parte" element={<Video />} />
          <Route path="/estilos" element={<Estilos />} />
          <Route path="/erros" element={<Erros />} />
          <Route path="*" element={<p className="vazio">Página não encontrada.</p>} />
        </Routes>
      </main>
    </div>
  );
}
