"""Baixa os arquivos mensais e grava cada um em UTF-8, com cabeçalho padronizado."""

from __future__ import annotations

import time
import unicodedata
from pathlib import Path

import requests

from .descobrir import CABECALHOS, ArquivoMensal


def padronizar_coluna(nome: str) -> str:
    """'Estado - Sigla' -> 'estado_sigla'; 'Município' -> 'municipio'."""
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    partes = "".join(c if c.isalnum() else " " for c in sem_acento.lower()).split()
    return "_".join(partes)


def decodificar(conteudo: bytes) -> str:
    """A ANP publica em UTF-8 com BOM; arquivos antigos podem vir em Latin-1."""
    for codificacao in ("utf-8-sig", "latin-1"):
        try:
            return conteudo.decode(codificacao)
        except UnicodeDecodeError:
            continue
    raise ValueError("codificação desconhecida")


def normalizar(texto: str) -> str:
    linhas = texto.splitlines()
    if not linhas:
        raise ValueError("arquivo vazio")
    cabecalho = ";".join(padronizar_coluna(c) for c in linhas[0].split(";"))
    return "\n".join([cabecalho, *linhas[1:]]) + "\n"


def baixar(arquivo: ArquivoMensal, pasta: Path, tentativas: int = 3) -> Path:
    destino = pasta / arquivo.nome_local
    if destino.exists():
        return destino
    pasta.mkdir(parents=True, exist_ok=True)

    for tentativa in range(1, tentativas + 1):
        try:
            resposta = requests.get(arquivo.url, headers=CABECALHOS, timeout=180)
            resposta.raise_for_status()
            texto = normalizar(decodificar(resposta.content))
            temporario = destino.with_suffix(".tmp")
            temporario.write_text(texto, encoding="utf-8")
            temporario.replace(destino)
            return destino
        except (requests.RequestException, ValueError):
            if tentativa == tentativas:
                raise
            time.sleep(5 * tentativa)
    raise RuntimeError("inalcançável")
