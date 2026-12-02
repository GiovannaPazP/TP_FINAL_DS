import pandas as pd
import numpy as np
from pathlib import Path
#from cruzamento_carol import norm

import unicodedata
#normalizando, utilizado para os rótulos das macrorregiões
def norm(s):
    if pd.isna(s):
        return s                #preserva os valores nulos
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return s.upper().strip()


RACAS = ["branca", "preta", "parda", "amarela_indigena"]

ARQ_PROP = Path("../Atualizados/prop_raca_macro_faixa_2016_2025.csv") # arquivo de interpolação

pasta_pop_long = Path("../Atualizados/pop_long")

prop_anual = pd.read_csv(ARQ_PROP)

chave = ["macro_key", "faixa", "ano"]

partes = []

for ano in range(2019, 2024):

    pop_long = pd.read_csv(
        pasta_pop_long / f"pop_long_{ano}.csv"
    )

    pop_long["macro_key"] = (
        pop_long["macrorregiao_de_saude"].map(norm)
    )

    prop_ano = prop_anual[prop_anual["ano"] == ano]

    pop = pop_long.merge(
        prop_ano[chave + [f"p_{r}" for r in RACAS]],
        on=chave,
        how="left",
        validate="one_to_one"
    )

    assert not pop[[f"p_{r}" for r in RACAS]].isna().any().any(), \
    "Existem proporções raciais sem correspondência"

    pop = pop.rename(columns={"pop": "pop_feminina"})

    # População estimada por raça/cor
    for r in RACAS:
        pop[r] = pop["pop_feminina"] * pop[f"p_{r}"]

    # Agregação das faixas etárias
    regional = (
        pop.groupby(["macro_key", "ano"])[
            ["pop_feminina"] + RACAS
        ]
        .sum()
        .reset_index()
    )

    # Percentuais por raça/cor
    for r in RACAS:
        regional[f"pct_{r}"] = (
            regional[r] / regional["pop_feminina"] * 100
        )

    partes.append(regional)

indicadores = pd.concat(partes, ignore_index=True)


# validações
pc = [f"pct_{r}" for r in RACAS]

print("Dimensões:", indicadores.shape)
print("Nulos:", indicadores.isna().sum().sum())

print("Macrorregiões por ano:")
print(indicadores.groupby("ano")["macro_key"].nunique())

print("Duplicidades:")
print(indicadores.duplicated(["macro_key", "ano"]).sum())

print("Maior desvio da soma dos percentuais:")
print((indicadores[pc].sum(axis=1) - 100).abs().max())


assert np.allclose(
    indicadores[RACAS].sum(axis=1),
    indicadores["pop_feminina"]
)

indicadores.to_parquet(
    "dados/indicadores_regionais.parquet",
    index=False
)