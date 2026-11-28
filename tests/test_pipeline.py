from pathlib import Path

import duckdb
import pytest

from anp_precos.baixar import decodificar, normalizar, padronizar_coluna
from anp_precos.carregar import carregar
from anp_precos.descobrir import classificar, extrair_links

BASE = "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsan"


@pytest.mark.parametrize(
    "ano, arquivo, mes, grupo",
    [
        (2024, "precos-gasolina-etanol-01.csv", 1, "gasolina-etanol"),
        (2025, "precos-diesel-gnv-12.csv", 12, "diesel-gnv"),
        (2026, "01-dados-abertos-precos-gasolina-etanol.csv", 1, "gasolina-etanol"),
        (2026, "02-cados-abertos-preco-gasolina-etanol.csv", 2, "gasolina-etanol"),
        (2026, "06-dados-abertos-precos-2026-06-diesel-gnv.csv", 6, "diesel-gnv"),
        (2026, "10-gasolina-etanol.csv", 10, "gasolina-etanol"),
    ],
)
def test_classifica_os_nomes_que_a_anp_usa(ano, arquivo, mes, grupo):
    item = classificar(ano, arquivo, f"{BASE}/{ano}/{arquivo}")
    assert (item.ano, item.mes, item.grupo) == (ano, mes, grupo)


def test_ignora_arquivo_sem_mes_ou_grupo():
    assert classificar(2026, "glp-2026-01.csv", "x") is None
    assert classificar(2026, "precos-gasolina-etanol.csv", "x") is None


def test_extrai_links_sem_repetir():
    html = (
        f'<a href="{BASE}/2026/10-gasolina-etanol.csv">a</a>'
        f'<a href="{BASE}/2026/10-gasolina-etanol.csv">a de novo</a>'
        f'<a href="{BASE}/2026/10-diesel-gnv.csv">b</a>'
        '<a href="https://outro.site/arquivo.csv">fora</a>'
    )
    itens = extrair_links(html)
    assert [(i.mes, i.grupo) for i in itens] == [(10, "diesel-gnv"), (10, "gasolina-etanol")]


def test_padroniza_cabecalho_e_codificacao():
    assert padronizar_coluna("Estado - Sigla") == "estado_sigla"
    assert padronizar_coluna("Município") == "municipio"
    assert decodificar("﻿A;B".encode("utf-8")) == "A;B"
    assert decodificar("Região".encode("latin-1")) == "Região"
    assert normalizar("Valor de Venda;Produto\n6,89;GASOLINA").startswith("valor_de_venda;produto\n")


def test_carga_converte_virgula_decimal_e_datas(tmp_path: Path):
    raw = tmp_path / "raw"
    raw.mkdir()
    cabecalho = (
        "Regiao - Sigla;Estado - Sigla;Municipio;Revenda;CNPJ da Revenda;Nome da Rua;Numero Rua;"
        "Complemento;Bairro;Cep;Produto;Data da Coleta;Valor de Venda;Valor de Compra;"
        "Unidade de Medida;Bandeira"
    )
    linhas = [
        "CO;GO;GOIANIA;POSTO A; 00.000.000/0001-00;RUA 1;1;;CENTRO;74000-000;GASOLINA;03/10/2026;6,49;;R$ / litro;BRANCA",
        "CO;GO;GOIANIA;POSTO B; 00.000.000/0002-00;RUA 2;2;;CENTRO;74000-000;ETANOL;03/10/2026;4,19;;R$ / litro;",
        "CO;GO;GOIANIA;POSTO C; 00.000.000/0003-00;RUA 3;3;;CENTRO;74000-000;ETANOL;03/10/2026;;;R$ / litro;IPIRANGA",
    ]
    (raw / "2026-10-gasolina-etanol.csv").write_text(
        normalizar("\n".join([cabecalho, *linhas])), encoding="utf-8"
    )
    banco = tmp_path / "anp.duckdb"
    qualidade = carregar(raw, banco)

    assert qualidade["linhas"] == 2  # a linha sem preço fica de fora
    with duckdb.connect(str(banco)) as con:
        precos = con.execute("SELECT produto, preco_venda, bandeira FROM precos ORDER BY produto").fetchall()
    assert precos == [("ETANOL", 4.19, "BRANCA"), ("GASOLINA", 6.49, "BRANCA")]
