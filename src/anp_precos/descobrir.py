"""Descobre os arquivos mensais de preços lendo a página de dados abertos da ANP.

A ANP muda o nome dos arquivos de um mês para outro (``precos-gasolina-etanol-01.csv``,
``01-dados-abertos-precos-...``, ``02-cados-abertos-...``, ``10-gasolina-etanol.csv``).
Em vez de montar URLs fixas, lemos os links da página e extraímos ano, mês e grupo de
produtos de cada nome.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass

import requests

PAGINA = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/"
    "serie-historica-de-precos-de-combustiveis"
)
CABECALHOS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,text/csv;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9",
}

# Links mensais ficam em .../shpc/dsan/<ano>/<arquivo>.csv
_LINK = re.compile(r'href="(?P<url>[^"]*/shpc/dsan/(?P<ano>\d{4})/(?P<arquivo>[^"/]+\.csv))"')
# O mês aparece no início ("10-gasolina...") ou no fim ("...-etanol-01") do nome.
_MES_INICIO = re.compile(r"^(\d{2})-")
_MES_FIM = re.compile(r"-(\d{2})\.csv$")


@dataclass(frozen=True, order=True)
class ArquivoMensal:
    ano: int
    mes: int
    grupo: str  # "gasolina-etanol" ou "diesel-gnv"
    url: str

    @property
    def nome_local(self) -> str:
        return f"{self.ano}-{self.mes:02d}-{self.grupo}.csv"


def classificar(ano: int, arquivo: str, url: str) -> ArquivoMensal | None:
    """Extrai mês e grupo do nome do arquivo. Devolve None se não reconhecer."""
    nome = arquivo.lower()
    if "gasolina" in nome or "etanol" in nome:
        grupo = "gasolina-etanol"
    elif "diesel" in nome or "gnv" in nome:
        grupo = "diesel-gnv"
    else:
        return None

    achado = _MES_INICIO.search(nome) or _MES_FIM.search(nome)
    if not achado:
        return None
    mes = int(achado.group(1))
    if not 1 <= mes <= 12:
        return None
    return ArquivoMensal(ano=ano, mes=mes, grupo=grupo, url=url)


def extrair_links(html: str) -> list[ArquivoMensal]:
    """Lista os arquivos mensais encontrados no HTML, sem repetição e em ordem."""
    vistos: dict[tuple[int, int, str], ArquivoMensal] = {}
    for m in _LINK.finditer(html):
        item = classificar(int(m["ano"]), m["arquivo"], m["url"])
        if item:
            vistos.setdefault((item.ano, item.mes, item.grupo), item)
    return sorted(vistos.values())


def descobrir(desde_ano: int = 2024, timeout: int = 60, tentativas: int = 4) -> list[ArquivoMensal]:
    for tentativa in range(1, tentativas + 1):
        try:
            resposta = requests.get(PAGINA, headers=CABECALHOS, timeout=timeout)
            resposta.raise_for_status()
            return [a for a in extrair_links(resposta.text) if a.ano >= desde_ano]
        except requests.RequestException:
            if tentativa == tentativas:
                raise
            time.sleep(10 * tentativa)
    raise RuntimeError("inalcançável")
