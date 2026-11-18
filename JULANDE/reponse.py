# ==========================================================
# reponse.py
# Génération des réponses de JULANDE001
# ==========================================================
#
# Quand le pipeline local (mémoire + logique) ne trouve rien, ce module
# tente une recherche web générique (DuckDuckGo, sans clé API) avant de
# renvoyer un message d'échec — pour que JULANDE001 puisse tenter de
# répondre à peu près à n'importe quelle question, pas seulement à celles
# présentes dans connaissances.json.

from __future__ import annotations

import traceback
from typing import Any, Optional


DEBUG = False
NOMBRE_RESULTATS_WEB = 3


# ==========================================================
# Moteur de recherche en repli (web)
# ==========================================================

def chercher_sur_le_web(question: str) -> Optional[str]:
    """Cherche une réponse générique sur le web via DuckDuckGo quand rien
    n'a été trouvé localement. Ne nécessite aucune clé API.

    Retourne None si la recherche échoue ou ne donne rien d'exploitable —
    jamais d'exception : c'est un filet de sécurité, pas un point de
    fragilité de plus dans le pipeline.

    Nécessite : pip install duckduckgo-search
    """
    if not question or not question.strip():
        return None

    try:
        from duckduckgo_search import DDGS

    except ImportError:
        print("[reponse.py] Le module 'duckduckgo-search' n'est pas installé "
              "(pip install duckduckgo-search) — recherche web désactivée.")
        return None

    try:
        with DDGS() as moteur:
            resultats = list(moteur.text(question, max_results=NOMBRE_RESULTATS_WEB))

        if not resultats:
            return None

        premier = resultats[0]
        extrait = premier.get("body") or premier.get("title")

        if not extrait:
            return None

        return extrait.strip()

    except Exception as erreur:
        if DEBUG:
            traceback.print_exc()
        print(f"[reponse.py] Recherche web indisponible : {erreur}")
        return None


# ==========================================================
# Mise en forme d'un résultat structuré (str / int / float / list / dict)
# ==========================================================

def _formater(resultat: Any) -> Optional[str]:
    """Convertit un résultat brut du pipeline (str, nombre, liste, dict...)
    en texte lisible. Retourne None si le résultat est vide ou absent,
    pour laisser la recherche web prendre le relais."""
    if resultat is None:
        return None

    if isinstance(resultat, str):
        return resultat if resultat.strip() else None

    if isinstance(resultat, (int, float)):
        return str(resultat)

    if isinstance(resultat, (list, tuple, set)):
        elements = [str(element) for element in resultat if str(element).strip()]
        return "\n".join(elements) if elements else None

    if isinstance(resultat, dict):
        if not resultat:
            return None

        # Format structuré de logique.raisonner() : {"type", "message", "confiance", ...}.
        # On n'affiche que le message à l'utilisateur — pas les métadonnées de
        # traçabilité (type, score de confiance), qui restent utiles pour le
        # debug (cerveau.py) mais n'ont rien à faire dans une réponse conversationnelle.
        if "message" in resultat:
            message = resultat.get("message")
            return str(message).strip() if message else None

        return "\n".join(f"{cle} : {valeur}" for cle, valeur in resultat.items())

    return str(resultat)


# ==========================================================
# Fonction principale
# ==========================================================

def generer_reponse(resultat: Any, question: Optional[str] = None) -> str:
    """Génère la réponse finale de JULANDE001 à partir du résultat du pipeline
    de raisonnement.

    `question` est optionnel pour rester compatible avec l'ancien appel
    `generer_reponse(resultat)` — mais sans elle, impossible de faire une
    recherche web de repli. Passe la question interne depuis cerveau.py :

        reponse_interne = generer_reponse(resultat, question_interne)
    """
    texte = _formater(resultat)

    if texte:
        return texte

    if question:
        depuis_le_web = chercher_sur_le_web(question)
        if depuis_le_web:
            return depuis_le_web

    return "Je n'ai pas trouvé de réponse."