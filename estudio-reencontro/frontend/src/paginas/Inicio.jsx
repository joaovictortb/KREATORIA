import { Link } from "react-router-dom";
import { Carregando, Erro, Vazio } from "../componentes.jsx";
import { usePainel } from "../painel.jsx";
import { Producao } from "../producao.jsx";
import { useApi } from "../useApi.js";

const nunca = () => false;

function Maquina() {
  const maquina = useApi("/api/maquina", { quando: nunca, aCada: 5000 });
  if (!maquina.dados) return null;
  const { gpu, voice_studio: voz } = maquina.dados;
  const gb = (mib) => (mib / 1024).toFixed(1).replace(".", ",");
  return (
    <section>
      <h2>Máquina</h2>
      <dl className="maquina">
        <Medida rotulo="Placa" valor={gpu ? `${gpu.uso_pct}%` : "Não medido"} dica={gpu?.nome ?? "nvidia-smi indisponível"} />
        {gpu && (
          <>
            <Medida
              rotulo="Memória da placa"
              valor={`${gb(gpu.memoria_usada_mib)} de ${gb(gpu.memoria_total_mib)} GB`}
              dica="Lido do nvidia-smi. Não diz qual programa ocupa a memória."
            />
            <Medida rotulo="Temperatura" valor={`${gpu.temperatura_c} °C`} />
          </>
        )}
        <Medida rotulo="Voice Studio" valor={voz ? "Ligado" : "Desligado"} dica="Verifica a porta do programa" />
      </dl>
    </section>
  );
}

function Medida({ rotulo, valor, dica }) {
  return (
    <div title={dica}>
      <dt>{rotulo}</dt>
      <dd>{valor}</dd>
    </div>
  );
}

export default function Inicio() {
  const { resumo } = usePainel();
  if (resumo.carregando) return <Carregando />;
  if (!resumo.dados) return <Erro mensagem={`Sem resposta do backend: ${resumo.erro}`} />;
  const { videos, aguardando, erros } = resumo.dados;

  return (
    <div className="pagina">
      <h1>Ao vivo</h1>
      {videos === 0 && (
        <Vazio>
          Nenhum vídeo ainda. <Link to="/videos">Criar ou importar o primeiro</Link>.
        </Vazio>
      )}
      {(aguardando > 0 || erros > 0) && (
        <section className="alerta-precisa" aria-label="Precisa de você">
          <strong>Precisa de você</strong>
          {aguardando > 0 && <Link to="/fila">{aguardando === 1 ? "1 etapa para aprovar" : `${aguardando} etapas para aprovar`}</Link>}
          {erros > 0 && <Link to="/erros">{erros === 1 ? "1 erro" : `${erros} erros`}</Link>}
        </section>
      )}
      <Producao />
      <Maquina />
    </div>
  );
}
