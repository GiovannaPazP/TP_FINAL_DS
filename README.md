# TP_FINAL_DS

## Coleta, limpeza e integração dos dados

O projeto analisa as internações femininas registradas no SIH/SUS entre **2019 e 2023**, segundo a **macrorregião de residência** em Minas Gerais. A integração combina os registros hospitalares, a população feminina de referência, a composição por raça/cor dos censos e os limites geográficos das macrorregiões.

### Fontes e estrutura dos dados

| Fonte | Estrutura utilizada | Principais informações |
|---|---|---|
| **SIH/SUS — Ministério da Saúde/DATASUS** | Arquivos de Autorizações de Internação Hospitalar (AIH), consolidados em uma base individual por ano | Identificador da internação, município de residência, diagnóstico principal, idade, raça/cor e ocorrência de óbito. [Acesso aos arquivos](https://datasus.saude.gov.br/transferencia-de-arquivos/) |
| **População residente — Ministério da Saúde/DATASUS, via TABNET** | População feminina por macrorregião, faixa etária e ano | População de referência usada como denominador das taxas de internação. [Dados populacionais](https://www.gov.br/saude/pt-br/composicao/seidigi/demas/dados-populacionais) |
| **Censos Demográficos de 2010 e 2022 — IBGE/SIDRA** | Contagens municipais da população residente por sexo, idade e cor ou raça | Dados usados para estimar a composição da população feminina por raça/cor em cada macrorregião e faixa etária. [Tabela 9606](https://sidra.ibge.gov.br/tabela/9606) |
| **Macrorregiões e Regiões de Saúde do Brasil — PDD/Cidacs e Ministério da Saúde** | Base geográfica com os limites das regiões de saúde, disponibilizada em shapefile | Delimitação das macrorregiões mineiras para o mapa interativo, utilizado no dashboard em formato GeoJSON. [Base geográfica, versão V1](https://doi.org/10.57833/cidacs/B9JHVC) |

### Tratamento e integração

1. **Localização e período.** Os códigos municipais foram padronizados para compatibilizar as fontes. Cada internação foi associada à macrorregião pelo município de residência (`MUNIC_RES`). O nome da macrorregião foi normalizado em `macro_key`, e o ano foi usado como chave temporal.
2. **Idade e raça/cor.** As idades foram agrupadas nas mesmas faixas nas bases hospitalar e populacional: **0–9, 10–24, 25–59 e 60 anos ou mais**. As categorias de raça/cor foram padronizadas em `branca`, `preta`, `parda` e `amarela_indigena`. Valores ausentes ou sem correspondência no mapeamento receberam o rótulo `ignorado`. Internações com raça/cor ignorada ou faixa etária nula foram excluídas antes do cruzamento final.
3. **População estimada por raça/cor.** As contagens dos censos foram agregadas por macrorregião e faixa etária. Para 2019–2021, a composição por raça/cor foi estimada por interpolação entre os censos de 2010 e 2022. Em 2022, foram usadas as proporções censitárias daquele ano, mantidas também em 2023. A população estimada de cada grupo (`pop_estimada`) foi calculada multiplicando a população feminina anual de referência (`pop_referencia`) pela proporção correspondente (`prop_raca`).
4. **Cruzamento com as internações.** Para cada ano, foi criada uma grade combinando os estratos populacionais com cada diagnóstico principal observado no recorte anual. A grade foi cruzada com as internações por `ano`, `DIAG_PRINC`, `macro_key`, `faixa` e `raca`, usando `left join` com validação `one_to_many`. Assim, cada internação preserva suas colunas individuais, e cada combinação sem internações permanece representada na base.
5. **Validação.** Foram conferidas a correspondência das macrorregiões e faixas etárias e a soma das populações estimadas em relação à população de referência. Após o cruzamento, os totais de internações e óbitos foram comparados aos da base hospitalar filtrada.

### Dicionário resumido da base integrada

| Campo | Significado |
|---|---|
| `ID_INTERNACAO`, `DIAG_PRINC` | Identificador da internação e código CID-10 do diagnóstico principal. |
| `MUNIC_RES`, `macro_key`, `ano` | Município de residência, macrorregião de residência padronizada e ano de referência. |
| `faixa`, `raca` | Faixa etária e categoria de raça/cor padronizadas para o cruzamento. |
| `pop_referencia`, `prop_raca`, `pop_estimada` | População feminina de referência do estrato, proporção estimada do grupo de raça/cor e população feminina estimada desse grupo. |
| `n_int` | Vale `1` em cada internação real e `0` nas linhas da grade que representam estratos sem internações. |
| `MORTE`, `n_obitos` | `MORTE` registra o desfecho da internação. A soma de `n_obitos` fornece o total de óbitos no recorte selecionado. |

**Leitura da base:** as internações são contadas pela soma de `n_int`. Como `pop_estimada` se repete entre diagnósticos e internações, o cálculo das taxas considera a população uma única vez por combinação de **ano, macrorregião, faixa etária e raça/cor**. Para a letalidade hospitalar, o denominador é o total de internações do recorte.

