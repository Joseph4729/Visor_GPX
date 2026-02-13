import gpxpy
import folium
import pydeck as pdk
import pandas as pd
import os
import base64
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS

# ======================================================
# 1. LEER ARCHIVO GPX
# ======================================================

archivo_gpx = "13_feb_2026_12_05_43_p._m..gpx"

with open(archivo_gpx, "r", encoding="utf-8") as gpx_file:
    gpx = gpxpy.parse(gpx_file)

coordenadas_ruta = []

for track in gpx.tracks:
    for segmento in track.segments:
        for punto in segmento.points:
            coordenadas_ruta.append((punto.latitude, punto.longitude))

# ======================================================
# 2. MAPA 2D CON FOLIUM
# ======================================================

mapa_2D = folium.Map(location=coordenadas_ruta[0], zoom_start=16)

folium.PolyLine(
    coordenadas_ruta,
    color="blue",
    weight=4
).add_to(mapa_2D)

# ======================================================
# FUNCIONES PARA LEER GPS DE FOTOS
# ======================================================

def convertir(coord):
    grados = float(coord[0])
    minutos = float(coord[1])
    segundos = float(coord[2])

    return grados + (minutos / 60) + (segundos / 3600)

def obtener_coordenadas(ruta_imagen):

    imagen = Image.open(ruta_imagen)
    exif = imagen._getexif()

    if exif is None:
        return None

    gps_info = {}

    for tag, valor in exif.items():
        nombre = TAGS.get(tag)

        if nombre == "GPSInfo":
            for t in valor:
                sub_nombre = GPSTAGS.get(t)
                gps_info[sub_nombre] = valor[t]

    if "GPSLatitude" in gps_info and "GPSLongitude" in gps_info:

        lat = convertir(gps_info["GPSLatitude"])
        lon = convertir(gps_info["GPSLongitude"])

        if gps_info["GPSLatitudeRef"] != "N":
            lat = -lat

        if gps_info["GPSLongitudeRef"] != "E":
            lon = -lon

        return (lat, lon)

    return None

# ======================================================
# CREAR POPUP CON FOTO
# ======================================================

def crear_popup_imagen(ruta_imagen):

    with open(ruta_imagen, "rb") as img:
        imagen_base64 = base64.b64encode(img.read()).decode()

    html = f"""
        <h4>{os.path.basename(ruta_imagen)}</h4>
        <img src="data:image/jpeg;base64,{imagen_base64}" width="250">
    """

    return folium.Popup(html, max_width=260)

# ======================================================
# AGREGAR FOTOS AL MAPA 2D
# ======================================================

carpeta_fotos = "fotos"

for archivo in os.listdir(carpeta_fotos):

    if archivo.lower().endswith(".jpg"):

        ruta_imagen = os.path.join(carpeta_fotos, archivo)

        coords = obtener_coordenadas(ruta_imagen)

        if coords:

            popup = crear_popup_imagen(ruta_imagen)

            folium.Marker(
                location=coords,
                popup=popup,
                icon=folium.Icon(color="blue", icon="camera")
            ).add_to(mapa_2D)

mapa_2D.save("mapa_2D.html")

# ======================================================
# 3. MAPA 3D CON PYDECK
# ======================================================

# Convertimos la ruta a DataFrame (tabla)
df = pd.DataFrame(coordenadas_ruta, columns=["lat", "lon"])

# PyDeck necesita coordenadas en formato [lon, lat]
df["coordinates"] = df.apply(lambda row: [row["lon"], row["lat"]], axis=1)

# Crear capa 3D de línea
layer = pdk.Layer(
    "PathLayer",
    data=[{"path": df["coordinates"].tolist()}],
    get_path="path",
    width_scale=10,
    width_min_pixels=3,
    get_color=[0, 0, 255]
)

# Vista del mapa
view_state = pdk.ViewState(
    latitude=df["lat"].mean(),
    longitude=df["lon"].mean(),
    zoom=16,
    pitch=50  # ← Esto crea efecto 3D
)

mapa_3D = pdk.Deck(
    layers=[layer],
    initial_view_state=view_state,
    map_style="mapbox://styles/mapbox/light-v9"
)

mapa_3D.to_html("mapa_3D.html")

print("Mapas creados correctamente")