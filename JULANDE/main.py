# ==========================================================
# JULANDE001
# Artificial Intelligence System — v2.0 "Nexus"
# ==========================================================

from __future__ import annotations

import sys
import time
import traceback
from typing import Optional

from reconnaissance_vocale import ecouter
from langage import detecter_langue, depuis_interne
from cerveau import penser
from voix import parler


DEBUG = False  # Passe à True pour voir les stack traces complètes en cas d'erreur


# ==========================================================
# Palette futuriste (codes ANSI)
# ==========================================================

class Couleur:
    CYAN = "\033[96m"
    CYAN_SOMBRE = "\033[36m"
    VIOLET = "\033[95m"
    BLEU = "\033[94m"
    VERT = "\033[92m"
    JAUNE = "\033[93m"
    ROUGE = "\033[91m"
    GRIS = "\033[90m"
    GRAS = "\033[1m"
    RESET = "\033[0m"


MOTS_SORTIE = {
    "exit", "quit", "bye", "goodbye", "sair", "salir",
    "au revoir", "adeus", "chao", "tchau", "sortir", "sair fora",
}


# ==========================================================
# Affichage effet "machine" (texte qui se dessine progressivement)
# ==========================================================

def afficher_effet(texte: str, delai: float = 0.012, couleur: str = Couleur.CYAN) -> None:
    """Affiche un texte caractère par caractère pour un rendu plus vivant."""
    sys.stdout.write(couleur)
    for caractere in texte:
        sys.stdout.write(caractere)
        sys.stdout.flush()
        time.sleep(delai)
    sys.stdout.write(Couleur.RESET + "\n")


# ==========================================================
# Logo futuriste
# ==========================================================

def afficher_logo() -> None:
    logo = f"""{Couleur.CYAN}{Couleur.GRAS}
   ╔═══════════════════════════════════════════════════════════╗
   ║                                                           ║
   ║      ██╗██╗   ██╗██╗      █████╗ ███╗   ██╗██████╗ ███████╗
   ║      ██║██║   ██║██║     ██╔══██╗████╗  ██║██╔══██╗██╔════╝
   ║      ██║██║   ██║██║     ███████║██╔██╗ ██║██║  ██║█████╗  
   ║      ██║██║   ██║██║     ██╔══██║██║╚██╗██║██║  ██║██╔══╝  
   ║      ██║╚██████╔╝███████╗██║  ██║██║ ╚████║██████╔╝███████╗
   ║      ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝╚═╝  ╚═══╝╚═════╝ ╚══════╝
   ║                                                           ║
   ║              0 1  · A R T I F I C I A L   I N T E L L I G E N C E   S Y S T E M ·  1 0
   ║                                                           ║
   ╚═══════════════════════════════════════════════════════════╝
{Couleur.RESET}"""
    print(logo)


def sequence_demarrage() -> None:
    """Petite animation de 'boot' pour renforcer l'ambiance futuriste."""
    etapes = [
        "Initialisation du noyau neuronal",
        "Calibrage des modules linguistiques",
        "Connexion au moteur de raisonnement",
        "Synchronisation vocale",
        "Système prêt",
    ]

    for etape in etapes:
        sys.stdout.write(f"{Couleur.GRIS}[{Couleur.VERT}●{Couleur.GRIS}] {etape}...{Couleur.RESET}")
        sys.stdout.flush()
        time.sleep(0.35)
        print(f" {Couleur.VERT}OK{Couleur.RESET}")

    print()


# ==========================================================
# Traduction messages système (avec repli de sécurité)
# ==========================================================

def traduire_message(message: str, langue: str) -> str:
    """Traduit un message vers la langue choisie.

    En cas d'échec du service de traduction, le message original (anglais)
    est renvoyé plutôt que de laisser le programme planter.
    """
    if langue == "en":
        return message

    try:
        return depuis_interne(message, langue)

    except Exception as erreur:
        if DEBUG:
            traceback.print_exc()
        print(f"{Couleur.JAUNE}[Avertissement] Traduction indisponible ({erreur}). "
              f"Affichage en anglais.{Couleur.RESET}")
        return message


# ==========================================================
# Message d'accueil
# ==========================================================
# La langue de l'utilisateur n'est plus choisie à l'avance : elle est détectée
# automatiquement à partir de son premier message (texte ou voix). Le message
# d'accueil reste donc générique et multilingue tant qu'aucun message n'a été reçu.

def message_accueil(nom: str) -> str:
    return f"""
Hello / Bonjour / Hola / Olá {nom}!

I am JULANDE001 — write or speak in any language, I will detect it automatically.
(Écris ou parle dans n'importe quelle langue, je l'adapterai automatiquement.)

Created by Antoine Marc Curry Meme.

I can help with:

- Medicine
- Robotics
- Automation
- Artificial Intelligence
- Programming
- Mathematics
- Physics
- Science
- Education
- Research

I am ready to help you.

Type exit to leave.
"""


# ==========================================================
# Saisie du nom (avec validation)
# ==========================================================

def demander_nom() -> str:
    while True:
        nom = input(f"{Couleur.BLEU}\nName: {Couleur.RESET}").strip()

        if nom:
            return nom

        print(f"{Couleur.ROUGE}Please enter a valid name.{Couleur.RESET}")


# ==========================================================
# Choisir mode
# ==========================================================

def choisir_mode() -> str:
    print(f"\n{Couleur.VIOLET}Choose input mode:{Couleur.RESET}")
    print("1 - Text")
    print("2 - Voice")

    while True:
        choix = input(f"\n{Couleur.BLEU}Mode: {Couleur.RESET}").strip().lower()

        if choix in ["1", "text", "texte"]:
            print(f"{Couleur.VERT}Mode: Text{Couleur.RESET}")
            return "texte"

        if choix in ["2", "voice", "voix"]:
            print(f"{Couleur.VERT}Mode: Voice{Couleur.RESET}")
            return "voix"

        print(f"{Couleur.ROUGE}Invalid choice. Use 1 or 2.{Couleur.RESET}")


# ==========================================================
# Détection de sortie (insensible à la langue choisie)
# ==========================================================

def est_commande_sortie(question: str) -> bool:
    return question.strip().lower() in MOTS_SORTIE


# ==========================================================
# Récupération de la question utilisateur
# ==========================================================

def obtenir_question(mode: str, langue: str) -> Optional[str]:
    try:
        if mode == "voix":
            print(f"\n{Couleur.CYAN}🎤 Listening...{Couleur.RESET}")
            return ecouter(langue)

        return input(f"\n{Couleur.BLEU}You: {Couleur.RESET}").strip()

    except Exception as erreur:
        if DEBUG:
            traceback.print_exc()
        print(f"{Couleur.ROUGE}[Erreur d'entrée] {erreur}{Couleur.RESET}")
        return None


# ==========================================================
# Programme principal
# ==========================================================

def programme() -> None:
    afficher_logo()
    sequence_demarrage()

    nom = demander_nom()
    mode = choisir_mode()

    # Langue de repli tant qu'aucun message n'a encore été analysé.
    # Utilisée aussi comme indice pour la reconnaissance vocale au premier tour.
    langue = "en"

    accueil = message_accueil(nom)

    afficher_effet(accueil, couleur=Couleur.CYAN)
    parler(accueil)

    while True:
        try:
            question = obtenir_question(mode, langue)

            if not question:
                continue

            # Détection automatique : chaque message peut changer de langue.
            # En cas de doute (texte trop court), on garde la dernière langue connue.
            langue = detecter_langue(question, repli=langue)

            if est_commande_sortie(question):
                sortie = traduire_message(f"Goodbye {nom}.", langue)
                afficher_effet(f"\nJULANDE001: {sortie}", couleur=Couleur.VIOLET)
                parler(sortie)
                break

            reponse = penser(
                question=question,
                langue=langue,
                utilisateur=nom,
            )

            afficher_effet(f"\nJULANDE001: {reponse}", couleur=Couleur.CYAN)
            parler(reponse)

        except KeyboardInterrupt:
            print(f"\n{Couleur.JAUNE}JULANDE001 stopped.{Couleur.RESET}")
            break

        except Exception as erreur:
            if DEBUG:
                traceback.print_exc()
            print(f"\n{Couleur.ROUGE}JULANDE001 Error: {erreur}{Couleur.RESET}")


# ==========================================================
# Démarrage
# ==========================================================

if __name__ == "__main__":
    programme()