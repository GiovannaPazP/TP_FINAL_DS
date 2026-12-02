import streamlit as st
import geopandas as gpd
import folium

from streamlit_folium import st_folium
from shapely.geometry import Point

import pandas as pd
from pathlib import Path

st.set_page_config(
    page_title="Saúde da Mulher em Minas Gerais",
    layout="wide"
)


# carregando os dados
pasta = Path("dados")

@st.cache_data
def carregar_mapa():
    return gpd.read_file(pasta / "macrorregioes_mg.geojson")

mg = carregar_mapa()


@st.cache_data
def carregar_indicadores():
    return pd.read_parquet(pasta / "indicadores_regionais.parquet")

indicadores = carregar_indicadores()


@st.cache_data
def carregar_resultados_b342():
    return {
        "ano": pd.read_parquet(pasta / "p3/b342_por_ano.parquet"),
        "macro": pd.read_parquet(pasta / "p3/b342_por_ano_macro.parquet"),
        "raca": pd.read_parquet(pasta / "p3/b342_por_ano_raca.parquet"),
        "macro_raca": pd.read_parquet(pasta / "p3/b342_por_ano_macro_raca.parquet"),
    }


if "macro_selecionada" not in st.session_state:
    st.session_state.macro_selecionada = None


# Cabeçalho
st.title("Saúde da Mulher em Minas Gerais")
st.caption("Análise das internações hospitalares durante a pandemia — SIH/SUS | 2019–2023")


# abas
aba_mapa, aba_perguntas = st.tabs(
    ["Mapa", "Perguntas de pesquisa"],
    on_change="rerun",
)


# aba mapa
if aba_mapa.open:
    with aba_mapa:
            
        # Seleção de camada
        camada = st.sidebar.radio(
            "Camadas do mapa",
            ["Mapa base", "Letalidade hospitalar por COVID-19 (B342)"]
        )

        ano = st.sidebar.selectbox(
            "Ano de referência (mapa)",
            options=list(range(2019, 2024)),
            index=1
        )


        # camada de letalidade
        camada_covid = camada == "Letalidade hospitalar por COVID-19 (B342)"

        if camada_covid:
            b342 = carregar_resultados_b342()
            resumo_ano = b342["ano"].loc[b342["ano"]["ano"].eq(ano)]

            st.subheader(f"Minas Gerais · {ano}")

            if resumo_ano.empty:
                st.info("Sem internações com diagnóstico principal B342 neste recorte.")
            else:
                linha = resumo_ano.iloc[0]
                c1, c2, c3 = st.columns(3)

                c1.metric("Internações", f"{linha['internacoes']:,.0f}".replace(",", "."))
                c2.metric("Óbitos hospitalares", f"{linha['obitos']:,.0f}".replace(",", "."))
                c3.metric("Letalidade hospitalar", f"{linha['letalidade_pct']:.2f}%".replace(".", ","))


        # Configuração visual
        # Limite superior de cada faixa, em porcentagem
        faixas_cor = [
            (5, "#fff5eb"),
            (10, "#fed7aa"),
            (15, "#fdae6b"),
            (20, "#f16913"),
            (25, "#b83205"),
        ]
        cor_25_ou_mais = "#7f2704"
        cor_sem_internacoes = "#d1d5db"

        letalidade_por_macro = {}
        if camada_covid:
            dados_macro = b342["macro"]
            letalidade_por_macro = (
                dados_macro.loc[dados_macro["ano"].eq(ano)]
                .set_index("macro_key")["letalidade_pct"]
                .to_dict()
            )

        def estilo_regiao(feature):
            macro = feature["properties"]["macro_key"]
            selecionada = macro == st.session_state.macro_selecionada

            if camada_covid:
                valor = letalidade_por_macro.get(macro)
                if pd.isna(valor):
                    cor = cor_sem_internacoes
                else:
                    cor = cor_25_ou_mais
                    for limite, cor_faixa in faixas_cor:
                        if valor < limite:
                            cor = cor_faixa
                            break
            else:
                cor = "#3182BD" if selecionada else "#C6DBEF"

            return {
                "fillColor": cor,
                "color": "#172554" if selecionada else "#475569",
                "weight": 3 if selecionada else 1,
                "fillOpacity": 0.9,
            }


        # configurando tooltip -- camada covid
        campos_tooltip = ["nome_ms"]
        rotulos_tooltip = ["Macrorregião:"]

        if camada_covid:
            valores = mg["macro_key"].map(letalidade_por_macro)

            mg["letalidade_tooltip"] = valores.map(
                lambda valor: f"{valor:.2f}%".replace(".", ",")
                if pd.notna(valor) else "Sem dados no recorte"
            )

            campos_tooltip.append("letalidade_tooltip")
            rotulos_tooltip.append(f"Letalidade em {ano}:")

            dados_raca = b342["macro_raca"]
            dados_ano = dados_raca.loc[dados_raca["ano"].eq(ano)]

            rotulos_raca = {
                "branca": "Branca",
                "preta": "Preta",
                "parda": "Parda",
                "amarela_indigena": "Amarela/Indígena",
            }

            for raca, rotulo in rotulos_raca.items():
                grupo = dados_ano.loc[dados_ano["raca"].eq(raca)].set_index("macro_key")
                campo = f"tooltip_{raca}"

                percentual = grupo["letalidade_pct"].map(lambda p: f"{p:.2f}%".replace(".", ","))
                contagem = grupo["obitos"].astype(str) + "/" + grupo["internacoes"].astype(str)
                texto = percentual + " (" + contagem + ")"

                mg[campo] = mg["macro_key"].map(texto).fillna("Sem internações no recorte")
                campos_tooltip.append(campo)
                rotulos_tooltip.append(f"{rotulo}:")


        # Construção do mapa
        mapa = folium.Map(
            tiles=None,
            zoom_control=True
        )
        mapa.options.update(minZoom=5, maxZoom=8)

        folium.GeoJson(
            mg,
            name=camada,
            style_function=estilo_regiao,
            highlight_function=lambda feature: {
                "weight": 3,
                "color": "#172554",
            },
            tooltip=folium.GeoJsonTooltip(
                fields=campos_tooltip,
                aliases=rotulos_tooltip,
            ),
        ).add_to(mapa)

        xmin, ymin, xmax, ymax = mg.total_bounds

        mapa.fit_bounds([
            [ymin, xmin],
            [ymax, xmax]
        ])


        # Organização da interface
        col_mapa, col_info = st.columns([3, 1])


        with col_mapa:
            resultado = st_folium(
                mapa,
                height=600,
                use_container_width=True,
                key="mapa_mg",
                returned_objects=["last_object_clicked"]
            )

            if camada_covid:
                st.caption(
                    "Letalidade hospitalar · do laranja claro ao escuro: \n"
                    "0 a <5% · 5 a <10% · 10 a <15% · 15 a <20% · "
                    "20 a <25% · 25% ou mais. \nCinza: sem dados no recorte."
                )

            clique = resultado.get("last_object_clicked")

            if clique:
                ponto = Point(clique["lng"], clique["lat"])

                regiao = mg[mg.geometry.covers(ponto)]

                if not regiao.empty:
                    macro_key = regiao.iloc[0]["macro_key"]

                    if macro_key != st.session_state.macro_selecionada:
                        st.session_state.macro_selecionada = macro_key
                        st.rerun()


        with col_info:
            st.subheader("Indicadores regionais")

            selecionada = st.session_state.macro_selecionada

            if selecionada is None:
                st.info("Selecione uma macrorregião no mapa.")
                st.metric("Macrorregiões de saúde", len(mg))

            else:
                regiao = indicadores[
                    (indicadores["macro_key"] == selecionada) &
                    (indicadores["ano"] == ano)
                ].iloc[0]

                st.header(selecionada)
                st.caption(f"Ano de referência: {ano}")

                st.metric(
                    "População feminina",
                    f"{regiao['pop_feminina']:,.0f}".replace(",", ".")
                )

                st.divider()
                st.subheader("Composição por raça/cor")

                racas = {
                    "Branca": "branca",
                    "Preta": "preta",
                    "Parda": "parda",
                    "Amarela/Indígena": "amarela_indigena"
                }

                for nome, raca in racas.items():
                    percentual = regiao[f"pct_{raca}"]

                    st.progress(float(percentual / 100))
                    st.write(f"{nome}: {percentual:.2f}%")

                st.caption(
                    "Percentuais estimados a partir dos Censos de 2010 e 2022. "
                    "Para 2023, foram mantidas as proporções de 2022."
                )


# aba preguntas de pesquisa
if aba_perguntas.open:
    with aba_perguntas:
        tema = st.radio(
            "Selecione a pergunta",
            ["Perfil epidemiológico", "Desigualdades demográficas", "COVID-19 e letalidade"],
            horizontal=True,
        )

        if tema == "Perfil epidemiológico":
            st.subheader(
                "Quais grupos de doenças apresentam as maiores taxas de internação "
                "feminina em Minas e como essas taxas variaram entre 2019 e 2023?"
            )
            st.image("imagens/p1.jpeg")
            st.write("Excluindo o capítulo XV (gravidez, parto e puerpério), o capítulo IX"
                " (aparelho circulatório) lidera as taxas de internação feminina em Minas "
                "Gerais em quase todo o período, de cerca de 60 por 10 mil mulheres em 2019 "
                "para 68 em 2023, perdendo a primeira posição apenas em 2021, quando o "
                "capítulo I (infecciosas e parasitárias) dispara para cerca de 68, "
                "provavelmente por causa da COVID-19, e depois volta a 36 em 2023. Os demais "
                "capítulos (II, X, XI, XIV e XIX) caem de 2019 para 2020, ficam baixos em 2021 "
                "e se recuperam em 2022 e 2023, superando os valores de 2019, com destaque para "
                "o XI (aparelho digestivo), que passa de cerca de 48 para 65 e chega ao segundo "
                "lugar. Assim, o ranking mudou pouco entre 2019 e 2023, mas os níveis das taxas "
                "variaram bastante, com queda nos primeiros anos da pandemia e recuperação acima "
                "do nível pré-pandemia depois."
            )

        elif tema == "Desigualdades demográficas":
            st.subheader(
                "As taxas de internação pelos principais grupos de doenças diferem entre grupos "
                "de raça/cor, após considerar idade, macrorregião e ano?"
            )
            st.image("imagens/p2.jpeg")
            st.write(
                "Sim, as taxas de internação diferem entre os grupos de raça/cor mesmo após "
                "considerar idade, macrorregião e ano. Em todos os sete capítulos, a razão de "
                "taxas das mulheres pardas em relação às brancas fica entre 1,60 e 1,82. Já as "
                "mulheres pretas têm razões abaixo de 1 em todos os capítulos, de 0,58 a 0,93, "
                "ou seja, taxas menores que as das brancas. Isso não prova causalidade nem "
                "significa menor adoecimento, pois diferenças de acesso aos serviços, condições "
                "de vida e qualidade do registro da raça/cor também podem contribuir. O grupo "
                "amarela_indigena aparece com razões muito altas em relação às brancas, o que "
                "provavelmente se deve a um desbalanceamento entre o número de internações "
                "registradas e a população estimada desse grupo: ele representa uma fração pequena"
                " da população, mas concentra uma fração proporcionalmente maior das internações, "
                "o que infla suas taxas, e por isso os resultados desse grupo devem ser vistos com cautela."
            )

        else:
            st.subheader(
                "Como variaram as internações femininas quanto letalidade hospitalar "
                "para o diagnóstico B342 (COVID*) por raça/cor e macrorregião "
                "de residência, entre 2020 e 2023?"
            )
            st.image("imagens/p3.jpeg")

            st.write("""
                Em Minas Gerais, o recorte analisado não apresentou internações femininas com diagnóstico principal B342 em 2019. Em 2020, foram registradas 14.296 internações e 2.685 óbitos, com letalidade hospitalar de 18,78%. **O pico estadual ocorreu em 2021**, com 50.753 internações, 10.661 óbitos e letalidade de 21,01%. Nos anos seguintes, a letalidade caiu para 16,54% em 2022 e 11,10% em 2023.

                Os quatro grupos de raça/cor apresentaram sua maior letalidade em 2021. **As mulheres pretas tiveram a maior letalidade hospitalar naquele ano (22,72%), embora o grupo apresentasse o segundo menor número de internações e de óbitos.** Foram 685 óbitos em 3.015 internações. Entre as mulheres pardas, que concentraram o maior número de internações (24.862) e de óbitos (5.193), a letalidade foi de 20,89%.

                **Em 8 das 16 macrorregiões de residência, o pico de letalidade também ocorreu em 2021.** Naquele ano, o Triângulo do Norte atingiu 27,07%, o maior percentual regional observado no período. Na macrorregião Leste, o pico ocorreu em 2020 (26,35%) e, no Sul, em 2022 (21,35%).
                """
            )

            st.caption(
                "*B342 -- Infecção por coronavírus de localização não especificada na "
                "Classificação Internacional de Doenças (CID-10)"
            )
        

# referencias
st.divider()
st.caption(
    "**Fonte dos dados geográficos:** Plataforma de Dados "
    "Desidentificados (PDD) e Ministério da Saúde. "
    "*Macrorregiões e Regiões de Saúde do Brasil (Shapefile).* "
    "Centro de Integração de Dados e Conhecimento para Saúde "
    "(Cidacs), 2025, versão V1. "
    "[DOI: 10.57833/cidacs/B9JHVC](https://doi.org/10.57833/cidacs/B9JHVC)."
)

st.caption(
    "**Internações hospitalares.** Brasil. Ministério da Saúde. "
    "Sistema de Informações Hospitalares do SUS (SIH/SUS). "
    "Arquivos de Autorização de Internação Hospitalar reduzida (RD). "
    "Recorte do painel: Minas Gerais, 2019–2023. "
    "[Acesso aos arquivos no DATASUS](https://datasus.saude.gov.br/transferencia-de-arquivos/)."
)

st.caption(
    "**Composição por raça/cor.** Instituto Brasileiro de Geografia e Estatística "
    "(IBGE). Censos Demográficos de 2010 e 2022. "
    "Tabela 9606 — População residente, por cor ou raça, segundo o sexo e a idade. "
    "[Consultar tabela no SIDRA](https://sidra.ibge.gov.br/tabela/9606)."
)

st.caption(
    "**População feminina de referência.** Brasil. Ministério da Saúde. "
    "Estudo de Estimativas Populacionais por Município, Idade e Sexo. "
    "Dados consultados no TABNET para Minas Gerais, 2019–2023. "
    "[Consultar dados populacionais](https://www.gov.br/saude/pt-br/composicao/seidigi/demas/dados-populacionais)."
)