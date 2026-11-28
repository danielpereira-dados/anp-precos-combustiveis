"""Gera docs/capa.png (1200x630), a imagem de prévia do painel em redes sociais.

Desenha o título e a linha da gasolina a partir de docs/dados.json.
Uso: python scripts/capa.py
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
FONTES = Path("C:/Windows/Fonts")


def fonte(nome: str, tamanho: int) -> ImageFont.FreeTypeFont:
    for candidato in (FONTES / nome, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")):
        if candidato.exists():
            return ImageFont.truetype(str(candidato), tamanho)
    return ImageFont.load_default()


def main() -> None:
    dados = json.loads((RAIZ / "docs" / "dados.json").read_text(encoding="utf-8"))
    serie = [x for x in dados["serie_mensal"] if x["produto"] == "GASOLINA"]

    W, H, S = 1200, 630, 2
    img = Image.new("RGB", (W * S, H * S), (18, 22, 20))
    d = ImageDraw.Draw(img)
    verde, cinza, branco = (79, 194, 163), (154, 166, 159), (229, 235, 231)

    d.text((70 * S, 70 * S), "Preços de combustíveis no Brasil", font=fonte("segoeuib.ttf", 58 * S), fill=branco)
    d.text((70 * S, 150 * S), "Pipeline em Python + DuckDB com dados abertos da ANP",
           font=fonte("segoeui.ttf", 30 * S), fill=cinza)

    precos = [x["preco_medio"] for x in serie]
    lo, hi = min(precos) - 0.1, max(precos) + 0.1
    x0, x1, y0, y1 = 70, 1130, 260, 520
    pontos = [
        ((x0 + (x1 - x0) * i / (len(serie) - 1)) * S, (y1 - (y1 - y0) * (p - lo) / (hi - lo)) * S)
        for i, p in enumerate(precos)
    ]
    d.line(pontos, fill=verde, width=6 * S, joint="curve")
    ux, uy = pontos[-1]
    d.ellipse([ux - 9 * S, uy - 9 * S, ux + 9 * S, uy + 9 * S], fill=verde)

    rodape = (f"Gasolina: R$ {precos[0]:.2f} ({serie[0]['mes']}) → R$ {precos[-1]:.2f} ({serie[-1]['mes']})"
              .replace(".", ","))
    d.text((70 * S, 560 * S), rodape, font=fonte("segoeui.ttf", 28 * S), fill=branco)

    img.resize((W, H), Image.LANCZOS).save(RAIZ / "docs" / "capa.png", optimize=True)


if __name__ == "__main__":
    main()
