import { Link } from "react-router-dom";
import { useApi } from "../useApi.js";
import { Carregando, Erro, Vazio } from "../componentes.jsx";
import { STATUS_NOME } from "../rotulos.js";

export default function Inicio() {
  const estado = useApi("/api/estado");
  const fila = useApi("/api/fila-aprovacao");
  const erros = useApi("/api/erros");

  if (estado.carregando) return <Carregando />;
  if (estado.erro) return <Erro mensagem={`Sem resposta do backend: ${estado.erro}`} />;

  const { videos_por_status: porStatus, geracoes_ativas: ativas, gpu, motores } = estado.dados;
  const aguardando = fila.dados?.length ?? 0;
  const travados = porStatus.travada ?? 0;
  const errosAbertos = erros.dados?.length ?? 0;
  const totalVideos = Object.values(porStatus).reduce((a, b) => a + b, 0);

  return (
    <div className="pagina">
      <h1>Ao vivo</h1>

      {(aguardando > 0 || travados > 0 || errosAbertos > 0) && (
        <section className="alerta-precisa" aria-label="Precisa de você">
          <strong>Precisa de você:</strong>
          {aguardando > 0 && <Link to="/fila">{aguardando} aguardando aprovação</Link>}
          {travados > 0 && <span>{travados} travado(s)</span>}
          {errosAbertos > 0 && <Link to="/erros">{errosAbertos} erro(s)</Link>}
        </section>
      )}

      <section className="kpis">
        <Kpi rotulo="Vídeos ativos" valor={totalVideos} dica="Vídeos não arquivados" />
        <Kpi rotulo="Gerando agora" valor={ativas.length} dica="Gerações com status na fila ou rodando" />
        <Kpi rotulo="Aguardando você" valor={aguardando} dica="Etapas com material pronto para aprovar" />
        <Kpi rotulo="Travados" valor={travados} dica="Sem sinal do motor ou acima do limite na fila" />
      </section>

      <section>
        <h2>Gerando agora</h2>
        {ativas.length === 0 ? (
          <Vazio>Nada sendo gerado neste momento.</Vazio>
        ) : (
          <ul className="lista">
            {ativas.map((g) => (
              <li key={g.id} className="linha">
                <Link to={`/videos/${g.video_id.replace("/p", "/")}`}>{g.video_id}</Link>
                <span>{g.etapa} · {g.motor}</span>
                <span>{g.status === "rodando" ? `${g.progresso_pct.toFixed(0)}%` : "na fila"}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <h2>Saúde do hardware e serviços</h2>
        <div className="kpis">
          {gpu ? (
            <>
              <Kpi rotulo="GPU · uso" valor={`${gpu.uso_pct}%`} dica={gpu.nome} />
              <Kpi
                rotulo="VRAM"
                valor={`${(gpu.memoria_usada_mib / 1024).toFixed(1)} / ${(gpu.memoria_total_mib / 1024).toFixed(1)} GB`}
                dica="Lido do nvidia-smi agora. Não diz qual processo ocupa a memória."
              />
              <Kpi rotulo="GPU · temperatura" valor={`${gpu.temperatura_c} °C`} />
            </>
          ) : (
            <Kpi rotulo="GPU" valor="Não medido" dica="nvidia-smi indisponível" />
          )}
          <Kpi
            rotulo="Voice Studio (3900)"
            valor={motores.voice_studio ? "Ativo" : "Offline"}
            dica="Porta TCP local"
          />
        </div>
      </section>

      <section>
        <h2>Vídeos por status</h2>
        {totalVideos === 0 ? (
          <Vazio>
            Nenhum vídeo ainda. <Link to="/videos">Criar o primeiro vídeo</Link>.
          </Vazio>
        ) : (
          <ul className="lista">
            {Object.entries(porStatus).map(([status, n]) => (
              <li key={status} className="linha">
                <span>{STATUS_NOME(status)}</span>
                <span>{n}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

function Kpi({ rotulo, valor, dica }) {
  return (
    <div className="kpi" title={dica}>
      <span className="kpi-rotulo">{rotulo}</span>
      <strong className="kpi-valor">{valor}</strong>
    </div>
  );
}
