#entrennement de l'IA
# ==========================================
# apprentissage.py
# Module d'apprentissage de MonIA
# ==========================================

# Base de connaissances
connaissances = {}


def apprendre(sujet, information):
    """
    Ajoute une nouvelle connaissance.
    """

    sujet = sujet.lower().strip()
    information = information.strip()

    connaissances[sujet] = information

    return f"J'ai appris que {sujet} {information}."


def chercher(sujet):
    """
    Recherche une connaissance.
    """

    sujet = sujet.lower().strip()

    if sujet in connaissances:
        return connaissances[sujet]

    return None


def supprimer(sujet):
    """
    Supprime une connaissance.
    """

    sujet = sujet.lower().strip()

    if sujet in connaissances:
        del connaissances[sujet]
        return "Connaissance supprimée."

    return "Je ne connais pas ce sujet."


def modifier(sujet, nouvelle_information):
    """
    Modifie une connaissance existante.
    """

    sujet = sujet.lower().strip()

    if sujet in connaissances:
        connaissances[sujet] = nouvelle_information
        return "Connaissance mise à jour."

    return "Impossible de modifier : sujet inconnu."


def afficher_connaissances():
    """
    Affiche toutes les connaissances.
    """

    return connaissances


def nombre_connaissances():
    """
    Retourne le nombre de connaissances.
    """

    return len(connaissances)