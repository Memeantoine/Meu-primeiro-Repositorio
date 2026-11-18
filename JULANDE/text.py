# ==========================================================
# test_langage.py
# Démonstration de la détection automatique et de la traduction
# ==========================================================
#
# Ce script réutilise les fonctions de langage.py plutôt que d'appeler
# directement deep_translator/langdetect, pour rester cohérent avec le
# reste du projet JULANDE001 (une seule source de vérité pour la logique
# linguistique).

from __future__ import annotations

from langage import detecter_langue, traduire


class Couleur:
    CYAN = "\033[96m"
    VERT = "\033[92m"
    ROUGE = "\033[91m"
    GRIS = "\033[90m"
    GRAS = "\033[1m"
    RESET = "\033[0m"


PHRASES_TEST = [
    "Bonjour tout le monde",
    "Hello everyone, how are you?",
    "Hola, ¿cómo estás?",
    "Olá, tudo bem?",
]


def demo_detection_et_traduction(texte: str, cible: str = "en") -> None:
    """Détecte la langue d'un texte puis le traduit vers `cible`, avec un
    affichage clair et une gestion d'erreur propre (pas de crash si le
    service de traduction est indisponible)."""
    langue_detectee = detecter_langue(texte)

    print(f"{Couleur.GRIS}Texte      :{Couleur.RESET} {texte}")
    print(f"{Couleur.CYAN}Détectée   :{Couleur.RESET} {langue_detectee}")

    try:
        traduction = traduire(texte, source=langue_detectee, destination=cible)
        print(f"{Couleur.VERT}Traduction ({cible}) :{Couleur.RESET} {traduction}")

    except Exception as erreur:
        print(f"{Couleur.ROUGE}Erreur de traduction :{Couleur.RESET} {erreur}")

    print()


def main() -> None:
    print(f"{Couleur.GRAS}=== Test détection + traduction — JULANDE001 ==={Couleur.RESET}\n")

    for phrase in PHRASES_TEST:
        demo_detection_et_traduction(phrase, cible="en")


if __name__ == "__main__":
    main()