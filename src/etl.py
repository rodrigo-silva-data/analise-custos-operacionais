"""Etapas de limpeza e padronização da base bruta de despesas."""
from __future__ import annotations

import unicodedata

import pandas as pd

COLUNAS_OBRIGATORIAS = [
    "regional", "data_lancamento", "data_vencimento", "numero_nf",
    "fornecedor", "categoria", "natureza", "valor", "status_pagamento",
]
REGIONAIS_VALIDAS = {"SP", "MG", "CO"}


def _normalizar(texto: str) -> str:
    """Chave de comparação: sem acento, minúscula e sem espaços extras."""
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(texto.lower().split())


def validar_schema(df: pd.DataFrame) -> None:
    faltando = set(COLUNAS_OBRIGATORIAS) - set(df.columns)
    if faltando:
        raise ValueError(f"Colunas ausentes na base bruta: {sorted(faltando)}")


def parse_datas(serie: pd.Series) -> pd.Series:
    """Aceita AAAA-MM-DD, DD/MM/AAAA e DD-MM-AAAA na mesma coluna."""
    iso = pd.to_datetime(serie, format="%Y-%m-%d", errors="coerce")
    br_barra = pd.to_datetime(serie, format="%d/%m/%Y", errors="coerce")
    br_traco = pd.to_datetime(serie, format="%d-%m-%Y", errors="coerce")
    return iso.fillna(br_barra).fillna(br_traco)


def parse_valor(serie: pd.Series) -> pd.Series:
    """'1.234,56' -> 1234.56"""
    limpo = serie.astype(str).str.strip().str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(limpo, errors="coerce").round(2)


def padronizar_texto(serie: pd.Series) -> pd.Series:
    """Unifica grafias diferentes do mesmo nome usando a forma mais frequente."""
    chave = serie.map(_normalizar)
    canonico = (
        pd.DataFrame({"chave": chave, "original": serie.str.strip()})
        .groupby("chave")["original"]
        .agg(lambda s: s[~s.str.isupper()].mode().iat[0] if (~s.str.isupper()).any() else s.mode().iat[0])
    )
    return chave.map(canonico)


def transformar(bruto: pd.DataFrame) -> pd.DataFrame:
    validar_schema(bruto)
    df = bruto.copy()
    df["regional"] = df["regional"].str.strip().str.upper()
    df["fornecedor"] = padronizar_texto(df["fornecedor"])
    df["categoria"] = padronizar_texto(df["categoria"])
    df["data_lancamento"] = parse_datas(df["data_lancamento"])
    df["data_vencimento"] = parse_datas(df["data_vencimento"])
    df["valor"] = parse_valor(df["valor"])
    df["numero_nf"] = df["numero_nf"].astype(str).str.strip()

    invalidas = df["data_lancamento"].isna() | df["valor"].isna() | ~df["regional"].isin(REGIONAIS_VALIDAS)
    df = df[~invalidas]
    df = df.drop_duplicates(subset=["regional", "numero_nf", "fornecedor", "valor"])
    return df.sort_values("data_lancamento").reset_index(drop=True)


def relatorio_qualidade(bruto: pd.DataFrame, limpo: pd.DataFrame) -> dict:
    return {
        "linhas_brutas": len(bruto),
        "linhas_limpas": len(limpo),
        "removidas": len(bruto) - len(limpo),
        "fornecedores_brutos": bruto["fornecedor"].nunique(),
        "fornecedores_padronizados": limpo["fornecedor"].nunique(),
        "categorias_brutas": bruto["categoria"].nunique(),
        "categorias_padronizadas": limpo["categoria"].nunique(),
    }
