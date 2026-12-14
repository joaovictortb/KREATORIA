// Cliente HTTP mínimo. Erros da API chegam como ErroApi com a mensagem do backend.

export class ErroApi extends Error {
  constructor(status, mensagem) {
    super(mensagem);
    this.status = status;
  }
}

export async function chamar(caminho, { metodo = "GET", corpo } = {}) {
  const resposta = await fetch(caminho, {
    method: metodo,
    headers: corpo ? { "Content-Type": "application/json" } : undefined,
    body: corpo ? JSON.stringify(corpo) : undefined,
  });
  let dados = null;
  try {
    dados = await resposta.json();
  } catch {
    dados = null;
  }
  if (!resposta.ok) {
    const mensagem = dados?.detail ?? `Erro ${resposta.status} em ${caminho}`;
    throw new ErroApi(resposta.status, typeof mensagem === "string" ? mensagem : JSON.stringify(mensagem));
  }
  return dados;
}

// Página do vídeo, já aberta na etapa.
export const videoLink = (id, etapa) => `/videos/${id.replace("/p", "/")}${etapa ? `?etapa=${etapa}` : ""}`;

export const videoPath = (id) => `/api/videos/${id.split("/").map(encodeURIComponent).join("/")}`;
