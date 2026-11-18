# ==========================================================
# comprehension.py
# Module de compréhension intelligente de JULANDE001
# Utilise spaCy pour analyser les phrases
# ==========================================================
#
# Important : cerveau.py traduit systématiquement la question vers l'anglais
# (langue pivot) AVANT d'appeler comprendre() — voir l'étape
# "traduction→interne". Ce module reçoit donc toujours du texte en anglais,
# jamais la langue d'origine de l'utilisateur. Un seul modèle spaCy
# (en_core_web_sm) suffit donc, et les listes de mots-clés multilingues de
# l'ancienne version ne servaient à rien : "bonjour", "oi", "hola" ne
# pouvaient jamais matcher un texte déjà traduit en anglais.

from __future__ import annotations

from typing import Optional

import spacy


MODELE_SPACY = "en_core_web_sm"

_nlp: Optional["spacy.language.Language"] = None


def _charger_modele() -> Optional["spacy.language.Language"]:
    """Charge le modèle spaCy une seule fois (mis en cache pour tout le
    programme). Si le modèle n'est pas installé, prévient clairement au
    lieu de planter — comprendre() continue de fonctionner sans lui grâce
    aux mots-clés (juste sans l'analyse avancée des noms communs)."""
    global _nlp

    if _nlp is not None:
        return _nlp

    try:
        _nlp = spacy.load(MODELE_SPACY)
        return _nlp

    except OSError:
        print(f"[comprehension.py] Modèle spaCy '{MODELE_SPACY}' introuvable. "
              f"Installe-le avec : python -m spacy download {MODELE_SPACY}")
        return None

    except Exception as erreur:
        print(f"[comprehension.py] Erreur de chargement spaCy : {erreur}")
        return None


# ==========================================================
# Mots-clés d'intention (texte déjà en anglais à ce stade du pipeline)
# ==========================================================

SALUTATIONS = ["hello", "hi", "hey", "good morning", "good evening"]
IDENTITE = ["who are you", "your name", "who created you", "who made you", "who is your creator"]
REMERCIEMENTS = ["thanks", "thank you"]
SYMBOLES_CALCUL = ["+", "-", "*", "/"]
MOTS_QUESTION = ["what", "who", "why", "how", "when", "where", "which"]


# ==========================================================
# Compréhension principale
# ==========================================================

def comprendre(question: str) -> dict:
    """Analyse une question (en anglais) et détermine son intention parmi :
    salutation, identite, remerciement, calcul, recherche_information, ou
    discussion (repli par défaut si rien n'a été reconnu)."""
    texte = (question or "").lower().strip()

    if not texte:
        return {"intention": "vide", "texte": question}

    if any(mot in texte for mot in SALUTATIONS):
        return {"intention": "salutation", "texte": question}

    if any(mot in texte for mot in IDENTITE):
        return {"intention": "identite", "texte": question}

    if any(mot in texte for mot in REMERCIEMENTS):
        return {"intention": "remerciement", "texte": question}

    if any(symbole in texte for symbole in SYMBOLES_CALCUL):
        return {"intention": "calcul", "texte": question}

    if any(mot in texte for mot in MOTS_QUESTION):
        return {"intention": "recherche_information", "sujet": question, "texte": question}

    # Analyse spaCy avancée : si aucun mot-clé n'a matché, on cherche les
    # noms communs de la phrase pour trouver un sujet malgré tout.
    nlp = _charger_modele()

    if nlp:
        try:
            doc = nlp(texte)
            noms = [token.text for token in doc if token.pos_ == "NOUN"]

            if noms:
                return {
                    "intention": "recherche_information",
                    "sujet": " ".join(noms),
                    "texte": question,
                }

        except Exception as erreur:
            print(f"[comprehension.py] Erreur d'analyse spaCy : {erreur}")

    return {"intention": "discussion", "texte": question}