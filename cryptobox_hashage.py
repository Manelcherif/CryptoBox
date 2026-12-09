
"""CryptoBox - onglet Empreintes SHA-256.
Empreinte texte, empreinte fichier, comparaison de fichiers
et force brute configurable pour les empreintes SHA-256.
"""

import functools
import hashlib
import itertools
import os
import re

from cryptobox_fonctions import A

CY, MG, GR = (0, 229, 255), (255, 43, 214), (57, 255, 136)
BG, GREY, LINE, TXT, GOLD = (
    (7, 11, 22), (127, 163, 184), (40, 70, 110),
    (216, 246, 255), (255, 200, 60)
)
ERR = (255, 90, 90)

SOUS_MODES = ["texte", "fichier", "comparer", "bonus"]

SOUS_LABEL = {
    "texte": "EMPREINTE D'UN TEXTE",
    "fichier": "EMPREINTE D'UN FICHIER",
    "comparer": "COMPARER DEUX FICHIERS",
    "bonus": "BONUS · CASSER LE MOT DE PASSE"
}

SOUS_AIDE = {
    "texte": "tapez un texte, l'empreinte se met à jour",
    "fichier": "tapez le chemin d'un fichier",
    "comparer": "deux chemins séparés par | (ex: a.txt | b.txt)",
    "bonus": "HASH | LONGUEUR | ALPHABET (ou HASH seul)"
}

# Paramètres de l'animation
CRACK_T0 = 0.3
CRACK_DUR = 2.6


# --------------------------------------------------
# SHA-256
# --------------------------------------------------

def hash_texte(texte):
    """Empreinte SHA-256 d'un texte."""
    return hashlib.sha256(
        texte.encode("utf-8")
    ).hexdigest()


def hash_fichier(chemin, taille_bloc=65536):
    """Empreinte SHA-256 d'un fichier."""
    h = hashlib.sha256()

    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(taille_bloc), b""):
            h.update(bloc)

    return h.hexdigest()


def comparer_fichiers(chemin1, chemin2):
    """Compare les empreintes de deux fichiers."""
    h1 = hash_fichier(chemin1)
    h2 = hash_fichier(chemin2)

    return h1 == h2, h1, h2


# --------------------------------------------------
# FORCE BRUTE CONFIGURABLE
# --------------------------------------------------

def analyser_parametres(texte):
    """
    Formats acceptés :

    HASH
    HASH | LONGUEUR
    HASH | LONGUEUR | ALPHABET

    Si seule l'empreinte est donnée :
    longueur = 4
    alphabet = A-Z
    """

    parts = [p.strip() for p in texte.split("|")]

    empreinte = parts[0].lower()

    if not re.fullmatch(r"[0-9a-f]{64}", empreinte):
        raise ValueError(
            "L'empreinte doit contenir exactement 64 caractères hexadécimaux."
        )

    longueur = 4
    alphabet = A

    if len(parts) >= 2:
        try:
            longueur = int(parts[1])
        except ValueError:
            raise ValueError("La longueur doit être un nombre entier.")

    if longueur < 1:
        raise ValueError("La longueur doit être supérieure à zéro.")

    if len(parts) == 3:
        alphabet = parts[2]

    if len(parts) > 3:
        raise ValueError("Format incorrect : HASH | LONGUEUR | ALPHABET")

    if not alphabet:
        raise ValueError("L'alphabet ne peut pas être vide.")

    if len(set(alphabet)) != len(alphabet):
        raise ValueError("L'alphabet ne doit pas contenir de doublons.")

    return empreinte, longueur, alphabet


@functools.lru_cache(maxsize=16)
def casser_motdepasse(empreinte_cible, longueur=4, alphabet=A):
    """
    Essaie toutes les combinaisons possibles.

    Exemple :
    AAAA, AAAB, AAAC ... ZZZZ

    Renvoie :
    (mot trouvé, nombre d'essais)

    Si aucun mot ne correspond :
    (None, nombre total d'essais)
    """

    essais = 0

    for lettres_ in itertools.product(alphabet, repeat=longueur):

        mot = "".join(lettres_)
        essais += 1

        if hash_texte(mot) == empreinte_cible:
            return mot, essais

    return None, essais


# --------------------------------------------------
# CONSTRUCTION DU PLAN
# --------------------------------------------------

def _plan(sous_mode, err=None, total=0.6, **extra):
    return dict(
        kind="hash",
        sous_mode=sous_mode,
        err=err,
        total=total,
        steps=[],
        **extra
    )


@functools.lru_cache(maxsize=16)
def plan_hash(sous_mode, texte):

    if sous_mode not in SOUS_MODES:
        sous_mode = "texte"

    # EMPREINTE D'UN TEXTE
    if sous_mode == "texte":

        return _plan(
            sous_mode,
            lignes=[
                ("TEXTE", texte if texte else "(vide)"),
                ("SHA-256", hash_texte(texte))
            ]
        )

    # EMPREINTE D'UN FICHIER
    if sous_mode == "fichier":

        chemin = texte.strip()

        if not chemin:
            return _plan(
                sous_mode,
                err="tapez le chemin d'un fichier"
            )

        if not os.path.isfile(chemin):
            return _plan(
                sous_mode,
                err=f"fichier introuvable : {chemin}"
            )

        try:
            empreinte = hash_fichier(chemin)

        except OSError as exc:
            return _plan(
                sous_mode,
                err=f"impossible de lire ce fichier : {exc}"
            )

        taille = os.path.getsize(chemin)

        return _plan(
            sous_mode,
            lignes=[
                ("FICHIER", f"{chemin} ({taille} octets)"),
                ("SHA-256", empreinte)
            ]
        )

    # COMPARAISON DE DEUX FICHIERS
    if sous_mode == "comparer":

        parts = [p.strip() for p in texte.split("|")]

        if len(parts) != 2 or not all(parts):
            return _plan(
                sous_mode,
                err="deux chemins séparés par | (ex : a.txt | b.txt)"
            )

        c1, c2 = parts

        for c in (c1, c2):

            if not os.path.isfile(c):
                return _plan(
                    sous_mode,
                    err=f"fichier introuvable : {c}"
                )

        try:
            identiques, h1, h2 = comparer_fichiers(c1, c2)

        except OSError as exc:
            return _plan(
                sous_mode,
                err=f"impossible de lire un fichier : {exc}"
            )

        return _plan(
            sous_mode,
            identiques=identiques,
            lignes=[
                (os.path.basename(c1), h1),
                (os.path.basename(c2), h2)
            ],
            verdict="IDENTIQUES" if identiques else "DIFFÉRENTS"
        )

    # BONUS : FORCE BRUTE
    try:

        empreinte, longueur, alphabet = analyser_parametres(texte)

    except ValueError as exc:

        return _plan(
            sous_mode,
            err=str(exc)
        )

    # Recherche réelle
    mot, essais = casser_motdepasse(
        empreinte,
        longueur,
        alphabet
    )

    total_possibilites = len(alphabet) ** longueur

    return _plan(
        sous_mode,
        total=CRACK_T0 + CRACK_DUR + 1.0,
        empreinte=empreinte,
        mot=mot,
        essais=essais,
        longueur=longueur,
        alphabet=alphabet,
        total_possibilites=total_possibilites
    )


# --------------------------------------------------
# ÉTAT DE LA FORCE BRUTE
# --------------------------------------------------

def hash_state(plan, tt):
    """Détermine l'état de l'animation de force brute."""

    if tt < CRACK_T0:

        return dict(
            phase="attente",
            x=0.0,
            mot="?" * plan["longueur"]
        )

    if tt < CRACK_T0 + CRACK_DUR:

        x = (tt - CRACK_T0) / CRACK_DUR

        idx = min(
            plan["essais"] - 1,
            int(x * x * plan["essais"])
        )

        alphabet = plan["alphabet"]
        base = len(alphabet)
        n = plan["longueur"]

        mot = "".join(
            alphabet[
                (idx // (base ** (n - 1 - p))) % base
            ]
            for p in range(n)
        )

        return dict(
            phase="essai",
            x=x,
            mot=mot,
            idx=idx
        )

    return dict(
        phase="trouve" if plan["mot"] else "echec",
        x=1.0,
        mot=plan["mot"] or "AUCUN",
        idx=plan["essais"]
    )


# --------------------------------------------------
# AFFICHAGE GRAPHIQUE
# --------------------------------------------------

def _txt(surf, font, s, color, pos):

    img = font.render(s, True, color)
    surf.blit(img, img.get_rect(center=pos))


def draw_hash(surf, f_xs, f_sm, f_mid, plan, tt):
    """Dessine l'onglet Empreintes SHA-256."""

    sous, cx = plan["sous_mode"], 700

    _txt(
        surf,
        f_sm,
        SOUS_LABEL.get(sous, ""),
        CY,
        (cx, 112)
    )

    if plan.get("err"):

        _txt(
            surf,
            f_xs,
            plan["err"],
            ERR,
            (cx, 270)
        )

        return

    # BONUS : FORCE BRUTE
    if sous == "bonus":

        hs = hash_state(plan, max(tt, -1.0))

        _txt(
            surf,
            f_xs,
            "empreinte à casser :",
            GREY,
            (cx, 160)
        )

        _txt(
            surf,
            f_xs,
            plan["empreinte"],
            TXT,
            (cx, 180)
        )

        if hs["phase"] == "attente":

            _txt(
                surf,
                f_sm,
                "ENTRÉE pour lancer la force brute",
                MG,
                (cx, 280)
            )

        elif hs["phase"] == "essai":

            _txt(
                surf,
                f_mid,
                f"essai : {hs['mot']}",
                MG,
                (cx, 250)
            )

            pygame_rect_bar(surf, cx, 290, hs["x"])

            n_ess = (
                f"{hs['idx'] + 1:,} / {plan['essais']:,} "
                "mots essayés"
            ).replace(",", " ")

            _txt(
                surf,
                f_xs,
                n_ess,
                GREY,
                (cx, 312)
            )

        elif hs["phase"] == "trouve":

            _txt(
                surf,
                f_mid,
                f"MOT DE PASSE TROUVÉ : {hs['mot']}",
                GR,
                (cx, 260)
            )

            _txt(
                surf,
                f_xs,
                f"{plan['essais']:,} mots essayés".replace(",", " "),
                GREY,
                (cx, 290)
            )

        else:

            _txt(
                surf,
                f_mid,
                "AUCUN MOT DE PASSE TROUVÉ",
                ERR,
                (cx, 260)
            )

            _txt(
                surf,
                f_xs,
                f"{plan['essais']:,} combinaisons testées".replace(",", " "),
                GREY,
                (cx, 290)
            )

        return

    # AUTRES SOUS-MODES
    y = 180

    for label, val in plan["lignes"]:

        _txt(
            surf,
            f_xs,
            label,
            GREY,
            (cx, y)
        )

        _txt(
            surf,
            f_xs,
            val,
            GOLD if label == "SHA-256" else TXT,
            (cx, y + 20)
        )

        y += 56

    if sous == "comparer" and "verdict" in plan:

        _txt(
            surf,
            f_sm,
            plan["verdict"],
            GR if plan["identiques"] else ERR,
            (cx, y + 8)
        )


def pygame_rect_bar(surf, cx, y, frac):

    import pygame

    w = 280

    pygame.draw.rect(
        surf,
        LINE,
        (cx - w // 2, y, w, 8),
        1
    )

    pygame.draw.rect(
        surf,
        MG,
        (
            cx - w // 2 + 1,
            y + 1,
            int((w - 2) * frac),
            6
        )
    )
