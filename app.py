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

# --- STYLES COULEURS PAR ONGLET (MANCHES 1 À 6) ---
st.markdown(
    """
    <style>
    div[data-testid="stTabList"] {
        gap: 8px;
        flex-wrap: wrap;
    }
    button[data-testid="stTab"],
    button[data-testid="stTab"] > div {
        border-radius: 10px 10px 0 0 !important;
        font-weight: 600 !important;
        transition: transform 0.12s ease, box-shadow 0.12s ease !important;
    }
    button[data-testid="stTab"] {
        padding: 6px 14px !important;
        border: 1px solid rgba(17, 24, 39, 0.14) !important;
    }
    button[data-testid="stTab"]:nth-of-type(1),
    button[data-testid="stTab"]:nth-of-type(1) > div {
        background-color: #ffe4e6 !important;
        color: #9f1239 !important;
    }
    button[data-testid="stTab"]:nth-of-type(1) {
        border-bottom: 3px solid #e11d48 !important;
    }
    button[data-testid="stTab"]:nth-of-type(2),
    button[data-testid="stTab"]:nth-of-type(2) > div {
        background-color: #dbeafe !important;
        color: #1e40af !important;
    }
    button[data-testid="stTab"]:nth-of-type(2) {
        border-bottom: 3px solid #2563eb !important;
    }
    button[data-testid="stTab"]:nth-of-type(3),
    button[data-testid="stTab"]:nth-of-type(3) > div {
        background-color: #d1fae5 !important;
        color: #065f46 !important;
    }
    button[data-testid="stTab"]:nth-of-type(3) {
        border-bottom: 3px solid #059669 !important;
    }
    button[data-testid="stTab"]:nth-of-type(4),
    button[data-testid="stTab"]:nth-of-type(4) > div {
        background-color: #ffedd5 !important;
        color: #9a3412 !important;
    }
    button[data-testid="stTab"]:nth-of-type(4) {
        border-bottom: 3px solid #ea580c !important;
    }
    button[data-testid="stTab"]:nth-of-type(5),
    button[data-testid="stTab"]:nth-of-type(5) > div {
        background-color: #ede9fe !important;
        color: #5b21b6 !important;
    }
    button[data-testid="stTab"]:nth-of-type(5) {
        border-bottom: 3px solid #7c3aed !important;
    }
    button[data-testid="stTab"]:nth-of-type(6),
    button[data-testid="stTab"]:nth-of-type(6) > div {
        background-color: #fef9c3 !important;
        color: #854d0e !important;
    }
    button[data-testid="stTab"]:nth-of-type(6) {
        border-bottom: 3px solid #ca8a04 !important;
    }
    button[data-testid="stTab"][aria-selected="true"] {
        box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.10) !important;
        transform: translateY(-2px) !important;
        outline: 2px solid rgba(17, 24, 39, 0.30) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

MANCHES = [
    {"id": "m1", "num": 1, "label": "Manche 1 · 18 Oct. (RAID LANDES)", "lieu": "La Caffinière / La Chausselière — CVO #1 by RAID LANDES"},
    {"id": "m2", "num": 2, "label": "Manche 2 · 06 Déc. (CAP À L'OUEST)", "lieu": "La Barre-de-Monts / Fromentine — CVO #2 by CAP A L'OUEST"},
    {"id": "m3", "num": 3, "label": "Manche 3 · 17 Janv. (RVP)", "lieu": "CVO #3 by RVP"},
    {"id": "m4", "num": 4, "label": "Manche 4 · 31 Janv. (RAID'YON)", "lieu": "CVO #4 by RAID'YON"},
    {"id": "m5", "num": 5, "label": "Manche 5 · 14 Févr. (RAIDS DINGUES 85)", "lieu": "CVO #5 by LES RAIDS DINGUES 85"},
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
        base = [dict(b) for b in BINOMES_M1_DEFAUT]
    elif manche_id == "m2":
        base = [dict(b) for b in BINOMES_M2_DEFAUT]
    else:
        base = []

    source_df = None
    if fichier_upload is not None:
        nom_f = fichier_upload.name.lower()
        if nom_f.endswith(".xlsx") or nom_f.endswith(".xls"):
            source_df = pd.read_excel(fichier_upload)
        else:
            source_df = pd.read_csv(fichier_upload, sep=None, engine="python")
    else:
        candidats = [
            f"balises_{manche_id}.csv",
            f"resultats_{manche_id}.csv",
            f"balises_{manche_id}.xlsx",
        ]
        if manche_id == "m2":
            candidats += ["balises_binomes.csv", "resultats_binomes.csv", "balises_binomes.xlsx"]
        for cand in candidats:
            if os.path.exists(cand):
                if cand.endswith(".xlsx"):
                    source_df = pd.read_excel(cand)
                else:
                    source_df = pd.read_csv(cand, sep=None, engine="python")
                break

    if source_df is None or source_df.empty:
        return base

    cols_map = {normaliser_nom(c): c for c in source_df.columns}
    col_nom = next((cols_map[k] for k in cols_map if k in ["binome", "equipe", "nom", "team"]), None)
    col_ordre = next((cols_map[k] for k in cols_map if "ordre" in k or "parcours" in k or "enchainement" in k or k == "balises"), None)
    col_score = next((cols_map[k] for k in cols_map if "score" in k or "pts" in k or "point" in k), None)
    col_temps = next((cols_map[k] for k in cols_map if "temps" in k or "time" in k or "duree" in k), None)
    col_class = next((cols_map[k] for k in cols_map if "class" in k or "rang" in k), None)
    col_detail = next((cols_map[k] for k in cols_map if "detail" in k or "info" in k), None)
    col_bal_ok = next((cols_map[k] for k in cols_map if "balisesok" in k or "nb" in k or "totalbal" in k), None)

    par_cle = {normaliser_nom(b["nom"]): b for b in base}
    if not col_nom:
        return base

    for _, row in source_df.iterrows():
        nom_val = str(row.get(col_nom, "")).strip()
        if not nom_val:
            continue
        cle = normaliser_nom(nom_val)
        cible = par_cle.get(cle)
        if not cible:
            for k_b, b_obj in par_cle.items():
                if k_b in cle or cle in k_b:
                    cible = b_obj
                    break
        if not cible:
            cible = {
                "nom": nom_val,
                "couleur": COULEURS_7[len(base) % len(COULEURS_7)],
                "score": "—",
                "temps": "—",
                "classement": "",
                "detail": "",
                "balises_ok": 0,
                "ordre_balises": "",
            }
            base.append(cible)
            par_cle[cle] = cible

        if col_score and pd.notna(row.get(col_score)):
            cible["score"] = str(row[col_score]).strip()
        if col_temps and pd.notna(row.get(col_temps)):
            cible["temps"] = str(row[col_temps]).strip()
        if col_class and pd.notna(row.get(col_class)):
            cible["classement"] = str(row[col_class]).strip()
        if col_detail and pd.notna(row.get(col_detail)):
            cible["detail"] = str(row[col_detail]).strip()
        if col_bal_ok and pd.notna(row.get(col_bal_ok)):
            try:
                cible["balises_ok"] = int(float(row[col_bal_ok]))
            except ValueError:
                pass
        if col_ordre:
            ordre_lu = formater_ordre_balises(row.get(col_ordre))
            if ordre_lu:
                cible["ordre_balises"] = ordre_lu

    return base

def trouver_info_binome(nom_trace, liste_binomes):
    cle_trace = normaliser_nom(nom_trace)
    for b in liste_binomes:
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

def regrouper_zones_arret(stats_par_nom, liste_binomes, rayon_m=35.0, duree_min_zone_s=90.0, max_zones=12):
    evenements = []
    for _, info in stats_par_nom.items():
        binome = trouver_info_binome(info["nom"], liste_binomes)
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

@st.cache_data
def charger_carte_tournee(chemin_image, degres):
    img = Image.open(chemin_image).convert("RGBA")
    img_rot = img.rotate(degres, expand=True, resample=Image.BICUBIC)
    return np.array(img_rot)

def trouver_fichier_carte(manche_id):
    if manche_id == "m1":
        candidats = [
            "Carte_CVO_1.jpeg",
            "Carte_CVO_1.jpg",
            "Carte_m1.jpeg",
            "Carte_m1.jpg",
            "Carte_m1.png",
            "m1/Carte_CVO_1.jpeg",
            "m1/Carte_m1.jpeg",
            "m1/Carte.jpeg",
        ]
    elif manche_id == "m2":
        candidats = [
            "Carte_CVO_2.jpeg",
            "Carte_CVO_2.jpg",
            "Carte.jpeg",
            "Carte.jpg",
            "Carte.png",
            "Carte_m2.jpeg",
            "Carte_m2.jpg",
        ]
    else:
        candidats = [
            f"Carte_CVO_{manche_id[-1]}.jpeg",
            f"Carte_{manche_id}.jpeg",
            f"Carte_{manche_id}.jpg",
            f"Carte_{manche_id}.png",
        ]

    for c in candidats:
        if os.path.exists(c):
            return c
    return None

def lister_gpx_pour_manche(manche_num, manche_id):
    tous_gpx = sorted(
        set(
            glob.glob("*.gpx")
            + glob.glob("traces/*.gpx")
            + glob.glob(f"{manche_id}/*.gpx")
            + glob.glob(f"traces/{manche_id}/*.gpx")
        )
    )
    selection = []
    for chemin in tous_gpx:
        nom_base = os.path.basename(chemin)
        num_cvo = extraire_num_cvo(nom_base)
        dans_dossier = os.path.dirname(chemin).endswith(manche_id)
        if num_cvo == manche_num or (num_cvo is None and dans_dossier):
            selection.append(chemin)
    return selection

def rendu_onglet_manche(manche):
    m_id = manche["id"]
    m_num = manche["num"]
    st.caption(manche["lieu"])

    fichiers_locaux = lister_gpx_pour_manche(m_num, m_id)

    with st.sidebar.expander(f"Données & GPX — {manche['label']}", expanded=(m_id in ["m1", "m2"])):
        fichier_donnees_upload = st.file_uploader(
            "Fichier balises / résultats (CSV ou XLSX)",
            type=["csv", "xlsx", "xls"],
            key=f"data_{m_id}",
        )
        fichiers_upload = st.file_uploader(
            f"Importer des traces .gpx (CVO_{m_num}_...)",
            type=["gpx"],
            accept_multiple_files=True,
            key=f"gpx_{m_id}",
        )

    binomes_info = charger_donnees_binomes(m_id, fichier_donnees_upload)

    traces_a_charger = []
    if fichiers_locaux:
        for chemin in fichiers_locaux:
            nom_affiche = nettoyer_nom_trace(chemin)
            if st.sidebar.checkbox(f"[CVO_{m_num}] {nom_affiche}", value=(m_id in ["m1", "m2"]), key=f"chk_{m_id}_{chemin}"):
                traces_a_charger.append(("local", nom_affiche, chemin))

    if fichiers_upload:
        for f in fichiers_upload:
            nom_affiche = nettoyer_nom_trace(f.name)
            traces_a_charger.append(("upload", nom_affiche, f))

    c_opt1, c_opt2, c_opt3, c_opt4 = st.columns([1.2, 1.3, 1.3, 1.2])
    with c_opt1:
        depart_en_masse = st.checkbox("Départ en masse (00:00:00)", value=True, key=f"mass_{m_id}")
    with c_opt2:
        pas_echantillonnage = st.slider("Fluidité replay (1 pt / N)", 1, 20, 10, key=f"pas_{m_id}")
    with c_opt3:
        opacite = st.slider("Opacité de la carte", 0.0, 1.0, 1.0, 0.05, key=f"opa_{m_id}")
    with c_opt4:
        duree_min_pause = st.slider("Arrêt min (secondes)", 15, 180, 90, 5, key=f"pause_{m_id}")

    with st.expander("Réglages de calage & détection d'arrêts", expanded=False):
        rc1, rc2, rc3, rc4, rc5 = st.columns(5)
        def_w = 3180 if m_id == "m2" else 3400
        def_ev = 98.50 if m_id == "m2" else 82.0
        def_ang = 2.50 if m_id == "m2" else 0.0
        def_ns = 55 if m_id == "m2" else 0
        def_eo = 35 if m_id == "m2" else 0

        with rc1:
            largeur_metres = st.slider("Largeur (m)", 800, 12000, def_w, 20, key=f"w_{m_id}")
        with rc2:
            etirement_v = st.slider("Étirement V (%)", 50.0, 130.0, def_ev, 0.5, key=f"ev_{m_id}")
        with rc3:
            angle = st.slider("Rotation (°)", -45.0, 45.0, def_ang, 0.5, key=f"ang_{m_id}")
        with rc4:
            decalage_ns = st.slider("Nord / Sud (m)", -6000, 6000, def_ns, 20, key=f"ns_{m_id}")
        with rc5:
            decalage_eo = st.slider("Est / Ouest (m)", -6000, 6000, def_eo, 20, key=f"eo_{m_id}")

        dc1, dc2, dc3 = st.columns([1.2, 1.2, 1.1])
        with dc1:
            vitesse_seuil = st.slider("Vitesse max immobile (km/h)", 0.5, 3.0, 1.5, 0.1, key=f"vit_{m_id}")
        with dc2:
            rayon_zone_m = st.slider("Rayon regroupement zones (m)", 15, 80, 35, 5, key=f"ray_{m_id}")
        with dc3:
            ancrer_haut = st.checkbox(
                "Garder le haut fixe (étirement V)",
                value=True,
                key=f"top_fix_{m_id}",
            )

    if m_id == "m1":
        ref_lat, ref_lon = 46.94650, -1.24450
    elif m_id == "m2":
        ref_lat, ref_lon = 46.88450, -2.13850
    else:
        ref_lat, ref_lon = 46.94650, -1.24450

    m_par_deg_lat = 111320.0
    m_par_deg_lon = 111320.0 * math.cos(math.radians(ref_lat))

    centre_lat = ref_lat + (decalage_ns / m_par_deg_lat)
    centre_lon = ref_lon + (decalage_eo / m_par_deg_lon)

    m = folium.Map(location=[centre_lat, centre_lon], zoom_start=15, tiles="OpenStreetMap")

    fichier_carte = trouver_fichier_carte(m_id)
    if fichier_carte:
        image_carte = charger_carte_tournee(fichier_carte, angle)
        hauteur_px, largeur_px = image_carte.shape[:2]
        ratio_image = hauteur_px / largeur_px
        hauteur_base = largeur_metres * ratio_image
        hauteur_metres = hauteur_base * (etirement_v / 100.0)

        # Si on réduit l'étirement vertical tout en gardant le haut fixe, on remonte le centre de (H_base - H_new)/2
        centre_lat_ajuste = centre_lat
        if ancrer_haut:
            delta_h_m = (hauteur_base - hauteur_metres) / 2.0
            centre_lat_ajuste = centre_lat + (delta_h_m / m_par_deg_lat)

        demi_lat = (hauteur_metres / 2) / m_par_deg_lat
        demi_lon = (largeur_metres / 2) / m_par_deg_lon
        bounds = [
            [centre_lat_ajuste - demi_lat, centre_lon - demi_lon],
            [centre_lat_ajuste + demi_lat, centre_lon + demi_lon],
        ]
        folium.raster_layers.ImageOverlay(
            name="Carte Orientation",
            image=image_carte,
            bounds=bounds,
            opacity=opacite,
            interactive=False,
            zindex=1,
        ).add_to(m)

    features_animation = []
    date_ref = datetime(2000, 1, 1, 0, 0, 0)
    stats_gpx_par_nom = {}

    for idx, (source_type, nom_coureur, source) in enumerate(traces_a_charger):
        binome_associe = trouver_info_binome(nom_coureur, binomes_info)
        couleur = (
            binome_associe.get("couleur")
            if binome_associe and binome_associe.get("couleur")
            else COULEURS_7[idx % len(COULEURS_7)]
        )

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
                        temps_affiche = (date_ref + (pt.time - t0)).isoformat() if (depart_en_masse and t0 is not None) else pt.time.isoformat()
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
        binomes_info,
        rayon_m=rayon_zone_m,
        duree_min_zone_s=float(duree_min_pause),
        max_zones=12,
    )
    if zones_arret:
        calque_arrets = folium.FeatureGroup(name="Zones d'arrêt (cliquer)")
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

    gpx_par_binome = {}
    for cle_gpx, info_gpx in stats_gpx_par_nom.items():
        binome_match = trouver_info_binome(info_gpx["nom"], binomes_info)
        if binome_match:
            gpx_par_binome[binome_match["nom"]] = info_gpx

    couleurs_par_binome = {}
    for idx_b, b in enumerate(binomes_info):
        couleurs_par_binome[b["nom"]] = b.get("couleur") or COULEURS_7[idx_b % len(COULEURS_7)]

    col_carte, col_droite = st.columns([2.2, 1.1])

    with col_carte:
        st_folium(m, width=None, height=660, returned_objects=[], key=f"map_{m_id}")

        with st.container(border=True):
            st.subheader("Enchaînement des balises par binôme")
            st_balises = construire_tableau_balises(binomes_info, couleurs_par_binome)
            if st_balises is not None:
                st.dataframe(st_balises, width="stretch")
            elif binomes_info:
                st.caption("Aucune séquence de balises renseignée pour cette manche.")
            else:
                st.caption("Manche laissée à blanc : importez un fichier CSV/XLSX ou des traces GPX.")

    with col_droite:
        st.subheader("Classement & Ratios")
        if m_id == "m1":
            st.caption("Échelle 1/6500 · 34 balises à 25 pts + 4 à tracer (30 pts) + liaison (30 pts)")
        elif m_id == "m2":
            st.caption("40 balises + 2 à 30 pts + 2 à 40 pts + 2 liaisons à 20 pts")

        if binomes_info:
            for b in binomes_info:
                info_gpx = gpx_par_binome.get(b["nom"])
                coul_b = couleurs_par_binome.get(b["nom"], "#9ca3af")
                txt_b = couleur_texte_encart(coul_b)

                if info_gpx and info_gpx["km"] > 0:
                    km = info_gpx["km"]
                    bal_ok = b.get("balises_ok", 0) or 0
                    ratio_bal_km = f"{bal_ok / km:.2f} bal/km" if bal_ok > 0 else "—"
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
                        st.markdown(
                            f"<div style='display:flex;align-items:center;gap:8px'>"
                            f"<span style='display:inline-block;width:12px;height:12px;"
                            f"border-radius:50%;background:{coul_b};border:1px solid #111827;"
                            f"flex-shrink:0'></span>"
                            f"<span style='font-weight:700;color:{txt_b}'>{b['nom']}</span>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                        if b.get("classement"):
                            st.caption(b["classement"])
                    with c2:
                        st.markdown(f"**{b['score']}** · `{b['temps']}`")
                        st.caption(f"{dist_txt} · **{ratio_bal_km}**")
                    if b.get("detail"):
                        st.caption(b["detail"])
                    if info_gpx:
                        st.caption(
                            f"Mouvement : **{vit_mvt_txt}** (**{all_mvt_txt}**) · "
                            f"Global : {vit_glob_txt} ({all_glob_txt})"
                        )
                        st.caption(
                            f"Temps statique : **{statique_txt}**"
                            + (f" · Arrêts : {pauses_txt}" if pauses_txt else "")
                        )
        else:
            st.caption("Manche laissée à blanc : importez un fichier CSV/XLSX ou des traces GPX.")

onglets = st.tabs([m["label"] for m in MANCHES])
for onglet, manche in zip(onglets, MANCHES):
    with onglet:
        rendu_onglet_manche(manche)