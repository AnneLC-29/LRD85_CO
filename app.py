import streamlit as st
import folium
from folium.plugins import TimestampedGeoJson
from streamlit_folium import st_folium
import gpxpy

st.set_page_config(page_title="Suivi GPS - Fromentine", layout="wide")
st.title("Suivi de traces GPS - La Barre-de-Monts")

# --- 1. BARRE LATÉRALE : CALAGE ET IMPORT ---
st.sidebar.header("1. Calage de la carte")
st.sidebar.caption("Ajustez ces valeurs jusqu'à ce que la côte et la RD38 s'alignent avec le fond de carte.")

opacite = st.sidebar.slider("Opacité de la carte", 0.0, 1.0, 0.8, 0.05)

# Coordonnées approximatives de Fromentine / Le Pey de la Blet
lat_sud = st.sidebar.number_input("Latitude Sud (bas)", value=46.8800, format="%.5f", step=0.0005)
lat_nord = st.sidebar.number_input("Latitude Nord (haut)", value=46.9020, format="%.5f", step=0.0005)
lon_ouest = st.sidebar.number_input("Longitude Ouest (gauche)", value=-2.1550, format="%.5f", step=0.0005)
lon_est = st.sidebar.number_input("Longitude Est (droite)", value=-2.1200, format="%.5f", step=0.0005)

st.sidebar.divider()
st.sidebar.header("2. Traces GPX")
fichiers_gpx = st.sidebar.file_uploader("Importer un ou plusieurs fichiers .gpx", type=["gpx"], accept_multiple_files=True)
pas_echantillonnage = st.sidebar.slider("Fluidité du replay (1 point tous les N points)", 1, 20, 5)

# --- 2. CRÉATION DE LA CARTE ---
centre_lat = (lat_sud + lat_nord) / 2
centre_lon = (lon_ouest + lon_est) / 2

m = folium.Map(location=[centre_lat, centre_lon], zoom_start=15, tiles="OpenStreetMap")

# Superposition de votre image de carte
folium.raster_layers.ImageOverlay(
    name="Carte Orientation",
    image="Carte.jpeg",
    bounds=[[lat_sud, lon_ouest], [lat_nord, lon_est]],
    opacity=opacite,
    interactive=False,
    zindex=1,
).add_to(m)

# --- 3. LECTURE DES GPX ET ANIMATION ---
couleurs = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4"]
features_animation = []

if fichiers_gpx:
    for idx, fichier in enumerate(fichiers_gpx):
        couleur = couleurs[idx % len(couleurs)]
        gpx = gpxpy.parse(fichier)
        points_trace = []

        for track in gpx.tracks:
            for segment in track.segments:
                # Tracé complet de la course
                for pt in segment.points:
                    points_trace.append((pt.latitude, pt.longitude))

                # Points pour l'animation (échantillonnés pour éviter de ralentir le navigateur)
                for pt in segment.points[::pas_echantillonnage]:
                    if pt.time:
                        features_animation.append({
                            "type": "Feature",
                            "geometry": {
                                "type": "Point",
                                "coordinates": [pt.longitude, pt.latitude],
                            },
                            "properties": {
                                "time": pt.time.isoformat(),
                                "icon": "circle",
                                "iconstyle": {
                                    "fillColor": couleur,
                                    "fillOpacity": 1,
                                    "stroke": "true",
                                    "radius": 7,
                                    "color": "white",
                                    "weight": 2,
                                },
                                "popup": fichier.name,
                            },
                        })

        if points_trace:
            folium.PolyLine(
                points_trace,
                color=couleur,
                weight=3,
                opacity=0.8,
                tooltip=fichier.name,
            ).add_to(m)

    # Ajout du lecteur temporel (Play / Pause / Curseur)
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

# Affichage dans Streamlit
st_folium(m, width=1200, height=700, returned_objects=[])