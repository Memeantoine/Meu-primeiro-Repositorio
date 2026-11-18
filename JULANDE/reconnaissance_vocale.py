# ==========================================================
# reconnaissance_vocale.py
# Reconnaissance vocale de JULANDE001
# ==========================================================

from __future__ import annotations

import time
from typing import Optional

import speech_recognition as sr


# ==========================================================
# Palette (cohérente avec main.py)
# ==========================================================

class Couleur:
    CYAN = "\033[96m"
    VERT = "\033[92m"
    JAUNE = "\033[93m"
    ROUGE = "\033[91m"
    GRIS = "\033[90m"
    RESET = "\033[0m"


# ==========================================================
# Réglages
# ==========================================================

DUREE_CALIBRAGE_BRUIT = 1        # secondes d'écoute silencieuse pour calibrer le bruit ambiant
TIMEOUT_ATTENTE = 10             # secondes max d'attente avant qu'un son commence
LIMITE_PHRASE = 15               # durée max d'une phrase captée
INDEX_MICROPHONE: Optional[int] = None  # force un micro précis (voir lister_microphones()), None = par défaut

# Correspondance langue JULANDE001 -> Google Speech
LANGUES_VOCALES = {
    "fr": "fr-FR",
    "en": "en-US",
    "pt": "pt-BR",
    "es": "es-ES",
    "it": "it-IT",
    "de": "de-DE",
    "nl": "nl-NL",
    "ru": "ru-RU",
    "zh-CN": "zh-CN",
    "ja": "ja-JP",
    "ko": "ko-KR",
    "ar": "ar-SA",
    "ht": "ht-HT",
}


# ==========================================================
# Utilitaire : lister les microphones disponibles
# ==========================================================

def lister_microphones() -> None:
    """Affiche les microphones détectés sur le système, avec leur index.
    Utile pour renseigner INDEX_MICROPHONE si le micro par défaut n'est
    pas le bon (cas fréquent avec plusieurs périphériques audio)."""
    noms = sr.Microphone.list_microphone_names()

    if not noms:
        print(f"{Couleur.ROUGE}Aucun microphone détecté sur ce système.{Couleur.RESET}")
        return

    for index, nom in enumerate(noms):
        print(f"{Couleur.CYAN}{index}{Couleur.RESET} — {nom}")


# ==========================================================
# Écoute et reconnaissance
# ==========================================================

def ecouter(langue: str = "fr") -> Optional[str]:
    """Écoute le microphone et retourne le texte reconnu.

    Retourne None (et jamais une chaîne d'erreur) quand rien n'a pu être
    transcrit — silence, incompréhension, service indisponible ou
    microphone absent. C'est essentiel : main.py fait `if not question:
    continue`, donc un None est correctement ignoré, alors qu'une chaîne
    comme "No speech detected." serait envoyée telle quelle au cerveau
    comme si c'était une vraie question de l'utilisateur.
    """
    reconnaissance = sr.Recognizer()

    try:
        with sr.Microphone(device_index=INDEX_MICROPHONE) as source:
            print(f"{Couleur.CYAN}\n🎤 JULANDE001 écoute...{Couleur.RESET}")

            reconnaissance.adjust_for_ambient_noise(source, duration=DUREE_CALIBRAGE_BRUIT)

            debut = time.perf_counter()
            audio = reconnaissance.listen(source, timeout=TIMEOUT_ATTENTE, phrase_time_limit=LIMITE_PHRASE)
            duree_ecoute = time.perf_counter() - debut

        code_langue = LANGUES_VOCALES.get(langue, "en-US")

        texte = reconnaissance.recognize_google(audio, language=code_langue)

        print(f"{Couleur.VERT}Vous ({code_langue}, {duree_ecoute:.1f}s) : {texte}{Couleur.RESET}")
        return texte

    except sr.WaitTimeoutError:
        print(f"{Couleur.GRIS}[reconnaissance_vocale] Aucun son détecté (silence).{Couleur.RESET}")
        return None

    except sr.UnknownValueError:
        print(f"{Couleur.JAUNE}[reconnaissance_vocale] Parole non comprise.{Couleur.RESET}")
        return None

    except sr.RequestError as erreur:
        print(f"{Couleur.ROUGE}[reconnaissance_vocale] Service indisponible : {erreur}{Couleur.RESET}")
        return None

    except OSError as erreur:
        # Cas fréquent : aucun microphone détecté, ou INDEX_MICROPHONE invalide.
        print(f"{Couleur.ROUGE}[reconnaissance_vocale] Microphone indisponible : {erreur}{Couleur.RESET}")
        print(f"{Couleur.GRIS}Astuce : lister_microphones() pour voir les périphériques disponibles.{Couleur.RESET}")
        return None

    except Exception as erreur:
        print(f"{Couleur.ROUGE}[reconnaissance_vocale] Erreur vocale : {erreur}{Couleur.RESET}")
        return None