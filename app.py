import streamlit as st
import folium
from folium.plugins import TimestampedGeoJson
from streamlit_folium import st_folium
import gpxpy
from datetime import datetime
from PIL import Image
import numpy as np
import math
import glob
import os

st.set_page_config(page_title="Suivi GPS - Fromentine", layout="wide")
st.title("Suivi de traces GPS - La Barre-de-Monts")

# --- 1. BARRE LATÉRALE : TRACES DU CLUB ET OPTIONS ---
st.sidebar.header("1. Traces GPX")

# Détection automatique des fichiers .gpx déposés sur GitHub (à la racine ou dans un dossier "traces/")
fichiers_locaux = sorted(glob.glob("*.gpx") + glob.glob("traces/*.gpx"))

traces_a_charger = []

if fichiers_locaux:
    st.sidebar.subheader("Équipes intégrées")
    for chemin in fichiers_locaux:
        nom = os.path.basename(chemin).replace(".gpx", "")
        if st.sidebar.checkbox(nom, value=True, key=f"chk_{chemin}"):
            traces_a_charger.append(("local", nom, chemin))

fichiers_upload = st.sidebar.file_uploader(
    "Ajouter d'autres fichiers .gpx (optionnel)",
    type=["gpx"],
    accept_multiple_files=True,
)
if fichiers_upload:
    for f in fichiers_upload:
        traces_a_charger.append(("upload", f.name.replace(".gpx", ""), f))

st.sidebar.divider()
depart_en_masse = st.sidebar.checkbox(
    "Simuler un départ en masse (00:00:00)",
    value=True,
    help="Recale toutes les traces à 00:00:00 pour voir tous les coureurs partir ensemble.",
)

pas_echantillonnage = st.sidebar.slider(
    "Fluidité du replay (1 point tous les N points)", 1, 20, 10
)

opacite = st.sidebar.slider("Opacité de la carte", 0.0, 1.0, 1.0, 0.05)

# --- RÉGLAGES DE CALAGE FIGÉS PAR DÉFAUT ---
with st.sidebar.expander("Réglages de calage (Taille / Position / Rotation)", expanded=False):
    largeur_metres = st.slider("Taille / Échelle (largeur en m)", 1500, 4500, 3180, 10)
    etirement_v = st.slider("Étirement vertical (%)", 90.0, 110.0, 98.50, 0.5)
    angle = st.slider("Rotation (degrés)", -20.0, 20.0, 2.50, 0.5)
    decalage_ns = st.slider("Déplacer Nord / Sud (m)", -1000, 1000, 55, 5)
    decalage_eo = st.slider("Déplacer Est / Ouest (m)", -1000, 1000, 35, 5)

# --- 2. CHARGEMENT, ROTATION ET CALCUL DES PROPORTIONS ---
@st.cache_data
def charger_carte_tournee(chemin_image, degres):
    img = Image.open(chemin_image).convert("RGBA")
    img_rot = img.rotate(degres, expand=True, resample=Image.BICUBIC)
    return np.array(img_rot)

image_carte = charger_carte_tournee("Carte.jpeg", angle)
hauteur_px, largeur_px = image_carte.shape[:2]
ratio_image = hauteur_px / largeur_px

ref_lat = 46.88450
ref_lon = -2.13850

m_par_deg_lat = 111320.0
m_par_deg_lon = 111320.0 * math.cos(math.radians(ref_lat))

centre_lat = ref_lat + (decalage_ns / m_par_deg_lat)
centre_lon = ref_lon + (decalage_eo / m_par_deg_lon)

hauteur_metres = largeur_metres * ratio_image * (etirement_v / 100.0)

demi_lat = (hauteur_metres / 2) / m_par_deg_lat
demi_lon = (largeur_metres / 2) / m_par_deg_lon

bounds = [
    [centre_lat - demi_lat, centre_lon - demi_lon],
    [centre_lat + demi_lat, centre_lon + demi_lon],
]

m = folium.Map(location=[centre_lat, centre_lon], zoom_start=15, tiles="OpenStreetMap")

folium.raster_layers.ImageOverlay(
    name="Carte Orientation",
    image=image_carte,
    bounds=bounds,
    opacity=opacite,
    interactive=False,
    zindex=1,
).add_to(m)

# --- 3. LECTURE DES GPX ET ANIMATION ---
couleurs_defaut = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#42d4f4", "#f032e6"]
features_animation = []
date_ref = datetime(2000, 1, 1, 0, 0, 0)

if traces_a_charger:
    st.sidebar.divider()
    st.sidebar.subheader("Couleurs des coureurs")

    for idx, (source_type, nom_coureur, source) in enumerate(traces_a_charger):
        couleur_init = couleurs_defaut[idx % len(couleurs_defaut)]
        couleur = st.sidebar.color_picker(nom_coureur, couleur_init, key=f"color_{idx}_{nom_coureur}")

        if source_type == "local":
            with open(source, "r", encoding="utf-8") as f:
                gpx = gpxpy.parse(f)
        else:
            gpx = gpxpy.parse(source)

        points_trace = []
        t0 = None

        for track in gpx.tracks:
            for segment in track.segments:
                for pt in segment.points:
                    points_trace.append((pt.latitude, pt.longitude))
                    if t0 is None and pt.time:
                        t0 = pt.time

                for pt in segment.points[::pas_echantillonnage]:
                    if pt.time:
                        if depart_en_masse and t0 is not None:
                            temps_affiche = (date_ref + (pt.time - t0)).isoformat()
                        else:
                            temps_affiche = pt.time.isoformat()

                        features_animation.append({
                            "type": "Feature",
                            "geometry": {
                                "type": "Point",
                                "coordinates": [pt.longitude, pt.latitude],
                            },
                            "properties": {
                                "time": temps_affiche,
                                "icon": "circle",
                                "iconstyle": {
                                    "fillColor": couleur,
                                    "fillOpacity": 1,
                                    "stroke": "true",
                                    "radius": 7,
                                    "color": "white",
                                    "weight": 2,
                                },
                                "popup": nom_coureur,
                            },
                        })

        if points_trace:
            calque_coureur = folium.FeatureGroup(name=nom_coureur)
            folium.PolyLine(
                points_trace,
                color=couleur,
                weight=3,
                opacity=0.85,
                tooltip=nom_coureur,
            ).add_to(calque_coureur)
            calque_coureur.add_to(m)

    if features_animation:
        TimestampedGeoJson(
            {"type": "FeatureCollection", "features": features_animation},
            period="PT10S",
            duration="PT10S",
            add_last_point=True,
            auto_play=False,
            loop=False,
            max_speed=10,
            loop_button=True,
            date_options="HH:mm:ss",
            time_slider_drag_update=True,
        ).add_to(m)

folium.LayerControl().add_to(m)

st_folium(m, width=1200, height=700, returned_objects=[])