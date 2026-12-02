# de sih_ibge.py

import pandas as pd
import re
import numpy as np
import unicodedata
from pathlib import Path
from interpolacao import gerar_prop_anual, RACAS

# DADOS GERAIS
pasta_saida = Path("DadosCarol")
pasta_saida.mkdir(exist_ok=True)

ARQ_PROP = Path("Atualizados/prop_raca_macro_faixa_2016_2025.csv") # arquivo de interpolação
ARQ_MACRO = Path("municipio_macrorregiao_mg.csv")                  # arquivo de macrorregiões

## ano dos arquivos 
ano = 2023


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


# agregando macrorregiões de saúde
print("\n\n\n\t\t--> Agregando macroregiões de saúde")

# lendo os arquivos
mapa = pd.read_csv(ARQ_MACRO, dtype=str, sep=",")

caminho_sih = f"corrigidos_ipca_3/sih_mg_{ano}_tratada_ipca.parquet"  #caminho dos dados

# colunas de interesse
colunas_sih = [
    "ID_INTERNACAO",
    "MUNIC_RES", 
    "DIAR_ACOM",
    "IDADE",
    "MORTE",
    "DIAS_PERM",
    "NUM_FILHOS",
    "INSTRU",
    "CONTRACEP1",
    "CONTRACEP2",
    "CBOR",
    "VINCPREV",
    "RACA_COR",
    "mes",
    "ano",
    "def_num_filhos",
    "def_dias_perm",
    "def_raca_cor",
    "def_cbo",
    "def_cbor",
    "def_diag_princ_cap",
    "def_idade_anos",
    "CID3",
    "VAL_TOT",
    "MARCA_UTI",
    "CID_PRIMEIRO",
    "VAL_TOT_IPCA"
]
sih = pd.read_parquet(caminho_sih, columns=colunas_sih)

# verificações
print("ARQUIVO: ", caminho_sih)

# renomeando
mapa = mapa.rename(columns={"cod_municipio" : "MUNIC_RES"})
sih = sih.rename(columns = {"CID_PRIMEIRO" : "DIAG_PRINC"})  


# validação dos códigos dos municipios
print("\nFormato dos códigos municipais:")
print(mapa["MUNIC_RES"].str.len().value_counts(dropna=False))
print(sih["MUNIC_RES"].astype("string").str.len().value_counts(dropna=False))

print("\nMunicípios nulos no SIH:", sih["MUNIC_RES"].isna().sum())                #esperamos 0
print("Municípios nulos no mapa:", mapa["MUNIC_RES"].isna().sum())             #esperamos 0
print("Municípios duplicados no mapa:", mapa["MUNIC_RES"].duplicated().sum())   #esperamos 0


# cruzamento das tabelas pelo código do municipio preservando os dados do sih
total_antes = len(sih)

sih = sih.merge(
    mapa, 
    on="MUNIC_RES", 
    how="left",
    validate="many_to_one"
)

# validações
print("\nMacrorregiões nulas: ", sih["macrorregiao_de_saude"].isna().sum())  #0, para ter dado certo (nenhuma macro nula)
print("Internações antes:", total_antes)
print("Internações depois:", len(sih))
print("Diferença:", total_antes - len(sih))
print("Distribuição por macrorregião:")
print(sih["macrorregiao_de_saude"].value_counts(dropna=False))


print("\nCriando os rótulos e a coluna faixa")

bins = [0, 10, 25, 60, np.inf]
labels = [
    "De 0 a 9 anos",
    "De 10 a 24 anos",
    "De 25 a 59 anos",
    "De 60 anos ou mais"
]
sih["faixa"] = pd.cut(
    sih["def_idade_anos"],
    bins=bins,
    labels=labels,
    right=False
).astype("string")


print("\n--------- VALIDAÇÃO DAS FAIXAS ---------")

print("Idades nulas:")
print(sih["def_idade_anos"].isna().sum())

print("Distribuição das idades:")
print(sih["def_idade_anos"].describe())

print("Faixas não identificadas:")
print(sih["faixa"].isna().sum())

print("Quantidade de faixas:")
print(sih["faixa"].nunique())

print("Distribuição das faixas:")
print(sih["faixa"].value_counts(dropna=False).reindex(labels, fill_value=0))

print("Faixas inesperadas:")
print(set(sih["faixa"].dropna()) - set(labels))



# população estimada de referencia
pasta_pop_long = Path("Atualizados/pop_long")

print("\n\n\n\t\t--> Configurando a população estimada de referência -- TABNET")
caminho_popref = pasta_pop_long/f"pop_long_{ano}.csv"

# verificando
print("ARQUIVO: ", caminho_popref)

#lendo
pop_long = pd.read_csv(
    caminho_popref, 
    sep=",", 
    encoding="utf-8"
)

#validçaão
print("Ano da população de referência:")
print(pop_long["ano"].unique())

print("Diferenças entre as faixas e os labels:")
print(set(pop_long["faixa"]) ^ set(labels)) # tem que ser vazio


# censo
print("\n\n\n\t\t--> Configurando o CENSO (2010, 2022)")
caminho_popcenso10 = "Atualizados/censo_2010_macro_faixa_decenal.csv"
caminho_popcenso22 = "Atualizados/censo_2022_macro_faixa_decenal.csv"

popcenso10 = pd.read_csv(caminho_popcenso10, sep=",", encoding="utf-8")
popcenso22 = pd.read_csv(caminho_popcenso22, sep=",", encoding="utf-8")

print("\n--------- VALIDAÇÃO CENSOS ---------")

print("Diferenças entre Censo 2010 e labels:")
print(set(popcenso10["faixa"]) ^ set(labels))

print("Diferenças entre Censo 2022 e labels:")
print(set(popcenso22["faixa"]) ^ set(labels))



# conferindo conjunto de dados
print("\n\n\n\t\t--> Conferindo Conjunto de Dados")
print("Conferindo a igualdade das bases em questão da faixa, esperado nenhum nulo e 4 faixas")
fontes = {"pop": pop_long, "censo10": popcenso10, "censo22": popcenso22, "sih": sih}
for nome, d in fontes.items():
    print(nome, d["faixa"].isna().sum(), "nulos |", d["faixa"].nunique(), "faixas")

# verificando se todas as faixas do SIH existem no TABNET
print("\nFaixas do SIH sem correspondência no TABNET:")
print(set(sih["faixa"].dropna()) - set(pop_long["faixa"].dropna()))


# interpolação
print("\n\n\n\t\t--> Preparando os dados para interpolação")
for nome, d in fontes.items():
    d["macro_key"] = d["macrorregiao_de_saude"].map(norm)
    print(nome, "| Macrorregiões nulas:", d["macro_key"].isna().sum())


#conferindo as chaves
chave = ["macro_key", "faixa"]

print("\nDuplicidades nas chaves populacionais:")
for nome in ["pop", "censo10", "censo22"]:
    print(nome, fontes[nome].duplicated(chave).sum())

chaves_pop = set(map(tuple, pop_long[chave].values))
chaves_c10 = set(map(tuple, popcenso10[chave].values))
chaves_c22 = set(map(tuple, popcenso22[chave].values))
chaves_sih = set(map(tuple, sih[chave].values))

print("\nDiferenças entre TABNET e Censo 2010:")
print(chaves_pop ^ chaves_c10)

print("\nDiferenças entre TABNET e Censo 2022:")
print(chaves_pop ^ chaves_c22)

print("\nCombinações do SIH sem correspondência populacional:")
print(chaves_sih - chaves_pop)

#criando a coluna agrupada amarela_indigena
for c in (popcenso10, popcenso22):
    c["amarela_indigena"] = c["amarela"] + c["indigena"]

# células com contagem zero em algum censo (caem na reserva linear)
cont = popcenso10[chave + RACAS].merge(
    popcenso22[chave + RACAS], 
    on=chave, 
    suffixes=("_10", "_22"),
    validate="one_to_one"
)

print("\nTotal de células (macro x faixa):", len(cont))
for r in RACAS:
    print(r, "zeros 2010:", (cont[f"{r}_10"] == 0).sum(), "\t| zeros 2022:", (cont[f"{r}_22"] == 0).sum())

print("\nAnálise descritiva das contagens por raça/cor e censo:")
for r in RACAS:
    print(r, cont[[f"{r}_10", f"{r}_22"]].describe().loc[["min", "25%", "50%"]].round(0).to_dict())


cols_cont = [f"{r}_{s}" for r in RACAS for s in ("10", "22")]
zeros_faixa = (
    (cont[cols_cont] == 0)
    .groupby(cont["faixa"])
    .sum()
    .sum(axis=1)
)

print("\nQuantidade de zeros por faixa:")
print(zeros_faixa.sort_values(ascending=False))


# fazendo interpolação 
print("\n\n\n\t-> INTERPOLANDO")
if ARQ_PROP.exists():   #faz apenas 1 vez
    prop_anual = pd.read_csv(ARQ_PROP)
else:
    prop_anual = gerar_prop_anual(
        popcenso10, popcenso22, saida=ARQ_PROP
    )

#verificações
print("\n--------- VALIDAÇÃO DA INTERPOLAÇÃO ---------")

pc = [f"p_{r}" for r in RACAS] #percentual_raça

print("Dimensões:")
print(prop_anual.shape)

print("Proporções nulas:")
print(prop_anual[pc].isna().sum().sum())

print("Proporções fora do intervalo [0, 1]:")
print(((prop_anual[pc] < 0) | (prop_anual[pc] > 1)).sum().sum())

print("Maior desvio da soma das proporções em relação a 1:")
print((prop_anual[pc].sum(axis=1) - 1).abs().max())

print("\nDuplicidades por macrorregião, faixa e ano:")
print(prop_anual.duplicated(chave + ["ano"]).sum())

print("Anos não correspondentes:")
print(set(prop_anual["ano"]) ^ set(range(2016, 2026)))

print("Quantidade de estratos por ano:")
print(prop_anual.groupby("ano").size())

# validando manutenção das proporções
prop22 = (
    prop_anual.query("ano == 2022")
    .set_index(chave)[pc]
)

print("\nDiferenças entre as chaves anuais e o Censo:")
for a, d in prop_anual.groupby("ano"):
    print(a, set(map(tuple, d[chave].values)) ^ chaves_c22)

print("\nMaior diferença em relação ao Censo 2022:")
censo22_ref = popcenso22.set_index(chave)[RACAS]
interp22 = prop_anual.query("ano == 2022").set_index(chave)[RACAS]
print((interp22 - censo22_ref).abs().max())

print("\nMaior diferença das proporções em relação a 2022:")
for a in range(2023, 2026):
    prop_ano = (
        prop_anual[prop_anual["ano"] == a]
        .set_index(chave)[pc]
    )
    print(a, (prop_ano - prop22).abs().max().max())



# montando a tabela populacional
print("\n\n\n\t\t--> Montando a Tabela Populacional")
prop_ano = prop_anual[prop_anual["ano"] == ano].copy()

# combina população de referência e proporções raciais
pop = pop_long.merge(
    prop_ano[ chave + ["ano"] + pc],
    on= chave + ["ano"],
    how="left",
    validate="one_to_one"
)

pop = pop.rename(columns={"pop": "pop_referencia"})

#verificação
print("Proporções sem correspondência:")
print(pop[pc].isna().sum())

# Transforma as proporções raciais em linhas
pop = pop.melt(
    id_vars=["macro_key", "faixa", "ano", "pop_referencia"],
    value_vars=pc,
    var_name="raca",
    value_name="prop_raca"
)

pop["raca"] = pop["raca"].str.replace("p_", "", regex=False)

#calculando a populaçaõ estimada por raça
pop["pop_estimada"] = pop["pop_referencia"] * pop["prop_raca"]


# validação
print("\n--------- VALIDAÇÃO DA POPULAÇÃO ESTIMADA ---------")

print("Dimensões:")
print(pop.shape)

print("Populações estimadas nulas:")
print(pop["pop_estimada"].isna().sum())

print("Populações estimadas menores ou iguais a zero:")
print((pop["pop_estimada"] <= 0).sum())

print("Duplicidades nas chaves populacionais:")
print(pop.duplicated(chave + ["raca", "ano"]).sum())

print("Quantidade de estratos por raça/cor:")
print(pop["raca"].value_counts())

## garantindo que as pop estimadas das categorias seja igual a pop de ref
pop_soma = pop.groupby(chave + ["ano"])["pop_estimada"].sum()

pop_ref = pop_long.set_index(chave + ["ano"])["pop"]

diferenca = pop_soma - pop_ref

print("Maior diferença populacional por estrato:")
print(diferenca.abs().max())

print("População total de referência:")
print(pop_long["pop"].sum())

print("População total estimada:")
print(pop["pop_estimada"].sum())


# mergeando com a tabela do sih
print("\n\n\n\t\t--> Mergeando com a tabela do sih")

#fazendo o mapeamento
print("\nmapeamento raça:")
mapa_raca = {
    "Branca": "branca", 
    "Preta": "preta", 
    "Parda": "parda",
    "Amarela": "amarela_indigena", 
    "Indígena": "amarela_indigena"
}  

sih["raca"] = sih["def_raca_cor"].map(mapa_raca).fillna("ignorado")

# verificação
print("\nCategorias classificadas como ignoradas:")
print(
    sih.loc[sih["raca"] == "ignorado", "def_raca_cor"]
    .value_counts(dropna=False)
)

#validação das variaveis
print(sih[["MORTE", "MARCA_UTI", "DIAS_PERM", "VAL_TOT"]].isna().sum())
print(sih["MORTE"].value_counts(dropna=False))

#contabilizando ignorados
## na base
total_ignorados = (sih["raca"] == "ignorado").sum()

## por cid
ignorados_por_cid = (
    sih[sih["raca"] == "ignorado"]
    .groupby("DIAG_PRINC")
    .agg(
        n_ignorados=("DIAG_PRINC", "size"),
        obitos_ignorados=("MORTE", lambda s: (
            pd.to_numeric(s, errors="coerce") == 1
        ).sum())
    )
    .reset_index()
)

print(sih["raca"].value_counts(dropna=False))
print("\ntotal ignorados = ", total_ignorados)
print("Percentual de ignorados:", total_ignorados / len(sih) * 100)
print("\nignorados por cid:", ignorados_por_cid)


#excluindo faixa nula e raça ignorado
sih = sih.loc[sih["raca"].ne("ignorado") & sih["faixa"].notna()]

print("\n\n\n\n\t-------> Iniciando agrupamento (tabela mergeada com população estimada)")
total_original = len(sih)
total_obitos_original = (pd.to_numeric(sih["MORTE"], errors="coerce") == 1).sum()


#merge

## grade populacional por cid
## para não omitir combinações populacionais sem internações para determinado cid
print("\n\nConstruindo a grade populacional por CID")

cids = sih[["DIAG_PRINC"]].dropna().drop_duplicates()

grade_pop = pop.merge(cids, how="cross")

print("Dimensões da grade populacional:")
print(grade_pop.shape)


chave_merge = ["DIAG_PRINC", "macro_key", "faixa", "raca", "ano"]

chaves_grade = set(map(tuple, grade_pop[chave_merge].values))
chaves_sih_agrupado = set(map(tuple, sih[chave_merge].values))

print("\nCombinações do SIH sem correspondência na grade:")
print(chaves_sih_agrupado - chaves_grade)       # esperamos vazio

print("\n\nMergeando")
base_sih = grade_pop.merge(
    sih,
    on=chave_merge,
    how="left",
    validate="one_to_many",
    indicator=True
)

print(base_sih["_merge"].value_counts())

base_sih["n_int"] = base_sih["_merge"].eq("both").astype(int)
base_sih["n_obitos"] = (
    pd.to_numeric(base_sih["MORTE"], errors="coerce")
    .eq(1).fillna(False).astype(int)
)

# validação
print("\nValores ausentes:")

print("Internações e óbitos:")
print(base_sih[["n_int", "n_obitos"]].isna().sum())

print("Populações estimadas nulas:")
print(base_sih["pop_estimada"].isna().sum())

print("Populações estimadas menores ou iguais a zero:")
print((base_sih["pop_estimada"] <= 0).sum())

base_sih[["n_int", "n_obitos"]] = (
    base_sih[["n_int", "n_obitos"]].fillna(0).astype(int)
)


#validação
print("\n--------- VALIDAÇÃO DA BASE FINAL ---------")

print("Dimensões:")
print(base_sih.shape)

print("CIDs nulos:")
print(base_sih["DIAG_PRINC"].isna().sum())

print("Duplicidades nas chaves:")
print(base_sih.duplicated(chave_merge + ["ano"]).sum())

print("Quantidade de estratos por CID:")
print(base_sih["DIAG_PRINC"].value_counts())

print("Estratos sem internações:")
print((base_sih["n_int"] == 0).sum())

print("Estratos com mais óbitos que internações:")
print((base_sih["n_obitos"] > base_sih["n_int"]).sum())

total_final = base_sih["n_int"].sum()
total_obitos_final = base_sih["n_obitos"].sum()

print("\nInternações esperadas:")
print(total_original)

print("Internações na base final:")
print(total_final)

print("Diferença:")
print(total_original - total_final)

print("\nÓbitos esperados:")
print(total_obitos_original)

print("Óbitos na base final:")
print(total_obitos_final)

print("Diferença:")
print(total_obitos_original - total_obitos_final)


# printando novamente
print(f"\n\nINTERNAÇÕES RAÇA IGNORADA:\nInternações com raça/cor ignorada na base original: {total_ignorados:,}")


# salvando
## retirando coluna do _merge -- usada apenas para validação do cruzamento
base_sih = base_sih.drop(columns=["_merge"])

pasta_individual = pasta_saida / "individual"
pasta_individual.mkdir(parents=True, exist_ok=True)

base_sih.to_parquet(
    pasta_individual / f"sih_mg_{ano}_processado.parquet",
    index=False
)