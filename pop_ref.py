#separado do cruzamento para melhor organização
import pandas as pd
import re
import unicodedata
from pathlib import Path

# DADOS GERAIS
pasta_saida = Path("Atualizados/pop_long")
pasta_saida.mkdir(parents=True, exist_ok=True)

ARQ_MACRO = Path("municipio_macrorregiao_mg.csv")
mapa = pd.read_csv(ARQ_MACRO, dtype=str, sep=",")

ano = 2025

#normalizando, utilizado para os rótulos das macrorregiões
def norm(s):
    if pd.isna(s):
        return s                #preserva os valores nulos
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return s.upper().strip()

# padroniza rotulos da faixa
def padroniza_faixa(x):
    m = re.search(r"\d+", str(x))

    if m is None:
        return None                      #Total ou rótulo sem número

    n = int(m.group())

    if n < 10:
        return "De 0 a 9 anos"
    elif n < 25:
        return "De 10 a 24 anos"
    elif n < 60:
        return "De 25 a 59 anos"
    else:
        return "De 60 anos ou mais"

labels = [
    "De 0 a 9 anos",
    "De 10 a 24 anos",
    "De 25 a 59 anos",
    "De 60 anos ou mais"
] 


# população estimada de referencia
print("\n\n\n\t\t--> Configurando a população estimada de referência -- TABNET")
caminho_popref = f"popsvs/ibge_cnv_popsvs{ano}.csv"

# verificando
print("ARQUIVO: ", caminho_popref)

#lendo
popref = pd.read_csv(
    caminho_popref, 
    sep=";", 
    skiprows=6, 
    header=0,
    dtype=str, 
    encoding="utf-8"
)

# renomeando
popref = popref.rename(columns={"Macrorregião de Saúde": "macrorregiao_de_saude"})

#verificando
print("\nMacrorregiões duplicadas:")
print(popref["macrorregiao_de_saude"].duplicated().sum())

# trocando as colunas para rotulos
id_vars = ["macrorregiao_de_saude"]        #imutável   
cols_faixa = [c for c in popref.columns if c not in id_vars and c.lower() != "total"] #colunas que serão rotulos da faixa 

# unificando em linhas
pop_long = popref.melt(
    id_vars=id_vars, 
    value_vars=cols_faixa,
    var_name="faixa", 
    value_name="pop"                #população estimada pelo tabnet
)

#transforma o número da população para numérico e já troca - 
print("\nTransformando para numérico")
pop_long["pop"] = pd.to_numeric(pop_long["pop"].replace("-", "0"), errors="coerce")
print(pop_long["pop"].isna().sum())    # Tem que ser 0
print(pop_long["faixa"].nunique())     # 17 faixas diferentes

#retira o código da macrorregião
print("retirando o código da macrorregião")
pop_long["macrorregiao_de_saude"] = pop_long["macrorregiao_de_saude"].str.replace(r"^\d+\s*", "", regex=True).str.strip()

# verificando
print("\nMacrorregiões nulas:")
print(pop_long["macrorregiao_de_saude"].isna().sum())

# a soma de pop_long por faixa deve ser igual ao total de cada faixa na linha removida
print("\nSeparando a entrada 'total'")
mask_total = pop_long["macrorregiao_de_saude"].str.lower().eq("total")
total_tabnet = pop_long.loc[mask_total, ["faixa", "pop"]].copy()
pop_long = pop_long.loc[~mask_total].copy()

# verificando se existe diferença entre o tabnet e o mapa
print("\nDiferenças entre as macrorregiões do TABNET e do mapa:")
print(
    set(pop_long["macrorregiao_de_saude"].map(norm)) ^
    set(mapa["macrorregiao_de_saude"].map(norm))
)

#validação
print("\nDuplicidades por macrorregião e faixa:")
print( # assing cria coluna temporaria, map(norm) para garantir que as macro estão normalizadas
    pop_long.assign(
        macro_key=pop_long["macrorregiao_de_saude"].map(norm)
    ).duplicated(["macro_key", "faixa"]).sum()
)

print("\nDiferença populacional por faixa original:")
print(
    total_tabnet.set_index("faixa")["pop"] -
    pop_long.groupby("faixa")["pop"].sum()
)

# padronizando a faixa 
total_antes = pop_long["pop"].sum()

pop_long["faixa"] = pop_long["faixa"].map(padroniza_faixa)
total_tabnet["faixa"] = total_tabnet["faixa"].map(padroniza_faixa)

print("\nFaixas não identificadas:")
print(pop_long["faixa"].isna().sum())
print(total_tabnet["faixa"].isna().sum())

#agrupando por macrorregiao e faixa, somando as populações
pop_long = pop_long.groupby(
    ["macrorregiao_de_saude", "faixa"],
    as_index=False
)["pop"].sum()

total_tabnet = total_tabnet.groupby(
    "faixa", as_index=False
)["pop"].sum()

# validando
print("\n--------- VALIDAÇÃO TABNET ---------")

print("Quantidade de macrorregiões:")
print(pop_long["macrorregiao_de_saude"].nunique())

print("Quantidade de faixas:")
print(pop_long["faixa"].nunique())

print("Distribuição das faixas:")
print(pop_long["faixa"].value_counts())

print("Diferença entre as faixas e os labels:")
print(set(pop_long["faixa"]) ^ set(labels))

print("Diferença populacional após agrupamento:")
print(total_antes - pop_long["pop"].sum())

print("Diferença populacional por faixa em relação ao TABNET:")
print(
    total_tabnet.set_index("faixa")["pop"] -
    pop_long.groupby("faixa")["pop"].sum()
)

# salvando
pop_long["ano"] = ano

pop_long.to_csv(
    pasta_saida / f"pop_long_{ano}.csv",
    index=False,
    encoding="utf-8-sig"
)