# Análise de Custos Operacionais · ETL + Data Warehouse + KPIs

[![CI](https://github.com/rodrigo-silva-data/analise-custos-operacionais/actions/workflows/ci.yml/badge.svg)](https://github.com/rodrigo-silva-data/analise-custos-operacionais/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-ETL-150458?logo=pandas&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-SQL%20OLAP-FFF000?logo=duckdb&logoColor=black)
![pytest](https://img.shields.io/badge/pytest-tested-0A9EDC?logo=pytest&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-análise-F37626?logo=jupyter&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

Pipeline de dados ponta a ponta para responder **onde está o gasto da operação, como ele evolui e o que precisa de revisão gerencial**. É a versão aberta, com **dados sintéticos**, da lógica que uso no [Cockpit Financeiro](https://github.com/rodrigo-silva-data/cockpit-financeiro) das regionais.

📓 **[Ver o notebook de análise com gráficos](notebooks/analise_custos.ipynb)**, executado automaticamente pelo GitHub Actions a cada push.

---

## Problema
Despesas lançadas à mão por várias regionais geram uma base com:
- datas em 3 formatos diferentes e valores com vírgula decimal
- o mesmo fornecedor escrito de vários jeitos (`AUTO POSTO`, ` auto posto `, `Auto Posto`)
- categorias sem padrão e lançamentos duplicados

Sem tratamento, nenhum KPI é confiável. Veja a [amostra da base bruta](data/sample/despesas_raw_amostra.csv).

## Arquitetura

```mermaid
flowchart LR
    A[(CSV bruto<br/>3 regionais)] --> B[ETL pandas<br/>validação · parsing<br/>padronização · dedup]
    B --> C[(Parquet<br/>camada processed)]
    B --> D[(DuckDB<br/>modelo estrela)]
    D --> E[KPIs em SQL<br/>window functions]
    E --> F[Relatórios CSV]
    E --> G[Notebook<br/>análise e gráficos]
    H[GitHub Actions] -.testa, roda e publica.-> G
```

## Modelo de dados

```mermaid
erDiagram
    fato_despesas }o--|| dim_regional : id_regional
    fato_despesas }o--|| dim_categoria : id_categoria
    fato_despesas }o--|| dim_fornecedor : id_fornecedor
    fato_despesas }o--|| dim_calendario : data_lancamento
    fato_despesas {
        string numero_nf
        date data_lancamento
        date data_vencimento
        decimal valor
        string status_pagamento
    }
    dim_categoria {
        int id_categoria
        string categoria
        string natureza
    }
    dim_regional {
        string id_regional
        string nome_regional
    }
    dim_fornecedor {
        int id_fornecedor
        string fornecedor
    }
    dim_calendario {
        date data
        int ano
        int mes
        string ano_mes
    }
```

## KPIs ([`sql/02_kpis.sql`](sql/02_kpis.sql))
| Query | Pergunta | Técnica |
|---|---|---|
| `gasto_mensal_regional` | Quanto cada regional gastou por mês e quanto variou? | `LAG` · variação MoM |
| `mix_categoria` | Para onde vai o dinheiro? Quanto é fixo x variável? | `SUM() OVER ()` · participação % |
| `pareto_fornecedores` | Quais fornecedores concentram 80% do gasto? | curva ABC com soma acumulada |
| `contas_vencidas` | Qual o passivo vencido por regional? | filtro por data de corte |
| `outliers` | Quais lançamentos fogem do padrão da categoria? | regra do IQR (`quantile_cont`) |

## Resultado do ETL
| Métrica | Bruto | Tratado |
|---|---|---|
| Linhas | 3.069 | 3.009 (60 duplicadas removidas) |
| Grafias de fornecedor | 75 | 25 |
| Categorias | 36 | 12 |

## Principais achados (dados sintéticos)
- **Terceirizados passam de 50% do gasto**: é a maior alavanca de negociação
- Poucos fornecedores (classe A) concentram 80% do valor
- A regra do IQR reduz a revisão gerencial a ~20 lançamentos no ano, em vez de 3 mil

## Como rodar
```bash
git clone https://github.com/rodrigo-silva-data/analise-custos-operacionais.git
cd analise-custos-operacionais
pip install -r requirements.txt
python -m src.pipeline      # gera dados, roda ETL, monta o DuckDB e exporta KPIs em reports/
pytest -q                   # 7 testes: parsing, padronização, dedup e reconciliação fato x staging
```

## Estrutura
```
├── src/
│   ├── gerar_dados.py     # base sintética com problemas reais de qualidade (seed fixa)
│   ├── etl.py             # validação de schema, parsing, padronização e deduplicação
│   └── pipeline.py        # orquestra ETL → Parquet → DuckDB → KPIs
├── sql/
│   ├── 01_modelo.sql      # modelo estrela (fato + 4 dimensões)
│   └── 02_kpis.sql        # queries de KPI
├── notebooks/analise_custos.ipynb
├── tests/test_etl.py
├── data/sample/           # amostra da base bruta
└── .github/workflows/ci.yml
```

## Testes e qualidade
- Validação de schema na entrada (falha rápido se faltar coluna)
- Teste de **reconciliação**: soma da tabela fato = soma da staging
- Teste de integridade: participação das categorias soma 100%
- CI no GitHub Actions: testes, pipeline e notebook rodam a cada push

## Autor
Rodrigo Silva · [LinkedIn](https://www.linkedin.com/in/rodrigosilva-ops)
