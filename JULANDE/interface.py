# ==========================================================
# interface.py
# Grande interface graphique de JULANDE001 (Tkinter, rien à installer)
#
# Lancer :  python interface.py
# Place ce fichier dans le MÊME dossier que main.py, cerveau.py, etc.
#
# Pages : Conversation · Mémoire · Connaissances · Système · Réglages
#
# Si un module du projet est cassé (paquet manquant, erreur de syntaxe…),
# l'erreur s'affiche DANS la fenêtre avec la commande pour la corriger,
# au lieu de disparaître dans un terminal.
# ==========================================================

from __future__ import annotations

import importlib
import importlib.util
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from collections import Counter
from dataclasses import dataclass
from tkinter import font as tkfont
from tkinter import messagebox
from typing import Any, Callable, Optional

DOSSIER = os.path.dirname(os.path.abspath(__file__))
if DOSSIER not in sys.path:
    sys.path.insert(0, DOSSIER)


# ==========================================================
# Palette (cyan / violet du logo de main.py)
# ==========================================================

BG = "#0A1020"
PANEL = "#111A2E"
PANEL_2 = "#17233D"
BULLE_BOT = "#14213A"
BULLE_USER = "#25356B"
CYAN = "#4DE1F0"
CYAN_CLAIR = "#7FEBF6"
VIOLET = "#A78BFA"
TEXTE = "#E6EDF7"
MUET = "#7C8AA5"
VERT = "#5EE6A8"
JAUNE = "#FFC857"
ROUGE = "#FF6B7A"

NOMS_LANGUES = {
    "fr": "Français", "en": "English", "pt": "Português", "es": "Español",
    "it": "Italiano", "de": "Deutsch", "nl": "Nederlands", "ru": "Русский",
    "ja": "日本語", "ko": "한국어", "ar": "العربية", "ht": "Kreyòl",
    "zh-CN": "中文",
}

MOTS_SORTIE = {
    "exit", "quit", "bye", "goodbye", "sair", "salir",
    "au revoir", "adeus", "chao", "tchau", "sortir", "sair fora",
}

SUGGESTIONS = [
    "Qui es-tu ?",
    "What is a PLC?",
    "Capital of Brazil",
    "O que é inteligência artificial?",
    "¿Qué es un sensor?",
]

# nom du module Python -> paquet à installer avec pip
PAQUETS_PIP = {
    "spacy": "spacy",
    "deep_translator": "deep-translator",
    "langdetect": "langdetect",
    "speech_recognition": "SpeechRecognition",
    "pyttsx3": "pyttsx3",
    "pyaudio": "PyAudio",
    "duckduckgo_search": "duckduckgo-search",
}


# ==========================================================
# Chargement du projet (isolé : une erreur ne fait jamais planter la fenêtre)
# ==========================================================

@dataclass
class Etat:
    cle: str
    titre: str
    ok: Optional[bool]   # True = ok, False = erreur, None = avertissement
    detail: str


def decrire_erreur(erreur: BaseException) -> str:
    if isinstance(erreur, ModuleNotFoundError) and erreur.name:
        racine = erreur.name.split(".")[0]
        paquet = PAQUETS_PIP.get(racine)
        if paquet:
            return f"Module « {racine} » manquant. Dans le terminal : pip install {paquet}"
        return f"Module « {racine} » introuvable (fichier absent du dossier du projet ?)"
    if isinstance(erreur, SyntaxError):
        fichier = os.path.basename(erreur.filename or "?")
        return f"Erreur de syntaxe dans {fichier}, ligne {erreur.lineno} : {erreur.msg}"
    if "PyAudio" in str(erreur):
        return "PyAudio manquant. Dans le terminal : pip install PyAudio"
    return f"{type(erreur).__name__} : {erreur}"


class Projet:
    """Importe les modules de JULANDE001 un par un et garde le résultat."""

    def __init__(self) -> None:
        self.etats: list[Etat] = []
        self.penser: Optional[Callable] = None
        self.detecter_langue: Optional[Callable] = None
        self.langage: Any = None
        self.memoire: Any = None
        self.logique: Any = None
        self.ecouter: Optional[Callable] = None
        self.voix_ok = False

    def etat(self, cle: str) -> Optional[Etat]:
        for e in self.etats:
            if e.cle == cle:
                return e
        return None

    def charger(self, progression: Callable[[str], None]) -> None:
        self.etats = []

        def essayer(cle: str, titre: str, action: Callable[[], str], critique: bool = True) -> None:
            progression(f"{titre}…")
            try:
                detail = action() or "OK"
                self.etats.append(Etat(cle, titre, True, detail))
            except Exception as erreur:  # noqa: BLE001 - on veut tout attraper ici
                self.etats.append(Etat(cle, titre, False if critique else None, decrire_erreur(erreur)))

        def charge_langage() -> str:
            self.langage = importlib.import_module("langage")
            self.detecter_langue = self.langage.detecter_langue
            return "Détection et traduction prêtes"

        def charge_memoire() -> str:
            self.memoire = importlib.import_module("memoire")
            return "Mémoire chargée"

        def charge_logique() -> str:
            self.logique = importlib.import_module("logique")
            return "Raisonnement chargé"

        def charge_voix() -> str:
            if importlib.util.find_spec("pyttsx3") is None:
                raise ModuleNotFoundError("pyttsx3", name="pyttsx3")
            if not os.path.exists(os.path.join(DOSSIER, "voix.py")):
                raise FileNotFoundError("voix.py absent du dossier")
            self.voix_ok = True
            return "Synthèse vocale disponible"

        def charge_micro() -> str:
            module = importlib.import_module("reconnaissance_vocale")
            import speech_recognition as sr
            noms = sr.Microphone.list_microphone_names()
            if not noms:
                raise RuntimeError("Aucun microphone détecté")
            self.ecouter = module.ecouter
            return f"{len(noms)} micro(s) détecté(s)"

        def charge_cerveau() -> str:
            cerveau = importlib.import_module("cerveau")
            self.penser = cerveau.penser
            return "Pipeline complet chargé"

        def verifie_connaissances() -> str:
            chemin = os.path.join(DOSSIER, "connaissances.json")
            if os.path.exists(chemin):
                return "connaissances.json trouvé"
            conseil = ""
            if os.path.exists(os.path.join(DOSSIER, "meu.json")):
                conseil = " — meu.json existe : page Connaissances → « Utiliser meu.json »"
            raise FileNotFoundError("connaissances.json absent" + conseil)

        def verifie_spacy() -> str:
            if importlib.util.find_spec("en_core_web_sm") is None:
                raise RuntimeError("Modèle absent. Terminal : python -m spacy download en_core_web_sm")
            return "Modèle en_core_web_sm présent"

        def verifie_web() -> str:
            if importlib.util.find_spec("duckduckgo_search") is None:
                raise ModuleNotFoundError("duckduckgo_search", name="duckduckgo_search")
            return "Recherche web de repli disponible"

        essayer("langage", "Langues", charge_langage)
        essayer("memoire", "Mémoire", charge_memoire)
        essayer("logique", "Logique", charge_logique)
        essayer("voix", "Voix", charge_voix, critique=False)
        essayer("micro", "Micro", charge_micro, critique=False)
        essayer("cerveau", "Cerveau", charge_cerveau)
        essayer("connaissances", "Connaissances", verifie_connaissances, critique=False)
        essayer("spacy", "Modèle spaCy", verifie_spacy, critique=False)
        essayer("web", "Recherche web", verifie_web, critique=False)


# ==========================================================
# Petits composants
# ==========================================================

class Bouton(tk.Label):
    def __init__(self, parent, texte, commande, fond=PANEL, couleur=TEXTE,
                 survol=PANEL_2, police=None, padx=16, pady=8, ancre="center"):
        super().__init__(parent, text=texte, bg=fond, fg=couleur, font=police,
                         padx=padx, pady=pady, cursor="hand2", anchor=ancre)
        self._fond, self._survol, self._commande, self._couleur = fond, survol, commande, couleur
        self._actif = True
        self.bind("<Enter>", lambda _e: self._actif and self.config(bg=self._survol))
        self.bind("<Leave>", lambda _e: self.config(bg=self._fond))
        self.bind("<Button-1>", lambda _e: self._actif and self._commande())

    def activer(self, actif: bool) -> None:
        self._actif = actif
        self.config(fg=self._couleur if actif else MUET, cursor="hand2" if actif else "arrow")

    def recolorer(self, fond: str, couleur: str, survol: Optional[str] = None) -> None:
        self._fond, self._couleur = fond, couleur
        if survol:
            self._survol = survol
        self.config(bg=fond, fg=couleur)

    def changer(self, texte: str) -> None:
        self.config(text=texte)


def choisir_police(candidats: list[str], defaut: str = "Helvetica") -> str:
    disponibles = set(tkfont.families())
    for nom in candidats:
        if nom in disponibles:
            return nom
    return defaut


# ==========================================================
# Application
# ==========================================================

class Application(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("JULANDE001")
        self.geometry("1200x780")
        self.minsize(920, 600)
        self.configure(bg=BG)

        famille = choisir_police(["Segoe UI", "SF Pro Text", "Ubuntu", "Noto Sans", "DejaVu Sans"])
        self.famille = famille
        self.f_texte = (famille, 12)
        self.f_petit = (famille, 9)
        self.f_gras = (famille, 11, "bold")
        self.f_titre = (famille, 20, "bold")
        self.f_grand = (famille, 46, "bold")

        self.projet = Projet()
        self.nom = "Utilisateur"
        self.langue = "en"
        self.mode_voix = False
        self.reponse_vocale = True
        self.effet_machine = True
        self.taille_texte = 12

        self.occupe = False
        self.reflechit = False
        self._points = 0
        self.charge_termine = False
        self.evenements: queue.Queue = queue.Queue()
        self.processus_voix: Optional[subprocess.Popen] = None

        self.stats = {"messages": 0, "temps": [], "langues": Counter()}

        self.pages: dict[str, tk.Frame] = {}
        self.nav: dict[str, Bouton] = {}
        self.pastilles: dict[str, tuple[tk.Label, tk.Label]] = {}

        self._construire_accueil()
        self._lancer_chargement()
        self.after(80, self._lire_evenements)
        self.protocol("WM_DELETE_WINDOW", self._fermer)

    def report_callback_exception(self, exc, val, tb) -> None:
        import traceback
        traceback.print_exception(exc, val, tb)
        try:
            self._ecrire(f"Erreur interne : {decrire_erreur(val)}\n", "erreur")
        except Exception:  # noqa: BLE001
            pass

    # ------------------------------------------------------
    # Chargement du projet en arrière-plan
    # ------------------------------------------------------

    def _lancer_chargement(self) -> None:
        self.charge_termine = False

        def travail() -> None:
            try:
                self.projet.charger(lambda t: self.evenements.put(("progression", t)))
            except Exception as erreur:  # noqa: BLE001
                self.projet.etats.append(Etat("interne", "Chargement", False, decrire_erreur(erreur)))
            self.evenements.put(("charge", None))

        threading.Thread(target=travail, daemon=True).start()

    # ------------------------------------------------------
    # Écran d'accueil
    # ------------------------------------------------------

    def _construire_accueil(self) -> None:
        self.accueil = tk.Frame(self, bg=BG)
        self.accueil.pack(fill="both", expand=True)
        centre = tk.Frame(self.accueil, bg=BG)
        centre.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(centre, text="JULANDE001", font=self.f_grand, bg=BG, fg=CYAN).pack()
        tk.Label(centre, text="Assistant d'intelligence artificielle multilingue",
                 font=self.f_texte, bg=BG, fg=MUET).pack(pady=(0, 24))

        carte = tk.Frame(centre, bg=PANEL, padx=30, pady=26)
        carte.pack()

        tk.Label(carte, text="Ton prénom", font=self.f_petit, bg=PANEL, fg=MUET).pack(anchor="w")
        contour = tk.Frame(carte, bg=PANEL_2, padx=1, pady=1)
        contour.pack(fill="x", pady=(4, 16))
        self.entree_nom = tk.Entry(contour, font=(self.famille, 14), bg=BG, fg=TEXTE,
                                   insertbackground=CYAN, relief="flat", width=28)
        self.entree_nom.pack(ipady=10, ipadx=10)
        self.entree_nom.bind("<FocusIn>", lambda _e: contour.config(bg=CYAN))
        self.entree_nom.bind("<FocusOut>", lambda _e: contour.config(bg=PANEL_2))
        self.entree_nom.bind("<Return>", lambda _e: self._demarrer())
        self.entree_nom.focus_set()

        ligne = tk.Frame(carte, bg=PANEL)
        ligne.pack(fill="x", pady=(0, 18))
        self.mode_choisi = "texte"
        self.btn_ecrire = Bouton(ligne, "Écrire", lambda: self._choisir_mode("texte"), fond=VIOLET,
                                 couleur=BG, police=self.f_gras)
        self.btn_parler = Bouton(ligne, "Parler", lambda: self._choisir_mode("voix"), fond=BG,
                                 police=self.f_gras)
        self.btn_ecrire.pack(side="left", expand=True, fill="x", padx=(0, 5))
        self.btn_parler.pack(side="left", expand=True, fill="x", padx=(5, 0))

        self.btn_commencer = Bouton(carte, "Chargement…", self._demarrer, fond=PANEL_2, couleur=MUET,
                                    survol=PANEL_2, police=self.f_gras, pady=12)
        self.btn_commencer.pack(fill="x")
        self.btn_commencer.activer(False)

        self.lbl_progression = tk.Label(carte, text="", font=self.f_petit, bg=PANEL, fg=MUET)
        self.lbl_progression.pack(anchor="w", pady=(14, 0))
        self.zone_resultats = tk.Frame(carte, bg=PANEL)
        self.zone_resultats.pack(fill="x")

    def _choisir_mode(self, mode: str) -> None:
        self.mode_choisi = mode
        actif, inactif = (self.btn_ecrire, self.btn_parler) if mode == "texte" else (self.btn_parler, self.btn_ecrire)
        actif.recolorer(VIOLET, BG)
        inactif.recolorer(BG, TEXTE, PANEL_2)

    def _afficher_resultats_accueil(self) -> None:
        for enfant in self.zone_resultats.winfo_children():
            enfant.destroy()
        problemes = [e for e in self.projet.etats if e.ok is not True]
        if not problemes:
            self.lbl_progression.config(text="Tous les modules sont prêts.", fg=VERT)
            return
        graves = [e for e in problemes if e.ok is False]
        self.lbl_progression.config(
            text=("Certains modules ont un problème (détails ci-dessous et page Système) :" if graves
                  else "Prêt, avec quelques avertissements :"),
            fg=ROUGE if graves else JAUNE)
        for etat in problemes:
            couleur = ROUGE if etat.ok is False else JAUNE
            ligne = tk.Frame(self.zone_resultats, bg=PANEL)
            ligne.pack(fill="x", pady=2, anchor="w")
            tk.Label(ligne, text="●", font=self.f_petit, bg=PANEL, fg=couleur).pack(side="left", anchor="n")
            tk.Label(ligne, text=f"{etat.titre} : {etat.detail}", font=self.f_petit, bg=PANEL, fg=TEXTE,
                     justify="left", wraplength=460, anchor="w").pack(side="left", padx=6)

    def _demarrer(self) -> None:
        if not self.charge_termine:
            return
        self.nom = self.entree_nom.get().strip() or "Utilisateur"
        self.mode_voix = self.mode_choisi == "voix"
        self.accueil.destroy()
        self._construire_coque()
        self._maj_pastilles()
        self._aller("chat")
        def apres_accueil() -> None:
            if self.projet.penser is None:
                self._ecrire("Le cerveau n'a pas pu se charger. Ouvre la page Système : "
                             "l'erreur et la commande de correction y sont affichées.\n", "erreur")
            if self.mode_voix:
                self.after(600, self._ecouter)

        self._message_bot(
            f"Hello / Bonjour / Hola / Olá {self.nom} !\n"
            "Je suis JULANDE001. Écris ou parle dans n'importe quelle langue, je la détecte toute seule. "
            "Je peux t'aider en médecine, robotique, automation, IA, programmation, maths et physique.",
            parler_aussi=False,
            apres=apres_accueil,
        )

    # ------------------------------------------------------
    # Coque principale : barre latérale + pages
    # ------------------------------------------------------

    def _construire_coque(self) -> None:
        coque = tk.Frame(self, bg=BG)
        coque.pack(fill="both", expand=True)
        coque.columnconfigure(1, weight=1)
        coque.rowconfigure(0, weight=1)

        barre = tk.Frame(coque, bg=PANEL, width=250)
        barre.grid(row=0, column=0, sticky="ns")
        barre.pack_propagate(False)

        contenu = tk.Frame(coque, bg=BG)
        contenu.grid(row=0, column=1, sticky="nsew")
        contenu.rowconfigure(0, weight=1)
        contenu.columnconfigure(0, weight=1)
        self.contenu = contenu

        # --- Barre latérale
        tk.Label(barre, text="JULANDE001", font=(self.famille, 17, "bold"), bg=PANEL, fg=CYAN).pack(
            anchor="w", padx=22, pady=(24, 0))
        tk.Label(barre, text=self.nom, font=self.f_petit, bg=PANEL, fg=MUET).pack(anchor="w", padx=22, pady=(2, 22))

        for cle, titre in (("chat", "Conversation"), ("memoire", "Mémoire"),
                           ("connaissances", "Connaissances"), ("systeme", "Système"),
                           ("reglages", "Réglages")):
            bouton = Bouton(barre, titre, lambda c=cle: self._aller(c), fond=PANEL, police=self.f_gras,
                            padx=22, pady=11, ancre="w")
            bouton.pack(fill="x")
            self.nav[cle] = bouton

        tk.Frame(barre, bg=PANEL).pack(fill="both", expand=True)

        bas = tk.Frame(barre, bg=PANEL)
        bas.pack(fill="x", padx=22, pady=(0, 22))
        tk.Label(bas, text="État des modules", font=self.f_petit, bg=PANEL, fg=MUET).pack(anchor="w", pady=(0, 6))
        for cle, titre in (("cerveau", "Cerveau"), ("memoire", "Mémoire"), ("voix", "Voix"),
                           ("micro", "Micro"), ("connaissances", "Connaissances")):
            ligne = tk.Frame(bas, bg=PANEL)
            ligne.pack(fill="x", pady=1)
            point = tk.Label(ligne, text="●", font=self.f_petit, bg=PANEL, fg=MUET)
            point.pack(side="left")
            texte = tk.Label(ligne, text=titre, font=self.f_petit, bg=PANEL, fg=TEXTE)
            texte.pack(side="left", padx=6)
            self.pastilles[cle] = (point, texte)

        # --- Pages
        for cle, fabrique in (("chat", self._page_chat), ("memoire", self._page_memoire),
                              ("connaissances", self._page_connaissances),
                              ("systeme", self._page_systeme), ("reglages", self._page_reglages)):
            cadre = tk.Frame(contenu, bg=BG)
            cadre.grid(row=0, column=0, sticky="nsew")
            self.pages[cle] = cadre
            fabrique(cadre)

    def _aller(self, cle: str) -> None:
        self.pages[cle].tkraise()
        for nom, bouton in self.nav.items():
            if nom == cle:
                bouton.recolorer(PANEL_2, CYAN)
            else:
                bouton.recolorer(PANEL, TEXTE)
        if cle == "memoire":
            self._rafraichir_memoire()
        elif cle == "connaissances":
            self._rafraichir_connaissances()
        elif cle == "systeme":
            self._rafraichir_systeme()
        elif cle == "chat":
            self.entree.focus_set()

    def _maj_pastilles(self) -> None:
        for cle, (point, _texte) in self.pastilles.items():
            etat = self.projet.etat(cle)
            if etat is None:
                point.config(fg=MUET)
            else:
                point.config(fg=VERT if etat.ok else (ROUGE if etat.ok is False else JAUNE))

    def _entete(self, parent: tk.Frame, titre: str, sous_titre: str) -> tk.Frame:
        haut = tk.Frame(parent, bg=PANEL)
        haut.pack(fill="x")
        gauche = tk.Frame(haut, bg=PANEL)
        gauche.pack(side="left", padx=26, pady=16)
        tk.Label(gauche, text=titre, font=self.f_titre, bg=PANEL, fg=TEXTE).pack(anchor="w")
        tk.Label(gauche, text=sous_titre, font=self.f_petit, bg=PANEL, fg=MUET).pack(anchor="w")
        droite = tk.Frame(haut, bg=PANEL)
        droite.pack(side="right", padx=14)
        tk.Frame(parent, bg=CYAN, height=2).pack(fill="x")
        return droite

    # ------------------------------------------------------
    # Page Conversation
    # ------------------------------------------------------

    def _page_chat(self, p: tk.Frame) -> None:
        droite = self._entete(p, "Conversation", "Écris ou parle, la langue est détectée automatiquement.")
        Bouton(droite, "Effacer", self._effacer_chat, police=self.f_petit).pack(side="right", padx=3)
        Bouton(droite, "Stop voix", self._arreter_voix, police=self.f_petit).pack(side="right", padx=3)
        self.badge_langue = tk.Label(droite, text="Langue : auto", font=self.f_petit, bg=PANEL, fg=VIOLET, padx=10)
        self.badge_langue.pack(side="right")

        zone = tk.Frame(p, bg=BG)
        zone.pack(fill="both", expand=True)
        self.chat = tk.Text(zone, bg=BG, fg=TEXTE, font=(self.famille, self.taille_texte), wrap="word",
                            relief="flat", highlightthickness=0, padx=30, pady=18,
                            cursor="arrow", state="disabled", spacing2=3)
        barre = tk.Scrollbar(zone, command=self.chat.yview, troughcolor=BG, bd=0)
        self.chat.configure(yscrollcommand=barre.set)
        barre.pack(side="right", fill="y")
        self.chat.pack(side="left", fill="both", expand=True)

        self.chat.tag_configure("nom_bot", foreground=CYAN, font=self.f_petit,
                                lmargin1=30, lmargin2=30, spacing1=16)
        self.chat.tag_configure("nom_user", foreground=VIOLET, font=self.f_petit,
                                justify="right", rmargin=30, spacing1=16)
        self.chat.tag_configure("bot", background=BULLE_BOT, lmargin1=30, lmargin2=30,
                                rmargin=160, spacing1=4, spacing3=8)
        self.chat.tag_configure("user", background=BULLE_USER, justify="right",
                                lmargin1=160, lmargin2=160, rmargin=30, spacing1=4, spacing3=8)
        self.chat.tag_configure("erreur", foreground=ROUGE, lmargin1=30, lmargin2=30, spacing1=8)

        self.lbl_pensee = tk.Label(p, text="", font=self.f_petit, bg=BG, fg=MUET, anchor="w")
        self.lbl_pensee.pack(fill="x", padx=32)

        puces = tk.Frame(p, bg=BG)
        puces.pack(fill="x", padx=26, pady=(2, 8))
        for texte in SUGGESTIONS:
            Bouton(puces, texte, lambda t=texte: self._envoyer_texte(t), fond=PANEL, survol=PANEL_2,
                   police=self.f_petit, padx=12, pady=6).pack(side="left", padx=4)

        bas = tk.Frame(p, bg=BG)
        bas.pack(fill="x", padx=26, pady=(0, 20))
        contour = tk.Frame(bas, bg=PANEL_2, padx=1, pady=1)
        contour.pack(side="left", fill="x", expand=True)
        self.entree = tk.Entry(contour, font=(self.famille, 13), bg=PANEL, fg=TEXTE,
                               insertbackground=CYAN, relief="flat")
        self.entree.pack(fill="x", ipady=12, ipadx=12)
        self.entree.bind("<Return>", lambda _e: self._envoyer())
        self.entree.bind("<FocusIn>", lambda _e: contour.config(bg=CYAN))
        self.entree.bind("<FocusOut>", lambda _e: contour.config(bg=PANEL_2))

        self.btn_micro = Bouton(bas, "Micro", self._ecouter, police=self.f_gras, pady=12)
        self.btn_micro.pack(side="left", padx=(8, 0))
        Bouton(bas, "Envoyer", self._envoyer, fond=CYAN, couleur=BG, survol=CYAN_CLAIR,
               police=self.f_gras, pady=12, padx=22).pack(side="left", padx=(8, 0))

    def _ecrire(self, texte: str, *tags: str) -> None:
        self.chat.config(state="normal")
        self.chat.insert("end", texte, tags)
        self.chat.config(state="disabled")
        self.chat.see("end")

    def _message_user(self, texte: str) -> None:
        self._ecrire(f"{self.nom}\n", "nom_user")
        self._ecrire(f" {texte} \n", "user")

    def _message_bot(self, texte: str, parler_aussi: bool = False, apres: Optional[Callable] = None) -> None:
        self._ecrire("JULANDE001\n", "nom_bot")
        self._ecrire(" ", "bot")
        if parler_aussi and self.reponse_vocale:
            self._parler(texte)
        self.occupe = True
        if self.effet_machine:
            self._taper(texte, 0, apres)
        else:
            self._ecrire(texte + " \n", "bot")
            self._fin_message(apres)

    def _taper(self, texte: str, i: int, apres: Optional[Callable]) -> None:
        if i < len(texte):
            pas = 3 if len(texte) > 300 else (2 if len(texte) > 120 else 1)
            self._ecrire(texte[i:i + pas], "bot")
            self.after(9, self._taper, texte, i + pas, apres)
        else:
            self._ecrire(" \n", "bot")
            self._fin_message(apres)

    def _fin_message(self, apres: Optional[Callable]) -> None:
        self.occupe = False
        if apres:
            apres()

    def _effacer_chat(self) -> None:
        self.chat.config(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.config(state="disabled")

    def _animer_pensee(self) -> None:
        if not self.reflechit:
            self.lbl_pensee.config(text="")
            return
        self._points = (self._points + 1) % 4
        self.lbl_pensee.config(text="JULANDE001 réfléchit" + "." * self._points)
        self.after(350, self._animer_pensee)

    # --- Envoi

    def _envoyer(self) -> None:
        texte = self.entree.get().strip()
        if texte:
            self._envoyer_texte(texte)

    def _envoyer_texte(self, texte: str) -> None:
        if self.occupe:
            return
        self.entree.delete(0, "end")
        self._traiter(texte)

    def _detecter(self, texte: str) -> str:
        if self.projet.detecter_langue is None:
            return self.langue
        try:
            return self.projet.detecter_langue(texte, repli=self.langue)
        except Exception:  # noqa: BLE001
            return self.langue

    def _traiter(self, question: str) -> None:
        self.langue = self._detecter(question)
        self.badge_langue.config(text=f"Langue : {NOMS_LANGUES.get(self.langue, self.langue)}")
        self.stats["langues"][self.langue] += 1
        self._message_user(question)
        self._aller("chat")

        if question.strip().lower() in MOTS_SORTIE:
            self.occupe = True
            threading.Thread(target=self._travail_sortie, daemon=True).start()
            return

        if self.projet.penser is None:
            self._message_bot("Mon cerveau n'est pas chargé. Ouvre la page Système : "
                              "l'erreur et la commande de correction y sont affichées.")
            return

        self.occupe = True
        self.reflechit = True
        self._animer_pensee()
        threading.Thread(target=self._travail_question, args=(question,), daemon=True).start()

    # --- Threads : ils ne touchent jamais aux widgets, tout passe par la file

    def _travail_question(self, question: str) -> None:
        debut = time.perf_counter()
        try:
            reponse = self.projet.penser(question=question, langue=self.langue, utilisateur=self.nom)
            self.evenements.put(("reponse", (reponse, time.perf_counter() - debut)))
        except Exception as erreur:  # noqa: BLE001
            self.evenements.put(("erreur", decrire_erreur(erreur)))

    def _travail_sortie(self) -> None:
        message = f"Goodbye {self.nom}."
        try:
            if self.langue != "en" and self.projet.langage is not None:
                message = self.projet.langage.depuis_interne(message, self.langue)
        except Exception:  # noqa: BLE001
            pass
        self.evenements.put(("sortie", message))

    def _travail_micro(self) -> None:
        texte = None
        try:
            if self.projet.ecouter is not None:
                texte = self.projet.ecouter(self.langue)
        except Exception:  # noqa: BLE001
            texte = None
        self.evenements.put(("micro", texte))

    def _lire_evenements(self) -> None:
        try:
            while True:
                genre, contenu = self.evenements.get_nowait()
                self._traiter_evenement(genre, contenu)
        except queue.Empty:
            pass
        self.after(80, self._lire_evenements)

    def _traiter_evenement(self, genre: str, contenu: Any) -> None:
        if genre == "progression":
            if self.accueil.winfo_exists():
                self.lbl_progression.config(text=f"Chargement : {contenu}", fg=MUET)

        elif genre == "charge":
            self.charge_termine = True
            if hasattr(self, "accueil") and self.accueil.winfo_exists():
                self._afficher_resultats_accueil()
                self.btn_commencer.changer("Commencer")
                self.btn_commencer.recolorer(CYAN, BG, CYAN_CLAIR)
                self.btn_commencer.activer(True)
            if self.pastilles:
                self._maj_pastilles()
                if self.pages and self.nav:
                    self._rafraichir_systeme()

        elif genre == "reponse":
            reponse, duree = contenu
            self.reflechit = False
            self.stats["messages"] += 1
            self.stats["temps"].append(duree)
            self._message_bot(reponse, parler_aussi=True, apres=self._apres_reponse)

        elif genre == "erreur":
            self.reflechit = False
            self.occupe = False
            self._ecrire(f"Erreur : {contenu}\n", "erreur")

        elif genre == "sortie":
            self._message_bot(contenu, parler_aussi=True, apres=lambda: self._fermer_apres_voix(40))

        elif genre == "micro":
            self.btn_micro.changer("Micro")
            self.btn_micro.recolorer(PANEL, TEXTE)
            self.occupe = False
            if contenu:
                self._traiter(contenu)
            elif self.mode_voix:
                self.after(600, self._ecouter)

    def _apres_reponse(self) -> None:
        if self.mode_voix:
            self.after(500, self._attendre_voix_puis_ecouter)

    def _attendre_voix_puis_ecouter(self) -> None:
        if self.processus_voix is not None and self.processus_voix.poll() is None:
            self.after(300, self._attendre_voix_puis_ecouter)
        else:
            self._ecouter()

    # ------------------------------------------------------
    # Micro et voix (la voix tourne dans un sous-processus : pas de blocage,
    # et on peut la couper avec « Stop voix »)
    # ------------------------------------------------------

    def _ecouter(self) -> None:
        if self.occupe:
            return
        if self.projet.ecouter is None:
            self._ecrire("Micro indisponible : voir la page Système.\n", "erreur")
            return
        self.occupe = True
        self.btn_micro.changer("Écoute…")
        self.btn_micro.recolorer(ROUGE, BG)
        threading.Thread(target=self._travail_micro, daemon=True).start()

    def _parler(self, texte: str) -> None:
        if not self.projet.voix_ok or not texte.strip():
            return
        self._arreter_voix()
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import voix; voix.parler(sys.argv[2])")
        options: dict[str, Any] = {}
        if os.name == "nt":
            options["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
        try:
            self.processus_voix = subprocess.Popen(
                [sys.executable, "-c", code, DOSSIER, texte],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **options)
        except Exception:  # noqa: BLE001
            self.processus_voix = None

    def _arreter_voix(self) -> None:
        processus = self.processus_voix
        if processus is not None and processus.poll() is None:
            try:
                processus.terminate()
            except Exception:  # noqa: BLE001
                pass
        self.processus_voix = None

    def _fermer_apres_voix(self, essais: int) -> None:
        enCours = self.processus_voix is not None and self.processus_voix.poll() is None
        if enCours and essais > 0:
            self.after(250, self._fermer_apres_voix, essais - 1)
        else:
            self.after(600, self._fermer)

    def _fermer(self) -> None:
        self._arreter_voix()
        self.destroy()

    # ------------------------------------------------------
    # Page Mémoire
    # ------------------------------------------------------

    def _page_memoire(self, p: tk.Frame) -> None:
        droite = self._entete(p, "Mémoire", "Les questions déjà posées et les réponses gardées pour toi.")
        Bouton(droite, "Vider ma mémoire", self._vider_memoire, police=self.f_petit).pack(side="right", padx=3)
        Bouton(droite, "Actualiser", self._rafraichir_memoire, police=self.f_petit).pack(side="right", padx=3)

        self.txt_memoire = self._zone_texte(p)
        self.txt_memoire.tag_configure("date", foreground=MUET, font=self.f_petit, spacing1=14)
        self.txt_memoire.tag_configure("q", foreground=VIOLET, font=self.f_gras)
        self.txt_memoire.tag_configure("r", foreground=TEXTE)
        self.txt_memoire.tag_configure("vide", foreground=MUET)

    def _zone_texte(self, parent: tk.Frame) -> tk.Text:
        zone = tk.Frame(parent, bg=BG)
        zone.pack(fill="both", expand=True)
        texte = tk.Text(zone, bg=BG, fg=TEXTE, font=self.f_texte, wrap="word", relief="flat",
                        highlightthickness=0, padx=30, pady=14, state="disabled", cursor="arrow")
        barre = tk.Scrollbar(zone, command=texte.yview, troughcolor=BG, bd=0)
        texte.configure(yscrollcommand=barre.set)
        barre.pack(side="right", fill="y")
        texte.pack(side="left", fill="both", expand=True)
        return texte

    def _remplir(self, zone: tk.Text, morceaux: list[tuple[str, str]]) -> None:
        zone.config(state="normal")
        zone.delete("1.0", "end")
        for texte, tag in morceaux:
            zone.insert("end", texte, tag)
        zone.config(state="disabled")

    def _rafraichir_memoire(self) -> None:
        memoire = self.projet.memoire
        if memoire is None:
            self._remplir(self.txt_memoire, [("Le module mémoire n'est pas chargé (voir page Système).", "vide")])
            return
        historique = memoire.afficher(self.nom).get(self.nom, [])
        if not historique:
            self._remplir(self.txt_memoire, [("Aucun souvenir pour l'instant. Pose une question dans Conversation.", "vide")])
            return
        morceaux: list[tuple[str, str]] = []
        for echange in reversed(historique):
            date = str(echange.get("horodatage", ""))[:16].replace("T", " ")
            morceaux += [(date + "\n", "date"), (f"Q : {echange.get('question', '')}\n", "q"),
                         (f"R : {echange.get('reponse', '')}\n", "r")]
        self._remplir(self.txt_memoire, morceaux)

    def _vider_memoire(self) -> None:
        if self.projet.memoire is None:
            return
        if messagebox.askyesno("Vider la mémoire", f"Effacer tous les souvenirs de « {self.nom} » ?"):
            self.projet.memoire.vider(self.nom)
            self._rafraichir_memoire()

    # ------------------------------------------------------
    # Page Connaissances
    # ------------------------------------------------------

    def _page_connaissances(self, p: tk.Frame) -> None:
        droite = self._entete(p, "Connaissances", "Ce que JULANDE001 sait sans chercher sur le web.")
        self.var_filtre = tk.StringVar()
        contour = tk.Frame(droite, bg=PANEL_2, padx=1, pady=1)
        contour.pack(side="right", padx=3)
        champ = tk.Entry(contour, textvariable=self.var_filtre, font=self.f_texte, bg=BG, fg=TEXTE,
                         insertbackground=CYAN, relief="flat", width=22)
        champ.pack(ipady=6, ipadx=8)
        tk.Label(droite, text="Filtrer", font=self.f_petit, bg=PANEL, fg=MUET).pack(side="right", padx=6)
        self.var_filtre.trace_add("write", lambda *_a: self._rafraichir_connaissances())

        self.bandeau_meu = tk.Frame(p, bg=PANEL_2)
        tk.Label(self.bandeau_meu, text="connaissances.json est introuvable, mais meu.json existe.",
                 font=self.f_texte, bg=PANEL_2, fg=JAUNE).pack(side="left", padx=20, pady=12)
        Bouton(self.bandeau_meu, "Utiliser meu.json", self._utiliser_meu, fond=JAUNE, couleur=BG,
               survol="#FFD98A", police=self.f_gras).pack(side="right", padx=16, pady=8)

        self.txt_connaissances = self._zone_texte(p)
        t = self.txt_connaissances
        t.tag_configure("cat", foreground=CYAN, font=self.f_gras, spacing1=18, spacing3=4)
        t.tag_configure("pat", foreground=VIOLET, spacing1=8)
        t.tag_configure("rep", foreground=TEXTE, lmargin1=18, lmargin2=18)
        t.tag_configure("vide", foreground=MUET)

    def _chemin_connaissances(self) -> str:
        if self.projet.logique is not None:
            return self.projet.logique.CHEMIN_CONNAISSANCES
        return os.path.join(DOSSIER, "connaissances.json")

    def _utiliser_meu(self) -> None:
        source = os.path.join(DOSSIER, "meu.json")
        cible = self._chemin_connaissances()
        try:
            shutil.copyfile(source, cible)
            if self.projet.logique is not None:
                self.projet.logique.charger_connaissances(forcer=True)
        except Exception as erreur:  # noqa: BLE001
            messagebox.showerror("Copie impossible", decrire_erreur(erreur))
            return
        self._rafraichir_connaissances()
        self._lancer_chargement()

    def _rafraichir_connaissances(self) -> None:
        manque = not os.path.exists(self._chemin_connaissances())
        if manque and os.path.exists(os.path.join(DOSSIER, "meu.json")):
            self.bandeau_meu.pack(fill="x", before=self.txt_connaissances.master)
        else:
            self.bandeau_meu.pack_forget()

        if self.projet.logique is None:
            self._remplir(self.txt_connaissances, [("Le module logique n'est pas chargé (voir page Système).", "vide")])
            return
        base = self.projet.logique.charger_connaissances()
        filtre = self.var_filtre.get().strip().lower()
        morceaux: list[tuple[str, str]] = []
        total = 0
        for categorie, entrees in base.items():
            if categorie == "meta" or not isinstance(entrees, list):
                continue
            lignes = []
            for entree in entrees:
                motifs = entree.get("patterns", [])
                reponse = entree.get("answer", "")
                if filtre and filtre not in (" ".join(motifs) + " " + reponse).lower():
                    continue
                lignes.append((motifs, reponse))
            if not lignes:
                continue
            total += len(lignes)
            morceaux.append((f"{categorie}  ({len(lignes)})\n", "cat"))
            for motifs, reponse in lignes:
                morceaux.append(("   /   ".join(motifs) + "\n", "pat"))
                morceaux.append((reponse + "\n", "rep"))
        if not morceaux:
            morceaux = [("Aucune connaissance à afficher." if not manque else
                         "Aucune base de connaissances chargée : connaissances.json est absent.", "vide")]
        self._remplir(self.txt_connaissances, morceaux)

    # ------------------------------------------------------
    # Page Système
    # ------------------------------------------------------

    def _page_systeme(self, p: tk.Frame) -> None:
        droite = self._entete(p, "Système", "État de chaque module, erreurs et statistiques de la session.")
        Bouton(droite, "Relancer le diagnostic", self._relancer_diagnostic, police=self.f_petit).pack(side="right")

        self.zone_modules = tk.Frame(p, bg=BG)
        self.zone_modules.pack(fill="both", expand=True, padx=26, pady=14)

    def _relancer_diagnostic(self) -> None:
        self._lancer_chargement()

    def _rafraichir_systeme(self) -> None:
        if not hasattr(self, "zone_modules"):
            return
        for enfant in self.zone_modules.winfo_children():
            enfant.destroy()

        tk.Label(self.zone_modules, text=f"Dossier du projet : {DOSSIER}", font=self.f_petit,
                 bg=BG, fg=MUET, anchor="w").pack(fill="x", pady=(0, 10))

        for etat in self.projet.etats:
            couleur = VERT if etat.ok else (ROUGE if etat.ok is False else JAUNE)
            carte = tk.Frame(self.zone_modules, bg=PANEL)
            carte.pack(fill="x", pady=3)
            tk.Label(carte, text="●", font=self.f_texte, bg=PANEL, fg=couleur).pack(side="left", padx=(16, 8), pady=10)
            tk.Label(carte, text=etat.titre, font=self.f_gras, bg=PANEL, fg=TEXTE, width=14, anchor="w").pack(side="left")
            tk.Label(carte, text=etat.detail, font=self.f_texte, bg=PANEL, fg=TEXTE if etat.ok else couleur,
                     anchor="w", justify="left", wraplength=640).pack(side="left", padx=8, fill="x", expand=True)

        temps = self.stats["temps"]
        moyenne = f"{sum(temps) / len(temps):.1f} s" if temps else "—"
        langues = ", ".join(f"{NOMS_LANGUES.get(l, l)} ×{n}" for l, n in self.stats["langues"].most_common()) or "—"
        tk.Label(self.zone_modules, text="Cette session", font=self.f_gras, bg=BG, fg=CYAN, anchor="w").pack(
            fill="x", pady=(22, 4))
        tk.Label(self.zone_modules,
                 text=f"Réponses : {self.stats['messages']}     Temps moyen : {moyenne}     Langues : {langues}",
                 font=self.f_texte, bg=BG, fg=TEXTE, anchor="w").pack(fill="x")
        self._maj_pastilles()

    # ------------------------------------------------------
    # Page Réglages
    # ------------------------------------------------------

    def _page_reglages(self, p: tk.Frame) -> None:
        self._entete(p, "Réglages", "Ces choix s'appliquent tout de suite.")
        corps = tk.Frame(p, bg=BG)
        corps.pack(fill="both", expand=True, padx=26, pady=14)

        def ligne(titre: str, aide: str) -> tk.Frame:
            carte = tk.Frame(corps, bg=PANEL)
            carte.pack(fill="x", pady=4)
            texte = tk.Frame(carte, bg=PANEL)
            texte.pack(side="left", padx=20, pady=14)
            tk.Label(texte, text=titre, font=self.f_gras, bg=PANEL, fg=TEXTE, anchor="w").pack(anchor="w")
            tk.Label(texte, text=aide, font=self.f_petit, bg=PANEL, fg=MUET, anchor="w").pack(anchor="w")
            return carte

        def interrupteur(carte: tk.Frame, lire: Callable[[], bool], changer: Callable[[], None]) -> None:
            def libelle() -> str:
                return "Activé" if lire() else "Désactivé"

            def basculer() -> None:
                changer()
                bouton.changer(libelle())
                bouton.recolorer(CYAN if lire() else PANEL_2, BG if lire() else TEXTE)

            bouton = Bouton(carte, libelle(), basculer, fond=CYAN if lire() else PANEL_2,
                            couleur=BG if lire() else TEXTE, police=self.f_gras, padx=20)
            bouton.pack(side="right", padx=16)

        def inverser(attribut: str) -> Callable[[], None]:
            return lambda: setattr(self, attribut, not getattr(self, attribut))

        interrupteur(ligne("Réponse vocale", "JULANDE001 lit ses réponses à voix haute."),
                     lambda: self.reponse_vocale, inverser("reponse_vocale"))
        interrupteur(ligne("Effet machine à écrire", "Le texte apparaît lettre par lettre."),
                     lambda: self.effet_machine, inverser("effet_machine"))
        interrupteur(ligne("Écoute automatique", "Le micro se rouvre après chaque réponse."),
                     lambda: self.mode_voix, inverser("mode_voix"))

        carte = ligne("Taille du texte", "Pour la conversation.")
        self.lbl_taille = tk.Label(carte, text=str(self.taille_texte), font=self.f_gras, bg=PANEL, fg=CYAN, width=3)
        Bouton(carte, "A+", lambda: self._changer_taille(1), police=self.f_gras, fond=PANEL_2, padx=14).pack(side="right", padx=(4, 16))
        self.lbl_taille.pack(side="right")
        Bouton(carte, "A−", lambda: self._changer_taille(-1), police=self.f_gras, fond=PANEL_2, padx=14).pack(side="right", padx=4)

    def _changer_taille(self, delta: int) -> None:
        self.taille_texte = max(9, min(22, self.taille_texte + delta))
        self.chat.config(font=(self.famille, self.taille_texte))
        self.lbl_taille.config(text=str(self.taille_texte))


# ==========================================================
# Démarrage (les erreurs de lancement s'affichent dans une fenêtre)
# ==========================================================

def main() -> None:
    try:
        Application().mainloop()
    except Exception as erreur:  # noqa: BLE001
        import traceback
        details = traceback.format_exc()
        print(details)
        try:
            racine = tk.Tk()
            racine.withdraw()
            messagebox.showerror("JULANDE001 — erreur au démarrage", f"{decrire_erreur(erreur)}\n\n{details[-900:]}")
        except Exception:  # noqa: BLE001
            pass
        input("Appuie sur Entrée pour fermer…")


if __name__ == "__main__":
    main()
