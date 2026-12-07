import pandas as pd
import pytest

from src import etl, gerar_dados
from src.pipeline import construir_warehouse, executar_kpis


@pytest.fixture(scope="module")
def bruto() -> pd.DataFrame:
    return gerar_dados.gerar(n_por_mes_sp=20).astype(str)


@pytest.fixture(scope="module")
def limpo(bruto) -> pd.DataFrame:
    return etl.transformar(bruto)


def test_parse_datas_aceita_formatos_mistos():
    s = pd.Series(["2026-03-05", "05/03/2026", "05-03-2026", "lixo"])
    r = etl.parse_datas(s)
    assert r.iloc[:3].nunique() == 1
    assert r.iloc[0] == pd.Timestamp(2026, 3, 5)
    assert pd.isna(r.iloc[3])


def test_parse_valor_formato_brasileiro():
    r = etl.parse_valor(pd.Series(["1.234,56", "99,9", " 10 "]))
    assert r.tolist() == [1234.56, 99.9, 10.0]


def test_padronizar_texto_unifica_grafias():
    r = etl.padronizar_texto(pd.Series(["Auto Posto", "AUTO POSTO", "  auto posto ", "Auto Posto"]))
    assert r.nunique() == 1
    assert r.iloc[0] == "Auto Posto"


def test_schema_invalido_falha():
    with pytest.raises(ValueError):
        etl.validar_schema(pd.DataFrame({"regional": ["SP"]}))


def test_transformar_remove_duplicadas_e_mantem_tipos(bruto, limpo):
    assert len(limpo) < len(bruto)
    assert not limpo.duplicated(subset=["regional", "numero_nf", "fornecedor", "valor"]).any()
    assert pd.api.types.is_datetime64_any_dtype(limpo["data_lancamento"])
    assert limpo["valor"].gt(0).all()
    assert set(limpo["regional"]) <= etl.REGIONAIS_VALIDAS


def test_categorias_padronizadas(limpo):
    assert limpo["categoria"].nunique() == len(gerar_dados.CATEGORIAS)


def test_warehouse_reconcilia_com_staging(limpo, tmp_path):
    con = construir_warehouse(limpo, tmp_path / "t.duckdb")
    total_fato = con.execute("SELECT SUM(valor) FROM fato_despesas").fetchone()[0]
    assert total_fato == pytest.approx(limpo["valor"].sum(), rel=1e-9)
    kpis = executar_kpis(con)
    assert {"gasto_mensal_regional", "mix_categoria", "pareto_fornecedores", "contas_vencidas", "outliers"} <= set(kpis)
    assert kpis["mix_categoria"]["participacao_pct"].sum() == pytest.approx(100, abs=0.5)
    con.close()
