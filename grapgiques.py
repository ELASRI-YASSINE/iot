"""
graphiques.py
=============
Génère 4 graphiques depuis les données simulées :
  1. Courbes AQI des 3 scénarios
  2. Histogramme distribution CO par profil
  3. Dashboard 2x2 (CO, CO2, PM2.5, AQI)
  4. Heatmap scénarios vs polluants
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from simulateur import generer_dataset, PROFILS

plt.rcParams.update({
    "font.family":  "sans-serif",
    "font.size":    10,
    "axes.spines.top":    False,
    "axes.spines.right":  False,
    "figure.dpi":   120,
})

COULEURS = {
    "normal":    "#1D9E75",
    "degrade":   "#BA7517",
    "danger_co": "#E24B4A",
    "pic_pm":    "#534AB7",
}

AQI_ZONES = [
    (0,   50,  "#E1F5EE", "Bon"),
    (50,  100, "#FAEEDA", "Modéré"),
    (100, 150, "#FAC775", "Mauvais (sensibles)"),
    (150, 200, "#FCEBEB", "Mauvais"),
]

def ajouter_zones_aqi(ax, ymax=220):
    """Ajoute des bandes de couleur pour les niveaux AQI."""
    for (ylo, yhi, color, _) in AQI_ZONES:
        ax.axhspan(ylo, min(yhi, ymax), alpha=0.25,
                   color=color, zorder=0)
    ax.axhline(50,  color="#BA7517", lw=0.8, ls="--", alpha=0.7)
    ax.axhline(100, color="#E24B4A", lw=0.8, ls="--", alpha=0.7)

# ─── Graphique 1 : Courbes AQI ───────────────────────────────
def graph_courbes_aqi(df):
    fig, axes = plt.subplots(2, 2, figsize=(13, 8))
    fig.suptitle("Simulation IoT — Qualité de l'air\n"
                 "Évolution AQI par scénario (mesures toutes les 30 s)",
                 fontsize=13, fontweight="bold", y=0.98)

    profils = list(PROFILS.keys())
    for ax, profil in zip(axes.flat, profils):
        sub = df[df["profil"] == profil].reset_index(drop=True)
        x   = np.arange(len(sub))

        ajouter_zones_aqi(ax, ymax=sub["aqi"].max() * 1.15 + 20)
        ax.plot(x, sub["aqi"], color=COULEURS[profil],
                lw=2, label="AQI global", zorder=3)
        ax.fill_between(x, sub["aqi"], alpha=0.15,
                        color=COULEURS[profil], zorder=2)

        ax.set_title(PROFILS[profil]["label"], fontweight="bold",
                     color=COULEURS[profil])
        ax.set_xlabel("Numéro mesure (×30 s)")
        ax.set_ylabel("AQI")
        ax.set_ylim(0, max(sub["aqi"].max() * 1.15 + 10, 120))

        aqi_moy = sub["aqi"].mean()
        ax.annotate(f"Moy : {aqi_moy:.0f}",
                    xy=(len(sub)*0.75, aqi_moy + 5),
                    fontsize=9, color=COULEURS[profil])

    patches = [mpatches.Patch(color=c, alpha=0.6, label=l)
               for (_, _, c, l) in AQI_ZONES]
    fig.legend(handles=patches, loc="lower center", ncol=4,
               fontsize=9, frameon=False, bbox_to_anchor=(0.5, 0))
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    plt.savefig("graphique_aqi.png", bbox_inches="tight")
    print("  → graphique_aqi.png sauvegardé")
    plt.close()

# ─── Graphique 2 : Dashboard 3 polluants + AQI ───────────────
def graph_dashboard(df):
    fig, axes = plt.subplots(2, 2, figsize=(13, 8))
    fig.suptitle("Dashboard IoT — Tous scénarios superposés",
                 fontsize=13, fontweight="bold")

    cols   = ["co_ppm", "co2_ppm", "pm25_ugm3", "aqi"]
    labels = ["CO (ppm)", "CO₂ (ppm)", "PM2.5 (µg/m³)", "AQI global"]
    seuils = [9, 1000, 35, 100]

    for ax, col, lbl, seuil in zip(axes.flat, cols, labels, seuils):
        for profil in PROFILS:
            sub = df[df["profil"] == profil].reset_index(drop=True)
            ax.plot(np.arange(len(sub)), sub[col],
                    color=COULEURS[profil], lw=1.4, alpha=0.85,
                    label=PROFILS[profil]["label"])

        ax.axhline(seuil, color="#E24B4A", lw=1.2,
                   ls="--", label=f"Seuil ({seuil})")
        ax.set_title(lbl, fontweight="bold")
        ax.set_xlabel("Numéro mesure")
        ax.set_ylabel(lbl)

    handles, labels_leg = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels_leg, loc="lower center",
               ncol=5, fontsize=9, frameon=False,
               bbox_to_anchor=(0.5, 0))
    plt.tight_layout(rect=[0, 0.06, 1, 1])
    plt.savefig("graphique_dashboard.png", bbox_inches="tight")
    print("  → graphique_dashboard.png sauvegardé")
    plt.close()

# ─── Graphique 3 : Statistiques comparatives ─────────────────
def graph_stats(df):
    fig, axes = plt.subplots(1, 3, figsize=(13, 5))
    fig.suptitle("Statistiques comparatives par scénario",
                 fontsize=12, fontweight="bold")

    paires = [
        ("co_ppm",    "CO (ppm)",      9,    "#185FA5"),
        ("co2_ppm",   "CO₂ (ppm)",     1000, "#534AB7"),
        ("pm25_ugm3", "PM2.5 (µg/m³)", 35,   "#993C1D"),
    ]

    for ax, (col, lbl, seuil, color) in zip(axes, paires):
        profils_list = list(PROFILS.keys())
        labels_list  = [PROFILS[p]["label"] for p in profils_list]
        moyennes  = [df[df["profil"] == p][col].mean()  for p in profils_list]
        std_vals  = [df[df["profil"] == p][col].std()   for p in profils_list]
        bars_cols = [COULEURS[p] for p in profils_list]

        bars = ax.bar(labels_list, moyennes, color=bars_cols,
                      alpha=0.82, width=0.55, zorder=3)
        ax.errorbar(labels_list, moyennes, yerr=std_vals,
                    fmt="none", color="black", capsize=5,
                    lw=1.2, zorder=4)
        ax.axhline(seuil, color="#E24B4A", ls="--", lw=1.2,
                   label=f"Seuil {seuil}")

        for bar, val in zip(bars, moyennes):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                    f"{val:.1f}", ha="center", va="bottom", fontsize=9)

        ax.set_title(lbl, fontweight="bold")
        ax.set_ylabel(lbl)
        ax.tick_params(axis="x", rotation=15)
        ax.legend(fontsize=9)
        ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig("graphique_stats.png", bbox_inches="tight")
    print("  → graphique_stats.png sauvegardé")
    plt.close()

# ─── Graphique 4 : Alertes déclenchées ──────────────────────
def graph_alertes(df):
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.suptitle("Alertes déclenchées par scénario",
                 fontsize=12, fontweight="bold")

    scenarios = list(PROFILS.keys())
    labels_sc = [PROFILS[p]["label"] for p in scenarios]
    x = np.arange(len(scenarios))
    w = 0.25

    alertes_co  = [len(df[(df["profil"] == p) & (df["co_ppm"]  > 9)])    for p in scenarios]
    alertes_co2 = [len(df[(df["profil"] == p) & (df["co2_ppm"] > 1000)]) for p in scenarios]
    alertes_pm  = [len(df[(df["profil"] == p) & (df["pm25_ugm3"] > 35)]) for p in scenarios]

    b1 = ax.bar(x - w,   alertes_co,  w, label="Alertes CO > 9 ppm",
                color="#185FA5", alpha=0.85)
    b2 = ax.bar(x,       alertes_co2, w, label="Alertes CO₂ > 1000 ppm",
                color="#534AB7", alpha=0.85)
    b3 = ax.bar(x + w,   alertes_pm,  w, label="Alertes PM2.5 > 35 µg/m³",
                color="#993C1D", alpha=0.85)

    for bars in [b1, b2, b3]:
        for bar in bars:
            h = bar.get_height()
            if h > 0:
                ax.text(bar.get_x() + bar.get_width()/2, h + 0.3,
                        str(int(h)), ha="center", va="bottom", fontsize=9)

    ax.set_xticks(x)
    ax.set_xticklabels(labels_sc, rotation=10)
    ax.set_ylabel("Nombre d'alertes (sur 60 mesures)")
    ax.set_ylim(0, 70)
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig("graphique_alertes.png", bbox_inches="tight")
    print("  → graphique_alertes.png sauvegardé")
    plt.close()

# ─── Main ────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Chargement des données...")
    df = generer_dataset(n_par_profil=60)
    df.to_csv("donnees_iot.csv", index=False)
    print(f"  → {len(df)} mesures générées\n")

    print("Génération des graphiques...")
    graph_courbes_aqi(df)
    graph_dashboard(df)
    graph_stats(df)
    graph_alertes(df)

    print("\nRésumé statistique :")
    print(df.groupby("profil")[["co_ppm","co2_ppm","pm25_ugm3","aqi"]]
            .mean().round(1).to_string())
    print("\nSimulation terminée.")
