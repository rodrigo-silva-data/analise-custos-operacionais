"""Pipeline ponta a ponta: bruto -> ETL (pandas) -> warehouse (DuckDB) -> KPIs (SQL).

Uso:
    python -m src.pipeline
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb
import pandas as pd

from src import etl, gerar_dados

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw" / "despesas_raw.csv"
PROCESSED = RAIZ / "data" / "processed" / "despesas.parquet"
WAREHOUSE = RAIZ / "data" / "warehouse" / "custos.duckdb"
REPORTS = RAIZ / "reports"
SQL = RAIZ / "sql"


def carregar_queries(arquivo: Path) -> dict[str, str]:
    """Separa um .sql com vários blocos '-- name: <nome>'."""
    texto = arquivo.read_text(encoding="utf-8")
    partes = re.split(r"^-- name: (\w+)\s*$", texto, flags=re.MULTILINE)
    return {partes[i]: partes[i + 1].strip().rstrip(";") for i in range(1, len(partes), 2)}


def construir_warehouse(limpo: pd.DataFrame, caminho: Path | str = WAREHOUSE) -> duckdb.DuckDBPyConnection:
    """Carrega a base limpa no DuckDB e materializa o modelo estrela. Use ':memory:' para análises ad hoc."""
    if str(caminho) != ":memory:":
        Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(caminho))
    con.register("limpo_df", limpo)
    con.execute("CREATE OR REPLACE TABLE stg_despesas AS SELECT * FROM limpo_df")
    con.execute((SQL / "01_modelo.sql").read_text(encoding="utf-8"))
    return con


def executar_kpis(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    return {nome: con.execute(q).df() for nome, q in carregar_queries(SQL / "02_kpis.sql").items()}


def main() -> dict:
    if not RAW.exists():
        gerar_dados.salvar(RAW)
    bruto = pd.read_csv(RAW, sep=";", dtype=str)
    limpo = etl.transformar(bruto)

    con = construir_warehouse(limpo)
    PROCESSED.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY stg_despesas TO '{PROCESSED.as_posix()}' (FORMAT parquet)")
    kpis = executar_kpis(con)
    con.close()

    REPORTS.mkdir(exist_ok=True)
    for nome, df in kpis.items():
        df.to_csv(REPORTS / f"{nome}.csv", index=False)

    qualidade = etl.relatorio_qualidade(bruto, limpo)
    (REPORTS / "qualidade.json").write_text(json.dumps(qualidade, indent=2, ensure_ascii=False), encoding="utf-8")

    print("Qualidade dos dados:", json.dumps(qualidade, ensure_ascii=False))
    for nome, df in kpis.items():
        print(f"\n== {nome} ({len(df)} linhas) ==")
        print(df.head(5).to_string(index=False))
    return {"qualidade": qualidade, "kpis": kpis}


if __name__ == "__main__":
    main()
