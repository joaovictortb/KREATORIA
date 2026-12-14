// Rótulos em português e cores semânticas. Mesmo status = mesma cor em todas as telas.

export const ETAPA_ROTULO = {
  ideia: "Ideia",
  roteiro: "Roteiro",
  cenas: "Cenas",
  personagens: "Personagens",
  imagens: "Imagens",
  animacao: "Animação",
  narracao: "Narração",
  legendas: "Legendas",
  montagem: "Montagem",
  capa: "Capa",
  revisao: "Revisão",
  agendamento: "Agendamento",
  publicacao: "Publicação",
};

// Como as etapas aparecem no trilho. As dependências reais ficam em `dominio.py` (DEPENDE_DE).
export const GRUPOS = [
  { nome: "Texto", area: "texto", etapas: ["ideia", "roteiro"] },
  { nome: "Imagem", area: "imagem", etapas: ["cenas", "personagens", "imagens", "animacao"] },
  { nome: "Voz", area: "voz", etapas: ["narracao", "legendas"] },
  { nome: "Final", area: "final", etapas: ["montagem", "capa", "revisao", "agendamento", "publicacao"] },
];

export const STATUS_ROTULO = {
  bloqueada: "Bloqueada",
  pronta_para_iniciar: "Pronta",
  na_fila: "Na fila",
  gerando: "Gerando",
  aguardando_aprovacao: "Aguarda você",
  aprovada: "Aprovada",
  pulada: "Pulada",
  erro: "Erro",
  travada: "Travada",
  concluido: "Concluído",
};

// Grupo visual: "ativo" (azul), "espera" (âmbar), "ok" (verde), "falha" (vermelho), "neutro" (cinza)
export const STATUS_TOM = {
  gerando: "ativo",
  na_fila: "ativo",
  aguardando_aprovacao: "espera",
  aprovada: "ok",
  concluido: "ok",
  erro: "falha",
  travada: "falha",
  pronta_para_iniciar: "neutro",
  bloqueada: "neutro",
  pulada: "neutro",
};

export const ETAPA_NOME = (etapa) => ETAPA_ROTULO[etapa] ?? etapa;
export const STATUS_NOME = (status) => STATUS_ROTULO[status] ?? status;
