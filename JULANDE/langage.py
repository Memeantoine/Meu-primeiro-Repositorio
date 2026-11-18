# ==========================================================
# langage.py
# Gestion des langues de JULANDE001 — détection automatique
# ==========================================================

from __future__ import annotations

from typing import Optional

from deep_translator import GoogleTranslator
from langdetect import detect, DetectorFactory
from langdetect.lang_detect_exception import LangDetectException


# Rend la détection reproductible (évite les résultats qui varient d'un appel à l'autre
# sur des textes courts ou ambigus).
DetectorFactory.seed = 0


# ==========================================================
# Normalisation des codes
# ==========================================================
# langdetect renvoie parfois des codes qui ne correspondent pas exactement
# à ceux attendus par deep_translator / Google Translate.

CODES_NORMALISES = {
    "zh-cn": "zh-CN",
    "zh-tw": "zh-TW",
}


def normaliser_code(code: str) -> str:
    return CODES_NORMALISES.get(code, code)


# ==========================================================
# Détection automatique de la langue
# ==========================================================

def detecter_langue(texte: str, repli: str = "en") -> str:
    """Détecte automatiquement la langue d'un texte.

    Ne repose sur aucune liste fixe : n'importe quelle langue reconnue par
    langdetect (~55 langues) peut être détectée. Si le texte est trop court,
    ambigu, ou vide, la langue de repli (`repli`) est renvoyée — par défaut
    la dernière langue connue de l'utilisateur, pour rester stable d'un
    message à l'autre plutôt que de retomber sur l'anglais à chaque fois.
    """
    texte = (texte or "").strip()

    if len(texte) < 2:
        return repli

    try:
        code = detect(texte)
        return normaliser_code(code)

    except LangDetectException:
        return repli


# ==========================================================
# Traduction principale
# ==========================================================

def traduire(texte: str, source: str, destination: str) -> str:
    if not texte:
        return ""

    if source == destination:
        return texte

    try:
        traducteur = GoogleTranslator(source=source, target=destination)

        lignes = texte.split("\n")
        resultat = []

        for ligne in lignes:
            if ligne.strip():
                resultat.append(traducteur.translate(ligne))
            else:
                resultat.append("")

        return "\n".join(resultat)

    except Exception as erreur:
        print(f"[langage.py] Erreur de traduction : {erreur}")
        return texte


# ==========================================================
# Langue interne : anglais (pivot utilisé par cerveau.py)
# ==========================================================

def vers_interne(texte: str, langue_utilisateur: str) -> str:
    return traduire(texte, langue_utilisateur, "en")


def depuis_interne(texte: str, langue_utilisateur: str) -> str:
    return traduire(texte, "en", langue_utilisateur)