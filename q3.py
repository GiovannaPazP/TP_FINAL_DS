'''
Como variaram, de 2020 a 2023, as internações femininas com diagnóstico principal 
B342 e a letalidade hospitalar, por raça/cor e macrorregião de residência em Minas Gerais?
'''

from pathlib import Path
import pandas as pd

pasta = Path("../DadosCarol/individual")
partes = []

for ano in range(2019, 2024):
    covid = pd.read_parquet(
        pasta / f"sih_mg_{ano}_processado.parquet",
        columns=["ano", "macro_key", "raca", "n_int", "n_obitos"],
        filters=[("DIAG_PRINC", "==", "B342"), ("n_int", "==", 1)],
    )

    print(f"Arquivo {ano}: {len(covid)} internações | anos na coluna: {covid['ano'].unique()}")
    
    resumo = (
        covid.groupby(
            ["ano", "macro_key", "raca"],
            as_index=False,
            observed=True,
            dropna=False,
        )
        .agg(internacoes=("n_int", "sum"), obitos=("n_obitos", "sum"))
    )
    partes.append(resumo)

por_macro_raca = pd.concat(partes, ignore_index=True)


# Resultado estadual de cada ano
por_ano = (
    por_macro_raca.groupby("ano", as_index=False)[["internacoes", "obitos"]]
    .sum()
)

for tabela in (por_macro_raca, por_ano):
    tabela["letalidade_pct"] = (
        100 * tabela["obitos"] / tabela["internacoes"]
    ).round(2)

print(por_ano.to_string(index=False))


por_ano_raca = (
    por_macro_raca.groupby(["ano", "raca"], as_index=False)
    [["internacoes", "obitos"]].sum()
)

por_ano_raca["letalidade_pct"] = (
    100 * por_ano_raca["obitos"] / por_ano_raca["internacoes"]
).round(2)

print(por_ano_raca.sort_values(["raca", "ano"]).to_string(index=False))


por_ano_macro = (
    por_macro_raca.groupby(["macro_key", "ano"], as_index=False)
    [["internacoes", "obitos"]].sum()
)

por_ano_macro["letalidade_pct"] = (
    100 * por_ano_macro["obitos"] / por_ano_macro["internacoes"]
).round(2)

print(por_ano_macro.pivot(
    index="macro_key", columns="ano", values="letalidade_pct"
).to_string())


# salvando
saida = Path("dados/p3")  # pasta de dados do dashboard
saida.mkdir(parents=True, exist_ok=True)

por_ano.to_parquet(saida / "b342_por_ano.parquet", index=False)
por_ano_raca.to_parquet(saida / "b342_por_ano_raca.parquet", index=False)
por_ano_macro.to_parquet(saida / "b342_por_ano_macro.parquet", index=False)
por_macro_raca.to_parquet(saida / "b342_por_ano_macro_raca.parquet", index=False)


# graficos
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

anos = [2020, 2021, 2022, 2023]
fig, (ax_raca, ax_macro) = plt.subplots(
    1, 2, figsize=(14, 7), layout="constrained"
)

# Painel 1 — evolução por raça/cor
rotulos = {
    "branca": "Branca",
    "preta": "Preta",
    "parda": "Parda",
    "amarela_indigena": "Amarela/Indígena",
}

for raca, rotulo in rotulos.items():
    serie = (
        por_ano_raca.loc[por_ano_raca["raca"].eq(raca)]
        .set_index("ano")["letalidade_pct"]
        .reindex(anos)
    )
    ax_raca.plot(anos, serie, marker="o", linewidth=2, label=rotulo)

ax_raca.set_title("Por raça/cor · Minas Gerais")
ax_raca.set_ylabel("Letalidade hospitalar")
ax_raca.set_xticks(anos)
ax_raca.set_ylim(bottom=0)
ax_raca.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
ax_raca.grid(axis="y", alpha=0.25)
ax_raca.legend()

# Painel 2 — comparação entre macrorregiões
tabela_macro = por_ano_macro.pivot(
    index="macro_key", columns="ano", values="letalidade_pct"
).sort_index()

posicoes = range(len(tabela_macro))
for ano, marcador in zip(anos, ["o", "s", "^", "D"]):
    ax_macro.scatter(
        tabela_macro[ano], posicoes, label=str(ano),
        marker=marcador, s=45, zorder=3
    )

ax_macro.set_title("Por macrorregião de residência")
ax_macro.set_xlabel("Letalidade hospitalar")
ax_macro.set_yticks(list(posicoes), labels=tabela_macro.index)
ax_macro.invert_yaxis()
ax_macro.set_xlim(left=0)
ax_macro.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
ax_macro.grid(axis="y", alpha=0.25)
ax_macro.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.10))

fig.suptitle(
    "Letalidade nas internações femininas com diagnóstico principal B342",
    fontsize=15,
)

# Use a pasta imagens/ do dashboard
pasta_imagens = Path("imagens")
pasta_imagens.mkdir(parents=True, exist_ok=True)
fig.savefig(pasta_imagens / "letalidade_b342.jpeg", dpi=180, bbox_inches="tight")
plt.close(fig)