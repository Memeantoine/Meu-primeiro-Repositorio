# ==========================================================
# voix.py
# Synthèse vocale de JULANDE001
# ==========================================================

from __future__ import annotations

import traceback
from typing import Optional

import pyttsx3


DEBUG = False

# Réglages par défaut — ajuste selon le rendu souhaité
VITESSE_PAROLE = 175      # mots par minute (défaut pyttsx3 ~200)
VOLUME = 1.0              # 0.0 à 1.0
INDEX_VOIX: Optional[int] = None  # force un index précis (prioritaire sur tout le reste), None = auto

GENRE_PREFERE = "feminine"  # "feminine", "masculine" ou None pour laisser le système décider

# Mots-clés utilisés pour repérer une voix féminine quand le système ne fournit
# pas d'attribut "gender" exploitable (cas fréquent sous Linux/espeak).
NOMS_VOIX_FEMININES = [
    "zira", "hazel", "susan", "samantha", "victoria", "karen",
    "moira", "tessa", "fiona", "amelie", "amélie", "audrey",
    "female", "féminine", "feminine", "woman", "f1", "f2", "f3",
]


def _voix_est_feminine(voix) -> bool:
    """Détermine si une voix pyttsx3 est féminine, via l'attribut 'gender'
    quand il existe, sinon par correspondance de mots-clés dans son nom/id."""
    genre = getattr(voix, "gender", None)
    if genre:
        return "female" in str(genre).lower()

    texte = f"{voix.name} {voix.id}".lower()
    return any(mot in texte for mot in NOMS_VOIX_FEMININES)


def _choisir_voix_automatique(moteur, genre_prefere: Optional[str]):
    """Retourne l'id de la première voix correspondant au genre préféré, ou None
    si aucune correspondance n'est trouvée (le système gardera sa voix par défaut)."""
    if not genre_prefere:
        return None

    for voix in moteur.getProperty("voices"):
        est_feminine = _voix_est_feminine(voix)

        if genre_prefere == "feminine" and est_feminine:
            return voix.id

        if genre_prefere == "masculine" and not est_feminine:
            return voix.id

    return None


def _initialiser_moteur() -> Optional["pyttsx3.Engine"]:
    """Initialise le moteur pyttsx3 et applique la configuration.

    Retourne None si l'initialisation échoue (ex: pas de driver audio disponible),
    pour permettre au reste du programme de continuer sans voix plutôt que de planter.
    """
    try:
        moteur = pyttsx3.init()
        moteur.setProperty("rate", VITESSE_PAROLE)
        moteur.setProperty("volume", VOLUME)

        voix_disponibles = moteur.getProperty("voices")

        if INDEX_VOIX is not None:
            # Choix manuel explicite : prioritaire sur tout le reste.
            if 0 <= INDEX_VOIX < len(voix_disponibles):
                moteur.setProperty("voice", voix_disponibles[INDEX_VOIX].id)
        else:
            id_choisi = _choisir_voix_automatique(moteur, GENRE_PREFERE)
            if id_choisi:
                moteur.setProperty("voice", id_choisi)
            elif GENRE_PREFERE:
                print(f"[voix.py] Aucune voix '{GENRE_PREFERE}' trouvée sur ce système, "
                      f"voix par défaut utilisée. Essaie lister_voix() pour voir les options.")

        return moteur

    except Exception as erreur:
        if DEBUG:
            traceback.print_exc()
        print(f"[voix.py] Impossible d'initialiser la synthèse vocale : {erreur}")
        return None


moteur = _initialiser_moteur()


def lister_voix() -> None:
    """Affiche les voix disponibles sur le système, avec leur index et leur langue."""
    if moteur is None:
        print("[voix.py] Moteur vocal indisponible.")
        return

    for i, voix in enumerate(moteur.getProperty("voices")):
        langues = getattr(voix, "languages", [])
        print(f"{i} — {voix.name} ({langues})")


def parler(texte: str) -> None:
    """Prononce le texte donné à voix haute.

    Ne fait rien si le texte est vide ou si le moteur vocal est indisponible,
    afin de ne jamais interrompre le fonctionnement du reste du programme.
    """
    if not texte or moteur is None:
        return

    try:
        moteur.say(texte)
        moteur.runAndWait()

    except Exception as erreur:
        if DEBUG:
            traceback.print_exc()
        print(f"[voix.py] Erreur pendant la synthèse vocale : {erreur}")