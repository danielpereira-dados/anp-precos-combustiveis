"""Carrega os CSVs padronizados num banco DuckDB, com tipos e valores limpos."""

from __future__ import annotations

from pathlib import Path

import duckdb

SQL_CARGA = """
CREATE OR REPLACE TABLE precos AS
SELECT
    trim(regiao_sigla)                                   AS regiao,
    trim(estado_sigla)                                   AS uf,
    trim(municipio)                                      AS municipio,
    upper(trim(produto))                                 AS produto,
    upper(coalesce(nullif(trim(bandeira), ''), 'BRANCA')) AS bandeira,
    strptime(trim(data_da_coleta), '%d/%m/%Y')::DATE     AS data_coleta,
    replace(trim(valor_de_venda), ',', '.')::DOUBLE      AS preco_venda,
    regexp_replace(trim(cnpj_da_revenda), '[^0-9]', '', 'g') AS cnpj_revenda
FROM read_csv(
    ?, delim = ';', header = true, all_varchar = true,
    union_by_name = true, ignore_errors = true
)
WHERE trim(valor_de_venda) <> ''
"""

SQL_QUALIDADE = """
SELECT
    count(*)                                         AS linhas,
    count(*) FILTER (WHERE preco_venda IS NULL)      AS sem_preco,
    count(*) FILTER (WHERE preco_venda NOT BETWEEN 1 AND 20
                       AND produto <> 'GNV')         AS preco_fora_da_faixa,
    min(data_coleta)                                 AS primeira_coleta,
    max(data_coleta)                                 AS ultima_coleta
FROM precos
"""


def carregar(pasta_raw: Path, banco: Path) -> dict:
    arquivos = sorted(str(p) for p in pasta_raw.glob("*.csv"))
    if not arquivos:
        raise FileNotFoundError(f"nenhum CSV em {pasta_raw}")
    banco.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(banco)) as con:
        con.execute(SQL_CARGA, [arquivos])
        # Preço fora da faixa plausível é erro de digitação na coleta: fica fora das análises.
        con.execute("DELETE FROM precos WHERE preco_venda IS NULL OR preco_venda <= 0")
        colunas = [d[0] for d in con.execute(SQL_QUALIDADE).description]
        return dict(zip(colunas, con.execute(SQL_QUALIDADE).fetchone()))
