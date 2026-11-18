# ==========================================================
# cerveau.py
# Cerveau central de JULANDE001
# ==========================================================

from __future__ import annotations

import re
import time
import traceback
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Optional

from comprehenssion import comprendre
from memoire import rechercher, enregistrer
from logique import raisonner
from reponse import generer_reponse
from langage import vers_interne, depuis_interne


DEBUG = False  # Passe à True pour voir le détail (durée, résultat) de chaque étape du pipeline

MESSAGE_INSUFFISANT = "I do not have enough information to answer this question yet."
MESSAGE_ERREUR_INTERNE = "Sorry, an internal error occurred."


# ==========================================================
# Salutations
# ==========================================================
# Une salutation n'est pas une question : elle ne doit pas passer par la
# mémoire ni la logique. On la détecte avant le pipeline et on répond
# directement. Les formes sont comparées sans accents ni ponctuation.

REPONSE_SALUTATION = "Hello! How can I help you?"

_SALUTATIONS = {
    # Anglais
    "hello", "hi", "hey", "hey there", "hello there", "greetings",
    "good morning", "good afternoon", "good evening", "good day",
    "howdy", "yo", "whats up", "how are you",
    # Français
    "bonjour", "salut", "bonsoir", "coucou", "allo", "bonne journee",
    "bonne soiree", "ca va", "comment ca va", "comment allez vous",
    # Espagnol
    "hola", "buenos dias", "buenas tardes", "buenas noches", "que tal",
    # Portugais
    "ola", "oi", "bom dia", "boa tarde", "boa noite", "tudo bem",
    "e ai", "como vai",
}


def _normaliser(texte: str) -> str:
    """Minuscules, sans accents, sans ponctuation, espaces nettoyés."""
    texte = unicodedata.normalize("NFD", texte.lower())
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    texte = re.sub(r"[^\w\s]", " ", texte)
    return re.sub(r"\s+", " ", texte).strip()


def _est_salutation(texte: str) -> bool:
    propre = _normaliser(texte)
    if propre in _SALUTATIONS:
        return True
    # Salutation suivie d'un nom ou d'un mot court : "bonjour julande", "hi there"
    mots = propre.split()
    return 1 < len(mots) <= 3 and mots[0] in _SALUTATIONS


# ==========================================================
# Trace d'exécution d'une pensée
# ==========================================================
# Un "cerveau moderne" doit pouvoir expliquer comment il est arrivé à une
# réponse, pas seulement la renvoyer. Cette trace garde chaque étape du
# raisonnement (utile pour le debug, les logs, ou une future UI de suivi).

@dataclass
class TraceEtape:
    nom: str
    succes: bool
    duree_ms: float
    erreur: Optional[str] = None


@dataclass
class TracePensee:
    question_originale: str
    langue: str
    etapes: list[TraceEtape] = field(default_factory=list)

    def ajouter(self, nom: str, succes: bool, duree_ms: float, erreur: Optional[str] = None) -> None:
        self.etapes.append(TraceEtape(nom, succes, duree_ms, erreur))

    def afficher(self) -> None:
        print(f"\n[cerveau] Trace pour : \"{self.question_originale}\" ({self.langue})")
        for etape in self.etapes:
            statut = "OK" if etape.succes else "ÉCHEC"
            detail = f" — {etape.erreur}" if etape.erreur else ""
            print(f"  · {etape.nom:<20} {statut:<6} {etape.duree_ms:.1f} ms{detail}")


def _executer_etape(trace: TracePensee, nom: str, fonction, *args, defaut: Any = None, **kwargs) -> Any:
    """Exécute une étape du pipeline en l'isolant : si elle échoue, le reste
    du raisonnement continue avec une valeur de repli plutôt que de tout
    faire s'effondrer. C'est ce qui rend le cerveau résilient — un module
    en panne (mémoire, logique...) dégrade la réponse au lieu de la bloquer.
    """
    debut = time.perf_counter()

    try:
        resultat = fonction(*args, **kwargs)
        trace.ajouter(nom, succes=True, duree_ms=(time.perf_counter() - debut) * 1000)
        return resultat

    except Exception as erreur:
        if DEBUG:
            traceback.print_exc()
        trace.ajouter(nom, succes=False, duree_ms=(time.perf_counter() - debut) * 1000, erreur=str(erreur))
        return defaut


# ==========================================================
# Fonction principale de raisonnement
# ==========================================================

def penser(question: str, langue: str = "en", utilisateur: str = "Utilisateur") -> str:
    """Fait passer une question à travers le pipeline complet de JULANDE001 :
    traduction → compréhension → mémoire → logique → génération → traduction retour.

    Les salutations sont traitées en amont, sans passer par le pipeline.

    Chaque étape est isolée : si l'une d'elles échoue (module indisponible,
    erreur de logique, etc.), le pipeline continue avec une valeur de repli
    au lieu de tout interrompre, et l'échec est tracé plutôt que silencieux.
    """
    if not question or not question.strip():
        return depuis_interne(MESSAGE_INSUFFISANT, langue)

    # 0. Salutation : réponse directe, sans pipeline
    if _est_salutation(question):
        if langue == "en":
            return REPONSE_SALUTATION
        try:
            return depuis_interne(REPONSE_SALUTATION, langue)
        except Exception:
            return REPONSE_SALUTATION

    trace = TracePensee(question_originale=question, langue=langue)

    try:
        # 1. Traduction vers la langue interne (anglais) — inutile si déjà en anglais
        question_interne = question if langue == "en" else _executer_etape(
            trace, "traduction→interne", vers_interne, question, langue, defaut=question
        )

        # 2. Compréhension du texte
        analyse = _executer_etape(
            trace, "compréhension", comprendre, question_interne, defaut={}
        )

        # 3. Recherche dans la mémoire — propre à chaque utilisateur, pour éviter
        # qu'un utilisateur reçoive le souvenir d'une conversation d'un autre
        souvenir = _executer_etape(
            trace, "mémoire", rechercher, question_interne, utilisateur, defaut=None
        )

        # 4. Raisonnement logique
        resultat = _executer_etape(
            trace, "raisonnement", raisonner, question_interne, analyse, souvenir, defaut=None
        )

        # 5. Génération de la réponse interne (avec repli web si rien n'est trouvé localement)
        reponse_interne = _executer_etape(
            trace, "génération", generer_reponse, resultat, question_interne, defaut=None
        )

        if not reponse_interne:
            reponse_interne = MESSAGE_INSUFFISANT

        # 6. Sauvegarde en mémoire — la vraie réponse finale, pas le dict brut de
        # raisonner() : c'est ce que rechercher() doit pouvoir renvoyer tel quel
        # la prochaine fois. Best-effort : ne doit jamais bloquer la réponse.
        _executer_etape(
            trace, "sauvegarde", enregistrer, question_interne, reponse_interne, utilisateur, defaut=None
        )

        # 7. Traduction vers la langue de l'utilisateur — inutile si déjà en anglais
        reponse_finale = reponse_interne if langue == "en" else _executer_etape(
            trace, "traduction→utilisateur", depuis_interne, reponse_interne, langue, defaut=reponse_interne
        )

        if DEBUG:
            trace.afficher()

        return reponse_finale

    except Exception as erreur:
        # Filet de sécurité ultime : ne devrait quasiment jamais se déclencher
        # grâce à l'isolation par étape ci-dessus, mais protège contre toute
        # erreur imprévue en dehors du pipeline lui-même.
        if DEBUG:
            traceback.print_exc()
            trace.afficher()

        print(f"[cerveau] Brain error: {erreur}")
        return depuis_interne(MESSAGE_ERREUR_INTERNE, langue)


# ==========================================================
# Test rapide : python cerveau.py
# ==========================================================

if __name__ == "__main__":
    for phrase in ["Bonjour", "Salut !", "hello", "Bom dia", "Hola", "bonjour julande"]:
        print(f"{phrase!r:20} -> {penser(phrase, langue='fr')}")