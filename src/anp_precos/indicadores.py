"""Calcula os indicadores do painel a partir da tabela ``precos``."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import duckdb

PRODUTOS_SERIE = ["GASOLINA", "GASOLINA ADITIVADA", "ETANOL", "DIESEL", "DIESEL S10", "GNV"]
PARIDADE_ETANOL = 0.70  # regra prática: etanol compensa abaixo de 70% do preço da gasolina


def _linhas(con: duckdb.DuckDBPyConnection, sql: str, params: list | None = None) -> list[dict]:
    cursor = con.execute(sql, params or [])
    colunas = [d[0] for d in cursor.description]
    return [dict(zip(colunas, linha)) for linha in cursor.fetchall()]


def calcular(banco: Path) -> dict:
    with duckdb.connect(str(banco), read_only=True) as con:
        ultimo_mes = con.execute(
            "SELECT strftime(max(data_coleta), '%Y-%m') FROM precos"
        ).fetchone()[0]

        meta = _linhas(con, """
            SELECT count(*) AS coletas,
                   count(DISTINCT cnpj_revenda) AS postos,
                   count(DISTINCT uf || municipio) AS municipios,
                   strftime(min(data_coleta), '%Y-%m-%d') AS primeira_coleta,
                   strftime(max(data_coleta), '%Y-%m-%d') AS ultima_coleta
            FROM precos
        """)[0]

        serie = _linhas(con, """
            SELECT strftime(data_coleta, '%Y-%m') AS mes, produto,
                   round(avg(preco_venda), 3) AS preco_medio,
                   count(*) AS coletas
            FROM precos
            WHERE produto IN (SELECT unnest(?::VARCHAR[]))
            GROUP BY ALL ORDER BY mes, produto
        """, [PRODUTOS_SERIE])

        por_uf = _linhas(con, """
            WITH m AS (
                SELECT uf, produto, avg(preco_venda) AS preco
                FROM precos
                WHERE strftime(data_coleta, '%Y-%m') = ?
                  AND produto IN ('GASOLINA', 'ETANOL')
                GROUP BY ALL
            )
            SELECT g.uf,
                   round(g.preco, 2) AS gasolina,
                   round(e.preco, 2) AS etanol,
                   round(e.preco / g.preco, 3) AS razao_etanol_gasolina,
                   e.preco / g.preco < ? AS etanol_compensa
            FROM m g JOIN m e ON e.uf = g.uf AND e.produto = 'ETANOL'
            WHERE g.produto = 'GASOLINA'
            ORDER BY razao_etanol_gasolina
        """, [ultimo_mes, PARIDADE_ETANOL])

        por_bandeira = _linhas(con, """
            SELECT bandeira,
                   round(avg(preco_venda), 3) AS gasolina,
                   count(DISTINCT cnpj_revenda) AS postos
            FROM precos
            WHERE strftime(data_coleta, '%Y-%m') = ? AND produto = 'GASOLINA'
            GROUP BY ALL
            HAVING count(DISTINCT cnpj_revenda) >= 50
            ORDER BY gasolina
        """, [ultimo_mes])

        maior_variacao = _linhas(con, """
            SELECT uf, municipio,
                   count(DISTINCT cnpj_revenda) AS postos,
                   round(min(preco_venda), 2) AS menor,
                   round(max(preco_venda), 2) AS maior,
                   round(max(preco_venda) - min(preco_venda), 2) AS diferenca
            FROM precos
            WHERE strftime(data_coleta, '%Y-%m') = ? AND produto = 'GASOLINA'
            GROUP BY ALL
            HAVING count(DISTINCT cnpj_revenda) >= 10
            ORDER BY diferenca DESC
            LIMIT 10
        """, [ultimo_mes])

    return {
        "atualizado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "fonte": "ANP — Série histórica de preços de combustíveis (dados abertos)",
        "ultimo_mes": ultimo_mes,
        "paridade_etanol": PARIDADE_ETANOL,
        "resumo": meta,
        "serie_mensal": serie,
        "por_uf": por_uf,
        "por_bandeira": por_bandeira,
        "maior_variacao_municipio": maior_variacao,
    }
