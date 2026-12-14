import React, { useEffect, useRef, useState } from "react";

// ---------- conexão ao vivo (SSE) ----------
function useAoVivo() {
  const [estado, setEstado] = useState(null);
  const [conexao, setConexao] = useState({ status: "conectando", ultimaMsg: 0, coletadoEm: 0, servidor: 0 });
  const fonte = useRef(null);

  useEffect(() => {
    let vivo = true;
    const abrir = () => {
      fonte.current?.close();
      const es = new EventSource("/eventos");
      fonte.current = es;
      const marcar = (d) =>
        setConexao({ status: "ok", ultimaMsg: Date.now(), coletadoEm: d.coletadoEm, servidor: d.servidor });
      es.addEventListener("estado", (e) => {
        const d = JSON.parse(e.data);
        setEstado(d);
        marcar(d);
      });
      es.addEventListener("batida", (e) => marcar(JSON.parse(e.data)));
      es.onerror = () => vivo && setConexao((c) => ({ ...c, status: "caiu" }));
    };
    abrir();
    // se a conexão ficar muda (sem batida) por 10 s, reabre na marra
    const vigia = setInterval(() => {
      setConexao((c) => {
        if (c.ultimaMsg && Date.now() - c.ultimaMsg > 10000) abrir();
        return c;
      });
    }, 5000);
    return () => {
      vivo = false;
      clearInterval(vigia);
      fonte.current?.close();
    };
  }, []);
  return { estado, conexao };
}

function useRelogio() {
  const [, set] = useState(0);
  useEffect(() => {
    const t = setInterval(() => set((x) => x + 1), 1000);
    return () => clearInterval(t);
  }, []);
}

// ---------- formatação ----------
const duracao = (s) => {
  s = Math.max(0, Math.round(s));
  if (s < 60) return `${s} s`;
  if (s < 3600) return `${Math.floor(s / 60)} min ${s % 60 ? (s % 60) + " s" : ""}`.trim();
  if (s < 86400) return `${Math.floor(s / 3600)} h ${Math.floor((s % 3600) / 60)} min`;
  return `${Math.floor(s / 86400)} d ${Math.floor((s % 86400) / 3600)} h`;
};
const hora = (t) =>
  new Date(t * 1000).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
const dia = (t) => {
  const d = new Date(t * 1000);
  const hoje = new Date();
  return d.toDateString() === hoje.toDateString()
    ? hora(t)
    : d.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
};
const arroba = (a) => (a && a !== "?" ? "@" + a : "sem dono");

// ---------- partes da tela ----------
function Aviso({ conexao, estado }) {
  const agora = Date.now();
  if (conexao.status === "conectando" && !estado) return <div className="aviso info">Conectando ao painel…</div>;
  const semMsg = conexao.ultimaMsg ? (agora - conexao.ultimaMsg) / 1000 : 999;
  if (conexao.status === "caiu" || semMsg > 5)
    return (
      <div className="aviso ruim">
        Sem conexão com o painel {conexao.ultimaMsg ? `desde ${hora(conexao.ultimaMsg / 1000)}` : ""}. Tentando de novo
        sozinho… O que está abaixo pode estar desatualizado.
      </div>
    );
  const atraso = conexao.servidor - conexao.coletadoEm;
  if (atraso > 10)
    return (
      <div className="aviso ruim">
        Os dados estão velhos: a última leitura dos agentes foi há {duracao(atraso)}. O coletor pode ter travado.
      </div>
    );
  return null;
}

function Barra({ pct }) {
  if (pct == null) return null;
  return (
    <div className="barra" title="medido pelo log do programa">
      <div style={{ width: `${pct}%` }} />
      <span>{pct}%</span>
    </div>
  );
}

function Trabalho({ t, agora }) {
  return (
    <div className="trabalho">
      {t.preview && <img className="mini" src={`/arquivo?id=${t.preview}`} alt="" />}
      <div className="trabalho-corpo">
        <div className="trabalho-titulo">
          {t.funcao} <span className="mut">· {t.rotulo}</span>
        </div>
        <div className="mut">
          há {duracao(agora - t.desde)} (desde {hora(t.desde)})
          {t.novos ? ` · ${t.novos} arquivo${t.novos > 1 ? "s" : ""} novo${t.novos > 1 ? "s" : ""}` : ""}
          {t.ultimoArquivo ? ` · último: ${t.ultimoArquivo}` : ""}
        </div>
        <Barra pct={t.pct} />
        {t.ultimaLinha && (
          <div className="linha" title={t.log}>
            {t.ultimaLinha}
          </div>
        )}
      </div>
    </div>
  );
}

function CartaoAgora({ c, agora }) {
  const ocupado = c.trabalhos.length > 0;
  return (
    <div className={`cartao ${ocupado ? "ocupado" : ""}`}>
      <div className="cartao-topo">
        <span className="ponto" />
        <b>{arroba(c.agente)}</b>
        <span className="mut">trabalhando há {duracao(agora - c.desde)}</span>
        {c.sessao?.modelo && <span className="selo">{c.sessao.modelo}</span>}
      </div>
      {c.acao && (
        <div className="acao">
          {c.acao.texto} <span className="mut">· há {duracao(agora - c.acao.quando)}</span>
        </div>
      )}
      {c.trabalhos.map((t) => (
        <Trabalho key={t.id} t={t} agora={agora} />
      ))}
      {c.recado && (
        <div className="recado mut">
          Informado pelo agente: {c.recado.texto}
          {c.recado.etapa ? ` (${c.recado.etapa})` : ""}
        </div>
      )}
    </div>
  );
}

function Item({ h, erro }) {
  return (
    <li className={erro ? "erro" : ""}>
      {h.preview && <img className="mini" src={`/arquivo?id=${h.preview}`} alt="" />}
      <div>
        <div>
          <b>{h.agente ? arroba(h.agente) : h.funcao}</b> {h.agente ? h.funcao : ""}
          <span className="mut"> · {h.rotulo}</span>
        </div>
        <div className="mut">
          {erro ? "falhou" : "terminou"} às {dia(h.fim)}
          {h.duracao ? ` · levou ${duracao(h.duracao)}` : ""}
          {h.novos && h.tipo === "programa" ? ` · ${h.novos} arquivo${h.novos > 1 ? "s" : ""}` : ""}
          {h.motivo ? ` · ${h.motivo}` : ""}
        </div>
        {h.ultimaLinha && <div className="linha">{h.ultimaLinha}</div>}
      </div>
    </li>
  );
}

function Lista({ itens, erro, vazio }) {
  if (!itens?.length) return <p className="mut vazio">{vazio}</p>;
  return (
    <ul className="lista">
      {itens.map((h) => (
        <Item key={h.id + h.fim} h={h} erro={erro} />
      ))}
    </ul>
  );
}

export default function App() {
  const { estado, conexao } = useAoVivo();
  useRelogio();
  // relógio do servidor, para "há quanto tempo" não depender do relógio do navegador
  const desvio = conexao.servidor && conexao.ultimaMsg ? conexao.servidor - conexao.ultimaMsg / 1000 : 0;
  const agora = Date.now() / 1000 + desvio;
  const e = estado || { agora: [], terminou: [], erros: [], parados: [] };
  const gpu = e.gpu;

  return (
    <main>
      <header>
        <h1>Agentes ao vivo</h1>
        <div className="mut">
          {conexao.status === "ok" ? <span className="ok-dot">● ao vivo</span> : <span className="ruim-dot">● desconectado</span>}
          {conexao.coletadoEm ? ` · leitura às ${hora(conexao.coletadoEm)}` : ""}
          {gpu ? ` · placa de vídeo ${gpu.uso}% · ${(gpu.mem / 1024).toFixed(1)}/${(gpu.total / 1024).toFixed(1)} GB · ${gpu.temp} °C` : ""}
        </div>
      </header>
      <Aviso conexao={conexao} estado={estado} />

      <section>
        <h2>Agora</h2>
        {e.agora.length ? (
          <div className="cartoes">
            {e.agora.map((c) => (
              <CartaoAgora key={c.agente} c={c} agora={agora} />
            ))}
          </div>
        ) : (
          <p className="mut vazio">Nenhum agente trabalhando neste momento.</p>
        )}
        {e.parados.length > 0 && (
          <div className="parados">
            <span className="mut">Parados:</span>
            {e.parados.map((p) => (
              <span key={p.agente} className="parado" title={p.acao || ""}>
                {arroba(p.agente)} <span className="mut">{p.ultimo ? `há ${duracao(agora - p.ultimo)}` : "sem atividade"}</span>
              </span>
            ))}
          </div>
        )}
      </section>

      <div className="colunas">
        <section>
          <h2>Terminou</h2>
          <Lista itens={e.terminou} vazio="Nada terminou ainda." />
        </section>
        <section>
          <h2 className="titulo-erro">Deu erro</h2>
          <Lista itens={e.erros} erro vazio="Nenhum erro. 🙌" />
        </section>
      </div>
    </main>
  );
}
