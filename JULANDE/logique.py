# ==========================================================
# logique.py
# Module de raisonnement de JULANDE001
# ==========================================================

from __future__ import annotations

import difflib
import json
import os
from typing import Any, Optional


DEBUG = False

# Chemin robuste : toujours relatif à ce fichier, peu importe le dossier
# depuis lequel le programme est lancé (contrairement à "connaissances.json" seul).
CHEMIN_CONNAISSANCES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "connaissances.json")

# En dessous de ce score de similarité (0.0 à 1.0), on considère qu'il n'y a
# pas de correspondance fiable et on laisse la recherche web prendre le relais.
SEUIL_SIMILARITE = 0.72


# ==========================================================
# Chargement de la base de connaissances (avec cache + rechargement à chaud)
# ==========================================================
# Lire le fichier JSON à chaque question serait inutilement coûteux ; le
# cache évite ça, tout en détectant automatiquement si connaissances.json a
# été modifié entre-temps (via sa date de modification), pour permettre de
# l'éditer sans redémarrer JULANDE001.

_cache_connaissances: Optional[dict] = None
_cache_mtime: Optional[float] = None


def charger_connaissances(forcer: bool = False) -> dict:
    global _cache_connaissances, _cache_mtime

    if not os.path.exists(CHEMIN_CONNAISSANCES):
        if DEBUG:
            print(f"[logique.py] Fichier introuvable : {CHEMIN_CONNAISSANCES}")
        return _cache_connaissances or {}

    mtime = os.path.getmtime(CHEMIN_CONNAISSANCES)

    if not forcer and _cache_connaissances is not None and mtime == _cache_mtime:
        return _cache_connaissances

    try:
        with open(CHEMIN_CONNAISSANCES, "r", encoding="utf-8") as fichier:
            _cache_connaissances = json.load(fichier)
            _cache_mtime = mtime
            return _cache_connaissances

    except Exception as erreur:
        print(f"[logique.py] Impossible de charger la base de connaissances : {erreur}")
        return _cache_connaissances or {}


# ==========================================================
# Recherche par intentions (patterns) avec repli flou
# ==========================================================

def _normaliser(texte: str) -> str:
    return (texte or "").strip().lower()


def chercher_reponse(question: str) -> Optional[dict]:
    """Cherche la meilleure correspondance dans connaissances.json.

    Compatible avec le format à intentions (chaque entrée a une liste
    `patterns` menant à une seule `answer`). D'abord une correspondance
    exacte (le pattern apparaît tel quel dans la question, priorité à la
    formulation la plus longue/spécifique) ; si rien ne matche exactement,
    un repli par similarité floue (difflib) rattrape les fautes de frappe
    ou formulations légèrement différentes.

    Retourne un dict {categorie, pattern, answer, score} ou None si rien
    n'atteint le seuil de confiance.
    """
    connaissances = charger_connaissances()
    question_norm = _normaliser(question)

    if not question_norm:
        return None

    meilleure: Optional[dict] = None
    meilleur_score = 0.0

    for categorie, entrees in connaissances.items():
        if categorie == "meta" or not isinstance(entrees, list):
            continue

        for entree in entrees:
            reponse = entree.get("answer")
            if not reponse:
                continue

            for pattern in entree.get("patterns", []):
                pattern_norm = _normaliser(pattern)
                if not pattern_norm:
                    continue

                if pattern_norm in question_norm:
                    # Correspondance exacte : toujours prioritaire sur le flou.
                    # Bonus léger à la formulation la plus longue (plus spécifique).
                    score = 1.0 + len(pattern_norm) / 1000
                else:
                    score = difflib.SequenceMatcher(None, pattern_norm, question_norm).ratio()

                if score > meilleur_score:
                    meilleur_score = score
                    meilleure = {
                        "categorie": categorie,
                        "pattern": pattern,
                        "answer": reponse,
                        "score": min(score, 1.0),
                    }

    if meilleure and meilleur_score >= SEUIL_SIMILARITE:
        if DEBUG:
            print(f"[logique.py] Correspondance : \"{meilleure['pattern']}\" "
                  f"(catégorie={meilleure['categorie']}, score={meilleure['score']:.2f})")
        return meilleure

    return None


# ==========================================================
# Raisonnement principal — appelé par cerveau.py
# ==========================================================

def raisonner(question: str, analyse: Any = None, souvenir: Any = None) -> dict:
    """Détermine la réponse à une question, par ordre de priorité :
    mémoire > base de connaissances > réponses réflexes > inconnu.

    `message: None` dans le cas "inconnu" est intentionnel : reponse.py
    interprète une réponse vide comme "rien trouvé localement" et bascule
    automatiquement sur une recherche web de repli.
    """
    if souvenir:
        return {"type": "memoire", "message": souvenir, "confiance": 1.0}

    correspondance = chercher_reponse(question)

    if correspondance:
        return {
            "type": "connaissance",
            "message": correspondance["answer"],
            "categorie": correspondance["categorie"],
            "confiance": round(correspondance["score"], 2),
        }

    texte = _normaliser(question)

    if any(mot in texte for mot in ("bonjour", "hello", "salut", "hi")):
        return {
            "type": "salutation",
            "message": "Hello! I am JULANDE001. How can I help you?",
            "confiance": 1.0,
        }

    if any(mot in texte for mot in ("qui es-tu", "qui es tu", "who are you")):
        return {
            "type": "identite",
            "message": "I am JULANDE001, an artificial intelligence created by Antoine Marc Curry Meme.",
            "confiance": 1.0,
        }

    return {"type": "recherche", "message": None, "confiance": 0.0}