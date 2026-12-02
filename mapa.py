import geopandas as gpd

caminho = "dados/shapefile/macrorregiao.shp"
macro = gpd.read_file(caminho)

mg = macro[macro["sigla_uf"] == "MG"].copy()

mg["macro_key"] = (
    mg["nome_ms"]
    .str.normalize("NFKD")
    .str.encode("ascii", errors="ignore")
    .str.decode("utf-8")
    .str.upper()
    .str.strip()
)

mg = mg[["cd_ms", "nome_ms", "macro_key", "geometry"]]

# Conversão para o sistema de coordenadas utilizado pelo Folium
mg = mg.to_crs(epsg=4326)

print("Quantidade de macrorregiões:", len(mg))
print(mg[["cd_ms", "macro_key"]].to_string(index=False))
print("Geometrias válidas:", mg.geometry.is_valid.all())

assert len(mg) == 16
assert mg["macro_key"].is_unique
assert mg.geometry.is_valid.all()

mg.to_file(
    "dados/macrorregioes_mg.geojson",
    driver="GeoJSON"
)