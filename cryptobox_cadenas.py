"""CryptoBox - onglet Cadenas RSA.
Alice chiffre avec la clé publique (n, e) ; Bob déchiffre avec d.
Le mode CHIFFRER et le mode DÉCHIFFRER sont séparés.
"""

import functools
import math
import pygame

from cryptobox_fonctions import A, fabriquer_cles, puissance_mod_simple

CY, MG, GR = (0, 229, 255), (255, 43, 214), (57, 255, 136)
BG, GREY, LINE, TXT, GOLD = (
    (7, 11, 22), (127, 163, 184), (40, 70, 110),
    (216, 246, 255), (255, 200, 60)
)
ERR, SEL_BG = (255, 90, 90), (0, 90, 160)

INTRO, BLOCK_DUR = 2.5, 4.5
AX, BX, MY = 120, 820, 255
CX = (AX + BX) // 2
X0, X1 = AX + 55, BX - 55
LOCK_HOME = (AX, MY - 80)

CHIFFRES = "0123456789"
CHAMPS_RSA = {
    "p": pygame.Rect(60, 430, 120, 30),
    "q": pygame.Rect(200, 430, 120, 30),
    "e": pygame.Rect(340, 430, 120, 30),
}


def ease(p):
    return 1 - (1 - p) ** 3


@functools.lru_cache(maxsize=512)
def _puiss(m, e, n):
    return puissance_mod_simple(m, e, n)


def _lire_blocs(texte, n, mode):
    """Lit un mot A-Z ou des blocs numériques. M: identifie un mot chiffré."""
    blocs = []
    if mode == -1 and texte.startswith("M:"):
        jetons = texte[2:].split()
        for i, jeton in enumerate(jetons):
            if not jeton.isdigit() or int(jeton) >= n:
                raise ValueError(f"bloc chiffré invalide : {jeton}")
            blocs.append({"ch": jeton, "m": int(jeton), "nombre": False, "inp": i, "lettre": True})
        return blocs

    i = 0
    while i < len(texte):
        ch = texte[i]
        if ch in A:
            # A=1 ... Z=26 : compatible avec n=55 et sans ambiguïté avec le déchiffrement.
            m = A.index(ch) + 1
            if m >= n:
                raise ValueError(f"le code de {ch} doit être plus petit que n = {n}")
            blocs.append({"ch": ch, "m": m, "nombre": False, "inp": i, "lettre": True})
            i += 1
        elif ch in CHIFFRES:
            j = i
            while j < len(texte) and texte[j] in CHIFFRES:
                j += 1
            valeur = int(texte[i:j])
            if valeur >= n:
                raise ValueError(f"le nombre {valeur} doit être plus petit que n = {n}")
            blocs.append({"ch": texte[i:j], "m": valeur, "nombre": True, "inp": i})
            i = j
        else:
            blocs.append({"ch": ch, "m": None, "nombre": None, "inp": i})
            i += 1
    return blocs


@functools.lru_cache(maxsize=32)
def plan_cadenas(t, cle, mode=1):
    """
    mode=1 : chiffre le texte (m -> c) avec e.
    mode=-1 : déchiffre les blocs (c -> m) avec d.
    Les lettres sont codées A=0 ... Z=25 ; les nombres restent des blocs entiers.
    """
    mot_chiffre = mode == 1 and any(c in A for c in t)
    p_txt, q_txt, e_txt = (cle.split() + ["", "", ""])[:3]
    cl = fabriquer_cles(p_txt, q_txt, e_txt)

    if cl["err"]:
        return dict(
            kind="cadenas", t=t, steps=[], total=1.0,
            err=cl["err"], cles=None, blocs=[], sortie=""
        )

    n, e, d = cl["n"], cl["e"], cl["d"]

    try:
        entrees = _lire_blocs(t, n, mode)
    except ValueError as exc:
        return dict(
            kind="cadenas", t=t, steps=[], total=1.0,
            err=str(exc), cles=cl, blocs=[], sortie=""
        )

    steps, cur, blocs, sortie = [], INTRO, [], []

    for item in entrees:
        ch = item["ch"]

        # Espaces et ponctuation : recopiés tels quels.
        if item["m"] is None:
            sortie.append(ch)
            steps.append(dict(
                s=cur, d=0.18, inp=item["inp"], c=None,
                ch=ch, out=ch, separator=True
            ))
            cur += 0.18
            continue

        valeur = item["m"]
        if mode == 1:
            # Chiffrement : m^e mod n = c
            m = valeur
            c = _puiss(m, e, n)
            m2 = c
            res = str(c)
            operation = "chiffrement"
        else:
            # Déchiffrement : c^d mod n = m
            c = valeur
            m = _puiss(c, d, n)
            m2 = m
            est_lettre = item.get("lettre", False)
            res = A[m - 1] if est_lettre and 1 <= m <= 26 else str(m)
            operation = "déchiffrement"

        blocs.append(c if mode == 1 else m)
        sortie.append(res)

        steps.append(dict(
            s=cur, d=BLOCK_DUR, inp=item["inp"],
            ch=ch, m=m, c=c, m2=m2,
            nombre=item["nombre"], res=res, out=res,
            operation=operation, separator=False
        ))
        cur += BLOCK_DUR

    return dict(
        kind="cadenas", t=t, steps=steps, total=cur + 0.8,
        err=None, cles=cl, blocs=blocs,
        sortie=("M:" + " ".join(str(v) for v in blocs) if mot_chiffre else "".join(sortie)), mode=mode
    )


# ---------- Champs p, q, e ----------

def draw_champs(surf, f_sm, cles, focus, libre, now, erreur, sel, plan):
    for nom, r in CHAMPS_RSA.items():
        actif, val = focus == nom, cles[nom]
        pygame.draw.rect(surf, (0, 0, 0), r, border_radius=6)
        pygame.draw.rect(
            surf, ERR if erreur else (MG if actif else LINE),
            r, 1, border_radius=6
        )
        surf.blit(
            f_sm.render(nom, True, MG if actif else GREY),
            (r.x + 10, r.y + 7)
        )
        if sel == nom and val:
            pygame.draw.rect(
                surf, SEL_BG,
                (r.x + 28, r.y + 4, f_sm.size(val)[0] + 4, 20)
            )
        curs = "_" if actif and libre and int(now * 2) % 2 == 0 else ""
        surf.blit(f_sm.render(val + curs, True, TXT), (r.x + 30, r.y + 7))

    cl = plan.get("cles")
    if cl:
        surf.blit(
            f_sm.render(
                f"n = {cl['n']} · φ(n) = {cl['phi']} · d = {cl['d']}",
                True, GREY
            ),
            (480, 437)
        )


# ---------- Dessin des personnages et objets ----------

def _txt(surf, font, s, color, pos):
    img = font.render(str(s), True, color)
    surf.blit(img, img.get_rect(center=pos))


def _perso(surf, f_sm, x, y, nom, col, actif=False):
    pygame.draw.circle(surf, col, (x, y - 30), 15, 3 if actif else 2)
    pygame.draw.circle(surf, col, (x - 5, y - 33), 2)
    pygame.draw.circle(surf, col, (x + 5, y - 33), 2)
    pygame.draw.arc(
        surf, col, pygame.Rect(x - 6, y - 29, 12, 8),
        math.pi, 2 * math.pi, 1
    )
    pygame.draw.rect(
        surf, col, (x - 19, y - 10, 38, 45),
        3 if actif else 2, border_radius=10
    )
    _txt(surf, f_sm, nom, col, (x, y + 53))


def _eve(surf, f_xs, x, y):
    pygame.draw.ellipse(surf, GREY, (x - 14, y + 32, 28, 16), 2)
    pygame.draw.circle(surf, GREY, (x, y + 40), 4)
    _txt(surf, f_xs, "ÈVE", GREY, (x, y + 60))


def _cadenas(surf, x, y, s, col, ferme):
    corps = pygame.Rect(x - s, y, 2 * s, int(1.5 * s))
    haut = y - int(1.2 * s) if ferme else y - int(1.9 * s)
    arc = pygame.Rect(x - int(0.65 * s), haut, int(1.3 * s), int(1.6 * s))
    pygame.draw.arc(surf, col, arc, 0, math.pi, 3)
    pygame.draw.line(
        surf, col, (arc.left, arc.centery),
        (arc.left, y if ferme else y - int(0.6 * s)), 3
    )
    if ferme:
        pygame.draw.line(
            surf, col, (arc.right - 1, arc.centery),
            (arc.right - 1, y), 3
        )
    pygame.draw.rect(surf, BG, corps, border_radius=3)
    pygame.draw.rect(surf, col, corps, 3, border_radius=3)
    pygame.draw.circle(
        surf, col, (x, y + int(0.65 * s)), max(2, s // 5)
    )


def _cle(surf, x, y, col):
    pygame.draw.circle(surf, col, (x, y), 7, 2)
    pygame.draw.line(surf, col, (x + 7, y), (x + 30, y), 2)
    pygame.draw.line(surf, col, (x + 24, y), (x + 24, y + 6), 2)
    pygame.draw.line(surf, col, (x + 30, y), (x + 30, y + 6), 2)


def _boite(surf, x, y, col):
    r = pygame.Rect(x - 24, y - 12, 48, 34)
    pygame.draw.rect(surf, BG, r, border_radius=4)
    pygame.draw.rect(surf, col, r, 2, border_radius=4)
    pygame.draw.line(surf, col, (r.x, r.y + 9), (r.right - 1, r.y + 9), 2)


def draw_cadenas(surf, f_xs, f_sm, f_mid, plan, tt, act):
    """Scène animée : clés, calcul modulaire, envoi et résultat final."""
    by = MY
    mode = plan.get("mode", 1)
    chiffre = mode == 1

    pygame.draw.line(
        surf, LINE, (AX + 30, by + 8), (BX - 30, by + 8), 1
    )
    _perso(surf, f_sm, AX, by, "ALICE", MG, actif=bool(act))
    _perso(surf, f_sm, BX, by, "BOB", CY, actif=bool(act))
    _eve(surf, f_xs, CX, by)

    cl = plan.get("cles")
    if cl is None:
        _txt(surf, f_sm, "CLÉS RSA À VÉRIFIER", CY, (CX, 112))
        _txt(surf, f_sm, plan.get("err", ""), ERR, (CX, 384))
        _txt(surf, f_xs, "Vérifie p, q et e dans les champs ci-dessous", GREY, (CX, 408))
        return

    n, e, d, phi = cl["n"], cl["e"], cl["d"], cl["phi"]

    if plan.get("err"):
        _txt(surf, f_sm, "ENTRÉE RSA INVALIDE", ERR, (CX, 112))
        _txt(surf, f_sm, plan["err"], ERR, (CX, 384))
        _txt(surf, f_xs, f"n = {n} · clé publique e = {e} · clé privée d = {d}", GREY, (CX, 408))
        return

    if tt < 0:
        _txt(surf, f_sm, "CADENAS RSA · CHIFFREMENT" if chiffre else "CADENAS RSA · DÉCHIFFREMENT", CY, (CX, 112))
        _cadenas(surf, BX - 55, by - 70, 12, CY, False)
        _txt(surf, f_sm, f"Clé publique : (n={n}, e={e})", TXT, (CX, 376))
        _txt(surf, f_sm, f"Clé privée : d={d} · φ(n)={phi}", GREY, (CX, 402))
        _txt(surf, f_xs, "ENTRÉE : lancer les étapes une par une", MG, (CX, 425))
        return

    if not act or act.get("separator"):
        fini = bool(plan["steps"]) and tt >= plan["steps"][-1]["s"] + plan["steps"][-1]["d"]
        if fini:
            _txt(surf, f_sm, "MESSAGE TRAITÉ", GR, (CX, 112))
            _txt(surf, f_mid, plan["sortie"], GR, (CX, 285))
            _txt(surf, f_sm, "Résultat final", GR, (CX, 376))
            _txt(surf, f_xs, f"Clé utilisée : {'publique e=' + str(e) if chiffre else 'privée d=' + str(d)}", GREY, (CX, 402))
        else:
            _txt(surf, f_sm, "ALICE PRÉPARE LE MESSAGE", MG, (CX, 112))
            _cadenas(surf, LOCK_HOME[0], LOCK_HOME[1], 12, CY, False)
            _txt(surf, f_sm, f"n = {n} · e = {e} · d = {d}", TXT, (CX, 376))
        return

    p = max(0.0, min(1.0, act["p"]))
    m, c = act["m"], act["c"]
    ch, res = act["ch"], act["res"]
    lx, ly = LOCK_HOME
    bx = X0
    lock_col, lock_ferme = CY, False

    if chiffre:
        _txt(surf, f_sm, f"ALICE CHIFFRE « {ch} »", MG, (CX, 112))
        _txt(surf, f_xs, f"Message d'entrée : {m}", TXT, (CX, 136))
        if p < 0.22:
            q = ease(p / 0.22)
            _txt(surf, f_mid, ch, MG, (X0, int(by - 70 + 55 * q)))
            _boite(surf, X0, by, MG)
            _txt(surf, f_sm, f"Clé publique : (n={n}, e={e})", TXT, (CX, 376))
            _txt(surf, f_xs, "Alice choisit la clé publique de Bob", GREY, (CX, 402))
        elif p < 0.48:
            q = ease((p - 0.22) / 0.26)
            lx = int(LOCK_HOME[0] + (X0 - LOCK_HOME[0]) * q)
            ly = int(LOCK_HOME[1] + (by - 30 - LOCK_HOME[1]) * q)
            lock_ferme = q > 0.75
            _boite(surf, X0, by, MG)
            _cadenas(surf, lx, ly, 11, MG, lock_ferme)
            _txt(surf, f_mid, f"{m}^{e} mod {n} = {c}", MG, (CX, 376))
            _txt(surf, f_xs, "On calcule le reste de la division par n", GREY, (CX, 402))
        elif p < 0.78:
            q = ease((p - 0.48) / 0.30)
            bx = int(X0 + (X1 - X0) * q)
            _boite(surf, bx, by, MG)
            _cadenas(surf, bx, by - 30, 10, MG, True)
            _txt(surf, f_mid, str(c), GOLD, (bx, by - 55))
            _txt(surf, f_sm, f"Message chiffré envoyé : {c}", MG, (CX, 376))
            _txt(surf, f_xs, "Ève voit le bloc, mais pas la clé privée", GREY, (CX, 402))
        else:
            q = ease((p - 0.78) / 0.22)
            _boite(surf, X1, by, MG)
            _cadenas(surf, X1, by - 30, 10, GR, False)
            _cle(surf, BX - 25, by - 18, CY)
            _txt(surf, f_mid, str(c), GOLD, (X1, by - 55))
            _txt(surf, f_sm, f"BOB REÇOIT : {c}", CY, (CX, 376))
            _txt(surf, f_xs, f"Résultat du chiffrement : {res}", GR, (CX, 402))
    else:
        _txt(surf, f_sm, f"BOB DÉCHIFFRE LE BLOC {ch}", CY, (CX, 112))
        _txt(surf, f_xs, f"Bloc reçu : {c}", GOLD, (CX, 136))
        if p < 0.22:
            q = ease(p / 0.22)
            _boite(surf, X0, by, MG)
            _txt(surf, f_mid, str(c), GOLD, (X0, int(by - 55 + 35 * q)))
            _txt(surf, f_sm, f"Clé privée de Bob : d = {d}", TXT, (CX, 376))
            _txt(surf, f_xs, "Bob est le seul à posséder cette clé privée", GREY, (CX, 402))
        elif p < 0.50:
            q = ease((p - 0.22) / 0.28)
            lx = int(LOCK_HOME[0] + (X1 - LOCK_HOME[0]) * q)
            ly = int(LOCK_HOME[1] + (by - 30 - LOCK_HOME[1]) * q)
            _boite(surf, X1, by, MG)
            _cadenas(surf, lx, ly, 11, MG, q > 0.8)
            _txt(surf, f_mid, f"{c}^{d} mod {n} = {m}", CY, (CX, 376))
            _txt(surf, f_xs, "Bob applique la clé privée au bloc reçu", GREY, (CX, 402))
        elif p < 0.78:
            q = ease((p - 0.50) / 0.28)
            bx = int(X1 + (X0 - X1) * q)
            _boite(surf, bx, by, GR)
            _cadenas(surf, bx, by - 30, 10, GR, False)
            _txt(surf, f_mid, str(m), GR, (bx, by - 55))
            _txt(surf, f_sm, f"Message retrouvé : {m}", GR, (CX, 376))
            _txt(surf, f_xs, "Le calcul modulaire restitue le bloc original", GREY, (CX, 402))
        else:
            _boite(surf, X0, by, GR)
            _cle(surf, BX - 25, by - 18, CY)
            _txt(surf, f_mid, str(m), GR, (X0, by - 55))
            _txt(surf, f_sm, f"RÉSULTAT : {res}", GR, (CX, 376))
            _txt(surf, f_xs, f"Clé utilisée : d = {d}", GREY, (CX, 402))

    # Rappel permanent des deux clés, sans confondre leur rôle.
    _txt(surf, f_xs, f"publique (n={n}, e={e})", CY, (AX + 45, by + 105))
    _txt(surf, f_xs, f"privée d={d}", GREY, (BX - 20, by + 105))


def pygame_rect_bar(surf, cx, y, frac):
    w = 280
    pygame.draw.rect(surf, LINE, (cx - w // 2, y, w, 8), 1)
    pygame.draw.rect(
        surf, MG,
        (cx - w // 2 + 1, y + 1, int((w - 2) * frac), 6)
    )
