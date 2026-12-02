import numpy as np
import pandas as pd

# Categorias raciais consideradas na interpolação
RACAS = ["branca", "preta", "parda", "amarela_indigena"]

# Chaves que identificam cada estrato populacional
CHAVE = ["macro_key", "faixa"]

def gerar_prop_anual(c10, c22, anos=range(2016, 2026), saida=None):
    # Cada combinação de macrorregião e faixa deve ser única.
    cont = c10[CHAVE + RACAS].merge(
        c22[CHAVE + RACAS], 
        on=CHAVE, 
        suffixes=("_10", "_22"),
        validate="one_to_one"
    )

    # Verifica se todas as células censitárias foram preservadas
    if len(cont) != len(c10) or len(cont) != len(c22):
        raise ValueError("Existem chaves censitárias sem correspondência.")

    # Validação das contagens populacionais
    cols_cont = [f"{r}_{s}" for r in RACAS for s in ("10", "22")]

    if cont[cols_cont].isna().any().any():
        raise ValueError("Existem contagens censitárias nulas.")

    if (cont[cols_cont] < 0).any().any():
        raise ValueError("Existem contagens censitárias negativas.")

    #armazena os df gerados para cada ano
    partes = []
    for ano in anos:
        # Posição relativa do ano no intervalo entre os censos.
        # 2010 corresponde a t = 0 e 2022 a t = 1.Mantém t=1 após 2022 para
        # evitar extrapolar tendências intercensitárias 
        t = (min(ano, 2022) - 2010) / 12

        #preserva chaves geograficas e etárias
        out = cont[CHAVE].copy()
        for r in RACAS:
            a, b = cont[f"{r}_10"], cont[f"{r}_22"]

            #razaõ entre as populaões de 2022 e 2010,
            ratio = np.where(
                a > 0, 
                b / a.replace(0, np.nan), 
                np.nan
            )

            #interpolação geometrica quando as duas contagens são positivas
            # se alguma for zero usa interpolação linear.
            out[r] = np.where(
                (a > 0) & (b > 0), 
                a * ratio ** t, 
                (1 - t) * a + t * b
            )

        soma = out[RACAS].sum(axis=1)

        # Impede a divisão por denominadores inválidos
        if (soma <= 0).any():
            raise ValueError("População interpolada menor ou igual a zero.")

        #normalização das contagens p/ obter as proporções raciais dentro de cada estrato
        for r in RACAS:
            out[f"p_{r}"] = out[r] / soma

        out["ano"] = ano
        partes.append(out)

    #juntando todos os anos em um unico df
    prop = pd.concat(partes, ignore_index=True)

    #salvando
    if saida is not None:
        prop.to_csv(saida, index=False, encoding="utf-8-sig")
    return prop


    ## validando
    print(prop.shape)

    print(prop["faixa"].value_counts())

    print(prop.groupby("ano").size())

    print("Duplicidades:")
    print(prop.duplicated(["macro_key", "faixa", "ano"]).sum())

    print("Soma das proporções:")
    print(prop[[f"p_{r}" for r in RACAS]].sum(axis=1).describe())