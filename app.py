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
import re

st.set_page_config(page_title="Suivi GPS - Fromentine", layout="wide")
st.title("Suivi de traces GPS - La Barre-de-Monts")

# --- DONNÉES DES 7 BINÔMES ---
BINOMES_INFO = [
    {
        "nom": "Axelle & Mathieu",
        "score": "980 pts",
        "temps": "2:23:07",
        "classement": "29ème / 211 — 3ème mixte / 49",
        "detail": "40 balises + 2×30 pts + 2×40 pts + 2 liaisons",
        "balises_ok": 44,
    },
    {
        "nom": "Simon & Tony",
        "score": "880 pts",
        "temps": "2:32:58",
        "classement": "74ème / 211",
        "detail": "38 balises + 2×30 pts + 2×40 pts + 2 liaisons (−60 pts / 3' entamées)",
        "balises_ok": 42,
    },
    {
        "nom": "François_Jean-François",
        "score": "790 pts",
        "temps": "2:28:53",
        "classement": "100ème / 211",
        "detail": "37/40 balises + 1×30 pts + 0×40 pts + 1 liaison",
        "balises_ok": 39,
    },
    {
        "nom": "Raphaël & Rémy",
        "score": "740 pts",
        "temps": "2:23:10",
        "classement": "109ème / 211",
        "detail": "30 balises + 2×30 pts + 2×40 pts + 2 liaisons",
        "balises_ok": 34,
    },
    {
        "nom": "Delphine & Christophe",
        "score": "720 pts",
        "temps": "2:28:44",
        "classement": "122ème / 211 — 20ème mixte / 49",
        "detail": "28/40 balises + 2×30 pts + 2×40 pts + 1 liaison",
        "balises_ok": 31,
    },
    {
        "nom": "Anne & Céline",
        "score": "640 pts",
        "temps": "2:29:11",
        "classement": "156ème / 211 — 15ème féminine / 35",
        "detail": "27/40 balises + 2×30 pts + 1×40 pts + 1 liaison",
        "balises_ok": 31,
    },
    {
        "nom": "Anne & Nadine",
        "score": "520 pts",
        "temps": "2:28:40",
        "classement": "186ème / 211 — 26ème féminine / 35",
        "detail": "24/40 balises + 0×30 pts + 1×40 pts + 0 liaison",
        "balises_ok": 25,
    },
]

def normaliser_nom(texte):
    replacements = {
        "é": "e", "è": "e", "ê": "e", "ë": "e",
        "à": "a", "â": "a", "ä": "a",
        "î": "i", "ï": "i",
        "ô": "o", "ö": "o",
        "ù": "u", "û": "u", "ü": "u",
        "ç": "c",
    }
    t = texte.lower()
    for k, v in replacements.items():
        t = t.replace(k, v)
    return re.sub(r"[^a-z0-9]", "", t)

def trouver_info_binome(nom_trace):
    cle_trace = normaliser_nom(nom_trace)
    for b in BINOMES_INFO:
        cle_b = normaliser_nom(b["nom"])
        if cle_trace == cle_b or cle_b in cle_trace or cle_trace in cle_b:
            return b
    return None

def calculer_distance_km(gpx):
    total_metres = gpx.length_3d()
    if not total_metres or total_metres <= 0:
        total_metres = gpx.length_2d() or 0.0
    return total_metres / 1000.0

def calculer_duree_trace_s(gpx):
    t_min = None
    t_max = None
    for track in gpx.tracks:
        for segment in track.segments:
            for pt in segment.points:
                if pt.time is not None:
                    if t_min is None or pt.time < t_min:
                        t_min = pt.time
                    if t_max is None or pt.time > t_max:
                        t_max = pt.time
    if t_min and t_max and t_max > t_min:
        return (t_max - t_min).total_seconds()
    return 0.0

def formater_allure_min_km(km, secondes):
    if km <= 0 or secondes <= 0:
        return "—"
    sec_par_km = secondes / km
    minutes = int(sec_par_km // 60)
    rest_sec = int(round(sec_par_km % 60))
    if rest_sec == 60:
        minutes += 1
        rest_sec = 0
    return f"{minutes}'{rest_sec:02d}\"/km"

def formater_vitesse_kmh(km, secondes):
    if km <= 0 or secondes <= 0:
        return "—"
    vitesse = km / (secondes / 3600.0)
    return f"{vitesse:.1f} km/h"

def formater_duree(secondes):
    secondes = max(0, int(round(secondes)))
    h = secondes // 3600
    m = (secondes % 3600) // 60
    s = secondes % 60
    if h > 0:
        return f"{h}h{m:02d}m{s:02d}s"
    return f"{m}m{s:02d}s"

def formater_ecoule(secondes):
    secondes = max(0, int(round(secondes)))
    h = secondes // 3600
    m = (secondes % 3600) // 60
    return f"+{h:02d}h{m:02d}m"

def distance_metres(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def analyser_temps_statique(gpx, vitesse_max_kmh=1.5, duree_min_arret_s=90):
    t_debut_trace = None
    for track in gpx.tracks:
        for segment in track.segments:
            for pt in segment.points:
                if pt.time is not None:
                    if t_debut_trace is None or pt.time < t_debut_trace:
                        t_debut_trace = pt.time

    total_statique_s = 0.0
    pauses = []

    for track in gpx.tracks:
        for segment in track.segments:
            pts = [p for p in segment.points if p.time is not None]
            arret_debut = None
            arret_duree = 0.0
            arret_lat = None
            arret_lon = None

            for i in range(1, len(pts)):
                p_prev = pts[i - 1]
                p_curr = pts[i]
                dt = (p_curr.time - p_prev.time).total_seconds()
                if dt <= 0 or dt > 300:
                    if arret_duree >= duree_min_arret_s and arret_debut is not None and t_debut_trace is not None:
                        total_statique_s += arret_duree
                        ecoule_s = max(0.0, (arret_debut - t_debut_trace).total_seconds())
                        pauses.append({"duree_s": arret_duree, "ecoule_s": ecoule_s, "lat": arret_lat, "lon": arret_lon})
                    arret_debut = None
                    arret_duree = 0.0
                    arret_lat = None
                    arret_lon = None
                    continue

                dist_m = p_prev.distance_2d(p_curr) or 0.0
                vitesse_kmh = (dist_m / dt) * 3.6

                if vitesse_kmh <= vitesse_max_kmh:
                    if arret_debut is None:
                        arret_debut = p_prev.time
                        arret_lat = p_prev.latitude
                        arret_lon = p_prev.longitude
                    arret_duree += dt
                else:
                    if arret_duree >= duree_min_arret_s and arret_debut is not None and t_debut_trace is not None:
                        total_statique_s += arret_duree
                        ecoule_s = max(0.0, (arret_debut - t_debut_trace).total_seconds())
                        pauses.append({"duree_s": arret_duree, "ecoule_s": ecoule_s, "lat": arret_lat, "lon": arret_lon})
                    arret_debut = None
                    arret_duree = 0.0
                    arret_lat = None
                    arret_lon = None

            if arret_duree >= duree_min_arret_s and arret_debut is not None and t_debut_trace is not None:
                total_statique_s += arret_duree
                ecoule_s = max(0.0, (arret_debut - t_debut_trace).total_seconds())
                pauses.append({"duree_s": arret_duree, "ecoule_s": ecoule_s, "lat": arret_lat, "lon": arret_lon})

    pauses.sort(key=lambda x: x["duree_s"], reverse=True)
    return total_statique_s, pauses

def regrouper_zones_arret(stats_par_nom, rayon_m=35.0, duree_min_zone_s=90.0, max_zones=12):
    evenements = []
    for _, info in stats_par_nom.items():
        binome = trouver_info_binome(info["nom"])
        libelle = binome["nom"] if binome else info["nom"]
        for p in info["pauses"]:
            if p["lat"] is not None and p["lon"] is not None and p["duree_s"] > duree_min_zone_s:
                evenements.append({
                    "binome": libelle,
                    "duree_s": p["duree_s"],
                    "ecoule_s": p["ecoule_s"],
                    "lat": p["lat"],
                    "lon": p["lon"],
                })

    evenements.sort(key=lambda x: x["duree_s"], reverse=True)
    zones = []

    for ev in evenements:
        zone_proche = None
        for z in zones:
            if distance_metres(ev["lat"], ev["lon"], z["lat"], z["lon"]) <= rayon_m:
                zone_proche = z
                break

        if zone_proche is None:
            zones.append({
                "lat": ev["lat"],
                "lon": ev["lon"],
                "total_s": ev["duree_s"],
                "par_binome": {ev["binome"]: [ev]},
            })
        else:
            zone_proche["total_s"] += ev["duree_s"]
            zone_proche["par_binome"].setdefault(ev["binome"], []).append(ev)

    zones = [z for z in zones if z["total_s"] > duree_min_zone_s]
    zones.sort(key=lambda z: z["total_s"], reverse=True)
    return zones[:max_zones]

# --- 1. BARRE LATÉRALE : TRACES DU CLUB ET OPTIONS ---
st.sidebar.header("1. Traces GPX")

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

with st.sidebar.expander("Détection temps statique & zones", expanded=False):
    vitesse_seuil = st.slider("Vitesse max considérée immobile (km/h)", 0.5, 3.0, 1.5, 0.1)
    duree_min_pause = st.slider("Durée minimale d'un arrêt (secondes)", 15, 180, 90, 5)
    rayon_zone_m = st.slider("Rayon de regroupement sur carte (m)", 15, 80, 35, 5)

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
stats_gpx_par_nom = {}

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

        km_parcourus = calculer_distance_km(gpx)
        duree_totale_s = calculer_duree_trace_s(gpx)
        statique_s, pauses_liste = analyser_temps_statique(
            gpx,
            vitesse_max_kmh=vitesse_seuil,
            duree_min_arret_s=duree_min_pause,
        )
        temps_mouvement_s = max(1.0, duree_totale_s - statique_s) if duree_totale_s > 0 else 0.0

        stats_gpx_par_nom[normaliser_nom(nom_coureur)] = {
            "nom": nom_coureur,
            "km": km_parcourus,
            "duree_totale_s": duree_totale_s,
            "temps_mouvement_s": temps_mouvement_s,
            "statique_s": statique_s,
            "pauses": pauses_liste,
            "couleur": couleur,
        }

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

    zones_arret = regrouper_zones_arret(
        stats_gpx_par_nom,
        rayon_m=rayon_zone_m,
        duree_min_zone_s=float(duree_min_pause),
        max_zones=12,
    )
    if zones_arret:
        calque_arrets = folium.FeatureGroup(name="Zones d'arrêt > 1'30 (cliquer)")
        for rang, z in enumerate(zones_arret, start=1):
            lignes_html = []
            items_tries = sorted(
                z["par_binome"].items(),
                key=lambda kv: sum(e["duree_s"] for e in kv[1]),
                reverse=True,
            )
            for nom_b, evs in items_tries:
                somme_b = sum(e["duree_s"] for e in evs)
                moments = ", ".join(formater_ecoule(e["ecoule_s"]) for e in evs)
                lignes_html.append(
                    f"<li><b>{nom_b}</b> : {formater_duree(somme_b)} <small>({moments})</small></li>"
                )

            popup_html = (
                f"<div style='min-width:190px'>"
                f"<b>Zone d'arrêt #{rang}</b><br>"
                f"<small>Cumul zone : {formater_duree(z['total_s'])}</small>"
                f"<ul style='margin:6px 0 0 0;padding-left:16px'>{''.join(lignes_html)}</ul>"
                f"</div>"
            )

            folium.CircleMarker(
                location=[z["lat"], z["lon"]],
                radius=9,
                color="#111827",
                weight=2,
                fill=True,
                fill_color="#facc15",
                fill_opacity=0.9,
                tooltip=f"Arrêt #{rang} ({formater_duree(z['total_s'])}) — cliquer",
                popup=folium.Popup(popup_html, max_width=280),
            ).add_to(calque_arrets)

        calque_arrets.add_to(m)

folium.LayerControl().add_to(m)

# --- 4. AFFICHAGE PRINCIPAL : CARTE À GAUCHE, BINÔMES À DROITE ---
col_carte, col_droite = st.columns([2.2, 1.1])

with col_carte:
    st_folium(m, width=None, height=720, returned_objects=[])

with col_droite:
    st.subheader("Classement & Ratios (7 binômes)")
    st.caption("40 balises + 2 à 30 pts + 2 à 40 pts + 2 liaisons à 20 pts")

    gpx_par_binome = {}
    for cle_gpx, info_gpx in stats_gpx_par_nom.items():
        binome_match = trouver_info_binome(info_gpx["nom"])
        if binome_match:
            gpx_par_binome[binome_match["nom"]] = info_gpx

    for b in BINOMES_INFO:
        info_gpx = gpx_par_binome.get(b["nom"])
        if info_gpx and info_gpx["km"] > 0:
            km = info_gpx["km"]
            ratio_bal_km = f"{b['balises_ok'] / km:.2f} bal/km"
            dist_txt = f"{km:.1f} km"
            statique_txt = formater_duree(info_gpx["statique_s"])

            vit_mvt_txt = formater_vitesse_kmh(km, info_gpx["temps_mouvement_s"])
            all_mvt_txt = formater_allure_min_km(km, info_gpx["temps_mouvement_s"])
            vit_glob_txt = formater_vitesse_kmh(km, info_gpx["duree_totale_s"])
            all_glob_txt = formater_allure_min_km(km, info_gpx["duree_totale_s"])

            top_pauses = info_gpx["pauses"][:3]
            pauses_txt = ", ".join(
                f"{formater_duree(p['duree_s'])} @ {formater_ecoule(p['ecoule_s'])}"
                for p in top_pauses
            )
        else:
            ratio_bal_km = "—"
            dist_txt = "GPX à charger"
            statique_txt = "—"
            vit_mvt_txt = "—"
            all_mvt_txt = "—"
            vit_glob_txt = "—"
            all_glob_txt = "—"
            pauses_txt = ""

        with st.container(border=True):
            c1, c2 = st.columns([1.55, 1.05])
            with c1:
                st.markdown(f"**{b['nom']}**")
                st.caption(b["classement"])
            with c2:
                st.markdown(f"**{b['score']}** · `{b['temps']}`")
                st.caption(f"{dist_txt} · **{ratio_bal_km}**")
            st.caption(b["detail"])
            if info_gpx:
                st.caption(
                    f"Mouvement : **{vit_mvt_txt}** (**{all_mvt_txt}**) · "
                    f"Global : {vit_glob_txt} ({all_glob_txt})"
                )
                st.caption(
                    f"Temps statique (>1'30) : **{statique_txt}**"
                    + (f" · Arrêts : {pauses_txt}" if pauses_txt else "")
                )

    noms_connus = {normaliser_nom(b["nom"]) for b in BINOMES_INFO}
    autres_traces = [
        v for k, v in stats_gpx_par_nom.items()
        if not any(nk in k or k in nk for nk in noms_connus)
    ]
    if autres_traces:
        st.divider()
        st.caption("Autres traces chargées")
        for at in autres_traces:
            vit_m = formater_vitesse_kmh(at["km"], at["temps_mouvement_s"])
            all_m = formater_allure_min_km(at["km"], at["temps_mouvement_s"])
            st.write(f"• **{at['nom']}** : {at['km']:.1f} km · {vit_m} ({all_m}) · statique {formater_duree(at['statique_s'])}")