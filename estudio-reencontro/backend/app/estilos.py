"""Modelos de estilo: os que vêm prontos e as regras de aplicar num vídeo. Funções puras."""

from __future__ import annotations

import re

from .dominio import Estilo, Video, Visual

# Final que os prompts do pipeline já trazem. Um estilo novo entra no lugar dele: dois estilos no mesmo prompt brigam.
FINAL_DO_PIPELINE = re.compile(
    r"[\s,.]*epic biblical oil painting, cinematic composition(, no text, no letters, no signature)?[\s.]*$",
    re.IGNORECASE,
)
SEM_TEXTO = "no text, no letters, no signature"  # a imagem não pode trazer letras: o texto é do render

# Só o primeiro é o formato aprovado. Os outros usam textos de estilo que o pipeline já tem (posts e capa do canal).
PRONTOS = (
    Estilo(id="padrao", nome="Padrão do canal"),
    Estilo(
        id="aquarela",
        nome="Aquarela suave",
        visual=Visual(
            imagem="delicate watercolor on textured paper, soft pastel colors, airy, high quality illustration",
            cor_destaque="#F2B8A0",
            fonte="georgia",
            fusao=0.8,
        ),
    ),
    Estilo(
        id="luz-dourada",
        nome="Luz dourada",
        visual=Visual(
            imagem="painterly watercolor and soft oil illustration, warm golden hour light, cinematic, "
            "rich but gentle colors, high quality",
            cor_destaque="#FFB648",
            fonte="cinzel",
            legenda=1.15,
        ),
    ),
)


def prompt_final(prompt: str, imagem: str) -> str:
    """Prompt que vai para o motor. Sem estilo de imagem, vai exatamente o que foi escrito na cena."""
    prompt, imagem = prompt.strip(), imagem.strip(" ,.")
    if not prompt or not imagem:
        return prompt
    return f"{FINAL_DO_PIPELINE.sub('', prompt)}. {imagem}, {SEM_TEXTO}"


def aplicar(estilo: Estilo, video: Video) -> None:
    video.visual = estilo.visual.model_copy()
    video.estilo_id = estilo.id
    video.apresentacao.camera = estilo.camera
    video.apresentacao.intervalo_blocos = estilo.intervalo_blocos
    if estilo.narrador_id:
        video.narrador_id = estilo.narrador_id


def em_dia(estilo: Estilo, video: Video) -> bool:
    """O vídeo ainda está igual ao modelo? Muda quando o modelo é editado ou o vídeo é ajustado à mão."""
    copia = video.model_copy(deep=True)
    aplicar(estilo, copia)
    return (copia.visual, copia.apresentacao, copia.narrador_id) == (
        video.visual,
        video.apresentacao,
        video.narrador_id,
    )


def herdar(origem: Video, video: Video) -> None:
    """Parte nova de uma série começa com a mesma aparência e voz da anterior."""
    video.visual = origem.visual.model_copy()
    video.estilo_id = origem.estilo_id
    video.narrador_id = origem.narrador_id
    for campo in ("camera", "intervalo_blocos", "velocidade", "pausa_frase", "pausa_virgula", "musica"):
        setattr(video.apresentacao, campo, getattr(origem.apresentacao, campo))
