import streamlit as st
import folium
from folium.plugins import TimestampedGeoJson
from streamlit_folium import st_folium
import gpxpy
from datetime import datetime

st.set_page_config(page_title="Suivi GPS - Fromentine", layout="wide")
st.title("Suivi de traces GPS - La Barre-de-Monts")

# --- 1. BARRE LATÉRALE : IMPORT ET OPTIONS ---
st.sidebar.header("1. Traces GPX")
fichiers_gpx = st.sidebar.file_uploader(
    "Importer un ou plusieurs fichiers .gpx",
    type=["gpx"],
    accept_multiple_files=True,
)

depart_en_masse = st.sidebar.checkbox(
    "Simuler un départ en masse (00:00:00)",
    value=True,
    help="Recale toutes les traces à 00:00:00 pour voir tous les coureurs partir ensemble.",
)

pas_echantillonnage = st.sidebar.slider(
    "Fluidité du replay (1 point tous les N points)", 1, 20, 5
)

opacite = st.sidebar.slider("Opacité de la carte", 0.0, 1.0, 1.0, 0.05)

# Menu dépliable pour garder les réglages de calage sous la main sans encombrer l'écran
with st.sidebar.expander("Réglages de calage de la carte"):
    lat_sud = st.number_input("Latitude Sud (bas)", value=46.87400, format="%.5f", step=0.0005)
    lat_nord = st.number_input("Latitude Nord (haut)", value=46.89500, format="%.5f", step=0.0005)
    lon_ouest = st.number_input("Longitude Ouest (gauche)", value=-2.15800, format="%.5f", step=0.0005)
    lon_est = st.number_input("Longitude Est (droite)", value=-2.11900, format="%.5f", step=0.0005)

# --- 2. CRÉATION DE LA CARTE ---
centre_lat = (lat_sud + lat_nord) / 2
centre_lon = (lon_ouest + lon_est) / 2

m = folium.Map(location=[centre_lat, centre_lon], zoom_start=15, tiles="OpenStreetMap")

folium.raster_layers.ImageOverlay(
    name="Carte Orientation",
    image="Carte.jpeg",
    bounds=[[lat_sud, lon_ouest], [lat_nord, lon_est]],
    opacity=opacite,
    interactive=False,
    zindex=1,
).add_to(m)

# --- 3. LECTURE DES GPX ET ANIMATION ---
couleurs_defaut = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#42d4f4", "#f032e6"]
features_animation = []
date_ref = datetime(2000, 1, 1, 0, 0, 0)  # Référence fictive pour le mode 00:00:00

if fichiers_gpx:
    st.sidebar.divider()
    st.sidebar.subheader("Couleurs des coureurs")

    for idx, fichier in enumerate(fichiers_gpx):
        nom_coureur = fichier.name.replace(".gpx", "")
        couleur_init = couleurs_defaut[idx % len(couleurs_defaut)]
        couleur = st.sidebar.color_picker(nom_coureur, couleur_init, key=f"color_{idx}")

        gpx = gpxpy.parse(fichier)
        points_trace = []
        t0 = None  # Heure de départ de ce coureur

        for track in gpx.tracks:
            for segment in track.segments:
                for pt in segment.points:
                    points_trace.append((pt.latitude, pt.longitude))
                    if t0 is None and pt.time:
                        t0 = pt.time

                for pt in segment.points[::pas_echantillonnage]:
                    if pt.time:
                        if depart_en_masse and t0 is not None:
                            # On calcule le temps écoulé depuis le départ du coureur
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