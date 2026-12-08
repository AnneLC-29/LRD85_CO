import streamlit as st
import folium
from folium.plugins import TimestampedGeoJson
from streamlit_folium import st_folium
import gpxpy
from datetime import datetime
from PIL import Image
import numpy as np
import pandas as pd
import math
import glob
import os
import re

st.set_page_config(page_title="Challenge Vendée Orientation — 6 Manches", layout="wide")
st.title("Suivi GPS & Débriefing — Challenge Vendée Orientation")

MANCHES = [
    {"id": "m1", "num": 1, "label": "Manche 1 · 18 Oct. (RAID LANDES)", "lieu": "La Caffinière / Montaigu — CVO #1 by RAID LANDES"},
    {"id": "m2", "num": 2, "label": "Manche 2 · 06 Déc. (CAP À L'OUEST)", "lieu": "La Barre-de-Monts / Fromentine — CVO #2 by CAP A L'OUEST"},
    {"id": "m3", "num": 3, "label": "Manche 3 · 17 Janv. (RVP)", "lieu": "CVO #3 by RVP"},
    {"id": "m4", "num": 4, "label": "Manche 4 · 31 Janv. (RAID'YON)", "lieu": "CVO #4 by RAID'YON"},
    {"id": "m5", "num": "m5", "label": "Manche 5 · 14 Févr. (RAIDS DINGUES 85)", "lieu": "CVO #5 by LES RAIDS DINGUES 85"},
    {"id": "m6", "num": 6, "label": "Manche 6 · 07 Mars (CHANTONNAY RAID)", "lieu": "CVO #6 by CHANTONNAY RAID"},
]

COULEURS_7 = [
    "#e11d48",  # 1. Rouge
    "#2563eb",  # 2. Bleu roi
    "#059669",  # 3. Vert émeraude
    "#ea580c",  # 4. Orange
    "#7c3aed",  # 5. Violet
    "#eab308",  # 6. Jaune
    "#db2777",  # 7. Rose / Magenta
]

BINOMES_M1_DEFAUT = [
    {
        "nom": "Simon & Tony",
        "couleur": COULEURS_7[1],
        "score": "815 pts",
        "temps": "01:54:28",
        "classement": "46ème · BLUTEAU SIMON · WARD TONY",
        "detail": "31 balises + liaison + 38 / 35 (azimuth)",
        "balises_ok": 32,
        "ordre_balises": (
            "20 → 13 → 30 → 25 → 33 → 32 → 1 → 2 → 3 → 4 → 5 → 27 → 8 → 15 → "
            "14 → 23 → 31 → 21 → 38 → 19 → 18 → 22 → 26 → 12 → 11 → 34 → 6 → "
            "9 → 32 → 28 → 35 → 10"
        ),
    },
    {
        "nom": "Christophe & Grégory",
        "couleur": COULEURS_7[4],
        "score": "810 pts",
        "temps": "01:53:54",
        "classement": "48ème · BONNIN GREGORY · AUBRY CHRISTOPHE",
        "detail": "32 balises sans liaison + 37 / 35",
        "balises_ok": 32,
        "ordre_balises": (
            "20 → 13 → 30 → 25 → 33 → 8 → 27 → 5 → 23 → 14 → 31 → 21 → 4 → "
            "19 → 18 → 16 → 26 → 22 → 12 → 15 → 11 → 3 → 34 → 29 → 37 → 2 → "
            "24 → 6 → 32 → 28 → 35 → 10"
        ),
    },
    {
        "nom": "Julie & Jean-François",
        "couleur": COULEURS_7[2],
        "score": "700 pts",
        "temps": "01:45:43",
        "classement": "107ème — Mixt : 23 · BAUDRY JULIE · COUE JEAN FRANCOIS",
        "detail": "28 balises sans liaison",
        "balises_ok": 28,
        "ordre_balises": (
            "20 → 13 → 25 → 30 → 33 → 8 → 27 → 5 → 23 → 31 → 21 → 4 → 19 → "
            "18 → 22 → 26 → 12 → 15 → 11 → 3 → 34 → 6 → 24 → 9 → 1 → 32 → "
            "28 → 10"
        ),
    },
    {
        "nom": "Mathieu & Stéphane",
        "couleur": COULEURS_7[3],
        "score": "685 pts",
        "temps": "02:00:13",
        "classement": "111ème · RENAUD STEPHANE · BOBIN MATHIEU",
        "detail": "28 balises (dt 1 leurre ?) + liaison + 37",
        "balises_ok": 28,
        "ordre_balises": (
            "20 → 13 → 30 → 25 → 33 → 32 → 9 → 1 → 2 → 3 → 4 → 5 → 27 → 8 → "
            "15 → 14 → 23 → 31 → 22 → 45 → 26 → 16 → 12 → 7 → 29 → 37 → 24 → 6"
        ),
    },
    {
        "nom": "Gaëtan & Ludovic",
        "couleur": COULEURS_7[5],
        "score": "660 pts",
        "temps": "01:59:55",
        "classement": "120ème · BAUDRY GAETAN · JANVIER LUDOVIC",
        "detail": "25 balises + liaison + 37",
        "balises_ok": 26,
        "ordre_balises": (
            "10 → 28 → 32 → 1 → 2 → 3 → 4 → 5 → 8 → 27 → 15 → 14 → 23 → 31 → "
            "21 → 19 → 18 → 16 → 22 → 26 → 12 → 7 → 29 → 37 → 6"
        ),
    },
    {
        "nom": "Anne & Nadine",
        "couleur": COULEURS_7[6],
        "score": "580 pts",
        "temps": "01:51:34",
        "classement": "149ème — Fém : 13 · CHEVOLEAU ANNE · BRUNOT NADINE",
        "detail": "23 balises + 36",
        "balises_ok": 23,
        "ordre_balises": (
            "10 → 28 → 32 → 1 → 9 → 6 → 24 → 34 → 3 → 11 → 15 → 14 → 23 → "
            "31 → 5 → 27 → 8 → 33 → 25 → 30 → 36 → 13 → 20"
        ),
    },
]

BINOMES_M2_DEFAUT = [
    {
        "nom": "Axelle & Mathieu",
        "couleur": COULEURS_7[0],
        "score": "980 pts",
        "temps": "2:23:07",
        "classement": "29ème / 211 — 3ème mixte / 49",
        "detail": "40 balises + 2×30 pts + 2×40 pts + 2 liaisons",
        "balises_ok": 44,
        "ordre_balises": (
            "6 → 9 → 12 → 14 → 20 → 18 → 16 → 24 → 22 → 44 → 26 → 28 → 30 → "
            "1 → 2 → 4 → 34 → 3 → 32 → 36 → 41 → 40 → 38 → 39 → 37 → 35 → "
            "33 → 31 → 27 → 29 → 25 → 23 → 21 → 5 → 42 → 13 → 43 → 10 → 7 → "
            "15 → 17 → 19 → 11 → 8"
        ),
    },
    {
        "nom": "Simon & Tony",
        "couleur": COULEURS_7[1],
        "score": "880 pts",
        "temps": "2:32:58",
        "classement": "74ème / 211",
        "detail": "38 balises + 2×30 pts + 2×40 pts + 2 liaisons (−60 pts / 3' entamées)",
        "balises_ok": 42,
        "ordre_balises": (
            "6 → 9 → 12 → 14 → 20 → 18 → 16 → 22 → 24 → 44 → 26 → 28 → 30 → "
            "1 → 2 → 4 → 34 → 3 → 32 → 36 → 41 → 40 → 38 → 39 → 37 → 35 → "
            "33 → 31 → 27 → 29 → 25 → 23 → 21 → 5 → 42 → 13 → 43 → 10 → 7 → "
            "15 → 11 → 8"
        ),
    },
    {
        "nom": "François & Jean-François",
        "couleur": COULEURS_7[2],
        "score": "790 pts",
        "temps": "2:28:53",
        "classement": "100ème / 211",
        "detail": "37/40 balises + 1×30 pts + 0×40 pts + 1 liaison",
        "balises_ok": 39,
        "ordre_balises": (
            "9 → 6 → 12 → 14 → 16 → 18 → 20 → 44 → 22 → 24 → 26 → 28 → 30 → "
            "4 → 1 → 2 → 34 → 32 → 36 → 41 → 40 → 38 → 39 → 27 → 31 → 29 → "
            "25 → 23 → 21 → 5 → 13 → 15 → 17 → 19 → 11 → 8 → 10 → 7"
        ),
    },
    {
        "nom": "Raphaël & Rémy",
        "couleur": COULEURS_7[3],
        "score": "740 pts",
        "temps": "2:23:10",
        "classement": "109ème / 211",
        "detail": "30 balises + 2×30 pts + 2×40 pts + 2 liaisons",
        "balises_ok": 34,
        "ordre_balises": (
            "12 → 14 → 20 → 18 → 16 → 24 → 22 → 44 → 26 → 28 → 30 → 1 → 2 → "
            "4 → 34 → 32 → 3 → 36 → 41 → 40 → 38 → 39 → 37 → 35 → 31 → 27 → "
            "25 → 29 → 23 → 19 → 17 → 15 → 11 → 8"
        ),
    },
    {
        "nom": "Delphine & Christophe",
        "couleur": COULEURS_7[4],
        "score": "720 pts",
        "temps": "2:28:44",
        "classement": "122ème / 211 — 20ème mixte / 49",
        "detail": "28/40 balises + 2×30 pts + 2×40 pts + 1 liaison",
        "balises_ok": 31,
        "ordre_balises": (
            "8 → 11 → 19 → 17 → 15 → 13 → 5 → 43 → 21 → 42 → 25 → 23 → 27 → "
            "31 → 29 → 33 → 35 → 37 → 39 → 28 → 30 → 1 → 2 → 4 → 34 → 3 → "
            "32 → 44 → 22 → 24 → 16 → 12"
        ),
    },
    {
        "nom": "Anne & Céline",
        "couleur": COULEURS_7[5],
        "score": "640 pts",
        "temps": "2:29:11",
        "classement": "156ème / 211 — 15ème féminine / 35",
        "detail": "27/40 balises + 2×30 pts + 1×40 pts + 1 liaison",
        "balises_ok": 31,
        "ordre_balises": (
            "6 → 9 → 12 → 14 → 16 → 24 → 22 → 44 → 26 → 28 → 30 → 1 → 2 → "
            "4 → 34 → 3 → 32 → 36 → 41 → 40 → 41 → 39 → 31 → 27 → 29 → 25 → "
            "21 → 5 → 13 → 43"
        ),
    },
    {
        "nom": "Anne & Nadine",
        "couleur": COULEURS_7[6],
        "score": "520 pts",
        "temps": "2:28:40",
        "classement": "186ème / 211 — 26ème féminine / 35",
        "detail": "24/40 balises + 0×30 pts + 1×40 pts + 0 liaison",
        "balises_ok": 25,
        "ordre_balises": (
            "11 → 19 → 17 → 15 → 13 → 21 → 5 → 42 → 25 → 23 → 27 → 31 → 29 → "
            "33 → 35 → 37 → 39 → 18 → 20 → 44 → 26 → 22 → 24 → 16 → 12"
        ),
    },
]

def extraire_num_cvo(nom_fichier):
    m = re.match(r"^cvo[_\-\s]*([1-6])(?:[_\-\s]|$)", str(nom_fichier).strip().lower())
    return int(m.group(1)) if m else None

def nettoyer_nom_trace(nom_fichier):
    base = os.path.basename(str(nom_fichier))
    sans_ext = re.sub(r"\.gpx$", "", base, flags=re.IGNORECASE)
    nettoye = re.sub(r"^cvo[_\-\s]*[1-6][_\-\s]*", "", sans_ext, flags=re.IGNORECASE).strip(" _-")
    return nettoye if nettoye else sans_ext

def normaliser_nom(texte):
    replacements = {
        "é": "e", "è": "e", "ê": "e", "ë": "e",
        "à": "a", "â": "a", "ä": "a",
        "î": "i", "ï": "i",
        "ô": "o", "ö": "o",
        "ù": "u", "û": "u", "ü": "u",
        "ç": "c",
    }
    t = str(texte).lower()
    t = re.sub(r"^cvo[_\-\s]*[1-6][_\-\s]*", "", t)
    for k, v in replacements.items():
        t = t.replace(k, v)
    return re.sub(r"[^a-z0-9]", "", t)

def eclater_balises(val):
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return []
    texte = str(val).strip()
    if not texte:
        return []
    return [m.strip() for m in re.split(r"\s*(?:→|->|[,;/|])\s*|\s+", texte) if m.strip()]

def formater_ordre_balises(val):
    morceaux = eclater_balises(val)
    return " → ".join(morceaux)

def couleur_contraste_texte(hex_color):
    if not hex_color or not str(hex_color).startswith("#") or len(str(hex_color)) != 7:
        return "#111827"
    h = str(hex_color).lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    return "#111827" if luminance > 140 else "#ffffff"

def couleur_texte_encart(hex_color):
    if str(hex_color).lower() == "#eab308":
        return "#a16207"
    return hex_color

def construire_tableau_balises(liste_binomes, couleurs_par_binome=None):
    couleurs_par_binome = couleurs_par_binome or {}
    sequences = {b["nom"]: eclater_balises(b.get("ordre_balises", "")) for b in liste_binomes}
    max_len = max((len(seq) for seq in sequences.values()), default=0)
    if max_len == 0:
        return None

    lignes = []
    for b in liste_binomes:
        seq = sequences[b["nom"]]
        ligne = {"Binôme": b["nom"], "Nb": len(seq)}
        for i in range(max_len):
            ligne[f"#{i + 1}"] = seq[i] if i < len(seq) else ""
        lignes.append(ligne)

    df = pd.DataFrame(lignes)

    def styler_binome(row):
        nom_b = row["Binôme"]
        coul = couleurs_par_binome.get(nom_b)
        styles = [""] * len(row)
        if coul:
            txt_coul = couleur_contraste_texte(coul)
            styles[0] = (
                f"background-color: {coul}; color: {txt_coul}; "
                f"font-weight: 700; border-left: 4px solid {coul};"
            )
        return styles

    return df.style.apply(styler_binome, axis=1).hide(axis="index")

def charger_donnees_binomes(manche_id, fichier_upload=None):
    if manche_id == "m1":
        base = [dict(b) for b in BINOMES