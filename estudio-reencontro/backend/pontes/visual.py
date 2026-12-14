"""Aplica um visual ao render aprovado (`estudio.render_jose`) sem editar o arquivo dele.

Troca só constantes e fontes do módulo, dentro deste processo. O que não é trocado fica como o pipeline define.
"""

TAMANHOS_LEGENDA = (82, 58)  # vertical e horizontal, em render_jose.renderizar
NEGRITO, ITALICO, LEGENDA = "georgiab.ttf", "georgiai.ttf", "segoeuib.ttf"


def _cor(texto: str) -> tuple[int, int, int, int]:
    h = texto.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255


def aplicar(rj, visual: dict) -> None:
    rj.GOLD, rj.WHITE = _cor(visual["cor_destaque"]), _cor(visual["cor_texto"])
    rj.XF, rj.MUSICA_LUFS = float(visual["fusao"]), float(visual["musica_lufs"])
    fonte, escala = visual["fonte"], float(visual["legenda"])
    original, cinzel = rj.F, rj.F_gancho

    def escolher(nome, tam):
        if nome == LEGENDA and tam in TAMANHOS_LEGENDA:
            tam = round(tam * escala)
        if nome == NEGRITO and fonte == "cinzel":
            return cinzel(round(tam * 0.9))  # Cinzel é mais larga que a Georgia
        if fonte == "segoe":
            nome = {NEGRITO: "segoeuib.ttf", ITALICO: "segoeuii.ttf"}.get(nome, nome)
        return original(nome, tam)

    rj.F = escolher
    if fonte in ("georgia", "segoe"):
        rj.F_gancho = lambda tam: escolher(NEGRITO, tam)
