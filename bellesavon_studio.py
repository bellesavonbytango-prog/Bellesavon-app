#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BELLESAVON STUDIO — Rețete, Inventar, Costuri & Fișe Tehnice
==============================================================
Aplicație desktop (Tkinter + SQLite, doar bibliotecă standard Python 3,
fără dependențe externe).

Rulare:  python3 bellesavon_studio.py
Date:    salvate local în bellesavon1.db (SQLite), lângă acest fișier.

Funcționalități:
  • Calculator SAP (NaOH/KOH) pe bază de rețetă reală, cu superfat, apă %,
    puritate alcalin comercial reglabilă 90–99%.
  • Bibliotecă de materiale: uleiuri/unturi A→Z, acid stearic, stearină,
    acid citric, acid lactic, NaOH, KOH, aditivi, ambalaje — fiecare cu
    denumire INCI, adăugare/editare/ștergere, ajustare stoc.
  • Cod de culoare în liste: ADITIVI = albastru, STOC SUB MINIM = roșu,
    restul = negru (stocul sub minim are prioritate peste culoarea de
    categorie).
  • Rețete salvate, cu adaos comercial reglabil 30%–200%.
  • Cantitatea totală a produsului NU include materialele cu U.M. „buc”,
    „ore” sau „lunar” (ambalaje, manoperă, costuri fixe lunare).
  • Producție: înregistrare lot (scade stocul), anulare lot (restaurează
    stocul din instantaneul de consum salvat).
  • Fișă tehnică + printare rețetă: generează un HTML curat (nume produs,
    ingrediente cu INCI și procente, valori de saponificare, cost, preț
    recomandat, note de maturare și siguranță) și îl deschide în browser
    cu dialogul de printare pornit automat.
  • Rapoarte: materiale sub stoc minim (cu alertă la pornire), valoare
    inventar, profitabilitate per rețetă, raport consum materiale pe
    istoricul de producție — exportabil/printabil.
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from tkinter.scrolledtext import ScrolledText
from datetime import datetime
import os
import re
import tempfile
import webbrowser
import html as html_lib
import json
import socket
import threading
import http.server
import socketserver
import urllib.request
import urllib.parse
import urllib.error

# Dependență OPȚIONALĂ, doar pentru afișarea unui cod QR cu adresa serverului
# de sincronizare (restul aplicației rămâne complet fără dependențe externe).
# Dacă pachetul nu e instalat, tabul de Sincronizare arată adresa ca text și
# oferă în continuare butonul "Copiază adresa" — nimic nu se strică.
try:
    import qrcode
    HAS_QRCODE = True
except ImportError:
    HAS_QRCODE = False

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bellesavon1.db")
PRINT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fise_tehnice")

# Port implicit pentru serverul local de sincronizare cu aplicația de telefon
SYNC_PORT_DEFAULT = 8765

# Fișier local (lângă baza de date) unde se rețin adresa Apps Script și cheia
# secretă pentru sincronizarea prin Cloud, ca să nu trebuiască retastate la
# fiecare pornire a aplicației. Conține doar adresa și cheia (text simplu,
# ca un fișier de configurare oarecare) — nu date de producție.
CLOUD_CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bellesavon_cloud.json")

UM_EXCLUSE_DIN_CANTITATE = ("buc", "ore", "lunar")  # nu contribuie la greutatea produsului

COLOR_RED = "#B00020"
COLOR_BLUE = "#1450A3"
COLOR_BLACK = "#1B1B16"


# ---------------------------------------------------------------------------
# BAZĂ DE CUNOȘTINȚE: INCI + PROFIL ACIZI GRAȘI (pentru completare automată
# și pentru calculul caracteristicilor teoretice ale săpunului)
# ---------------------------------------------------------------------------
def _norm(s):
    """Normalizează un nume pentru potrivire: minuscule, fără diacritice."""
    s = (s or "").lower()
    repl = {
        "ă": "a", "â": "a", "î": "i", "ș": "s", "ş": "s", "ț": "t", "ţ": "t",
    }
    for k, v in repl.items():
        s = s.replace(k, v)
    return s


# Fiecare intrare: (cuvinte_cheie_obligatorii, INCI, profil_acizi_grași_sau_None)
# profil = dict cu procente (aproximative, valori de referință din industrie) pentru
# lauric, miristic, palmitic, stearic, ricinoleic, oleic, linoleic, linolenic,
# plus indicele de iod (iodine) și indicele INS — folosite la secțiunea
# "Caracteristici teoretice tehnice" din fișa tehnică. Ordinea contează: cele
# mai specifice potriviri (cuvinte compuse) trebuie să fie înaintea celor
# generice, pentru dezambiguizare (ex: "cocos fracționat" înaintea "cocos").
_FA = dict  # alias scurt pentru lizibilitate

MATERIAL_KNOWLEDGE = [
    (["cocos", "fractionat"], "Caprylic/Capric Triglyceride",
     _FA(lauric=30, myristic=10, palmitic=0, stearic=0, ricinoleic=0, oleic=0, linoleic=0, linolenic=0, iodine=0, ins=258)),
    (["cocos", "rafinat"], "Cocos Nucifera (Coconut) Oil",
     _FA(lauric=48, myristic=18, palmitic=8, stearic=3, ricinoleic=0, oleic=6, linoleic=2, linolenic=0, iodine=10, ins=258)),
    (["cocos"], "Cocos Nucifera (Coconut) Oil",
     _FA(lauric=48, myristic=18, palmitic=8, stearic=3, ricinoleic=0, oleic=6, linoleic=2, linolenic=0, iodine=10, ins=258)),
    (["masline", "pomace"], "Olea Europaea (Olive) Pomace Oil",
     _FA(lauric=0, myristic=0, palmitic=14, stearic=3, ricinoleic=0, oleic=70, linoleic=11, linolenic=1, iodine=85, ins=109)),
    (["masline", "virgin"], "Olea Europaea (Olive) Fruit Oil",
     _FA(lauric=0, myristic=0, palmitic=14, stearic=3, ricinoleic=0, oleic=71, linoleic=10, linolenic=1, iodine=85, ins=109)),
    (["masline"], "Olea Europaea (Olive) Fruit Oil",
     _FA(lauric=0, myristic=0, palmitic=14, stearic=3, ricinoleic=0, oleic=71, linoleic=10, linolenic=1, iodine=85, ins=109)),
    (["ricin"], "Ricinus Communis (Castor) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=1, stearic=1, ricinoleic=90, oleic=3, linoleic=4, linolenic=0, iodine=85, ins=95)),
    (["shea"], "Butyrospermum Parkii (Shea) Butter",
     _FA(lauric=0, myristic=0, palmitic=5, stearic=40, ricinoleic=0, oleic=48, linoleic=6, linolenic=0, iodine=60, ins=116)),
    (["karite"], "Butyrospermum Parkii (Shea) Butter",
     _FA(lauric=0, myristic=0, palmitic=5, stearic=40, ricinoleic=0, oleic=48, linoleic=6, linolenic=0, iodine=60, ins=116)),
    (["floarea-soarelui"], "Helianthus Annuus (Sunflower) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=6, stearic=4, ricinoleic=0, oleic=20, linoleic=69, linolenic=0.2, iodine=133, ins=63)),
    (["aloe", "unt"], "Aloe Barbadensis Leaf Extract",
     _FA(lauric=0, myristic=0, palmitic=12, stearic=5, ricinoleic=0, oleic=45, linoleic=30, linolenic=0, iodine=90, ins=80)),
    (["aloe"], "Aloe Barbadensis Leaf Extract",
     _FA(lauric=0, myristic=0, palmitic=12, stearic=5, ricinoleic=0, oleic=45, linoleic=30, linolenic=0, iodine=90, ins=80)),
    (["migdale"], "Prunus Amygdalus Dulcis (Sweet Almond) Oil",
     _FA(lauric=0, myristic=0, palmitic=6, stearic=2, ricinoleic=0, oleic=70, linoleic=20, linolenic=0, iodine=100, ins=97)),
    (["caise"], "Prunus Armeniaca (Apricot) Kernel Oil",
     _FA(lauric=0, myristic=0, palmitic=5, stearic=1, ricinoleic=0, oleic=65, linoleic=27, linolenic=0, iodine=100, ins=91)),
    (["avocado", "unt"], "Persea Gratissima (Avocado) Butter",
     _FA(lauric=0, myristic=0, palmitic=20, stearic=1, ricinoleic=0, oleic=60, linoleic=12, linolenic=1, iodine=85, ins=99)),
    (["avocado"], "Persea Gratissima (Avocado) Oil",
     _FA(lauric=0, myristic=0, palmitic=20, stearic=1, ricinoleic=0, oleic=60, linoleic=12, linolenic=1, iodine=85, ins=99)),
    (["babassu"], "Orbignya Oleifera Seed Oil",
     _FA(lauric=45, myristic=18, palmitic=9, stearic=4, ricinoleic=0, oleic=15, linoleic=3, linolenic=0, iodine=15, ins=230)),
    (["albine"], "Cera Alba (Beeswax)",
     _FA(lauric=0, myristic=0, palmitic=80, stearic=0, ricinoleic=0, oleic=15, linoleic=0, linolenic=0, iodine=10, ins=250)),
    (["limba-mielului"], "Borago Officinalis Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=10, stearic=4, ricinoleic=0, oleic=18, linoleic=38, linolenic=23, iodine=135, ins=66)),
    (["candelilla"], "Euphorbia Cerifera (Candelilla) Wax",
     _FA(lauric=0, myristic=0, palmitic=85, stearic=0, ricinoleic=0, oleic=10, linoleic=0, linolenic=0, iodine=15, ins=225)),
    (["canola"], "Brassica Campestris (Rapeseed) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=4, stearic=2, ricinoleic=0, oleic=61, linoleic=21, linolenic=9, iodine=110, ins=56)),
    (["cirese"], "Prunus Avium (Sweet Cherry) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=6, stearic=2, ricinoleic=0, oleic=45, linoleic=45, linolenic=0, iodine=110, ins=70)),
    (["pui"], "Chicken Fat",
     _FA(lauric=0, myristic=1, palmitic=25, stearic=6, ricinoleic=0, oleic=45, linoleic=20, linolenic=0, iodine=75, ins=84)),
    (["cacao"], "Theobroma Cacao (Cocoa) Seed Butter",
     _FA(lauric=0, myristic=0, palmitic=28, stearic=33, ricinoleic=0, oleic=35, linoleic=3, linolenic=0, iodine=37, ins=157)),
    (["porumb"], "Zea Mays (Corn) Germ Oil",
     _FA(lauric=0, myristic=0, palmitic=12, stearic=2, ricinoleic=0, oleic=30, linoleic=55, linolenic=1, iodine=123, ins=70)),
    (["bumbac"], "Gossypium Herbaceum (Cottonseed) Oil",
     _FA(lauric=0, myristic=0, palmitic=24, stearic=2, ricinoleic=0, oleic=18, linoleic=55, linolenic=0, iodine=105, ins=89)),
    (["emu"], "Dromaius Novaehollandiae Oil",
     _FA(lauric=0, myristic=0, palmitic=22, stearic=9, ricinoleic=0, oleic=48, linoleic=17, linolenic=1, iodine=72, ins=84)),
    (["luminita"], "Oenothera Biennis (Evening Primrose) Oil",
     _FA(lauric=0, myristic=0, palmitic=6, stearic=2, ricinoleic=0, oleic=9, linoleic=72, linolenic=10, iodine=155, ins=40)),
    (["flaxseed"], "Linum Usitatissimum (Linseed) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=6, stearic=3, ricinoleic=0, oleic=20, linoleic=17, linolenic=53, iodine=180, ins=40)),
    (["capra"], "Caprae (Goat) Fat",
     _FA(lauric=0, myristic=0, palmitic=25, stearic=20, ricinoleic=0, oleic=40, linoleic=3, linolenic=0, iodine=45, ins=145)),
    (["gasca"], "Goose Fat",
     _FA(lauric=0, myristic=0, palmitic=22, stearic=6, ricinoleic=0, oleic=57, linoleic=10, linolenic=0, iodine=80, ins=75)),
    (["struguri"], "Vitis Vinifera (Grape) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=7, stearic=4, ricinoleic=0, oleic=17, linoleic=71, linolenic=0, iodine=130, ins=66)),
    (["alune"], "Corylus Avellana (Hazel) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=5, stearic=3, ricinoleic=0, oleic=78, linoleic=10, linolenic=0, iodine=95, ins=94)),
    (["canepa"], "Cannabis Sativa Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=6, stearic=2, ricinoleic=0, oleic=12, linoleic=57, linolenic=20, iodine=165, ins=39)),
    (["jojoba"], "Simmondsia Chinensis (Jojoba) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=0, stearic=0, ricinoleic=0, oleic=70, linoleic=0, linolenic=0, iodine=80, ins=11)),
    (["macadamia"], "Macadamia Ternifolia Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=8, stearic=3, ricinoleic=0, oleic=59, linoleic=2, linolenic=0, iodine=75, ins=92)),
    (["lanolina"], "Lanolin",
     _FA(lauric=0, myristic=0, palmitic=40, stearic=20, ricinoleic=0, oleic=30, linoleic=0, linolenic=0, iodine=25, ins=210)),
    (["porc"], "Adeps Suillus (Lard)",
     _FA(lauric=0, myristic=0, palmitic=26, stearic=14, ricinoleic=0, oleic=44, linoleic=10, linolenic=0, iodine=65, ins=139)),
    (["lapte"], "Butyrospermum/Lac Fat",
     _FA(lauric=0, myristic=0, palmitic=26, stearic=12, ricinoleic=0, oleic=30, linoleic=3, linolenic=0, iodine=35, ins=150)),
    (["tahitiana"], "Cocos Nucifera Oil, Gardenia Tahitensis Flower",
     _FA(lauric=45, myristic=17, palmitic=9, stearic=3, ricinoleic=0, oleic=7, linoleic=2, linolenic=0, iodine=10, ins=250)),
    (["neem"], "Azadirachta Indica Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=16, stearic=18, ricinoleic=0, oleic=50, linoleic=15, linolenic=0, iodine=72, ins=124)),
    (["palmiste"], "Elaeis Guineensis (Palm Kernel) Oil",
     _FA(lauric=48, myristic=16, palmitic=8, stearic=2, ricinoleic=0, oleic=15, linoleic=2, linolenic=0, iodine=18, ins=227)),
    (["palmier"], "Elaeis Guineensis (Palm) Oil",
     _FA(lauric=0, myristic=1, palmitic=44, stearic=5, ricinoleic=0, oleic=39, linoleic=10, linolenic=0, iodine=53, ins=145)),
    (["piersici"], "Prunus Persica (Peach) Kernel Oil",
     _FA(lauric=0, myristic=0, palmitic=6, stearic=2, ricinoleic=0, oleic=65, linoleic=27, linolenic=0, iodine=100, ins=92)),
    (["arahide"], "Arachis Hypogaea (Peanut) Oil",
     _FA(lauric=0, myristic=0, palmitic=11, stearic=3, ricinoleic=0, oleic=48, linoleic=32, linolenic=0, iodine=93, ins=99)),
    (["dovleac"], "Cucurbita Pepo (Pumpkin) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=11, stearic=6, ricinoleic=0, oleic=34, linoleic=48, linolenic=0, iodine=115, ins=66)),
    (["tarate"], "Oryza Sativa (Rice) Bran Oil",
     _FA(lauric=0, myristic=0, palmitic=22, stearic=2, ricinoleic=0, oleic=38, linoleic=35, linolenic=1, iodine=100, ins=70)),
    (["sofranel"], "Carthamus Tinctorius (Safflower) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=6, stearic=2, ricinoleic=0, oleic=13, linoleic=78, linolenic=0, iodine=145, ins=53)),
    (["susan"], "Sesamum Indicum (Sesame) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=9, stearic=5, ricinoleic=0, oleic=41, linoleic=43, linolenic=0, iodine=110, ins=81)),
    (["soia"], "Glycine Soja (Soybean) Oil",
     _FA(lauric=0, myristic=0, palmitic=11, stearic=4, ricinoleic=0, oleic=24, linoleic=54, linolenic=7, iodine=130, ins=61)),
    (["vita"], "Tallow",
     _FA(lauric=0, myristic=3, palmitic=26, stearic=20, ricinoleic=0, oleic=42, linoleic=3, linolenic=0, iodine=45, ins=147)),
    (["oaie"], "Ovis Aries (Sheep) Tallow",
     _FA(lauric=0, myristic=3, palmitic=25, stearic=25, ricinoleic=0, oleic=38, linoleic=3, linolenic=0, iodine=40, ins=150)),
    (["tamanu"], "Calophyllum Inophyllum Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=12, stearic=13, ricinoleic=0, oleic=34, linoleic=38, linolenic=0, iodine=85, ins=90)),
    (["walnut"], "Juglans Regia (Walnut) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=7, stearic=2, ricinoleic=0, oleic=18, linoleic=58, linolenic=12, iodine=145, ins=42)),
    (["nuca"], "Juglans Regia (Walnut) Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=7, stearic=2, ricinoleic=0, oleic=18, linoleic=58, linolenic=12, iodine=145, ins=42)),
    (["germeni"], "Triticum Vulgare (Wheat) Germ Oil",
     _FA(lauric=0, myristic=0, palmitic=17, stearic=1, ricinoleic=0, oleic=20, linoleic=55, linolenic=6, iodine=120, ins=58)),
    (["stearic"], "Stearic Acid",
     _FA(lauric=0, myristic=0, palmitic=0, stearic=100, ricinoleic=0, oleic=0, linoleic=0, linolenic=0, iodine=0, ins=175)),
    (["stearina"], "Stearic Acid",
     _FA(lauric=0, myristic=0, palmitic=0, stearic=100, ricinoleic=0, oleic=0, linoleic=0, linolenic=0, iodine=0, ins=175)),
    (["rapita"], "Brassica Napus Seed Oil",
     _FA(lauric=0, myristic=0, palmitic=4, stearic=1, ricinoleic=0, oleic=60, linoleic=21, linolenic=9, iodine=105, ins=56)),
    (["portocale"], "Citrus Aurantium Dulcis (Orange) Peel Oil", None),
    (["lavanda"], "Lavandula Angustifolia (Lavender) Oil", None),
    (["eucalipt"], "Eucalyptus Globulus Leaf Oil", None),
    (["menta"], "Mentha Piperita (Peppermint) Oil", None),
    (["rozmarin"], "Rosmarinus Officinalis (Rosemary) Leaf Oil", None),
]


def lookup_material_knowledge(nume):
    """Caută INCI + profil de acizi grași pentru un nume de material, pe bază
    de cuvinte-cheie (fără diacritice). Returnează (inci, profil) sau (None, None)
    dacă nu se găsește nicio potrivire."""
    n = _norm(nume)
    for keywords, inci, profil in MATERIAL_KNOWLEDGE:
        if all(k in n for k in keywords):
            return inci, profil
    return None, None


# Intervale recomandate (uzuale în industrie, stil calculator SAP) pentru
# caracteristicile teoretice ale unui săpun, folosite ca reper informativ.
RECOMMENDED_RANGES = {
    "Duritate (Hardness)": (29, 54),
    "Curățare (Cleansing)": (12, 22),
    "Îngrijire / Condiționare (Conditioning)": (44, 69),
    "Spumă bogată (Bubbly Lather)": (14, 46),
    "Spumă cremoasă (Creamy Lather)": (16, 48),
    "Indice de iod (Iodine)": (41, 70),
    "Indice INS": (136, 165),
}


def soap_qualities(oil_rows):
    """
    Calculează caracteristicile teoretice ale unui săpun pe baza amestecului de
    uleiuri/unturi din rețetă. `oil_rows` = listă de (nume, cantitate) pentru
    materialele din categoria 'ulei'. Ignoră materialele fără profil de acizi
    grași cunoscut (ex. uleiuri esențiale folosite ca aditiv aromatic) și le
    raportează separat, ca informație.

    Returnează un dict cu valorile calculate + lista materialelor excluse din
    calcul din lipsă de profil, sau None dacă nu există date suficiente.
    """
    total = 0.0
    acc = dict(lauric=0.0, myristic=0.0, palmitic=0.0, stearic=0.0,
               ricinoleic=0.0, oleic=0.0, linoleic=0.0, linolenic=0.0,
               iodine=0.0, ins=0.0)
    excluse = []
    for nume, cantitate in oil_rows:
        _, profil = lookup_material_knowledge(nume)
        if not profil:
            excluse.append(nume)
            continue
        total += cantitate
        for k in acc:
            acc[k] += profil.get(k, 0) * cantitate

    if total <= 0:
        return None

    for k in acc:
        acc[k] /= total

    hardness = acc["lauric"] + acc["myristic"] + acc["palmitic"] + acc["stearic"]
    cleansing = acc["lauric"] + acc["myristic"]
    conditioning = acc["oleic"] + acc["linoleic"] + acc["linolenic"] + acc["ricinoleic"]
    bubbly = acc["lauric"] + acc["myristic"] + acc["ricinoleic"]
    creamy = acc["palmitic"] + acc["stearic"] + acc["ricinoleic"]

    return {
        "Duritate (Hardness)": hardness,
        "Curățare (Cleansing)": cleansing,
        "Îngrijire / Condiționare (Conditioning)": conditioning,
        "Spumă bogată (Bubbly Lather)": bubbly,
        "Spumă cremoasă (Creamy Lather)": creamy,
        "Indice de iod (Iodine)": acc["iodine"],
        "Indice INS": acc["ins"],
        "_excluse": excluse,
    }


# ---------------------------------------------------------------------------
# STRAT DE DATE (SQLite)
# ---------------------------------------------------------------------------
class DB:
    def __init__(self, path=DB_PATH):
        self.conn = sqlite3.connect(path)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.row_factory = sqlite3.Row
        self._create_schema()
        self._seed_defaults()

    def _create_schema(self):
        c = self.conn.cursor()
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS materiale (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nume TEXT NOT NULL UNIQUE,
                categorie TEXT NOT NULL,           -- ulei / acid / alcalin / aditiv / ambalaj
                unitate TEXT NOT NULL,             -- g, ml, buc, ore, lunar
                cost_per_unitate REAL NOT NULL DEFAULT 0,
                stoc REAL NOT NULL DEFAULT 0,
                stoc_minim REAL NOT NULL DEFAULT 0,
                sap_naoh REAL DEFAULT 0,
                sap_koh REAL DEFAULT 0,
                inci TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS retete (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nume TEXT NOT NULL UNIQUE,
                tip TEXT NOT NULL,                  -- sapun / sampon
                superfat REAL NOT NULL DEFAULT 5,
                apa_procent REAL NOT NULL DEFAULT 38,
                bucati_rezultate REAL NOT NULL DEFAULT 1,
                puritate_alcalin REAL NOT NULL DEFAULT 99,
                adaos_procent REAL NOT NULL DEFAULT 200,
                note TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS reteta_ingrediente (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reteta_id INTEGER NOT NULL REFERENCES retete(id) ON DELETE CASCADE,
                material_id INTEGER NOT NULL REFERENCES materiale(id),
                cantitate REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS productie (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reteta_id INTEGER NOT NULL REFERENCES retete(id),
                data TEXT NOT NULL,
                bucati REAL NOT NULL,
                cost_total REAL NOT NULL,
                cost_pe_bucata REAL NOT NULL,
                adaos_procent REAL NOT NULL DEFAULT 200,
                pret_vanzare_buc REAL NOT NULL DEFAULT 0,
                cantitate_totala REAL NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS productie_consum (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                productie_id INTEGER NOT NULL REFERENCES productie(id) ON DELETE CASCADE,
                material_id INTEGER NOT NULL REFERENCES materiale(id),
                cantitate REAL NOT NULL
            );
            """
        )
        self.conn.commit()
        self._migrate()

    def _migrate(self):
        """Adaugă coloane noi pe baze de date deja existente, fără să șteargă date."""
        c = self.conn.cursor()
        cols_mat = [r["name"] for r in c.execute("PRAGMA table_info(materiale)")]
        if "inci" not in cols_mat:
            c.execute("ALTER TABLE materiale ADD COLUMN inci TEXT DEFAULT ''")

        cols_retete = [r["name"] for r in c.execute("PRAGMA table_info(retete)")]
        if "puritate_alcalin" not in cols_retete:
            c.execute("ALTER TABLE retete ADD COLUMN puritate_alcalin REAL NOT NULL DEFAULT 99")
        if "adaos_procent" not in cols_retete:
            c.execute("ALTER TABLE retete ADD COLUMN adaos_procent REAL NOT NULL DEFAULT 200")

        cols_productie = [r["name"] for r in c.execute("PRAGMA table_info(productie)")]
        if "adaos_procent" not in cols_productie:
            c.execute("ALTER TABLE productie ADD COLUMN adaos_procent REAL NOT NULL DEFAULT 200")
        if "pret_vanzare_buc" not in cols_productie:
            c.execute("ALTER TABLE productie ADD COLUMN pret_vanzare_buc REAL NOT NULL DEFAULT 0")
            c.execute("UPDATE productie SET pret_vanzare_buc = cost_pe_bucata * 3 WHERE pret_vanzare_buc = 0")
        if "cantitate_totala" not in cols_productie:
            c.execute("ALTER TABLE productie ADD COLUMN cantitate_totala REAL NOT NULL DEFAULT 0")
        self.conn.commit()
        self._auto_completeaza_inci()

    def _auto_completeaza_inci(self):
        """Completează automat denumirea INCI pentru materialele din categoria
        'ulei' (uleiuri, unturi, grăsimi, ceruri, acid stearic etc.) care nu au
        încă INCI salvat, pe baza bazei de cunoștințe MATERIAL_KNOWLEDGE. Nu
        suprascrie niciodată un INCI completat manual de utilizator — doar
        umple câmpurile goale. Rulează la fiecare pornire, deci acoperă și
        materialele adăugate ulterior de utilizator."""
        c = self.conn.cursor()
        rows = c.execute(
            "SELECT id, nume FROM materiale WHERE categorie='ulei' AND (inci IS NULL OR TRIM(inci)='')"
        ).fetchall()
        completate = 0
        for r in rows:
            inci, _ = lookup_material_knowledge(r["nume"])
            if inci:
                c.execute("UPDATE materiale SET inci=? WHERE id=?", (inci, r["id"]))
                completate += 1
        if completate:
            self.conn.commit()

    def _seed_defaults(self):
        """
        Precompletează biblioteca de materiale (uleiuri A→Z, acid stearic, stearină,
        acid citric, acid lactic, NaOH, KOH, aditivi de bază), fiecare cu denumire
        INCI orientativă. Folosește INSERT OR IGNORE pe nume unic — nu atinge
        materialele deja editate de utilizator, doar completează ce lipsește.

        Categoria "acid" (citric, lactic) NU saponifică — consumă leșie printr-o
        reacție de neutralizare separată; sap_naoh/sap_koh reprezintă aici leșia
        CONSUMATĂ per gram, nu leșia de saponificare. Vezi TabRetete.recalculate().
        """
        c = self.conn.cursor()
        # nume, categorie, unitate, cost/unitate, stoc, stoc_minim, SAP_NaOH, SAP_KOH, INCI
        materiale = [
            ("Unt de Aloe Vera", "ulei", "g", 0, 0, 0, 0.1788, 0.2518, "Aloe Barbadensis Leaf Extract"),
            ("Ulei de Aloe Vera", "ulei", "g", 0, 0, 0, 0.1421, 0.2001, "Aloe Barbadensis Leaf Extract"),
            ("Ulei de migdale", "ulei", "g", 0, 0, 0, 0.1367, 0.1925, "Prunus Amygdalus Dulcis (Sweet Almond) Oil"),
            ("Ulei de caise (sâmburi)", "ulei", "g", 0, 0, 0, 0.1378, 0.1941, "Prunus Armeniaca (Apricot) Kernel Oil"),
            ("Unt de avocado", "ulei", "g", 0, 0, 0, 0.1339, 0.1886, "Persea Gratissima (Avocado) Butter"),
            ("Ulei de avocado", "ulei", "g", 0, 0, 0, 0.1337, 0.1883, "Persea Gratissima (Avocado) Oil"),
            ("Ulei de babassu", "ulei", "g", 0, 0, 0, 0.1749, 0.2463, "Orbignya Oleifera Seed Oil"),
            ("Ceară de albine", "ulei", "g", 0, 0, 0, 0.0689, 0.0970, "Cera Alba (Beeswax)"),
            ("Ulei de limba-mielului (borage)", "ulei", "g", 0, 0, 0, 0.1339, 0.1886, "Borago Officinalis Seed Oil"),
            ("Ceară de candelilla", "ulei", "g", 0, 0, 0, 0.0322, 0.0454, "Euphorbia Cerifera (Candelilla) Wax"),
            ("Ulei de canola", "ulei", "g", 0, 0, 0, 0.1328, 0.1870, "Brassica Campestris (Rapeseed) Seed Oil"),
            ("Ulei de ricin", "ulei", "g", 0, 0, 0, 0.1286, 0.1811, "Ricinus Communis (Castor) Seed Oil"),
            ("Ulei de sâmburi de cireșe", "ulei", "g", 0, 0, 0, 0.1389, 0.1956, "Prunus Avium (Sweet Cherry) Seed Oil"),
            ("Grăsime de pui", "ulei", "g", 0, 0, 0, 0.1356, 0.1910, "Chicken Fat"),
            ("Unt de cacao", "ulei", "g", 0, 0, 0, 0.1378, 0.1941, "Theobroma Cacao (Cocoa) Seed Butter"),
            ("Ulei de cocos (rafinat)", "ulei", "g", 0, 0, 0, 0.1910, 0.2690, "Cocos Nucifera (Coconut) Oil"),
            ("Ulei de cocos fracționat (100% saturat)", "ulei", "g", 0, 0, 0, 0.2321, 0.3269, "Caprylic/Capric Triglyceride"),
            ("Ulei de porumb", "ulei", "g", 0, 0, 0, 0.1368, 0.1927, "Zea Mays (Corn) Germ Oil"),
            ("Ulei de bumbac", "ulei", "g", 0, 0, 0, 0.1387, 0.1954, "Gossypium Herbaceum (Cottonseed) Oil"),
            ("Ulei de emu", "ulei", "g", 0, 0, 0, 0.1377, 0.1939, "Dromaius Novaehollandiae Oil"),
            ("Ulei de luminiță (evening primrose)", "ulei", "g", 0, 0, 0, 0.1362, 0.1918, "Oenothera Biennis (Evening Primrose) Oil"),
            ("Ulei de in (flaxseed)", "ulei", "g", 0, 0, 0, 0.1358, 0.1913, "Linum Usitatissimum (Linseed) Seed Oil"),
            ("Grăsime de capră", "ulei", "g", 0, 0, 0, 0.1382, 0.1946, "Caprae (Goat) Fat"),
            ("Grăsime de gâscă", "ulei", "g", 0, 0, 0, 0.1349, 0.1900, "Goose Fat"),
            ("Ulei din sâmburi de struguri", "ulei", "g", 0, 0, 0, 0.1321, 0.1861, "Vitis Vinifera (Grape) Seed Oil"),
            ("Ulei de alune (hazelnut)", "ulei", "g", 0, 0, 0, 0.1369, 0.1928, "Corylus Avellana (Hazel) Seed Oil"),
            ("Ulei de cânepă", "ulei", "g", 0, 0, 0, 0.1359, 0.1914, "Cannabis Sativa Seed Oil"),
            ("Ulei de jojoba", "ulei", "g", 0, 0, 0, 0.0695, 0.0979, "Simmondsia Chinensis (Jojoba) Seed Oil"),
            ("Unt de shea (Karite)", "ulei", "g", 0, 0, 0, 0.1296, 0.1825, "Butyrospermum Parkii (Shea) Butter"),
            ("Ulei de nuci de macadamia", "ulei", "g", 0, 0, 0, 0.1391, 0.1959, "Macadamia Ternifolia Seed Oil"),
            ("Lanolină", "ulei", "g", 0, 0, 0, 0.0748, 0.1054, "Lanolin"),
            ("Untură de porc (lard)", "ulei", "g", 0, 0, 0, 0.1399, 0.1970, "Adeps Suillus (Lard)"),
            ("Grăsime din lapte", "ulei", "g", 0, 0, 0, 0.1599, 0.2252, "Butyrospermum/Lac Fat"),
            ("Ulei de nucă tahitiană (monoï)", "ulei", "g", 0, 0, 0, 0.1796, 0.2530, "Cocos Nucifera Oil, Gardenia Tahitensis Flower"),
            ("Ulei de neem", "ulei", "g", 0, 0, 0, 0.1372, 0.1932, "Azadirachta Indica Seed Oil"),
            ("Ulei de măsline", "ulei", "g", 0, 0, 0, 0.1353, 0.1906, "Olea Europaea (Olive) Fruit Oil"),
            ("Ulei de palmiste (palm kernel)", "ulei", "g", 0, 0, 0, 0.1777, 0.2503, "Elaeis Guineensis (Palm Kernel) Oil"),
            ("Ulei de palmier", "ulei", "g", 0, 0, 0, 0.1420, 0.2000, "Elaeis Guineensis (Palm) Oil"),
            ("Ulei din sâmburi de piersici", "ulei", "g", 0, 0, 0, 0.1361, 0.1917, "Prunus Persica (Peach) Kernel Oil"),
            ("Ulei de arahide", "ulei", "g", 0, 0, 0, 0.1367, 0.1925, "Arachis Hypogaea (Peanut) Oil"),
            ("Ulei din semințe de dovleac", "ulei", "g", 0, 0, 0, 0.1389, 0.1956, "Cucurbita Pepo (Pumpkin) Seed Oil"),
            ("Ulei de tărâțe de orez", "ulei", "g", 0, 0, 0, 0.1284, 0.1808, "Oryza Sativa (Rice) Bran Oil"),
            ("Ulei de șofrănel (safflower)", "ulei", "g", 0, 0, 0, 0.1374, 0.1935, "Carthamus Tinctorius (Safflower) Seed Oil"),
            ("Ulei de susan", "ulei", "g", 0, 0, 0, 0.1336, 0.1882, "Sesamum Indicum (Sesame) Seed Oil"),
            ("Ulei de soia", "ulei", "g", 0, 0, 0, 0.1359, 0.1914, "Glycine Soja (Soybean) Oil"),
            ("Ulei de floarea-soarelui", "ulei", "g", 0, 0, 0, 0.1358, 0.1913, "Helianthus Annuus (Sunflower) Seed Oil"),
            ("Seu de vită (tallow)", "ulei", "g", 0, 0, 0, 0.1419, 0.1999, "Tallow"),
            ("Seu de oaie", "ulei", "g", 0, 0, 0, 0.1384, 0.1949, "Ovis Aries (Sheep) Tallow"),
            ("Ulei de tamanu", "ulei", "g", 0, 0, 0, 0.1437, 0.2024, "Calophyllum Inophyllum Seed Oil"),
            ("Ulei de nucă (walnut)", "ulei", "g", 0, 0, 0, 0.1349, 0.1900, "Juglans Regia (Walnut) Seed Oil"),
            ("Ulei din germeni de grâu", "ulei", "g", 0, 0, 0, 0.1319, 0.1858, "Triticum Vulgare (Wheat) Germ Oil"),
            ("Acid stearic (sursă vegetală)", "ulei", "g", 0, 0, 0, 0.1411, 0.1987, "Stearic Acid"),
            ("Acid stearic (sursă animală)", "ulei", "g", 0, 0, 0, 0.1413, 0.1990, "Stearic Acid"),
            ("Stearină (granule/fulgi)", "ulei", "g", 0, 0, 0, 0.1411, 0.1987, "Stearic Acid"),
            # Acizi care NU saponifică — consumă leșie separat
            ("Acid citric", "acid", "g", 0, 0, 0, 0.6246, 0.8761, "Citric Acid"),
            ("Acid lactic (100%)", "acid", "g", 0, 0, 0, 0.4441, 0.6228, "Lactic Acid"),
            # Alcalini
            ("Sodă caustică (NaOH)", "alcalin", "g", 0, 0, 0, 0, 0, "Sodium Hydroxide"),
            ("Hidroxid de potasiu (KOH)", "alcalin", "g", 0, 0, 0, 0, 0, "Potassium Hydroxide"),
            # Aditivi de bază
            ("Glicerină", "aditiv", "g", 0, 0, 0, 0, 0, "Glycerin"),
            ("Ulei esențial lavandă", "aditiv", "ml", 0, 0, 0, 0, 0, "Lavandula Angustifolia (Lavender) Oil"),
            ("Ulei esențial eucalipt", "aditiv", "ml", 0, 0, 0, 0, 0, "Eucalyptus Globulus Leaf Oil"),
            ("Ulei esențial mentă", "aditiv", "ml", 0, 0, 0, 0, 0, "Mentha Piperita (Peppermint) Oil"),
            ("Ulei esențial rozmarin", "aditiv", "ml", 0, 0, 0, 0, 0, "Rosmarinus Officinalis (Rosemary) Leaf Oil"),
            ("Argilă albă (caolin)", "aditiv", "g", 0, 0, 0, 0, 0, "Kaolin"),
            ("Zaț de cafea", "aditiv", "g", 0, 0, 0, 0, 0, "Coffea Arabica Seed Powder"),
            ("Fulgi de ovăz", "aditiv", "g", 0, 0, 0, 0, 0, "Avena Sativa (Oat) Kernel Flour"),
            ("Miere", "aditiv", "g", 0, 0, 0, 0, 0, "Honey (Mel)"),
        ]
        c.executemany(
            "INSERT OR IGNORE INTO materiale "
            "(nume, categorie, unitate, cost_per_unitate, stoc, stoc_minim, sap_naoh, sap_koh, inci) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            materiale,
        )
        self.conn.commit()

    def materiale_sub_minim(self):
        return self.conn.execute(
            "SELECT nume, stoc, stoc_minim, unitate FROM materiale WHERE stoc < stoc_minim ORDER BY nume"
        ).fetchall()


# ---------------------------------------------------------------------------
# SINCRONIZARE CU APLICAȚIA DE TELEFON (export/import JSON)
# ---------------------------------------------------------------------------
# Potrivirea materialelor/rețetelor între desktop (id-uri SQLite) și telefon
# (id-uri proprii, separate) se face după NUME, nu după id — id-urile nu au
# cum să coincidă între cele două baze de date. Numele materialelor și al
# rețetelor sunt UNIQUE în ambele aplicații, deci sunt o cheie sigură.
#
# Sincronizarea este completă (suprascrie), nu combină cele două baze de
# date rând cu rând — e simplu, predictibil și evită conflicte greu de
# rezolvat automat între două surse editate separat.
def db_export_json(db):
    """Construiește un dict JSON-serializabil cu toate datele din baza locală,
    folosind numele materialelor/rețetelor ca identificatori (nu id-urile
    SQLite), pentru portabilitate între desktop și telefon."""
    c = db.conn.cursor()

    materiale = []
    for m in c.execute("SELECT * FROM materiale ORDER BY nume"):
        materiale.append({
            "nume": m["nume"], "categorie": m["categorie"], "unitate": m["unitate"],
            "cost_per_unitate": m["cost_per_unitate"], "stoc": m["stoc"],
            "stoc_minim": m["stoc_minim"], "sap_naoh": m["sap_naoh"], "sap_koh": m["sap_koh"],
            "inci": m["inci"] or "",
        })

    id_to_nume = {r["id"]: r["nume"] for r in c.execute("SELECT id, nume FROM materiale")}

    retete = []
    for r in c.execute("SELECT * FROM retete ORDER BY nume"):
        ingr = []
        for ri in c.execute(
            "SELECT material_id, cantitate FROM reteta_ingrediente WHERE reteta_id=?", (r["id"],)
        ):
            nume_mat = id_to_nume.get(ri["material_id"])
            if nume_mat:
                ingr.append({"material": nume_mat, "cantitate": ri["cantitate"]})
        retete.append({
            "nume": r["nume"], "tip": r["tip"], "superfat": r["superfat"],
            "apa_procent": r["apa_procent"], "bucati_rezultate": r["bucati_rezultate"],
            "puritate_alcalin": r["puritate_alcalin"], "adaos_procent": r["adaos_procent"],
            "note": r["note"] or "", "ingrediente": ingr,
        })

    id_to_reteta_nume = {r["id"]: r["nume"] for r in c.execute("SELECT id, nume FROM retete")}

    productie = []
    for p in c.execute("SELECT * FROM productie ORDER BY data"):
        consum = []
        for pc in c.execute(
            "SELECT material_id, cantitate FROM productie_consum WHERE productie_id=?", (p["id"],)
        ):
            nume_mat = id_to_nume.get(pc["material_id"])
            if nume_mat:
                consum.append({"material": nume_mat, "cantitate": pc["cantitate"]})
        productie.append({
            "reteta": id_to_reteta_nume.get(p["reteta_id"], "(rețetă ștearsă)"),
            "data": p["data"], "bucati": p["bucati"], "cost_total": p["cost_total"],
            "cost_pe_bucata": p["cost_pe_bucata"], "adaos_procent": p["adaos_procent"],
            "pret_vanzare_buc": p["pret_vanzare_buc"], "cantitate_totala": p["cantitate_totala"],
            "consum": consum,
        })

    return {
        "aplicatie": "BELLESAVON",
        "versiune_schema": 1,
        "exportat_la": datetime.now().isoformat(),
        "materiale": materiale,
        "retete": retete,
        "productie": productie,
    }


def db_import_json(db, data):
    """Înlocuiește COMPLET conținutul bazei de date locale cu datele din
    `data` (structura produsă de db_export_json / echivalentul de pe
    telefon). Potrivirea se face după nume. Operația e transacțională:
    fie reușește integral, fie nu schimbă nimic."""
    c = db.conn.cursor()
    try:
        c.execute("PRAGMA foreign_keys = OFF")
        c.execute("DELETE FROM productie_consum")
        c.execute("DELETE FROM productie")
        c.execute("DELETE FROM reteta_ingrediente")
        c.execute("DELETE FROM retete")
        c.execute("DELETE FROM materiale")

        nume_to_id = {}
        for m in data.get("materiale", []):
            c.execute(
                "INSERT INTO materiale (nume, categorie, unitate, cost_per_unitate, stoc, stoc_minim, "
                "sap_naoh, sap_koh, inci) VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    m.get("nume", ""), m.get("categorie", "aditiv"), m.get("unitate", "g"),
                    float(m.get("cost_per_unitate", 0) or 0), float(m.get("stoc", 0) or 0),
                    float(m.get("stoc_minim", 0) or 0), float(m.get("sap_naoh", 0) or 0),
                    float(m.get("sap_koh", 0) or 0), m.get("inci", "") or "",
                ),
            )
            nume_to_id[m.get("nume")] = c.lastrowid

        reteta_nume_to_id = {}
        for r in data.get("retete", []):
            c.execute(
                "INSERT INTO retete (nume, tip, superfat, apa_procent, bucati_rezultate, "
                "puritate_alcalin, adaos_procent, note) VALUES (?,?,?,?,?,?,?,?)",
                (
                    r.get("nume", ""), r.get("tip", "sapun"), float(r.get("superfat", 5) or 0),
                    float(r.get("apa_procent", 38) or 0), float(r.get("bucati_rezultate", 1) or 1),
                    float(r.get("puritate_alcalin", 99) or 99), float(r.get("adaos_procent", 200) or 200),
                    r.get("note", "") or "",
                ),
            )
            rid = c.lastrowid
            reteta_nume_to_id[r.get("nume")] = rid
            for ing in r.get("ingrediente", []):
                mid = nume_to_id.get(ing.get("material"))
                if mid:
                    c.execute(
                        "INSERT INTO reteta_ingrediente (reteta_id, material_id, cantitate) VALUES (?,?,?)",
                        (rid, mid, float(ing.get("cantitate", 0) or 0)),
                    )

        for p in data.get("productie", []):
            rid = reteta_nume_to_id.get(p.get("reteta"))
            if rid is None:
                continue
            c.execute(
                "INSERT INTO productie (reteta_id, data, bucati, cost_total, cost_pe_bucata, "
                "adaos_procent, pret_vanzare_buc, cantitate_totala) VALUES (?,?,?,?,?,?,?,?)",
                (
                    rid, p.get("data", ""), float(p.get("bucati", 0) or 0),
                    float(p.get("cost_total", 0) or 0), float(p.get("cost_pe_bucata", 0) or 0),
                    float(p.get("adaos_procent", 200) or 200), float(p.get("pret_vanzare_buc", 0) or 0),
                    float(p.get("cantitate_totala", 0) or 0),
                ),
            )
            pid = c.lastrowid
            for con in p.get("consum", []):
                mid = nume_to_id.get(con.get("material"))
                if mid:
                    c.execute(
                        "INSERT INTO productie_consum (productie_id, material_id, cantitate) VALUES (?,?,?)",
                        (pid, mid, float(con.get("cantitate", 0) or 0)),
                    )

        c.execute("PRAGMA foreign_keys = ON")
        db.conn.commit()
    except Exception:
        db.conn.rollback()
        raise


def get_local_ip():
    """Determină adresa IP locală a calculatorului în rețeaua WiFi/LAN curentă
    (fără a trimite date reale — doar deschide un socket UDP pentru a afla
    interfața de ieșire), astfel încât telefonul să știe la ce adresă să se
    conecteze."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def load_cloud_config():
    """Citește adresa Apps Script și cheia secretă salvate local, dacă există."""
    try:
        with open(CLOUD_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("url", ""), data.get("cheie", "")
    except Exception:
        return "", ""


def save_cloud_config(url, cheie):
    """Salvează local adresa Apps Script și cheia secretă, ca să nu trebuiască
    retastate la fiecare pornire."""
    try:
        with open(CLOUD_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump({"url": url, "cheie": cheie}, f, ensure_ascii=False)
    except Exception:
        pass


def cloud_request(url, cheie, method="GET", extra_params=None, body_obj=None, timeout=20):
    """Trimite o cerere HTTP către scriptul Apps Script de sincronizare
    (GET pentru "adu", POST pentru "trimite"). Folosește doar `urllib`
    (bibliotecă standard) — nicio dependență externă. Ridică excepție dacă
    cererea eșuează la nivel de rețea; răspunsul JSON de la server poate
    conține el însuși {"ok": false, "error": "..."} pentru erori logice
    (ex. cheie greșită), pe care apelantul trebuie să le verifice."""
    if not url:
        raise ValueError("Adresa Apps Script (cloud) nu este completată.")
    params = {"cheie": cheie or ""}
    if extra_params:
        params.update(extra_params)
    separator = "&" if "?" in url else "?"
    full_url = url + separator + urllib.parse.urlencode(params)

    data = None
    headers = {}
    if body_obj is not None:
        data = json.dumps(body_obj, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "text/plain; charset=utf-8"

    req = urllib.request.Request(full_url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
    return json.loads(raw)


class SyncRequestHandler(http.server.BaseHTTPRequestHandler):
    """Handler HTTP minimal, doar bibliotecă standard, pentru sincronizarea
    cu aplicația de telefon (PWA) aflată pe aceeași rețea WiFi.

    Rute:
      GET  /api/ping   -> {"ok": true, "nume": "...", "ora": "..."} (test conexiune)
      GET  /api/data    -> tot conținutul bazei de date, ca JSON (pentru "Adu de pe desktop")
      POST /api/data    -> înlocuiește baza de date locală cu JSON-ul primit (pentru "Trimite pe desktop")
    """

    server_version = "BelleSavonSync/1.0"

    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self._cors_headers()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def do_GET(self):
        if self.path.startswith("/api/ping"):
            self._send_json({
                "ok": True, "nume": "BELLESAVON STUDIO",
                "ora": datetime.now().isoformat(),
            })
        elif self.path.startswith("/api/data"):
            try:
                data = db_export_json(self.server.db)
                self._send_json(data)
                self.server.notify("Cerere de export primită de la telefon (GET /api/data).")
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, code=500)
        else:
            self._send_json({"ok": False, "error": "not found"}, code=404)

    def do_POST(self):
        if self.path.startswith("/api/data"):
            try:
                length = int(self.headers.get("Content-Length", 0) or 0)
                raw = self.rfile.read(length) if length else b"{}"
                payload = json.loads(raw.decode("utf-8"))
                db_import_json(self.server.db, payload)
                self._send_json({"ok": True})
                self.server.notify(
                    f"Date primite de la telefon și importate cu succes "
                    f"({len(payload.get('materiale', []))} materiale, "
                    f"{len(payload.get('retete', []))} rețete, "
                    f"{len(payload.get('productie', []))} loturi)."
                )
                self.server.on_data_changed()
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, code=400)
                self.server.notify(f"Eroare la importul datelor primite de la telefon: {e}")
        else:
            self._send_json({"ok": False, "error": "not found"}, code=404)

    def log_message(self, format, *args):
        # nu scrie în consolă la fiecare cerere — vezi jurnalul din tabul Sincronizare
        pass


class SyncHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    """Server HTTP care rulează pe un thread separat, cât timp e pornit din
    tabul Sincronizare. `db` = instanța DB curentă. `notify` = funcție
    apelată cu un mesaj text (thread-safe, doar loghează). `on_data_changed`
    = funcție apelată (thread-safe) după ce datele locale au fost înlocuite
    printr-un import primit de la telefon, pentru a reîmprospăta interfața."""
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, server_address, db, notify, on_data_changed):
        super().__init__(server_address, SyncRequestHandler)
        self.db = db
        self._notify_cb = notify
        self._on_data_changed_cb = on_data_changed

    def notify(self, msg):
        self._notify_cb(msg)

    def on_data_changed(self):
        self._on_data_changed_cb()


def row_color(stoc, stoc_minim, categorie):
    """Roșu dacă stocul e sub minim (prioritate), altfel albastru pt. aditivi, altfel negru."""
    if stoc is not None and stoc_minim is not None and stoc < stoc_minim:
        return "red"
    if categorie == "aditiv":
        return "blue"
    return "black"


# ---------------------------------------------------------------------------
# APLICAȚIE
# ---------------------------------------------------------------------------
class BellesavonApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BELLESAVON STUDIO — Rețete, Inventar, Costuri & Fișe Tehnice")
        self.geometry("1180x720")
        self.minsize(980, 620)

        self.db = DB()

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_materiale = TabMateriale(nb, self.db)
        self.tab_retete = TabRetete(nb, self.db, self.tab_materiale)
        self.tab_productie = TabProductie(nb, self.db, self.tab_retete)
        self.tab_rapoarte = TabRapoarte(nb, self.db)
        self.tab_sincronizare = TabSincronizare(nb, self.db, self)

        nb.add(self.tab_materiale, text="  Materiale & Inventar  ")
        nb.add(self.tab_retete, text="  Rețete & Calculator SAP  ")
        nb.add(self.tab_productie, text="  Producție  ")
        nb.add(self.tab_rapoarte, text="  Rapoarte  ")
        nb.add(self.tab_sincronizare, text="  📱 Sincronizare telefon  ")

        # ca și restul tab-urilor să poată redeschide alerta de stoc la nevoie
        self.tab_rapoarte.set_refresh_hook(self.tab_materiale.refresh)

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(300, self.alerta_stoc_pornire)

    def on_close(self):
        """Oprește curat serverul de sincronizare (dacă e pornit) înainte de
        închiderea aplicației, ca portul să rămână liber pentru o repornire."""
        if getattr(self, "tab_sincronizare", None):
            self.tab_sincronizare.stop_server(silent=True)
        self.destroy()

    def refresh_dupa_sincronizare(self):
        """Reîmprospătează toate tab-urile după ce datele locale au fost
        înlocuite printr-o sincronizare (fie primită de la telefon prin
        server, fie adusă manual de pe telefon)."""
        self.tab_materiale.refresh()
        self.tab_retete.current_reteta_id = None
        self.tab_retete.refresh_material_combo()
        self.tab_retete.refresh_list()
        self.tab_retete.new_reteta()
        self.tab_productie.refresh()
        self.tab_rapoarte.refresh()

    def alerta_stoc_pornire(self):
        joase = self.db.materiale_sub_minim()
        if joase:
            lista = "\n".join(f"• {m['nume']}: {m['stoc']:.1f} {m['unitate']} (minim {m['stoc_minim']:.1f})" for m in joase[:12])
            extra = "\n…" if len(joase) > 12 else ""
            messagebox.showwarning(
                "⚠ Stocuri sub limita minimă",
                f"{len(joase)} material(e) sunt sub stocul minim de alertă:\n\n{lista}{extra}\n\n"
                "Vezi tabul „Rapoarte” pentru lista completă."
            )


# ---------------------------------------------------------------------------
# TAB 1: MATERIALE / INVENTAR
# ---------------------------------------------------------------------------
class TabMateriale(ttk.Frame):
    COLS = ("nume", "categorie", "unitate", "cost", "stoc", "stoc_min", "sap_naoh", "sap_koh", "inci")
    HEAD = ("Nume", "Categorie", "U.M.", "Cost/U.M.", "Stoc", "Stoc minim", "SAP NaOH", "SAP KOH", "INCI")

    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db

        top = ttk.Frame(self)
        top.pack(fill="x", padx=6, pady=6)
        ttk.Button(top, text="+ Material nou", command=self.add_material).pack(side="left")
        ttk.Button(top, text="Editează", command=self.edit_material).pack(side="left", padx=4)
        ttk.Button(top, text="Șterge", command=self.delete_material).pack(side="left")
        ttk.Button(top, text="Ajustează stoc", command=self.adjust_stock).pack(side="left", padx=4)

        legend = ttk.Frame(self)
        legend.pack(fill="x", padx=6)
        tk.Label(legend, text="●", fg=COLOR_BLUE).pack(side="left")
        ttk.Label(legend, text="aditiv   ").pack(side="left")
        tk.Label(legend, text="●", fg=COLOR_RED).pack(side="left")
        ttk.Label(legend, text="sub stocul minim   ").pack(side="left")
        tk.Label(legend, text="●", fg=COLOR_BLACK).pack(side="left")
        ttk.Label(legend, text="restul materialelor").pack(side="left")

        sort_bar = ttk.Frame(self)
        sort_bar.pack(fill="x", padx=6, pady=(0, 4))
        ttk.Label(sort_bar, text="Sortează după:").pack(side="left")
        self.var_sort_col = tk.StringVar(value="nume")
        self.combo_sort = ttk.Combobox(
            sort_bar, textvariable=self.var_sort_col, state="readonly", width=16,
            values=self.COLS,
        )
        self.combo_sort.pack(side="left", padx=4)
        self.combo_sort.bind("<<ComboboxSelected>>", lambda e: self._sort_by(self.var_sort_col.get(), self._sort_desc))
        self.var_sort_desc = tk.BooleanVar(value=False)
        ttk.Radiobutton(sort_bar, text="Ascendent (A→Z / mic→mare)", value=False,
                         variable=self.var_sort_desc,
                         command=lambda: self._sort_by(self.var_sort_col.get(), False)).pack(side="left", padx=6)
        ttk.Radiobutton(sort_bar, text="Descendent (Z→A / mare→mic)", value=True,
                         variable=self.var_sort_desc,
                         command=lambda: self._sort_by(self.var_sort_col.get(), True)).pack(side="left")
        ttk.Label(sort_bar, text="  (sau dă click direct pe antetul unei coloane)", foreground="#666").pack(side="left")

        self._sort_col = "nume"
        self._sort_desc = False

        self.tree = ttk.Treeview(self, columns=self.COLS, show="headings", selectmode="browse")
        for c, h in zip(self.COLS, self.HEAD):
            self.tree.heading(c, text=h, command=lambda col=c: self._sort_by(
                col, not self._sort_desc if col == self._sort_col else False))
            self.tree.column(c, width=105, anchor="center")
        self.tree.column("nume", width=190, anchor="w")
        self.tree.column("inci", width=230, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=6, pady=6)
        self.tree.tag_configure("red", foreground=COLOR_RED)
        self.tree.tag_configure("blue", foreground=COLOR_BLUE)
        self.tree.tag_configure("black", foreground=COLOR_BLACK)

        self.refresh()

    # Coloane cu valori numerice — se sortează valoric, nu alfabetic
    NUMERIC_COLS = ("cost", "stoc", "stoc_min", "sap_naoh", "sap_koh")
    # Corespondența coloană afișată -> coloană reală din tabela SQLite
    COL_TO_DB = {
        "nume": "nume", "categorie": "categorie", "unitate": "unitate",
        "cost": "cost_per_unitate", "stoc": "stoc", "stoc_min": "stoc_minim",
        "sap_naoh": "sap_naoh", "sap_koh": "sap_koh", "inci": "inci",
    }

    def _sort_by(self, col, desc):
        """Sortează lista de materiale după coloana aleasă, ascendent sau
        descendent — alfabetic pentru text (nume, categorie, INCI etc.) sau
        valoric pentru coloanele numerice (cost, stoc, SAP)."""
        self._sort_col = col
        self._sort_desc = desc
        self.var_sort_col.set(col)
        self.var_sort_desc.set(desc)
        # actualizează săgeata de sortare pe antetul coloanei
        for c, h in zip(self.COLS, self.HEAD):
            label = h
            if c == col:
                label += " ▼" if desc else " ▲"
            self.tree.heading(c, text=label)
        self.refresh(order_by=self.COL_TO_DB.get(col, "nume"),
                     numeric=col in self.NUMERIC_COLS, desc=desc)

    def refresh(self, order_by=None, numeric=None, desc=None):
        # fără argumente -> păstrează ultima sortare aleasă de utilizator
        if order_by is None:
            order_by = self.COL_TO_DB.get(self._sort_col, "nume")
            numeric = self._sort_col in self.NUMERIC_COLS
            desc = self._sort_desc
        for row in self.tree.get_children():
            self.tree.delete(row)
        c = self.db.conn.cursor()
        if numeric:
            sql = f"SELECT * FROM materiale ORDER BY {order_by} {'DESC' if desc else 'ASC'}, nume"
        else:
            sql = f"SELECT * FROM materiale ORDER BY {order_by} COLLATE NOCASE {'DESC' if desc else 'ASC'}, nume"
        for m in c.execute(sql):
            tag = row_color(m["stoc"], m["stoc_minim"], m["categorie"])
            self.tree.insert(
                "", "end", iid=m["id"],
                values=(m["nume"], m["categorie"], m["unitate"],
                        f'{m["cost_per_unitate"]:.4f}', f'{m["stoc"]:.2f}',
                        f'{m["stoc_minim"]:.2f}', m["sap_naoh"], m["sap_koh"], m["inci"] or ""),
                tags=(tag,),
            )

    def _selected_id(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def add_material(self):
        MaterialDialog(self, self.db, on_saved=self.refresh)

    def edit_material(self):
        mid = self._selected_id()
        if not mid:
            messagebox.showinfo("Selectează", "Alege un material din listă.")
            return
        MaterialDialog(self, self.db, material_id=mid, on_saved=self.refresh)

    def delete_material(self):
        mid = self._selected_id()
        if not mid:
            return
        if messagebox.askyesno("Confirmare", "Ștergi acest material? (dacă e folosit într-o rețetă, ștergerea va eșua)"):
            try:
                self.db.conn.execute("DELETE FROM materiale WHERE id=?", (mid,))
                self.db.conn.commit()
                self.refresh()
            except sqlite3.IntegrityError:
                messagebox.showerror("Eroare", "Materialul este folosit într-o rețetă și nu poate fi șters.")

    def adjust_stock(self):
        mid = self._selected_id()
        if not mid:
            messagebox.showinfo("Selectează", "Alege un material din listă.")
            return
        cur = self.db.conn.execute("SELECT stoc, nume FROM materiale WHERE id=?", (mid,)).fetchone()
        val = simpledialog.askfloat(
            "Ajustează stoc", f'Stoc nou pentru "{cur["nume"]}" (actual: {cur["stoc"]:.2f}):',
            initialvalue=cur["stoc"]
        )
        if val is not None:
            self.db.conn.execute("UPDATE materiale SET stoc=? WHERE id=?", (val, mid))
            self.db.conn.commit()
            self.refresh()


class MaterialDialog(tk.Toplevel):
    def __init__(self, parent, db, material_id=None, on_saved=None):
        super().__init__(parent)
        self.db = db
        self.material_id = material_id
        self.on_saved = on_saved
        self.title("Material nou" if material_id is None else "Editează material")
        self.resizable(False, False)
        self.grab_set()

        fields = [
            ("nume", "Nume"),
            ("categorie", "Categorie (ulei/acid/alcalin/aditiv/ambalaj)"),
            ("unitate", "Unitate de măsură (g/ml/buc/ore/lunar)"),
            ("cost_per_unitate", "Cost per unitate (RON)"),
            ("stoc", "Stoc curent"),
            ("stoc_minim", "Stoc minim (alertă)"),
            ("sap_naoh", "Valoare SAP - NaOH (0 dacă nu saponifică)"),
            ("sap_koh", "Valoare SAP - KOH (0 dacă nu saponifică)"),
            ("inci", "Denumire INCI"),
        ]
        self.vars = {}
        row = 0
        for key, label in fields:
            ttk.Label(self, text=label).grid(row=row, column=0, sticky="w", padx=8, pady=4)
            v = tk.StringVar()
            ttk.Entry(self, textvariable=v, width=32).grid(row=row, column=1, padx=8, pady=4)
            self.vars[key] = v
            row += 1

        if material_id:
            m = self.db.conn.execute("SELECT * FROM materiale WHERE id=?", (material_id,)).fetchone()
            for key in self.vars:
                self.vars[key].set(m[key])
        else:
            self.vars["categorie"].set("ulei")
            self.vars["unitate"].set("g")
            for k in ("cost_per_unitate", "stoc", "stoc_minim", "sap_naoh", "sap_koh"):
                self.vars[k].set("0")

        btns = ttk.Frame(self)
        btns.grid(row=row, column=0, columnspan=2, pady=10)
        ttk.Button(btns, text="Salvează", command=self.save).pack(side="left", padx=6)
        ttk.Button(btns, text="Anulează", command=self.destroy).pack(side="left")

    def save(self):
        try:
            data = {
                "nume": self.vars["nume"].get().strip(),
                "categorie": self.vars["categorie"].get().strip() or "aditiv",
                "unitate": self.vars["unitate"].get().strip() or "g",
                "cost_per_unitate": float(self.vars["cost_per_unitate"].get() or 0),
                "stoc": float(self.vars["stoc"].get() or 0),
                "stoc_minim": float(self.vars["stoc_minim"].get() or 0),
                "sap_naoh": float(self.vars["sap_naoh"].get() or 0),
                "sap_koh": float(self.vars["sap_koh"].get() or 0),
                "inci": self.vars["inci"].get().strip(),
            }
        except ValueError:
            messagebox.showerror("Eroare", "Verifică valorile numerice introduse.")
            return
        if not data["nume"]:
            messagebox.showerror("Eroare", "Numele este obligatoriu.")
            return

        c = self.db.conn.cursor()
        if self.material_id:
            c.execute(
                "UPDATE materiale SET nume=?, categorie=?, unitate=?, cost_per_unitate=?, "
                "stoc=?, stoc_minim=?, sap_naoh=?, sap_koh=?, inci=? WHERE id=?",
                (*data.values(), self.material_id),
            )
        else:
            c.execute(
                "INSERT INTO materiale (nume, categorie, unitate, cost_per_unitate, stoc, stoc_minim, "
                "sap_naoh, sap_koh, inci) VALUES (:nume,:categorie,:unitate,:cost_per_unitate,:stoc,"
                ":stoc_minim,:sap_naoh,:sap_koh,:inci)",
                data,
            )
        try:
            self.db.conn.commit()
        except sqlite3.IntegrityError:
            messagebox.showerror("Eroare", "Există deja un material cu acest nume.")
            return
        if self.on_saved:
            self.on_saved()
        self.destroy()


# ---------------------------------------------------------------------------
# TAB 2: REȚETE & CALCULATOR DE SAPONIFICARE
# ---------------------------------------------------------------------------
class TabRetete(ttk.Frame):
    def __init__(self, parent, db, tab_materiale):
        super().__init__(parent)
        self.db = db
        self.tab_materiale = tab_materiale
        self.current_reteta_id = None
        self._last_calc = None

        left = ttk.Frame(self)
        left.pack(side="left", fill="y", padx=6, pady=6)
        ttk.Label(left, text="Rețete", font=("", 11, "bold")).pack(anchor="w")
        self.list_retete = tk.Listbox(left, width=28, height=25)
        self.list_retete.pack(fill="y", expand=False)
        self.list_retete.bind("<<ListboxSelect>>", self.on_select)

        btns = ttk.Frame(left)
        btns.pack(fill="x", pady=6)
        ttk.Button(btns, text="+ Rețetă nouă", command=self.new_reteta).pack(fill="x")
        ttk.Button(btns, text="Șterge rețeta", command=self.delete_reteta).pack(fill="x", pady=2)
        ttk.Button(btns, text="🖨 Printează / Fișă tehnică", command=self.print_fisa_tehnica).pack(fill="x", pady=(10, 2))

        right = ttk.Frame(self)
        right.pack(side="left", fill="both", expand=True, padx=6, pady=6)

        header = ttk.Frame(right)
        header.pack(fill="x")
        ttk.Label(header, text="Nume:").grid(row=0, column=0, sticky="w")
        self.var_nume = tk.StringVar()
        ttk.Entry(header, textvariable=self.var_nume, width=25).grid(row=0, column=1, padx=4)
        ttk.Label(header, text="Tip:").grid(row=0, column=2, sticky="w")
        self.var_tip = tk.StringVar(value="sapun")
        ttk.Combobox(header, textvariable=self.var_tip, values=["sapun", "sampon"], width=10, state="readonly").grid(row=0, column=3, padx=4)

        ttk.Label(header, text="Superfat %:").grid(row=1, column=0, sticky="w", pady=4)
        self.var_superfat = tk.StringVar(value="5")
        ttk.Entry(header, textvariable=self.var_superfat, width=8).grid(row=1, column=1, sticky="w")
        ttk.Label(header, text="Apă % din uleiuri:").grid(row=1, column=2, sticky="w")
        self.var_apa = tk.StringVar(value="38")
        ttk.Entry(header, textvariable=self.var_apa, width=8).grid(row=1, column=3, sticky="w")

        ttk.Label(header, text="Bucăți rezultate din rețetă:").grid(row=2, column=0, sticky="w", columnspan=2)
        self.var_bucati = tk.StringVar(value="1")
        ttk.Entry(header, textvariable=self.var_bucati, width=8).grid(row=2, column=2, sticky="w")

        ttk.Label(header, text="Puritate alcalin comercial (%):").grid(row=3, column=0, sticky="w", pady=4, columnspan=2)
        self.var_puritate = tk.StringVar(value="99")
        ttk.Spinbox(header, from_=90, to=99, increment=1, textvariable=self.var_puritate, width=6,
                    state="readonly", command=self.recalculate).grid(row=3, column=2, sticky="w")
        ttk.Label(header, text="(NaOH/KOH din comerț au de regulă 90–99% puritate; restul e apă/impurități).",
                  foreground="#666").grid(row=4, column=0, columnspan=4, sticky="w")

        ttk.Label(header, text="Adaos comercial la preț (%):").grid(row=5, column=0, sticky="w", pady=4, columnspan=2)
        self.var_adaos = tk.StringVar(value="200")
        ttk.Spinbox(header, from_=30, to=200, increment=5, textvariable=self.var_adaos, width=6,
                    command=self.recalculate).grid(row=5, column=2, sticky="w")
        ttk.Label(header, text="(preț vânzare = cost/bucată × (1 + adaos/100); interval permis 30%–200%).",
                  foreground="#666").grid(row=6, column=0, columnspan=4, sticky="w")

        ttk.Button(header, text="Salvează rețeta", command=self.save_reteta).grid(row=0, column=4, rowspan=3, padx=10)

        # ingrediente
        ing_frame = ttk.LabelFrame(right, text="Ingrediente (uleiuri, alcalini, acizi, aditivi)")
        ing_frame.pack(fill="both", expand=True, pady=8)

        add_row = ttk.Frame(ing_frame)
        add_row.pack(fill="x", padx=4, pady=4)
        ttk.Label(add_row, text="Material:").pack(side="left")
        self.var_mat = tk.StringVar()
        self.combo_mat = ttk.Combobox(add_row, textvariable=self.var_mat, state="normal", width=32)
        self.combo_mat.pack(side="left", padx=4)
        self.combo_mat.bind("<KeyRelease>", self._filter_material_combo)
        self.combo_mat.bind("<<ComboboxSelected>>", lambda e: self.combo_mat.icursor("end"))
        ttk.Label(add_row, text="(tastează primele litere pentru a filtra lista)", foreground="#666").pack(side="left", padx=(0, 8))
        ttk.Label(add_row, text="Cantitate:").pack(side="left")
        self.var_cant = tk.StringVar()
        ttk.Entry(add_row, textvariable=self.var_cant, width=10).pack(side="left", padx=4)
        ttk.Button(add_row, text="Adaugă în rețetă", command=self.add_ingredient).pack(side="left", padx=6)

        self.tree_ing = ttk.Treeview(ing_frame, columns=("mat", "cant", "u", "cost", "inci"), show="headings", height=8)
        for c, h, w in (("mat", "Material", 200), ("cant", "Cantitate", 90), ("u", "U.M.", 55),
                        ("cost", "Cost (RON)", 90), ("inci", "INCI", 230)):
            self.tree_ing.heading(c, text=h)
            self.tree_ing.column(c, width=w, anchor="center" if c not in ("mat", "inci") else "w")
        self.tree_ing.pack(fill="both", expand=True, padx=4, pady=4)
        self.tree_ing.tag_configure("red", foreground=COLOR_RED)
        self.tree_ing.tag_configure("blue", foreground=COLOR_BLUE)
        self.tree_ing.tag_configure("black", foreground=COLOR_BLACK)
        ttk.Button(ing_frame, text="Șterge ingredient selectat", command=self.remove_ingredient).pack(anchor="e", padx=4, pady=2)

        # rezultate calcul
        calc_frame = ttk.LabelFrame(right, text="Calculator saponificare & cost")
        calc_frame.pack(fill="x", pady=6)
        self.lbl_naoh = ttk.Label(calc_frame, text="NaOH necesar: -")
        self.lbl_naoh.grid(row=0, column=0, sticky="w", padx=8, pady=2)
        self.lbl_koh = ttk.Label(calc_frame, text="KOH necesar: -")
        self.lbl_koh.grid(row=0, column=1, sticky="w", padx=8, pady=2)
        self.lbl_apa = ttk.Label(calc_frame, text="Apă necesară: -")
        self.lbl_apa.grid(row=1, column=0, sticky="w", padx=8, pady=2)
        self.lbl_alcalin_comercial = ttk.Label(calc_frame, text="Alcalin comercial necesar (cu puritate): -")
        self.lbl_alcalin_comercial.grid(row=1, column=1, sticky="w", padx=8, pady=2)
        self.lbl_cost_total = ttk.Label(calc_frame, text="Cost total lot: -", font=("", 10, "bold"))
        self.lbl_cost_total.grid(row=2, column=0, sticky="w", padx=8, pady=2)
        self.lbl_cost_buc = ttk.Label(calc_frame, text="Cost per bucată: -", font=("", 10, "bold"))
        self.lbl_cost_buc.grid(row=2, column=1, sticky="w", padx=8, pady=2)
        self.lbl_pret_vanzare = ttk.Label(calc_frame, text="Preț vânzare recomandat: -",
                                           font=("", 10, "bold"), foreground="#0a6b2c")
        self.lbl_pret_vanzare.grid(row=3, column=0, columnspan=2, sticky="w", padx=8, pady=2)
        self.lbl_cantitate_totala = ttk.Label(
            calc_frame, text="Cantitate totală produs/lot: -",
            font=("", 10, "bold"), foreground="#1a4d80",
        )
        self.lbl_cantitate_totala.grid(row=4, column=0, columnspan=2, sticky="w", padx=8, pady=2)
        ttk.Label(
            calc_frame,
            text="(ignoră materialele cu U.M. „buc”, „ore” sau „lunar” — ambalaje, manoperă, costuri fixe.)",
            foreground="#666",
        ).grid(row=5, column=0, columnspan=2, sticky="w", padx=8)

        ttk.Button(right, text="Recalculează", command=self.recalculate).pack(anchor="w", pady=4)

        self.refresh_list()
        self.refresh_material_combo()

    # -- data helpers --
    def refresh_material_combo(self):
        mats = self.db.conn.execute("SELECT id, nume FROM materiale ORDER BY nume").fetchall()
        self._mat_map = {m["nume"]: m["id"] for m in mats}
        self._mat_names_all = list(self._mat_map.keys())
        self.combo_mat["values"] = self._mat_names_all

    def _filter_material_combo(self, event=None):
        """Filtrează lista din combobox-ul de materiale pe măsură ce se tastează,
        pentru selecție rapidă după primele litere din denumire (ex: 'coc' ->
        toate materialele care încep cu 'coc', indiferent de diacritice/majuscule).
        Tastele de navigare (săgeți, Enter, Tab, Escape) nu declanșează filtrarea."""
        if event is not None and event.keysym in (
            "Up", "Down", "Left", "Right", "Return", "Tab", "Escape",
            "Shift_L", "Shift_R", "Control_L", "Control_R",
        ):
            return
        text = _norm(self.var_mat.get().strip())
        if not text:
            filtrate = self._mat_names_all
        else:
            # întâi potriviri "începe cu" (cele mai relevante), apoi "conține"
            incepe_cu = [n for n in self._mat_names_all if _norm(n).startswith(text)]
            contine = [n for n in self._mat_names_all if text in _norm(n) and n not in incepe_cu]
            filtrate = incepe_cu + contine
        self.combo_mat["values"] = filtrate
        # redeschide lista derulantă pentru a arăta rezultatele filtrate pe loc
        try:
            self.combo_mat.tk.call("ttk::combobox::Post", self.combo_mat)
            self.combo_mat.focus_set()
            self.combo_mat.icursor("end")
        except Exception:
            pass

    def refresh_list(self):
        self.list_retete.delete(0, "end")
        self._reteta_ids = []
        for r in self.db.conn.execute("SELECT id, nume FROM retete ORDER BY nume"):
            self.list_retete.insert("end", r["nume"])
            self._reteta_ids.append(r["id"])

    def on_select(self, event=None):
        sel = self.list_retete.curselection()
        if not sel:
            return
        rid = self._reteta_ids[sel[0]]
        self.load_reteta(rid)

    def load_reteta(self, rid):
        self.current_reteta_id = rid
        r = self.db.conn.execute("SELECT * FROM retete WHERE id=?", (rid,)).fetchone()
        self.var_nume.set(r["nume"])
        self.var_tip.set(r["tip"])
        self.var_superfat.set(str(r["superfat"]))
        self.var_apa.set(str(r["apa_procent"]))
        self.var_bucati.set(str(r["bucati_rezultate"]))
        self.var_puritate.set(str(int(r["puritate_alcalin"])))
        self.var_adaos.set(str(r["adaos_procent"]))
        self.refresh_ingredients()
        self.recalculate()

    def refresh_ingredients(self):
        for row in self.tree_ing.get_children():
            self.tree_ing.delete(row)
        if not self.current_reteta_id:
            return
        q = """SELECT ri.id, m.nume, ri.cantitate, m.unitate, m.cost_per_unitate, m.inci, m.categorie,
                      m.stoc, m.stoc_minim
               FROM reteta_ingrediente ri JOIN materiale m ON ri.material_id = m.id
               WHERE ri.reteta_id=?"""
        for row in self.db.conn.execute(q, (self.current_reteta_id,)):
            cost = row["cantitate"] * row["cost_per_unitate"]
            tag = row_color(row["stoc"], row["stoc_minim"], row["categorie"])
            self.tree_ing.insert("", "end", iid=row["id"],
                                  values=(row["nume"], row["cantitate"], row["unitate"], f"{cost:.2f}", row["inci"] or ""),
                                  tags=(tag,))

    def new_reteta(self):
        self.current_reteta_id = None
        self.var_nume.set("Rețetă nouă")
        self.var_tip.set("sapun")
        self.var_superfat.set("5")
        self.var_apa.set("38")
        self.var_bucati.set("1")
        self.var_puritate.set("99")
        self.var_adaos.set("200")
        self.refresh_ingredients()
        for l in (self.lbl_naoh, self.lbl_koh, self.lbl_apa, self.lbl_alcalin_comercial,
                  self.lbl_cost_total, self.lbl_cost_buc, self.lbl_pret_vanzare,
                  self.lbl_cantitate_totala):
            l.config(text=l.cget("text").split(":")[0] + ": -")

    def save_reteta(self):
        nume = self.var_nume.get().strip()
        if not nume:
            messagebox.showerror("Eroare", "Numele rețetei este obligatoriu.")
            return
        try:
            superfat = float(self.var_superfat.get())
            apa = float(self.var_apa.get())
            bucati = float(self.var_bucati.get())
            puritate = float(self.var_puritate.get())
            adaos = float(self.var_adaos.get())
        except ValueError:
            messagebox.showerror("Eroare", "Superfat / apă / bucăți / puritate / adaos trebuie să fie numere.")
            return
        if not (90 <= puritate <= 99):
            messagebox.showerror("Eroare", "Puritatea alcalinului trebuie să fie între 90% și 99%.")
            return
        if not (30 <= adaos <= 200):
            messagebox.showerror("Eroare", "Adaosul comercial trebuie să fie între 30% și 200%.")
            return

        c = self.db.conn.cursor()
        if self.current_reteta_id:
            c.execute("UPDATE retete SET nume=?, tip=?, superfat=?, apa_procent=?, bucati_rezultate=?, "
                      "puritate_alcalin=?, adaos_procent=? WHERE id=?",
                      (nume, self.var_tip.get(), superfat, apa, bucati, puritate, adaos, self.current_reteta_id))
        else:
            try:
                c.execute("INSERT INTO retete (nume, tip, superfat, apa_procent, bucati_rezultate, "
                          "puritate_alcalin, adaos_procent) VALUES (?,?,?,?,?,?,?)",
                          (nume, self.var_tip.get(), superfat, apa, bucati, puritate, adaos))
            except sqlite3.IntegrityError:
                messagebox.showerror("Eroare", "Există deja o rețetă cu acest nume.")
                return
            self.current_reteta_id = c.lastrowid
        self.db.conn.commit()
        self.refresh_list()
        self.recalculate()
        if messagebox.askyesno("Salvat", "Rețeta a fost salvată.\n\nGenerezi acum fișa tehnică / o printezi?"):
            self.print_fisa_tehnica()

    def delete_reteta(self):
        if not self.current_reteta_id:
            return
        if messagebox.askyesno("Confirmare", "Ștergi această rețetă și ingredientele ei?"):
            self.db.conn.execute("DELETE FROM retete WHERE id=?", (self.current_reteta_id,))
            self.db.conn.commit()
            self.current_reteta_id = None
            self.refresh_list()
            self.new_reteta()

    def add_ingredient(self):
        if not self.current_reteta_id:
            messagebox.showinfo("Salvează întâi", "Salvează rețeta înainte de a adăuga ingrediente.")
            return
        nume_mat = self.var_mat.get()
        if nume_mat not in self._mat_map:
            messagebox.showinfo("Selectează", "Alege un material din listă.")
            return
        try:
            cant = float(self.var_cant.get())
        except ValueError:
            messagebox.showerror("Eroare", "Cantitatea trebuie să fie un număr.")
            return
        self.db.conn.execute("INSERT INTO reteta_ingrediente (reteta_id, material_id, cantitate) VALUES (?,?,?)",
                             (self.current_reteta_id, self._mat_map[nume_mat], cant))
        self.db.conn.commit()
        self.var_cant.set("")
        self.refresh_ingredients()
        self.recalculate()

    def remove_ingredient(self):
        sel = self.tree_ing.selection()
        if not sel:
            return
        self.db.conn.execute("DELETE FROM reteta_ingrediente WHERE id=?", (int(sel[0]),))
        self.db.conn.commit()
        self.refresh_ingredients()
        self.recalculate()

    def recalculate(self):
        if not self.current_reteta_id:
            return
        q = """SELECT m.categorie, m.unitate, m.sap_naoh, m.sap_koh, m.cost_per_unitate, ri.cantitate
               FROM reteta_ingrediente ri JOIN materiale m ON ri.material_id = m.id
               WHERE ri.reteta_id=?"""
        rows = self.db.conn.execute(q, (self.current_reteta_id,)).fetchall()

        try:
            superfat = float(self.var_superfat.get())
            apa_pct = float(self.var_apa.get())
            bucati = float(self.var_bucati.get()) or 1
            puritate = float(self.var_puritate.get())
            adaos = float(self.var_adaos.get())
        except ValueError:
            return
        puritate = min(max(puritate, 90), 99)
        adaos = min(max(adaos, 30), 200)

        total_ulei = 0.0
        naoh_pur = 0.0
        koh_pur = 0.0
        naoh_consumat_acizi = 0.0
        koh_consumat_acizi = 0.0
        cost_total = 0.0
        # Cantitatea fizică totală a lotului — fără materialele în "buc"/"ore"/"lunar"
        # (ambalaje, manoperă, costuri fixe lunare), care nu contribuie la greutatea produsului.
        cantitate_totala_ingrediente = 0.0
        for r in rows:
            cost_total += r["cantitate"] * r["cost_per_unitate"]
            if r["unitate"] not in UM_EXCLUSE_DIN_CANTITATE:
                cantitate_totala_ingrediente += r["cantitate"]
            if r["categorie"] == "ulei":
                total_ulei += r["cantitate"]
                naoh_pur += r["cantitate"] * r["sap_naoh"]
                koh_pur += r["cantitate"] * r["sap_koh"]
            elif r["categorie"] == "acid":
                naoh_consumat_acizi += r["cantitate"] * r["sap_naoh"]
                koh_consumat_acizi += r["cantitate"] * r["sap_koh"]

        factor_superfat = 1 - (superfat / 100.0)
        naoh_necesar = naoh_pur * factor_superfat + naoh_consumat_acizi
        koh_necesar = koh_pur * factor_superfat + koh_consumat_acizi
        apa_necesara = total_ulei * (apa_pct / 100.0)

        alcalin_nume = "Sodă caustică (NaOH)" if self.var_tip.get() == "sapun" else "Hidroxid de potasiu (KOH)"
        alcalin_row = self.db.conn.execute("SELECT cost_per_unitate FROM materiale WHERE nume=?", (alcalin_nume,)).fetchone()
        cost_alcalin_unit = alcalin_row["cost_per_unitate"] if alcalin_row else 0
        necesar_alcalin_pur = naoh_necesar if self.var_tip.get() == "sapun" else koh_necesar
        necesar_alcalin_comercial = necesar_alcalin_pur / (puritate / 100.0) if puritate > 0 else necesar_alcalin_pur
        cost_total += necesar_alcalin_comercial * cost_alcalin_unit

        nota_acid = f" (din care {naoh_consumat_acizi:.2f}g consumat de acizi)" if naoh_consumat_acizi else ""
        self.lbl_naoh.config(text=f"NaOH necesar (pur): {naoh_necesar:.2f} g{nota_acid}")
        self.lbl_koh.config(text=f"KOH necesar (pur): {koh_necesar:.2f} g")
        self.lbl_apa.config(text=f"Apă necesară: {apa_necesara:.2f} g")
        self.lbl_alcalin_comercial.config(
            text=f"Alcalin comercial necesar (puritate {puritate:.0f}%): {necesar_alcalin_comercial:.2f} g"
        )

        cost_buc = cost_total / bucati
        pret_vanzare_buc = cost_buc * (1 + adaos / 100.0)
        self.lbl_cost_total.config(text=f"Cost total lot: {cost_total:.2f} RON")
        self.lbl_cost_buc.config(text=f"Cost per bucată: {cost_buc:.2f} RON")
        self.lbl_pret_vanzare.config(
            text=f"Preț vânzare recomandat (adaos {adaos:.0f}%): {pret_vanzare_buc:.2f} RON / bucată"
        )

        cantitate_totala = cantitate_totala_ingrediente + apa_necesara + necesar_alcalin_comercial
        cantitate_totala_buc = cantitate_totala / bucati if bucati else cantitate_totala
        self.lbl_cantitate_totala.config(
            text=f"Cantitate totală produs/lot: {cantitate_totala:.2f} g "
                 f"({cantitate_totala_buc:.2f} g/bucată)"
        )

        self._last_calc = {
            "cost_total": cost_total,
            "cost_buc": cost_buc,
            "pret_vanzare_buc": pret_vanzare_buc,
            "adaos_procent": adaos,
            "bucati": bucati,
            "puritate_alcalin": puritate,
            "necesar_alcalin_pur": necesar_alcalin_pur,
            "necesar_alcalin_comercial": necesar_alcalin_comercial,
            "cantitate_totala": cantitate_totala,
            "naoh_necesar": naoh_necesar,
            "koh_necesar": koh_necesar,
            "apa_necesara": apa_necesara,
            "superfat": superfat,
            "apa_pct": apa_pct,
        }

    # -------------------------------------------------------------
    # PRINTARE / FIȘĂ TEHNICĂ
    # -------------------------------------------------------------
    def print_fisa_tehnica(self):
        if not self.current_reteta_id:
            messagebox.showinfo("Selectează", "Alege sau salvează întâi o rețetă.")
            return
        self.recalculate()
        calc = self._last_calc
        if not calc:
            messagebox.showerror("Eroare", "Nu am putut calcula rețeta.")
            return

        nume = self.var_nume.get().strip()
        tip = "Săpun" if self.var_tip.get() == "sapun" else "Șampon"
        alcalin_folosit = "NaOH (sodă caustică)" if self.var_tip.get() == "sapun" else "KOH (hidroxid de potasiu)"

        q = """SELECT m.nume, ri.cantitate, m.unitate, m.inci, m.categorie
               FROM reteta_ingrediente ri JOIN materiale m ON ri.material_id = m.id
               WHERE ri.reteta_id=? ORDER BY m.categorie, ri.cantitate DESC"""
        ingr_toate = self.db.conn.execute(q, (self.current_reteta_id,)).fetchall()
        # La printare, se elimină materialele cu U.M. „buc”, „ore” sau „lunar”
        # (ambalaje, manoperă, costuri fixe lunare) — nu sunt ingrediente reale
        # ale produsului și nu au sens pe o etichetă INCI sau într-o fișă de rețetă.
        ingr = [r for r in ingr_toate if r["unitate"] not in UM_EXCLUSE_DIN_CANTITATE]

        greutate_ref = sum(r["cantitate"] for r in ingr) or 1

        randuri_html = []
        for r in ingr:
            procent = r["cantitate"] / greutate_ref * 100
            randuri_html.append(
                f"<tr><td>{html_lib.escape(r['nume'])}</td>"
                f"<td class='inci'>{html_lib.escape(r['inci'] or '—')}</td>"
                f"<td class='num'>{r['cantitate']:g} {html_lib.escape(r['unitate'])}</td>"
                f"<td class='num'>{procent:.1f}%</td></tr>"
            )

        # -------------------------------------------------------------
        # ETICHETĂ INCI — listă unică de denumiri INCI, în ordine
        # descrescătoare a cantității (convenția de etichetare cosmetică).
        # Apa și alcalinul (NaOH/KOH) sunt incluse cu denumirea lor INCI
        # standard; se adaugă o notă despre saponificare. Materialele cu
        # U.M. „buc”/„ore”/„lunar” (ambalaje, manoperă, costuri fixe) sunt
        # deja excluse din `ingr` mai sus.
        # -------------------------------------------------------------
        inci_cantitati = {}
        for r in ingr:
            nume_inci = r["inci"] or r["nume"]
            inci_cantitati[nume_inci] = inci_cantitati.get(nume_inci, 0) + r["cantitate"]
        if calc["apa_necesara"] > 0:
            inci_cantitati["Aqua"] = inci_cantitati.get("Aqua", 0) + calc["apa_necesara"]
        if calc["necesar_alcalin_comercial"] > 0:
            nume_alcalin_inci = "Sodium Hydroxide" if self.var_tip.get() == "sapun" else "Potassium Hydroxide"
            inci_cantitati[nume_alcalin_inci] = inci_cantitati.get(nume_alcalin_inci, 0) + calc["necesar_alcalin_comercial"]

        inci_ordonat = sorted(inci_cantitati.items(), key=lambda kv: kv[1], reverse=True)
        eticheta_inci_text = ", ".join(nume for nume, _ in inci_ordonat)
        eticheta_inci_html = ", ".join(html_lib.escape(nume) for nume, _ in inci_ordonat)

        # -------------------------------------------------------------
        # CARACTERISTICI TEORETICE TEHNICE — pe baza profilului de acizi
        # grași al uleiurilor/unturilor din rețetă (categoria 'ulei').
        # -------------------------------------------------------------
        oil_rows = [(r["nume"], r["cantitate"]) for r in ingr if r["categorie"] == "ulei"]
        calitati = soap_qualities(oil_rows)
        randuri_calitati_html = ""
        nota_excluse_html = ""
        if calitati:
            excluse = calitati.pop("_excluse", [])
            linii = []
            for eticheta, valoare in calitati.items():
                lo, hi = RECOMMENDED_RANGES.get(eticheta, (None, None))
                in_range = (lo is not None) and (lo <= valoare <= hi)
                interval_txt = f"{lo:.0f}–{hi:.0f}" if lo is not None else "—"
                clasa = "ok" if in_range else "atentie"
                linii.append(
                    f"<tr><td>{html_lib.escape(eticheta)}</td>"
                    f"<td class='num'>{valoare:.1f}</td>"
                    f"<td class='num'>{interval_txt}</td>"
                    f"<td class='{clasa}'>{'în interval' if lo is None else ('✔ în interval' if in_range else '⚠ în afara intervalului')}</td></tr>"
                )
            randuri_calitati_html = "".join(linii)
            if excluse:
                nota_excluse_html = (
                    "<p class='note-mic'>Notă: nu au fost incluse în acest calcul (lipsă profil de acizi grași "
                    "cunoscut — de regulă uleiuri esențiale/aditivi aromatici, nu uleiuri de bază): "
                    f"{html_lib.escape(', '.join(excluse))}.</p>"
                )
        else:
            randuri_calitati_html = "<tr><td colspan='4'>Nu există suficiente date (uleiuri cu profil cunoscut) pentru acest calcul.</td></tr>"

        data_gen = datetime.now().strftime("%d.%m.%Y %H:%M")

        html_doc = f"""<!DOCTYPE html>
<html lang="ro">
<head>
<meta charset="utf-8">
<title>Fișă tehnică — {html_lib.escape(nume)}</title>
<style>
  @media print {{ @page {{ margin: 16mm; }} }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color:#22221c; margin:0; padding:28px 36px; }}
  h1 {{ font-size:22px; margin:0 0 2px; }}
  .subtitle {{ color:#6b6a5e; font-size:12.5px; margin-bottom:18px; }}
  .brand {{ font-size:11px; letter-spacing:0.12em; text-transform:uppercase; color:#a9803d; margin-bottom:4px; }}
  h2 {{ font-size:14.5px; text-transform:uppercase; letter-spacing:0.04em; color:#6f7d45;
        border-bottom:1px solid #dcd7c6; padding-bottom:4px; margin-top:26px; }}
  table {{ width:100%; border-collapse:collapse; margin-top:8px; font-size:13px; }}
  th, td {{ text-align:left; padding:6px 8px; border-bottom:1px solid #e6e2d4; }}
  th {{ background:#f2efe4; font-size:11.5px; text-transform:uppercase; letter-spacing:0.03em; color:#6b6a5e; }}
  td.num {{ text-align:right; font-variant-numeric: tabular-nums; }}
  td.inci {{ font-style:italic; color:#555; }}
  .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:6px 24px; font-size:13px; margin-top:10px; }}
  .grid div b {{ color:#333; }}
  .price {{ font-size:17px; font-weight:700; color:#0a6b2c; margin-top:10px; }}
  .safety {{ background:#f4e0d6; border:1px solid #e3b79c; color:#7a2e12; border-radius:8px;
             padding:10px 14px; font-size:12.5px; margin-top:22px; }}
  .footer {{ margin-top:30px; font-size:11px; color:#999; text-align:center; }}
  .badge {{ display:inline-block; background:#6f7d45; color:#fff; font-size:11px; padding:2px 9px;
            border-radius:12px; margin-left:8px; vertical-align:middle; }}
  .inci-label {{ background:#f2efe4; border:1px solid #dcd7c6; border-radius:8px; padding:12px 14px;
                 font-size:12.5px; line-height:1.6; margin-top:8px; }}
  .inci-label b {{ display:block; font-size:11px; text-transform:uppercase; letter-spacing:0.05em;
                    color:#6b6a5e; margin-bottom:4px; }}
  td.ok {{ color:#0a6b2c; text-align:center; font-size:12px; }}
  td.atentie {{ color:#b06b00; text-align:center; font-size:12px; }}
  .note-mic {{ font-size:11px; color:#888; margin-top:6px; }}
</style>
</head>
<body>
  <div class="brand">Belle Savon — Atelier</div>
  <h1>Fișă tehnică: {html_lib.escape(nume)} <span class="badge">{html_lib.escape(tip)}</span></h1>
  <div class="subtitle">Generată automat la {data_gen} · document intern de producție</div>

  <h2>Ingrediente (ordine descrescătoare aproximativă — recomandat pentru etichetă INCI)</h2>
  <table>
    <thead><tr><th>Material</th><th>INCI</th><th>Cantitate</th><th>% din greutate</th></tr></thead>
    <tbody>{"".join(randuri_html)}</tbody>
  </table>

  <h2>Etichetă INCI (ordine descrescătoare)</h2>
  <div class="inci-label">
    <b>Ingredients / Compoziție</b>
    {eticheta_inci_html}
  </div>
  <p class="note-mic">Notă: leșia (NaOH/KOH) reacționează complet cu uleiurile în procesul de saponificare;
  pe eticheta finală a unui săpun matur, denumirea corectă a uleiurilor saponificate este de forma
  „Sodium [Ulei]ate” (ex. Sodium Olivate), nu numele uleiului brut sau al hidroxidului — verificați și
  adaptați eticheta finală conform reglementărilor cosmetice aplicabile înainte de comercializare.</p>

  <h2>Caracteristici teoretice tehnice ale săpunului</h2>
  <table>
    <thead><tr><th>Caracteristică</th><th>Valoare calculată</th><th>Interval recomandat</th><th>Status</th></tr></thead>
    <tbody>{randuri_calitati_html}</tbody>
  </table>
  {nota_excluse_html}
  <p class="note-mic">Valorile sunt teoretice, calculate din profilul mediu de acizi grași al uleiurilor
  din rețetă (surse de referință din industrie) și pot varia ±5–10% față de un lot real, în funcție de
  furnizor și puritatea materiilor prime.</p>

  <h2>Parametri rețetă & saponificare</h2>
  <div class="grid">
    <div><b>Tip produs:</b> {html_lib.escape(tip)}</div>
    <div><b>Alcalin folosit:</b> {html_lib.escape(alcalin_folosit)}</div>
    <div><b>Superfat / suprăgrăsare:</b> {calc['superfat']:.1f}%</div>
    <div><b>Apă (% din uleiuri):</b> {calc['apa_pct']:.1f}%</div>
    <div><b>NaOH necesar (pur):</b> {calc['naoh_necesar']:.2f} g</div>
    <div><b>KOH necesar (pur):</b> {calc['koh_necesar']:.2f} g</div>
    <div><b>Apă necesară (leșie):</b> {calc['apa_necesara']:.2f} g</div>
    <div><b>Puritate alcalin comercial:</b> {calc['puritate_alcalin']:.0f}%</div>
    <div><b>Alcalin comercial necesar:</b> {calc['necesar_alcalin_comercial']:.2f} g</div>
    <div><b>Bucăți rezultate din lot:</b> {calc['bucati']:.0f}</div>
    <div><b>Cantitate totală lot:</b> {calc['cantitate_totala']:.2f} g</div>
    <div><b>Cantitate / bucată:</b> {(calc['cantitate_totala']/calc['bucati'] if calc['bucati'] else 0):.2f} g</div>
  </div>

  <h2>Cost & preț de vânzare</h2>
  <div class="grid">
    <div><b>Cost total lot:</b> {calc['cost_total']:.2f} RON</div>
    <div><b>Cost per bucată:</b> {calc['cost_buc']:.2f} RON</div>
    <div><b>Adaos comercial:</b> {calc['adaos_procent']:.0f}%</div>
    <div class="price">Preț vânzare recomandat: {calc['pret_vanzare_buc']:.2f} RON / bucată</div>
  </div>

  <h2>Note de maturare & manipulare</h2>
  <div class="grid">
    <div><b>Timp de maturare (cure):</b> minimum 4–6 săptămâni la loc uscat și aerisit.</div>
    <div><b>pH final:</b> se verifică înainte de vânzare (recomandat 8–10 pentru săpun cald-la-rece).</div>
  </div>

  <div class="safety">
    ⚠ <b>Siguranță:</b> se toarnă întotdeauna alcalinul (NaOH/KOH) în lichid, niciodată invers.
    Se lucrează cu mănuși, ochelari de protecție și în spațiu ventilat. Valorile SAP sunt referințe
    standard de industrie și pot varia ±5% în funcție de furnizor/lot de ulei — verificați mereu cu un
    al doilea calculator SAP înainte de amestec.
  </div>

  <div class="footer">Document generat de BELLESAVON STUDIO — pentru uz intern de producție.</div>

<script>
  window.onload = function() {{ window.print(); }};
</script>
</body>
</html>"""

        os.makedirs(PRINT_DIR, exist_ok=True)
        safe_name = re.sub(r"[^\w\-]+", "_", nume).strip("_") or "reteta"
        fname = f"fisa_tehnica_{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        fpath = os.path.join(PRINT_DIR, fname)
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(html_doc)

        try:
            webbrowser.open("file://" + os.path.abspath(fpath))
        except Exception:
            pass
        messagebox.showinfo(
            "Fișă tehnică generată",
            f"Fișa tehnică a fost salvată la:\n{fpath}\n\n"
            "S-a deschis în browser cu dialogul de printare pornit automat "
            "(dacă browserul implicit e disponibil)."
        )


# ---------------------------------------------------------------------------
# TAB 3: PRODUCȚIE (înregistrare lot -> scade din inventar)
# ---------------------------------------------------------------------------
class TabProductie(ttk.Frame):
    def __init__(self, parent, db, tab_retete):
        super().__init__(parent)
        self.db = db
        self.tab_retete = tab_retete

        top = ttk.Frame(self)
        top.pack(fill="x", padx=6, pady=6)
        ttk.Label(top, text="Rețetă:").pack(side="left")
        self.var_reteta = tk.StringVar()
        self.combo = ttk.Combobox(top, textvariable=self.var_reteta, state="readonly", width=30)
        self.combo.pack(side="left", padx=4)
        ttk.Button(top, text="Înregistrează lot produs (scade stocul)", command=self.produce).pack(side="left", padx=10)
        ttk.Button(top, text="Reîmprospătează", command=self.refresh).pack(side="left")
        ttk.Button(top, text="Anulează lotul selectat (restaurează stocul)",
                   command=self.cancel_lot).pack(side="left", padx=10)

        self.tree = ttk.Treeview(
            self, columns=("data", "reteta", "bucati", "cantitate_totala", "cost_total", "cost_buc", "pret_vanzare"),
            show="headings"
        )
        for c, h in zip(
            ("data", "reteta", "bucati", "cantitate_totala", "cost_total", "cost_buc", "pret_vanzare"),
            ("Data", "Rețetă", "Bucăți", "Cantitate totală (g)", "Cost total (RON)", "Cost/bucată (RON)",
             "Preț vânzare recomandat"),
        ):
            self.tree.heading(c, text=h)
            self.tree.column(c, anchor="center", width=140)
        self.tree.pack(fill="both", expand=True, padx=6, pady=6)
        ttk.Label(self, text="Preț vânzare = cost/bucată × (1 + adaos/100). Adaosul se setează per rețetă (30%–200%), la tabul Rețete.",
                  foreground="#666").pack(anchor="w", padx=6)

        self.refresh()

    def refresh(self):
        retete = self.db.conn.execute("SELECT id, nume FROM retete ORDER BY nume").fetchall()
        self._reteta_map = {r["nume"]: r["id"] for r in retete}
        self.combo["values"] = list(self._reteta_map.keys())

        for row in self.tree.get_children():
            self.tree.delete(row)
        q = """SELECT p.id, p.data, r.nume, p.bucati, p.cantitate_totala, p.cost_total, p.cost_pe_bucata,
                      p.adaos_procent, p.pret_vanzare_buc
               FROM productie p JOIN retete r ON p.reteta_id = r.id ORDER BY p.data DESC"""
        for row in self.db.conn.execute(q):
            self.tree.insert(
                "", "end", iid=row["id"],
                values=(row["data"], row["nume"], row["bucati"], f'{row["cantitate_totala"]:.2f}',
                        f'{row["cost_total"]:.2f}', f'{row["cost_pe_bucata"]:.2f}',
                        f'{row["pret_vanzare_buc"]:.2f} (adaos {row["adaos_procent"]:.0f}%)'),
            )

    def produce(self):
        nume = self.var_reteta.get()
        if nume not in self._reteta_map:
            messagebox.showinfo("Selectează", "Alege o rețetă.")
            return
        rid = self._reteta_map[nume]

        q = """SELECT ri.material_id, ri.cantitate, m.nume, m.stoc, m.categorie
               FROM reteta_ingrediente ri JOIN materiale m ON ri.material_id = m.id
               WHERE ri.reteta_id=?"""
        ingr = self.db.conn.execute(q, (rid,)).fetchall()
        insuficiente = [i["nume"] for i in ingr if i["stoc"] < i["cantitate"]]
        if insuficiente:
            if not messagebox.askyesno(
                "Stoc insuficient",
                "Stoc insuficient pentru: " + ", ".join(insuficiente) + ".\nContinui oricum (stocul poate deveni negativ)?"
            ):
                return

        self.tab_retete.load_reteta(rid)
        self.tab_retete.recalculate()
        calc = getattr(self.tab_retete, "_last_calc", None)
        if not calc:
            messagebox.showerror("Eroare", "Nu am putut calcula costul rețetei.")
            return

        for i in ingr:
            self.db.conn.execute("UPDATE materiale SET stoc = stoc - ? WHERE id=?", (i["cantitate"], i["material_id"]))

        cur = self.db.conn.execute(
            "INSERT INTO productie (reteta_id, data, bucati, cost_total, cost_pe_bucata, "
            "adaos_procent, pret_vanzare_buc, cantitate_totala) VALUES (?,?,?,?,?,?,?,?)",
            (rid, datetime.now().strftime("%Y-%m-%d %H:%M"), calc["bucati"], calc["cost_total"],
             calc["cost_buc"], calc["adaos_procent"], calc["pret_vanzare_buc"], calc["cantitate_totala"]),
        )
        productie_id = cur.lastrowid

        for i in ingr:
            self.db.conn.execute(
                "INSERT INTO productie_consum (productie_id, material_id, cantitate) VALUES (?,?,?)",
                (productie_id, i["material_id"], i["cantitate"]),
            )

        self.db.conn.commit()
        messagebox.showinfo(
            "Înregistrat",
            f'Lot înregistrat. Cantitate totală: {calc["cantitate_totala"]:.2f} g — '
            f'Cost/bucată: {calc["cost_buc"]:.2f} RON — '
            f'Preț vânzare recomandat (adaos {calc["adaos_procent"]:.0f}%): '
            f'{calc["pret_vanzare_buc"]:.2f} RON/bucată'
        )
        self.refresh()

    def cancel_lot(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Selectează", "Alege un lot din listă pentru anulare.")
            return
        pid = int(sel[0])
        row = self.db.conn.execute("SELECT * FROM productie WHERE id=?", (pid,)).fetchone()
        if not row:
            return

        consum = self.db.conn.execute(
            "SELECT material_id, cantitate FROM productie_consum WHERE productie_id=?", (pid,)
        ).fetchall()

        detalii = "\n".join(
            f'- {self.db.conn.execute("SELECT nume FROM materiale WHERE id=?", (c["material_id"],)).fetchone()["nume"]}: '
            f'+{c["cantitate"]:.2f}'
            for c in consum
        ) if consum else "(nu există un instantaneu de consum pentru acest lot — stocul NU va fi restaurat automat)"

        if not messagebox.askyesno(
            "Anulare lot",
            f'Anulezi lotul din {row["data"]} ({row["bucati"]:.0f} buc.)?\n\n'
            f"Se va readuce în stoc:\n{detalii}\n\n"
            "Această acțiune nu poate fi anulată."
        ):
            return

        for c in consum:
            self.db.conn.execute(
                "UPDATE materiale SET stoc = stoc + ? WHERE id=?", (c["cantitate"], c["material_id"])
            )
        self.db.conn.execute("DELETE FROM productie WHERE id=?", (pid,))
        self.db.conn.commit()
        messagebox.showinfo("Anulat", "Lotul a fost anulat și stocul a fost restaurat.")
        self.refresh()


# ---------------------------------------------------------------------------
# TAB 4: RAPOARTE
# ---------------------------------------------------------------------------
class TabRapoarte(ttk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self._refresh_hook = None

        top = ttk.Frame(self)
        top.pack(fill="x", padx=6, pady=6)
        ttk.Button(top, text="Reîmprospătează", command=self.refresh).pack(side="left")
        ttk.Button(top, text="🖨 Exportă / printează raport consum", command=self.print_raport_consum).pack(side="left", padx=8)
        ttk.Button(top, text="🖨 Printează raport pe lot de producție", command=self.print_raport_loturi).pack(side="left", padx=8)

        ttk.Label(self, text="Materiale sub stocul minim", font=("", 11, "bold")).pack(anchor="w", padx=6, pady=(6, 0))
        self.tree_low = ttk.Treeview(self, columns=("nume", "stoc", "min", "um"), show="headings", height=6)
        for c, h in zip(("nume", "stoc", "min", "um"), ("Material", "Stoc curent", "Stoc minim", "U.M.")):
            self.tree_low.heading(c, text=h)
            self.tree_low.column(c, anchor="center", width=150)
        self.tree_low.tag_configure("red", foreground=COLOR_RED)
        self.tree_low.pack(fill="x", padx=6, pady=4)

        ttk.Label(self, text="Valoare totală inventar (cost × stoc)", font=("", 11, "bold")).pack(anchor="w", padx=6, pady=(12, 0))
        self.lbl_valoare = ttk.Label(self, text="-")
        self.lbl_valoare.pack(anchor="w", padx=6)

        ttk.Label(self, text="Profitabilitate estimată per rețetă (ultimul lot produs)", font=("", 11, "bold")).pack(anchor="w", padx=6, pady=(12, 0))
        self.tree_cost = ttk.Treeview(self, columns=("reteta", "cost_buc", "pret_vanzare"), show="headings", height=6)
        for c, h in zip(("reteta", "cost_buc", "pret_vanzare"),
                         ("Rețetă", "Ultimul cost/bucată (RON)", "Preț vânzare recomandat")):
            self.tree_cost.heading(c, text=h)
            self.tree_cost.column(c, anchor="center", width=220)
        self.tree_cost.pack(fill="x", padx=6, pady=4)

        ttk.Label(self, text="Raport consum materiale (întreg istoricul de producție)", font=("", 11, "bold")).pack(anchor="w", padx=6, pady=(12, 0))
        self.tree_consum = ttk.Treeview(self, columns=("nume", "categorie", "total", "um", "cost", "loturi"), show="headings", height=9)
        for c, h, w in (("nume", "Material", 200), ("categorie", "Categorie", 90), ("total", "Total consumat", 110),
                        ("um", "U.M.", 55), ("cost", "Cost total (RON)", 110), ("loturi", "Nr. loturi", 80)):
            self.tree_consum.heading(c, text=h)
            self.tree_consum.column(c, anchor="center" if c != "nume" else "w", width=w)
        self.tree_consum.tag_configure("blue", foreground=COLOR_BLUE)
        self.tree_consum.tag_configure("black", foreground=COLOR_BLACK)
        self.tree_consum.tag_configure("total", foreground=COLOR_RED)
        self.tree_consum.pack(fill="both", expand=True, padx=6, pady=4)

        ttk.Label(self, text="Raport consum pe lot de producție", font=("", 11, "bold")).pack(anchor="w", padx=6, pady=(12, 0))
        ttk.Label(self, text="(click pe un lot pentru a vedea consumul de materiale al acelui lot)",
                  foreground="#666").pack(anchor="w", padx=6)
        self.tree_loturi = ttk.Treeview(
            self, columns=("id", "reteta", "data", "bucati", "cost", "valoare"), show="headings", height=6)
        for c, h, w in (("id", "Lot #", 55), ("reteta", "Rețetă", 160), ("data", "Data", 100),
                        ("bucati", "Bucăți", 70), ("cost", "Cost total (RON)", 120),
                        ("valoare", "Valoare vânzare (RON)", 140)):
            self.tree_loturi.heading(c, text=h)
            self.tree_loturi.column(c, anchor="center" if c != "reteta" else "w", width=w)
        self.tree_loturi.tag_configure("total", foreground=COLOR_RED)
        self.tree_loturi.pack(fill="x", padx=6, pady=4)
        self.tree_loturi.bind("<<TreeviewSelect>>", self._detaliu_lot)

        self.tree_lot_detaliu = ttk.Treeview(
            self, columns=("nume", "categorie", "cant", "um", "cost"), show="headings", height=6)
        for c, h, w in (("nume", "Material", 200), ("categorie", "Categorie", 90), ("cant", "Cantitate", 90),
                        ("um", "U.M.", 55), ("cost", "Cost (RON)", 100)):
            self.tree_lot_detaliu.heading(c, text=h)
            self.tree_lot_detaliu.column(c, anchor="center" if c != "nume" else "w", width=w)
        self.tree_lot_detaliu.tag_configure("total", foreground=COLOR_RED)
        self.tree_lot_detaliu.pack(fill="both", expand=True, padx=6, pady=(0, 4))

        self.refresh()

    def set_refresh_hook(self, fn):
        self._refresh_hook = fn

    def refresh(self):
        for row in self.tree_low.get_children():
            self.tree_low.delete(row)
        for m in self.db.conn.execute("SELECT nume, stoc, stoc_minim, unitate FROM materiale WHERE stoc < stoc_minim ORDER BY nume"):
            self.tree_low.insert("", "end", values=(m["nume"], f'{m["stoc"]:.2f}', f'{m["stoc_minim"]:.2f}', m["unitate"]), tags=("red",))

        total = self.db.conn.execute("SELECT SUM(stoc * cost_per_unitate) AS v FROM materiale").fetchone()["v"] or 0
        self.lbl_valoare.config(text=f"{total:.2f} RON")

        for row in self.tree_cost.get_children():
            self.tree_cost.delete(row)
        q = """SELECT r.nume, p.cost_pe_bucata, p.adaos_procent, p.pret_vanzare_buc, p.data
               FROM productie p JOIN retete r ON p.reteta_id = r.id
               WHERE p.id IN (SELECT MAX(id) FROM productie GROUP BY reteta_id)
               ORDER BY r.nume"""
        for row in self.db.conn.execute(q):
            self.tree_cost.insert("", "end", values=(
                row["nume"], f'{row["cost_pe_bucata"]:.2f}',
                f'{row["pret_vanzare_buc"]:.2f} (adaos {row["adaos_procent"]:.0f}%)'
            ))

        for row in self.tree_consum.get_children():
            self.tree_consum.delete(row)
        qc = """SELECT m.nume, m.categorie, m.unitate,
                       SUM(pc.cantitate) AS total_cant,
                       SUM(pc.cantitate * m.cost_per_unitate) AS total_cost,
                       COUNT(DISTINCT pc.productie_id) AS nr_loturi
                FROM productie_consum pc JOIN materiale m ON pc.material_id = m.id
                GROUP BY pc.material_id
                ORDER BY total_cant DESC"""
        total_cost_general = 0.0
        for row in self.db.conn.execute(qc):
            tag = "blue" if row["categorie"] == "aditiv" else "black"
            total_cost_general += row["total_cost"] or 0
            self.tree_consum.insert("", "end", values=(
                row["nume"], row["categorie"], f'{row["total_cant"]:.2f}', row["unitate"],
                f'{row["total_cost"]:.2f}', row["nr_loturi"]
            ), tags=(tag,))
        nr_loturi_total = self.db.conn.execute("SELECT COUNT(*) AS n FROM productie").fetchone()["n"]
        self.tree_consum.insert(
            "", "end",
            values=("TOTAL GENERAL", "", "", "", f'{total_cost_general:.2f}', nr_loturi_total),
            tags=("total",),
        )

        # -------------------------------------------------------------
        # Raport consum pe lot de producție
        # -------------------------------------------------------------
        for row in self.tree_loturi.get_children():
            self.tree_loturi.delete(row)
        ql = """SELECT p.id, r.nume AS reteta, p.data, p.bucati, p.cost_total,
                       p.pret_vanzare_buc, (p.bucati * p.pret_vanzare_buc) AS valoare_vanzare
                FROM productie p JOIN retete r ON p.reteta_id = r.id
                ORDER BY p.data DESC, p.id DESC"""
        total_cost_loturi = 0.0
        total_valoare_loturi = 0.0
        for row in self.db.conn.execute(ql):
            total_cost_loturi += row["cost_total"] or 0
            total_valoare_loturi += row["valoare_vanzare"] or 0
            self.tree_loturi.insert(
                "", "end", iid=row["id"],
                values=(row["id"], row["reteta"], row["data"], f'{row["bucati"]:.0f}',
                        f'{row["cost_total"]:.2f}', f'{row["valoare_vanzare"]:.2f}'),
            )
        self.tree_loturi.insert(
            "", "end", iid="total",
            values=("", "TOTAL GENERAL", "", "", f'{total_cost_loturi:.2f}', f'{total_valoare_loturi:.2f}'),
            tags=("total",),
        )
        self._detaliu_lot(None)

        if self._refresh_hook:
            self._refresh_hook()

    def _detaliu_lot(self, event):
        for row in self.tree_lot_detaliu.get_children():
            self.tree_lot_detaliu.delete(row)
        sel = self.tree_loturi.selection()
        if not sel or sel[0] == "total":
            return
        productie_id = int(sel[0])
        qd = """SELECT m.nume, m.categorie, m.unitate, pc.cantitate,
                       (pc.cantitate * m.cost_per_unitate) AS cost
                FROM productie_consum pc JOIN materiale m ON pc.material_id = m.id
                WHERE pc.productie_id=? ORDER BY m.categorie, pc.cantitate DESC"""
        total_lot = 0.0
        for r in self.db.conn.execute(qd, (productie_id,)):
            total_lot += r["cost"] or 0
            self.tree_lot_detaliu.insert(
                "", "end",
                values=(r["nume"], r["categorie"], f'{r["cantitate"]:.2f}', r["unitate"], f'{r["cost"]:.2f}'),
            )
        self.tree_lot_detaliu.insert(
            "", "end", values=("TOTAL LOT", "", "", "", f'{total_lot:.2f}'), tags=("total",),
        )

    def print_raport_consum(self):
        qc = """SELECT m.nume, m.categorie, m.unitate,
                       SUM(pc.cantitate) AS total_cant,
                       SUM(pc.cantitate * m.cost_per_unitate) AS total_cost,
                       COUNT(DISTINCT pc.productie_id) AS nr_loturi
                FROM productie_consum pc JOIN materiale m ON pc.material_id = m.id
                GROUP BY pc.material_id
                ORDER BY total_cant DESC"""
        rows = self.db.conn.execute(qc).fetchall()
        joase = self.db.materiale_sub_minim()

        total_cost_general = sum(r["total_cost"] or 0 for r in rows)
        nr_loturi_total = self.db.conn.execute("SELECT COUNT(*) AS n FROM productie").fetchone()["n"]

        randuri = "".join(
            f"<tr><td>{html_lib.escape(r['nume'])}</td><td>{html_lib.escape(r['categorie'])}</td>"
            f"<td class='num'>{r['total_cant']:.2f} {html_lib.escape(r['unitate'])}</td>"
            f"<td class='num'>{r['total_cost']:.2f} RON</td><td class='num'>{r['nr_loturi']}</td></tr>"
            for r in rows
        ) or "<tr><td colspan='5'>Niciun consum înregistrat încă.</td></tr>"
        randuri += (
            f"<tr class='total'><td>TOTAL GENERAL</td><td></td><td></td>"
            f"<td class='num'>{total_cost_general:.2f} RON</td><td class='num'>{nr_loturi_total}</td></tr>"
        )

        alerte = "".join(
            f"<li>{html_lib.escape(m['nume'])}: {m['stoc']:.2f} {html_lib.escape(m['unitate'])} "
            f"(minim {m['stoc_minim']:.2f})</li>"
            for m in joase
        ) or "<li>Niciun material sub stocul minim.</li>"

        data_gen = datetime.now().strftime("%d.%m.%Y %H:%M")
        html_doc = f"""<!DOCTYPE html>
<html lang="ro"><head><meta charset="utf-8"><title>Raport consum materiale</title>
<style>
  @media print {{ @page {{ margin: 16mm; }} }}
  body {{ font-family:'Segoe UI', Arial, sans-serif; color:#22221c; padding:28px 36px; }}
  h1 {{ font-size:20px; margin-bottom:2px; }}
  .subtitle {{ color:#6b6a5e; font-size:12.5px; margin-bottom:18px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; margin-top:8px; }}
  th, td {{ text-align:left; padding:6px 8px; border-bottom:1px solid #e6e2d4; }}
  th {{ background:#f2efe4; font-size:11.5px; text-transform:uppercase; color:#6b6a5e; }}
  td.num {{ text-align:right; }}
  tr.total td {{ font-weight:bold; border-top:2px solid #22221c; border-bottom:none; }}
  .alert {{ background:#f4e0d6; border:1px solid #e3b79c; color:#7a2e12; border-radius:8px;
            padding:10px 14px; font-size:13px; margin-top:22px; }}
  h2 {{ font-size:14.5px; text-transform:uppercase; color:#6f7d45; border-bottom:1px solid #dcd7c6;
        padding-bottom:4px; margin-top:26px; }}
</style></head>
<body>
  <h1>Raport consum materiale — BELLESAVON STUDIO</h1>
  <div class="subtitle">Generat la {data_gen} · pe baza întregului istoric de producție</div>
  <h2>Consum cumulat pe material</h2>
  <table>
    <thead><tr><th>Material</th><th>Categorie</th><th>Total consumat</th><th>Cost total</th><th>Nr. loturi</th></tr></thead>
    <tbody>{randuri}</tbody>
  </table>
  <div class="alert"><b>⚠ Stocuri sub minim la data raportului:</b><ul>{alerte}</ul></div>
<script>window.onload=function(){{window.print();}}</script>
</body></html>"""

        os.makedirs(PRINT_DIR, exist_ok=True)
        fpath = os.path.join(PRINT_DIR, f"raport_consum_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(html_doc)
        try:
            webbrowser.open("file://" + os.path.abspath(fpath))
        except Exception:
            pass
        messagebox.showinfo("Raport generat", f"Raportul de consum a fost salvat la:\n{fpath}")

    def print_raport_loturi(self):
        """Generează raportul de consum pe lot de producție: pentru fiecare lot
        (rețetă produsă la o anumită dată), materialele consumate cu cantități
        și costuri, plus valoarea totală (cost și valoare de vânzare estimată)
        pe lot și un total general la final."""
        ql = """SELECT p.id, r.nume AS reteta, p.data, p.bucati, p.cost_total, p.cost_pe_bucata,
                       p.pret_vanzare_buc, (p.bucati * p.pret_vanzare_buc) AS valoare_vanzare
                FROM productie p JOIN retete r ON p.reteta_id = r.id
                ORDER BY p.data DESC, p.id DESC"""
        loturi = self.db.conn.execute(ql).fetchall()

        blocuri = []
        total_cost_general = 0.0
        total_valoare_general = 0.0
        for lot in loturi:
            qd = """SELECT m.nume, m.categorie, m.unitate, pc.cantitate,
                           (pc.cantitate * m.cost_per_unitate) AS cost
                    FROM productie_consum pc JOIN materiale m ON pc.material_id = m.id
                    WHERE pc.productie_id=? ORDER BY m.categorie, pc.cantitate DESC"""
            detalii = self.db.conn.execute(qd, (lot["id"],)).fetchall()
            total_cost_general += lot["cost_total"] or 0
            total_valoare_general += lot["valoare_vanzare"] or 0

            randuri_detaliu = "".join(
                f"<tr><td>{html_lib.escape(d['nume'])}</td><td>{html_lib.escape(d['categorie'])}</td>"
                f"<td class='num'>{d['cantitate']:.2f} {html_lib.escape(d['unitate'])}</td>"
                f"<td class='num'>{d['cost']:.2f} RON</td></tr>"
                for d in detalii
            ) or "<tr><td colspan='4'>Fără materiale înregistrate pentru acest lot.</td></tr>"

            blocuri.append(f"""
  <h2>Lot #{lot['id']} — {html_lib.escape(lot['reteta'])} <span class="badge">{html_lib.escape(lot['data'])}</span></h2>
  <table>
    <thead><tr><th>Material</th><th>Categorie</th><th>Cantitate consumată</th><th>Cost</th></tr></thead>
    <tbody>{randuri_detaliu}</tbody>
  </table>
  <p class="rezumat-lot">
    Bucăți produse: <b>{lot['bucati']:.0f}</b> &nbsp;·&nbsp;
    Cost total lot: <b>{lot['cost_total']:.2f} RON</b> ({lot['cost_pe_bucata']:.2f} RON/bucată) &nbsp;·&nbsp;
    Valoare de vânzare estimată: <b>{lot['valoare_vanzare']:.2f} RON</b>
  </p>""")

        continut = "".join(blocuri) or "<p>Niciun lot de producție înregistrat încă.</p>"
        data_gen = datetime.now().strftime("%d.%m.%Y %H:%M")
        html_doc = f"""<!DOCTYPE html>
<html lang="ro"><head><meta charset="utf-8"><title>Raport consum pe lot de producție</title>
<style>
  @media print {{ @page {{ margin: 16mm; }} }}
  body {{ font-family:'Segoe UI', Arial, sans-serif; color:#22221c; padding:28px 36px; }}
  h1 {{ font-size:20px; margin-bottom:2px; }}
  .subtitle {{ color:#6b6a5e; font-size:12.5px; margin-bottom:18px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; margin-top:8px; }}
  th, td {{ text-align:left; padding:6px 8px; border-bottom:1px solid #e6e2d4; }}
  th {{ background:#f2efe4; font-size:11.5px; text-transform:uppercase; color:#6b6a5e; }}
  td.num {{ text-align:right; }}
  h2 {{ font-size:14.5px; text-transform:uppercase; color:#6f7d45; border-bottom:1px solid #dcd7c6;
        padding-bottom:4px; margin-top:26px; }}
  .badge {{ display:inline-block; background:#6f7d45; color:#fff; font-size:11px; padding:2px 9px;
            border-radius:12px; margin-left:8px; vertical-align:middle; text-transform:none; }}
  .rezumat-lot {{ font-size:12.5px; color:#444; margin-top:4px; }}
  .total-final {{ background:#f2efe4; border:1px solid #dcd7c6; border-radius:8px; padding:14px 16px;
                   font-size:14px; margin-top:26px; }}
</style></head>
<body>
  <h1>Raport consum pe lot de producție — BELLESAVON STUDIO</h1>
  <div class="subtitle">Generat la {data_gen} · {len(loturi)} lot(uri) de producție înregistrate</div>
  {continut}
  <div class="total-final">
    <b>TOTAL GENERAL (toate loturile):</b><br>
    Cost total materiale: <b>{total_cost_general:.2f} RON</b> &nbsp;·&nbsp;
    Valoare totală de vânzare estimată: <b>{total_valoare_general:.2f} RON</b>
  </div>
<script>window.onload=function(){{window.print();}}</script>
</body></html>"""

        os.makedirs(PRINT_DIR, exist_ok=True)
        fpath = os.path.join(PRINT_DIR, f"raport_loturi_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(html_doc)
        try:
            webbrowser.open("file://" + os.path.abspath(fpath))
        except Exception:
            pass
        messagebox.showinfo("Raport generat", f"Raportul pe lot de producție a fost salvat la:\n{fpath}")


# ---------------------------------------------------------------------------
# TAB 5: SINCRONIZARE CU TELEFONUL
# ---------------------------------------------------------------------------
class TabSincronizare(ttk.Frame):
    def __init__(self, parent, db, app):
        super().__init__(parent)
        self.db = db
        self.app = app
        self.server = None
        self.server_thread = None

        # -----------------------------------------------------------
        # SECȚIUNE 1: SINCRONIZARE PRIN CLOUD (Google Drive, prin Apps Script)
        # Independentă de rețea — telefonul și acest calculator NU trebuie să
        # fie pornite în același timp sau pe aceeași rețea WiFi.
        # -----------------------------------------------------------
        cloud_frame = ttk.LabelFrame(
            self, text="☁ Sincronizare prin Cloud (Google Drive) — independentă de rețea"
        )
        cloud_frame.pack(fill="x", padx=10, pady=(10, 6))

        ttk.Label(
            cloud_frame,
            text=(
                "Funcționează oricând, oriunde, folosind un mic script Google Apps Script "
                "conectat la Drive-ul tău (gratuit, sub contul tău Google). Configurare o "
                "singură dată — vezi fișierul „SINCRONIZARE_CLOUD.md” pentru pașii exacți."
            ),
            wraplength=880, justify="left",
        ).pack(anchor="w", padx=8, pady=(6, 6))

        url0, cheie0 = load_cloud_config()

        cloud_row1 = ttk.Frame(cloud_frame)
        cloud_row1.pack(fill="x", padx=8, pady=2)
        ttk.Label(cloud_row1, text="URL Apps Script:").pack(side="left")
        self.var_cloud_url = tk.StringVar(value=url0)
        ttk.Entry(cloud_row1, textvariable=self.var_cloud_url, width=58).pack(
            side="left", padx=6, fill="x", expand=True
        )

        cloud_row2 = ttk.Frame(cloud_frame)
        cloud_row2.pack(fill="x", padx=8, pady=(2, 8))
        ttk.Label(cloud_row2, text="Cheie secretă:").pack(side="left")
        self.var_cloud_cheie = tk.StringVar(value=cheie0)
        ttk.Entry(cloud_row2, textvariable=self.var_cloud_cheie, width=28, show="•").pack(
            side="left", padx=6
        )
        ttk.Button(cloud_row2, text="Testează", command=self.cloud_test).pack(side="left", padx=(10, 4))
        ttk.Button(cloud_row2, text="⬆ Trimite spre cloud", command=self.cloud_push).pack(side="left", padx=4)
        ttk.Button(cloud_row2, text="⬇ Adu din cloud", command=self.cloud_pull).pack(side="left", padx=4)

        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=10, pady=(2, 4))

        # -----------------------------------------------------------
        # SECȚIUNE 2: SINCRONIZARE DIRECTĂ PRIN WIFI (alternativă locală)
        # -----------------------------------------------------------
        ttk.Label(
            self, text="📶 Sincronizare directă prin WiFi (alternativă, fără cloud)",
            font=("", 11, "bold"),
        ).pack(anchor="w", padx=10, pady=(2, 0))

        info = ttk.Label(
            self,
            text=(
                "Aplicația de telefon (BELLESAVON PWA) se poate conecta la acest calculator "
                "cât timp amândouă sunt pe aceeași rețea WiFi. Pornește serverul de mai jos, "
                "apoi în telefon, la tabul „Sync”, introdu adresa afișată."
            ),
            wraplength=880, justify="left",
        )
        info.pack(anchor="w", padx=10, pady=(10, 4))

        ctrl = ttk.Frame(self)
        ctrl.pack(fill="x", padx=10, pady=6)
        ttk.Label(ctrl, text="Port:").pack(side="left")
        self.var_port = tk.StringVar(value=str(SYNC_PORT_DEFAULT))
        ttk.Entry(ctrl, textvariable=self.var_port, width=8).pack(side="left", padx=6)
        self.btn_toggle = ttk.Button(ctrl, text="▶ Pornește server", command=self.toggle_server)
        self.btn_toggle.pack(side="left", padx=10)
        ttk.Button(ctrl, text="Copiază adresa", command=self.copy_address).pack(side="left")

        split = ttk.Frame(self)
        split.pack(fill="x", padx=10, pady=(4, 10))

        left = ttk.Frame(split)
        left.pack(side="left", fill="both", expand=True)

        self.var_status = tk.StringVar(value="Server oprit.")
        ttk.Label(left, textvariable=self.var_status, font=("", 11, "bold")).pack(anchor="w", pady=(0, 6))

        avert = ttk.Label(
            left,
            text=(
                "⚠ Sincronizarea este COMPLETĂ, nu combină datele: „Trimite” de pe telefon suprascrie "
                "integral baza de date de aici, iar „Adu” pe telefon suprascrie integral datele din telefon. "
                "Alege direcția cu atenție înainte de a confirma pe telefon."
            ),
            wraplength=620, justify="left", foreground="#7a2e12",
        )
        avert.pack(anchor="w", pady=(0, 0))

        qr_wrap = ttk.LabelFrame(split, text="Cod QR (scanează din telefon)")
        qr_wrap.pack(side="left", padx=(16, 0))
        self.qr_canvas = tk.Canvas(qr_wrap, width=180, height=180, bg="white", highlightthickness=0)
        self.qr_canvas.pack(padx=8, pady=8)
        self._draw_qr_placeholder("Pornește serverul\npentru a genera\ncodul QR.")

        ttk.Label(self, text="Jurnal sincronizare", font=("", 11, "bold")).pack(anchor="w", padx=10)
        self.log_box = ScrolledText(self, height=16, state="disabled", wrap="word")
        self.log_box.pack(fill="both", expand=True, padx=10, pady=(2, 10))

        self.log("Tab de sincronizare inițializat. Serverul este oprit implicit.")
        if not HAS_QRCODE:
            self.log(
                "Notă: pachetul opțional „qrcode” nu este instalat, deci codul QR nu poate fi "
                "desenat (instalează cu: pip install qrcode). Adresa poate fi copiată manual "
                "cu butonul „Copiază adresa”."
            )

    # -- jurnal (thread-safe: mereu programat pe firul principal Tk) --
    def log(self, msg):
        def _write():
            self.log_box.configure(state="normal")
            ora = datetime.now().strftime("%H:%M:%S")
            self.log_box.insert("end", f"[{ora}] {msg}\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        try:
            self.after(0, _write)
        except tk.TclError:
            pass  # fereastra s-a putut închide între timp

    def _on_data_changed_threadsafe(self):
        self.after(0, self.app.refresh_dupa_sincronizare)

    # -- pornire/oprire server --
    def toggle_server(self):
        if self.server is None:
            self.start_server()
        else:
            self.stop_server()

    def start_server(self):
        try:
            port = int(self.var_port.get())
        except ValueError:
            messagebox.showerror("Eroare", "Portul trebuie să fie un număr întreg (ex: 8765).")
            return
        try:
            self.server = SyncHTTPServer(
                ("0.0.0.0", port), self.db, self.log, self._on_data_changed_threadsafe
            )
        except OSError as e:
            messagebox.showerror("Eroare", f"Nu am putut porni serverul pe portul {port}:\n{e}")
            self.server = None
            return

        self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()

        ip = get_local_ip()
        adresa = f"http://{ip}:{port}"
        self.var_status.set(f"✔ Server pornit la {adresa}")
        self.btn_toggle.config(text="■ Oprește server")
        self.log(f"Server pornit la {adresa}. Introdu această adresă în tabul „Sync” din telefon.")
        self._draw_qr(adresa)

    def stop_server(self, silent=False):
        if self.server is None:
            return
        try:
            self.server.shutdown()
            self.server.server_close()
        except Exception:
            pass
        self.server = None
        self.server_thread = None
        self.var_status.set("Server oprit.")
        self.btn_toggle.config(text="▶ Pornește server")
        self._draw_qr_placeholder("Pornește serverul\npentru a genera\ncodul QR.")
        if not silent:
            self.log("Server oprit.")

    def _draw_qr_placeholder(self, mesaj):
        """Arată un mesaj text în locul codului QR (server oprit, sau
        pachetul opțional 'qrcode' nu e instalat)."""
        self.qr_canvas.delete("all")
        self.qr_canvas.create_text(
            90, 90, width=160, text=mesaj, font=("", 9), fill="#888", justify="center"
        )

    def _draw_qr(self, adresa):
        """Desenează codul QR al adresei serverului direct pe Canvas, ca
        pătrățele — nu se salvează nicio imagine, nu e nevoie de Pillow.
        Folosește doar matricea de module oferită de pachetul opțional
        'qrcode'; dacă nu e instalat, arată un mesaj explicativ."""
        if not HAS_QRCODE:
            self._draw_qr_placeholder(
                "Cod QR indisponibil.\n\nInstalează opțional:\npip install qrcode\n\n"
                "(sau folosește „Copiază\nadresa” și scrie-o manual\npe telefon)"
            )
            return
        try:
            qr = qrcode.QRCode(border=2, error_correction=qrcode.constants.ERROR_CORRECT_M)
            qr.add_data(adresa)
            qr.make(fit=True)
            matrice = qr.get_matrix()
        except Exception as e:
            self._draw_qr_placeholder(f"Eroare la generarea\ncodului QR:\n{e}")
            return

        self.qr_canvas.delete("all")
        n = len(matrice)
        dimensiune_canvas = 180
        celula = max(1, dimensiune_canvas // n)
        latura = celula * n
        self.qr_canvas.config(width=latura, height=latura)
        for y, rand in enumerate(matrice):
            for x, activ in enumerate(rand):
                if activ:
                    x0, y0 = x * celula, y * celula
                    self.qr_canvas.create_rectangle(
                        x0, y0, x0 + celula, y0 + celula, fill="black", outline="black"
                    )

    # -- sincronizare prin cloud (Google Apps Script) --
    def _save_cloud_cfg(self):
        save_cloud_config(self.var_cloud_url.get().strip(), self.var_cloud_cheie.get().strip())

    def cloud_test(self):
        self._save_cloud_cfg()
        url = self.var_cloud_url.get().strip()
        cheie = self.var_cloud_cheie.get().strip()
        if not url:
            messagebox.showinfo("Completează", "Introdu mai întâi adresa Apps Script.")
            return
        try:
            rezultat = cloud_request(url, cheie, method="GET", extra_params={"action": "ping"})
            if rezultat.get("ok"):
                self.log(f"Conexiune cloud reușită: {rezultat.get('nume', '')}")
                messagebox.showinfo("Conectat", "Conexiunea la cloud a reușit.")
            else:
                self.log(f"Eroare cloud: {rezultat.get('error')}")
                messagebox.showerror("Eroare", rezultat.get("error", "Eroare necunoscută."))
        except Exception as e:
            self.log(f"Eroare conexiune cloud: {e}")
            messagebox.showerror("Eroare", f"Nu m-am putut conecta la cloud:\n{e}")

    def cloud_push(self):
        self._save_cloud_cfg()
        url = self.var_cloud_url.get().strip()
        if not url:
            messagebox.showinfo("Completează", "Introdu mai întâi adresa Apps Script.")
            return
        if not messagebox.askyesno(
            "Confirmare",
            "Sigur trimiți datele locale în cloud?\n\nDatele existente în CLOUD vor fi ÎNLOCUITE complet."
        ):
            return
        try:
            payload = db_export_json(self.db)
            rezultat = cloud_request(url, self.var_cloud_cheie.get().strip(), method="POST", body_obj=payload)
            if rezultat.get("ok"):
                self.log("Date trimise în cloud cu succes.")
                messagebox.showinfo("Trimis", "Datele au fost trimise în cloud cu succes.")
            else:
                self.log(f"Eroare la trimitere în cloud: {rezultat.get('error')}")
                messagebox.showerror("Eroare", rezultat.get("error", "Eroare necunoscută."))
        except Exception as e:
            self.log(f"Eroare trimitere cloud: {e}")
            messagebox.showerror("Eroare", f"Nu am putut trimite datele în cloud:\n{e}")

    def cloud_pull(self):
        self._save_cloud_cfg()
        url = self.var_cloud_url.get().strip()
        if not url:
            messagebox.showinfo("Completează", "Introdu mai întâi adresa Apps Script.")
            return
        if not messagebox.askyesno(
            "Confirmare",
            "Sigur aduci datele din cloud?\n\nDatele existente LOCAL vor fi ÎNLOCUITE complet."
        ):
            return
        try:
            data = cloud_request(url, self.var_cloud_cheie.get().strip(), method="GET")
            if isinstance(data, dict) and data.get("ok") is False:
                self.log(f"Eroare la aducere din cloud: {data.get('error')}")
                messagebox.showerror("Eroare", data.get("error", "Eroare necunoscută."))
                return
            db_import_json(self.db, data)
            self.log(
                f"Date aduse din cloud cu succes ({len(data.get('materiale', []))} materiale, "
                f"{len(data.get('retete', []))} rețete, {len(data.get('productie', []))} loturi)."
            )
            messagebox.showinfo("Adus", "Datele din cloud au fost aduse cu succes.")
            self.app.refresh_dupa_sincronizare()
        except Exception as e:
            self.log(f"Eroare aducere cloud: {e}")
            messagebox.showerror("Eroare", f"Nu am putut aduce datele din cloud:\n{e}")

    def copy_address(self):
        if self.server is None:
            messagebox.showinfo("Server oprit", "Pornește mai întâi serverul pentru a avea o adresă de copiat.")
            return
        try:
            port = int(self.var_port.get())
        except ValueError:
            port = SYNC_PORT_DEFAULT
        adresa = f"http://{get_local_ip()}:{port}"
        self.clipboard_clear()
        self.clipboard_append(adresa)
        messagebox.showinfo("Copiat", f"Adresa a fost copiată în clipboard:\n{adresa}")


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app = BellesavonApp()
    app.mainloop()
