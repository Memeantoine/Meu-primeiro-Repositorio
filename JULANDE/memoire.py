# ==========================================================
# memoire.py
# Mémoire des conversations de JULANDE001
# ==========================================================
#
# Deux corrections importantes par rapport à l'ancienne version :
# 1. La mémoire était un simple `list` en RAM : tout était perdu à chaque
#    redémarrage du programme. Elle est maintenant persistée dans un
#    fichier JSON à côté de ce module, et rechargée automatiquement.
# 2. La mémoire était partagée entre TOUS les utilisateurs sans distinction :
#    deux personnes posant la même question se seraient vu renvoyer la
#    réponse enregistrée pour l'autre. Chaque utilisateur a maintenant son
#    propre historique.

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Optional

from langage import detecter_langue  # noqa: F401  (réservé pour une future recherche multilingue)


CHEMIN_MEMOIRE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "memoire.json")
MAX_SOUVENIRS_PAR_UTILISATEUR = 200  # évite une croissance illimitée du fichier


# ==========================================================
# Chargement / sauvegarde (persistance disque)
# ==========================================================

def _charger() -> dict:
    if not os.path.exists(CHEMIN_MEMOIRE):
        return {}

    try:
        with open(CHEMIN_MEMOIRE, "r", encoding="utf-8") as fichier:
            return json.load(fichier)

    except Exception as erreur:
        print(f"[memoire.py] Impossible de charger la mémoire : {erreur}")
        return {}


def _sauvegarder(donnees: dict) -> None:
    try:
        with open(CHEMIN_MEMOIRE, "w", encoding="utf-8") as fichier:
            json.dump(donnees, fichier, ensure_ascii=False, indent=2)

    except Exception as erreur:
        # Best-effort : une sauvegarde ratée ne doit jamais faire planter la conversation.
        print(f"[memoire.py] Impossible de sauvegarder la mémoire : {erreur}")


_memoire: dict = _charger()


# ==========================================================
# API publique — appelée par cerveau.py
# ==========================================================

def enregistrer(question: str, reponse: str, utilisateur: str = "Utilisateur") -> None:
    """Ajoute un échange à l'historique de cet utilisateur et persiste sur
    disque. Ne garde que les MAX_SOUVENIRS_PAR_UTILISATEUR plus récents
    par utilisateur pour éviter une croissance illimitée."""
    if not question or not reponse:
        return

    historique = _memoire.setdefault(utilisateur, [])

    historique.append({
        "question": question,
        "reponse": reponse,
        "horodatage": datetime.now(timezone.utc).isoformat(),
    })

    if len(historique) > MAX_SOUVENIRS_PAR_UTILISATEUR:
        del historique[: len(historique) - MAX_SOUVENIRS_PAR_UTILISATEUR]

    _sauvegarder(_memoire)


def rechercher(question: str, utilisateur: str = "Utilisateur") -> Optional[str]:
    """Cherche si cette question exacte a déjà été posée par CET utilisateur,
    et renvoie la réponse la plus récente si oui. Ne cherche jamais dans
    l'historique d'un autre utilisateur."""
    question_norm = (question or "").lower().strip()

    if not question_norm:
        return None

    for echange in reversed(_memoire.get(utilisateur, [])):
        if echange["question"].lower().strip() == question_norm:
            return echange["reponse"]

    return None


def afficher(utilisateur: Optional[str] = None) -> dict:
    """Retourne l'historique complet, ou seulement celui d'un utilisateur
    si précisé."""
    if utilisateur is not None:
        return {utilisateur: _memoire.get(utilisateur, [])}

    return _memoire


def vider(utilisateur: Optional[str] = None) -> None:
    """Efface la mémoire d'un utilisateur précis, ou de tout le monde si
    aucun utilisateur n'est précisé."""
    if utilisateur is not None:
        _memoire.pop(utilisateur, None)
    else:
        _memoire.clear()

    _sauvegarder(_memoire)