"""Gera uma base SINTÉTICA de lançamentos de despesas operacionais.

Os dados imitam os problemas reais de uma base alimentada à mão por várias
regionais: datas em formatos diferentes, valores com vírgula decimal,
fornecedores grafados de jeitos distintos, categorias sem padrão e
lançamentos duplicados. Nenhum dado real é usado.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
REGIONAIS = {"SP": 1.0, "MG": 0.55, "CO": 0.75}

# categoria: (peso, valor médio, desvio, natureza)
CATEGORIAS = {
    "Terceirizados - Manutenção": (0.14, 2800, 1200, "Variável"),
    "Terceirizados - Instalação": (0.06, 6500, 2500, "Variável"),
    "Combustível": (0.18, 650, 250, "Variável"),
    "Material / Insumos": (0.16, 900, 500, "Variável"),
    "Aluguel": (0.05, 4200, 600, "Fixo"),
    "Energia elétrica": (0.05, 1100, 300, "Fixo"),
    "Água": (0.04, 260, 80, "Fixo"),
    "Internet / Telefonia": (0.05, 320, 60, "Fixo"),
    "Limpeza / Conservação": (0.08, 1500, 500, "Fixo"),
    "Impostos / Taxas": (0.09, 480, 300, "Variável"),
    "Multas": (0.03, 390, 200, "Variável"),
    "Outros": (0.07, 350, 250, "Variável"),
}

FORNECEDORES = {
    "Terceirizados - Manutenção": ["Polar Serviços Técnicos", "Frio Norte Manutenção", "TecClima Assistência"],
    "Terceirizados - Instalação": ["Instala+ Climatização", "Grupo Ártico Instalações"],
    "Combustível": ["Auto Posto Avenida", "Rede Abastece Bem", "Posto Rodovia Sul"],
    "Material / Insumos": ["Casa do Refrigerista", "Distribuidora Gelo Peças", "Fixa Parafusos"],
    "Aluguel": ["Imobiliária Central", "Galpões Logísticos SA"],
    "Energia elétrica": ["Companhia de Energia"],
    "Água": ["Saneamento Municipal"],
    "Internet / Telefonia": ["Conecta Telecom", "FibraMax"],
    "Limpeza / Conservação": ["Limpa Tudo Serviços", "Brilho Facilities"],
    "Impostos / Taxas": ["Prefeitura Municipal", "Secretaria da Fazenda"],
    "Multas": ["Detran", "Prefeitura Municipal"],
    "Outros": ["Papelaria Escritório", "Loja de Ferramentas", "Diversos"],
}

FORMATOS_DATA = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"]


def _sujar_texto(rng: np.random.Generator, texto: str) -> str:
    r = rng.random()
    if r < 0.15:
        return texto.upper()
    if r < 0.25:
        return f"  {texto.lower()} "
    return texto


def gerar(n_por_mes_sp: int = 110, ano: int = 2026, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    nomes = list(CATEGORIAS)
    pesos = np.array([c[0] for c in CATEGORIAS.values()])
    pesos = pesos / pesos.sum()
    linhas = []
    nf = 10_000
    for mes in range(1, 13):
        sazonal = 1 + 0.25 * np.sin((mes - 1) / 12 * 2 * np.pi)  # verão puxa manutenção
        for regional, escala in REGIONAIS.items():
            n = int(n_por_mes_sp * escala * rng.uniform(0.9, 1.1))
            cats = rng.choice(nomes, size=n, p=pesos)
            for cat in cats:
                _, media, desvio, natureza = CATEGORIAS[cat]
                fator = sazonal if cat.startswith("Terceirizados") else 1
                valor = max(30.0, rng.normal(media * fator, desvio))
                if rng.random() < 0.01:  # outliers raros
                    valor *= rng.uniform(4, 8)
                dia = int(rng.integers(1, 28))
                data = pd.Timestamp(ano, mes, dia)
                venc = data + pd.Timedelta(days=int(rng.integers(5, 35)))
                pago = rng.random() < 0.86
                nf += 1
                linhas.append(
                    {
                        "regional": _sujar_texto(rng, regional),
                        "data_lancamento": data.strftime(rng.choice(FORMATOS_DATA)),
                        "data_vencimento": venc.strftime("%d/%m/%Y"),
                        "numero_nf": str(nf),
                        "fornecedor": _sujar_texto(rng, rng.choice(FORNECEDORES[cat])),
                        "categoria": _sujar_texto(rng, cat),
                        "natureza": natureza,
                        "valor": f"{valor:.2f}".replace(".", ","),
                        "status_pagamento": "Pago" if pago else "Pendente",
                    }
                )
    df = pd.DataFrame(linhas)
    duplicadas = df.sample(frac=0.02, random_state=seed)  # retrabalho: lançamento em dobro
    return pd.concat([df, duplicadas], ignore_index=True).sample(frac=1, random_state=seed).reset_index(drop=True)


def salvar(destino: Path = Path("data/raw/despesas_raw.csv")) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    gerar().to_csv(destino, index=False, sep=";", encoding="utf-8")
    return destino


if __name__ == "__main__":
    print(f"Base sintética gerada em {salvar()}")
