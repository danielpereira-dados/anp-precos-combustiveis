"""Pipeline completo: descobrir -> baixar -> carregar -> indicadores.

Uso:
    python -m anp_precos             # roda tudo
    python -m anp_precos --desde 2025
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from .baixar import baixar
from .carregar import carregar
from .descobrir import descobrir
from .indicadores import calcular

RAIZ = Path(__file__).resolve().parents[2]
PASTA_RAW = RAIZ / "data" / "raw"
BANCO = RAIZ / "data" / "anp.duckdb"
SAIDA = RAIZ / "docs" / "dados.json"

log = logging.getLogger("anp_precos")


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline de preços de combustíveis da ANP")
    parser.add_argument("--desde", type=int, default=2024, help="primeiro ano a baixar")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    arquivos = descobrir(desde_ano=args.desde)
    log.info("%d arquivos mensais encontrados na página da ANP", len(arquivos))
    for arquivo in arquivos:
        caminho = baixar(arquivo, PASTA_RAW)
        log.info("ok %s", caminho.name)

    qualidade = carregar(PASTA_RAW, BANCO)
    log.info("carga: %s", qualidade)

    indicadores = calcular(BANCO)
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps(indicadores, ensure_ascii=False, indent=1), encoding="utf-8")
    log.info("painel atualizado: %s (último mês %s)", SAIDA.name, indicadores["ultimo_mes"])


if __name__ == "__main__":
    main()
