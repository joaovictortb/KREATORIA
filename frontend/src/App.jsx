import { NavLink, Route, Routes } from "react-router-dom";
import { useEventos } from "./eventos.jsx";
import Inicio from "./paginas/Inicio.jsx";
import Videos from "./paginas/Videos.jsx";
import Video from "./paginas/Video.jsx";
import Fila from "./paginas/Fila.jsx";
import Erros from "./paginas/Erros.jsx";

const MENU = [
  { to: "/", rotulo: "Ao vivo", fim: true },
  { to: "/fila", rotulo: "Fila de aprovação" },
  { to: "/videos", rotulo: "Vídeos" },
  { to: "/erros", rotulo: "Erros" },
];

export default function App() {
  const { conexao } = useEventos();
  return (
    <div className="app">
      <aside className="menu" aria-label="Navegação principal">
        <div className="marca">Estúdio Reencontro</div>
        <nav>
          {MENU.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.fim}>
              {item.rotulo}
            </NavLink>
          ))}
        </nav>
        <div className={`conexao conexao-${conexao.replace(" ", "-")}`} aria-live="polite">
          ● {conexao}
        </div>
      </aside>
      <main className="conteudo">
        <Routes>
          <Route path="/" element={<Inicio />} />
          <Route path="/fila" element={<Fila />} />
          <Route path="/videos" element={<Videos />} />
          <Route path="/videos/:serie/:parte" element={<Video />} />
          <Route path="/erros" element={<Erros />} />
          <Route path="*" element={<p className="vazio">Página não encontrada.</p>} />
        </Routes>
      </main>
    </div>
  );
}
