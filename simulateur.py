"""
simulateur.py
=============
Génère des données réalistes pour 3 capteurs :
  - MQ-7   → CO  (ppm)
  - MQ-135 → CO2 (ppm)
  - GP2Y1010 → PM2.5 (µg/m³)

Calcule l'AQI selon les normes EPA / ASHRAE.
Exporte les résultats en CSV.
"""

import numpy as np
import pandas as pd
import math
import time
from datetime import datetime, timedelta

np.random.seed(42)

# ─── Tables AQI officielles ──────────────────────────────────
TABLE_CO = [
    (0.0,  4.4,   0,  50),
    (4.5,  9.4,  51, 100),
    (9.5,  12.4, 101, 150),
    (12.5, 15.4, 151, 200),
    (15.5, 30.4, 201, 300),
    (30.5, 40.4, 301, 400),
    (40.5, 50.4, 401, 500),
]

TABLE_PM = [
    (0.0,  12.0,  0,  50),
    (12.1, 35.4,  51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 150.4,151, 200),
    (150.5,250.4,201, 300),
    (250.5,350.4,301, 400),
    (350.5,500.4,401, 500),
]

def iaqi(C, table):
    """Formule IAQI officielle EPA."""
    for (BPlo, BPhi, Ilo, Ihi) in table:
        if BPlo <= C <= BPhi:
            return round((Ihi - Ilo) / (BPhi - BPlo) * (C - BPlo) + Ilo)
    return 500

def calcul_aqi(co, co2, pm):
    """AQI = max de tous les IAQI."""
    iaqi_co  = iaqi(co,  TABLE_CO)
    iaqi_co2 = min(500, round((co2 / 1000.0) * 50))   # ASHRAE
    iaqi_pm  = iaqi(pm,  TABLE_PM)
    aqi      = max(iaqi_co, iaqi_co2, iaqi_pm)
    return aqi, iaqi_co, iaqi_co2, iaqi_pm

def categorie(aqi):
    if aqi <= 50:   return "BON"
    if aqi <= 100:  return "MODERE"
    if aqi <= 150:  return "MAUVAIS_SENSIBLES"
    if aqi <= 200:  return "MAUVAIS"
    return                  "TRES_MAUVAIS"

# ─── Générateur de mesures ───────────────────────────────────
PROFILS = {
    "normal": {
        "co":  (4.0,  0.5),
        "co2": (600,  40),
        "pm":  (15.0, 3.0),
        "label": "Air normal"
    },
    "degrade": {
        "co":  (6.5,  1.0),
        "co2": (1150, 80),
        "pm":  (42.0, 5.0),
        "label": "Air dégradé"
    },
    "danger_co": {
        "co":  (18.0, 2.5),
        "co2": (900,  50),
        "pm":  (25.0, 4.0),
        "label": "Danger CO"
    },
    "pic_pm": {
        "co":  (3.5,  0.4),
        "co2": (720,  35),
        "pm":  (95.0, 10.0),
        "label": "Pic PM2.5"
    },
}

def generer_mesure(profil, timestamp=None, t=0):
    """Génère une mesure réaliste selon le profil donné."""
    p = PROFILS[profil]
    mu_co,  s_co  = p["co"]
    mu_co2, s_co2 = p["co2"]
    mu_pm,  s_pm  = p["pm"]

    # Bruit gaussien + légère dérive sinusoïdale pour plus de réalisme
    co  = max(0.0,  np.random.normal(mu_co,  s_co)  + 0.3 * math.sin(t / 8))
    co2 = max(350,  np.random.normal(mu_co2, s_co2) + 20  * math.sin(t / 12))
    pm  = max(0.0,  np.random.normal(mu_pm,  s_pm)  + 2   * math.sin(t / 6))

    aqi, i_co, i_co2, i_pm = calcul_aqi(co, co2, pm)
    cat = categorie(aqi)

    ts = timestamp or datetime.now()

    return {
        "timestamp":  ts.strftime("%Y-%m-%d %H:%M:%S"),
        "profil":     profil,
        "label":      p["label"],
        "co_ppm":     round(co,  1),
        "co2_ppm":    round(co2, 0),
        "pm25_ugm3":  round(pm,  1),
        "iaqi_co":    i_co,
        "iaqi_co2":   i_co2,
        "iaqi_pm":    i_pm,
        "aqi":        aqi,
        "categorie":  cat,
    }

# ─── Génération dataset complet ──────────────────────────────
def generer_dataset(n_par_profil=60):
    """
    Génère n mesures par profil espacées de 30 secondes.
    Retourne un DataFrame pandas.
    """
    rows = []
    debut = datetime(2026, 5, 17, 8, 0, 0)

    for profil in PROFILS:
        ts = debut
        for i in range(n_par_profil):
            row = generer_mesure(profil, timestamp=ts, t=i)
            rows.append(row)
            ts += timedelta(seconds=30)
        debut += timedelta(hours=1)   # chaque profil sur 1h différente

    return pd.DataFrame(rows)

if __name__ == "__main__":
    print("Génération des données simulées...")
    df = generer_dataset(n_par_profil=60)
    df.to_csv("donnees_iot.csv", index=False)
    print(f"  → {len(df)} mesures générées")
    print(f"  → Fichier : donnees_iot.csv")
    print()
    print("Aperçu par profil :")
    print(df.groupby("profil")[["co_ppm","co2_ppm","pm25_ugm3","aqi"]]
            .agg(["mean","min","max"])
            .round(1)
            .to_string())
