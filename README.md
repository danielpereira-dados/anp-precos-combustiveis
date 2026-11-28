# Preços de combustíveis no Brasil

Pipeline em Python que coleta, trata e analisa o levantamento de preços de combustíveis da ANP, e publica um painel web estático.

**Painel:** https://danielpereira-dados.github.io/anp-precos-combustiveis/

## O problema

A ANP publica um arquivo por mês para cada grupo de produtos, com dezenas de milhares de coletas em postos de todo o país. Os nomes dos arquivos mudam de um mês para outro (`precos-gasolina-etanol-01.csv`, `01-dados-abertos-precos-...`, `02-cados-abertos-...`, `10-gasolina-etanol.csv`), então um script com URLs fixas quebra todo mês.

## Como o pipeline resolve

```mermaid
flowchart LR
    A[Página de dados abertos da ANP] -->|web scraping dos links| B[descobrir.py]
    B -->|ano, mês e grupo de cada arquivo| C[baixar.py]
    C -->|UTF-8 e cabeçalho padronizado| D[(data/raw)]
    D --> E[carregar.py]
    E -->|tipos, vírgula decimal, datas| F[(DuckDB)]
    F --> G[indicadores.py]
    G --> H[docs/dados.json]
    H --> I[Painel no GitHub Pages]
```

| Etapa | O que faz |
| --- | --- |
| `descobrir.py` | Lê a página da ANP e extrai ano, mês e grupo de cada link, aceitando os vários padrões de nome |
| `baixar.py` | Baixa só o que ainda não existe, com novas tentativas; converte para UTF-8 e padroniza o cabeçalho (`Estado - Sigla` → `estado_sigla`) |
| `carregar.py` | Carrega tudo no DuckDB: vírgula decimal → número, texto → data, bandeira vazia → `BRANCA`, linhas sem preço fora |
| `indicadores.py` | Calcula a série mensal por produto, etanol × gasolina por estado, preço por bandeira e a maior diferença de preço dentro da mesma cidade |

## O que o painel responde

- Como o preço médio da gasolina, do etanol e do diesel evoluiu mês a mês.
- Em quais estados o etanol compensa, pela regra prática dos 70% do preço da gasolina.
- Se postos de bandeira cobram mais que os de bandeira branca.
- Em quais cidades a diferença entre o posto mais caro e o mais barato é maior.

## Rodar localmente

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m anp_precos --desde 2024   # baixa, carrega e gera docs/dados.json
pytest -q                                          # testes
```

Depois, abra `docs/index.html` com um servidor local (`python -m http.server -d docs`).

## Automação

- **Testes** a cada push (`.github/workflows/testes.yml`).
- **Atualização do painel:** o site da ANP (gov.br) recusa conexões vindas dos servidores do GitHub Actions, então a atualização roda a partir de uma máquina no Brasil: `PYTHONPATH=src python -m anp_precos` e um commit de `docs/dados.json`. O workflow `atualizar-painel.yml` fica desativado e documenta o fluxo para um runner próprio.

## Stack

Python · requests · DuckDB · SQL · GitHub Actions · GitHub Pages · HTML/SVG sem bibliotecas de gráfico

## Fonte

[ANP — Série histórica de preços de combustíveis](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis), dados abertos.

---

Feito por [Daniel da Silva Pereira](https://www.linkedin.com/in/daniel-da-silva-pereira-17224219a/), analista de dados.
