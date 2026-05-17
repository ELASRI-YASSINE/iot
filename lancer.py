#!/usr/bin/env python3
"""
lancer.py
=========
Script principal — lance tout en une seule commande.
Génère les graphiques PNG puis démarre le serveur.
"""

import os, sys, subprocess

print("""
╔══════════════════════════════════════════════════╗
║   Simulation IoT — Qualité de l'Air Intérieur   ║
║   Projet universitaire 2025-2026                ║
╚══════════════════════════════════════════════════╝
""")

# Étape 1 : Génération des données + graphiques
print("[1/2] Génération des données et graphiques...")
exec(open("graphiques.py").read())

print()

# Étape 2 : Lancement du serveur
print("[2/2] Lancement du serveur dashboard...")
print("      → Ouvre http://localhost:5000 dans ton navigateur\n")
exec(open("serveur.py").read())
