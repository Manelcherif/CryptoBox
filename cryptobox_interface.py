"""CryptoBox - interface : fenêtre pygame, dessin et gestion des événements."""
import math, re, textwrap, time
import pygame
from cryptobox_fonctions import (A, CH_MSG, CH_SUB, CH_COL, SPIN, lettres, etat_cle, cle_valide,
                                 build_plan, chiffrer, crack_state, couches, vigcrack_state,
                                 rsacrack_state, flag_rsa, RSA_FLAG_TXT, RSA_DEMO_TXT, puissance_mod)
from cryptobox_cadenas import draw_cadenas, draw_champs, CHAMPS_RSA
from cryptobox_hashage import draw_hash, SOUS_MODES, SOUS_AIDE
from cryptobox_interro import (draw_interro, draw_apercu, draw_champs_interro, lancer_interro, exporter_readme,
                               texte_interro, ouvrir_dialogue, lire_dialogue, appliquer_depots,
                               INTERRO_MODES, INTERRO_AIDE, INTERRO_DEFAUT, INTERRO_ONGLETS, CHAMPS_PATH,
                               BOITES_PATH, BTN_TRACE, BTN_DOSS)

W, H = 940, 620
CY, MG, GR = (0, 229, 255), (255, 43, 214), (57, 255, 136)
BG, DIM, TXT = (7, 11, 22), (20, 34, 60), (216, 246, 255)
GREY, LINE = (127, 163, 184), (40, 70, 110)
SCAN = (150, 170, 190)
ERR = (255, 90, 90)
GOLD_I = (255, 200, 60)
SEL_BG = (0, 90, 160)       # fond de la sélection (Ctrl+A)
TINT_IN, TINT_OUT, TINT_DONE = (90, 15, 80), (10, 90, 45), (8, 40, 25)

# ---------- Liste des algos (l'indice = le numéro utilisé partout dans le code) ----------
ALGOS = ["César", "Substitution", "Transposition", "Challenge", "Vigenère", "Casseur Vig.",
         "Flag RSA", "Casseur RSA", "Cadenas RSA", "Empreintes SHA-256", "L'interro"]
ALGO_DESC = ["Décalage de l'alphabet", "Alphabet mélangé", "Mélange des colonnes",
             "3 couches à retirer", "Clé qui se répète", "Retrouve la clé",
             "n, d : chiffre / déchiffre", "n, e : chiffre / factorise n",
             "BRO1, Alice et le cadenas", "Texte, fichier, comparaison, bonus",
             "Trace, scores, Vigenère, code"]
GROUPES = [("CLASSIQUES", [0, 1, 2, 4]),
           ("CASSEURS & CHALLENGES", [3, 5]),
           ("RSA", [6, 7, 8]),
           ("EMPREINTES & ENQUÊTE", [9, 10])]
AVEC_CLE = (1, 2, 4)        # onglets qui ont un champ de clé saisi au clavier
KEY_LABEL = ["Décalage", "Clé", "Clé", "Décalage", "Clé", "Longueur", "Clé privée", "Clé privée", "Clé", "Mode", "Mode"]
KEY_NAME = ["décalage", "clé", "clé", "décalage", "clé", "longueur", "clé privée", "clé privée", "clé", "mode", "mode"]
DEMO_TXT = "Bonjour CryptoBox"
# Texte de démonstration du casseur : du français chiffré avec Vigenère
# >>> REMETS ICI TON TEXTE (les morceaux entre guillemets, séparés par des virgules) <<<
DEMO_VIG = "".join([        # liste + join : reste une chaîne même si un formateur ajoute des virgules

])
# Onglets préchargés avec un texte de démonstration
# Flag RSA : "n d c1 c2 ..."  ·  Casseur RSA : "n e c1 c2 ..."  (n et d/e vont dans leurs champs)
PRESETS = {3: CH_MSG, 5: DEMO_VIG, 6: RSA_FLAG_TXT, 7: RSA_DEMO_TXT}
AUTO = (3, 5)               # pas de bouton CHIFFRER / DÉCHIFFRER (déchiffrent toujours)
SANS_MODE = (9, 10)         # Empreintes SHA-256 et L'interro : pas de bouton de mode (TAB change de sous-mode)
LONG = (9, 10)              # onglets dont la saisie peut être longue (chemins, empreintes, message)
BIG = (5, 6, 7)             # onglets avec la grande zone de texte (à faire défiler)
RSA_ALGOS = (6, 7)          # onglets RSA : champs N et D (6) / N et E (7) + blocs ou message dans la zone de texte


def ease(p):
    return 1 - (1 - p) ** 3


def coupe(s, n=38):
    """Garde la fin d'un texte trop long pour la zone de sortie."""
    return s if len(s) <= n else "…" + s[-(n - 1):]


# ---------- Cube 3D ----------
VERTS = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
EDGES = [(i, j) for i in range(8) for j in range(i + 1, 8)
         if sum(a != b for a, b in zip(VERTS[i], VERTS[j])) == 1]


def project(v, ax, ay, cx, cy, size):
    x, y, z = v
    y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
    x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
    f = 4 / (4 + z)
    return cx + x * size * f, cy + y * size * f


def draw_cube(surf, ax, ay, cx, cy, size, color, halo=28):
    glow = pygame.Surface((W, H), pygame.SRCALPHA)
    pts = [project(v, ax, ay, cx, cy, size) for v in VERTS]
    for width, alpha in ((14, 25), (8, 55), (3, 255)):
        for i, j in EDGES:
            pygame.draw.line(glow, (*color, alpha), pts[i], pts[j], width)
    pygame.draw.circle(glow, (*color, 60), (cx, cy), halo)
    surf.blit(glow, (0, 0))


# ---------- Petits utilitaires de dessin ----------
def blit_center(surf, font, text, color, pos):
    img = font.render(text, True, color)
    surf.blit(img, img.get_rect(center=pos))


def legend(surf, font, x, y, color, label):
    pygame.draw.circle(surf, color, (x, y + 7), 4)
    surf.blit(font.render(label, True, color), (x + 10, y))


# ---------- Disque de chiffrement (César) ----------
def draw_disk(surf, f_sm, f_mid, cx, cy, angle, color_in, hi=None, center=()):
    """Anneau intérieur = lettre d'entrée, anneau extérieur = lettre de sortie.
    hi = {'i': entrée, 'j': sortie, 'p': progression 0..1} pour la lettre en cours."""
    for r in (128, 96, 62):
        pygame.draw.circle(surf, DIM, (cx, cy), r, 1)

    if hi:
        ai = math.radians(hi["i"] * 360 / 26 - 90 + angle)
        ao = math.radians(hi["j"] * 360 / 26 - 90)
        p_in = (cx + 80 * math.cos(ai), cy + 80 * math.sin(ai))
        p_out = (cx + 112 * math.cos(ao), cy + 112 * math.sin(ao))
        pygame.draw.circle(surf, TINT_IN, p_in, 12)
        if hi["p"] >= 0.5:
            pygame.draw.circle(surf, TINT_OUT, p_out, 12)

    for i, c in enumerate(A):
        a = math.radians(i * 360 / 26 - 90)
        blit_center(surf, f_sm, c, CY, (cx + 112 * math.cos(a), cy + 112 * math.sin(a)))
        a2 = math.radians(i * 360 / 26 - 90 + angle)
        blit_center(surf, f_sm, c, color_in, (cx + 80 * math.cos(a2), cy + 80 * math.sin(a2)))

    if hi:                                   # trait qui va de l'entrée vers la sortie
        f = min(1.0, hi["p"] / 0.5)
        head = (p_in[0] + (p_out[0] - p_in[0]) * f, p_in[1] + (p_out[1] - p_in[1]) * f)
        pygame.draw.line(surf, GR if f >= 1 else MG, p_in, head, 3)
        pygame.draw.circle(surf, (255, 255, 255), head, 4)

    offs = {1: (0,), 2: (-10, 14), 3: (-18, 6, 24)}[len(center)] if center else ()
    for (txt, font, col), dy in zip(center, offs):
        blit_center(surf, font, txt, col, (cx, cy + dy))

    pygame.draw.polygon(surf, GR, [(cx - 8, cy - 150), (cx + 8, cy - 150), (cx, cy - 136)])


# ---------- Câblage (substitution) ----------
def draw_wires(surf, font, cx, m, n_wires, act):
    xs = [cx - 188 + i * 15 for i in range(26)]
    yt, yb = 205, 335
    if act and act["i"] is not None:
        pygame.draw.circle(surf, TINT_IN, (xs[act["i"]], yt), 10)
        if act["p"] >= 0.6:
            pygame.draw.circle(surf, TINT_OUT, (xs[act["j"]], yb), 10)
    for idx, a in enumerate(A[:n_wires]):
        pygame.draw.line(surf, LINE, (xs[idx], yt + 10), (xs[A.index(m[a])], yb - 10), 1)
    for i, c in enumerate(A):
        blit_center(surf, font, c, MG, (xs[i], yt))
        blit_center(surf, font, c, CY, (xs[i], yb))
    if act and act["i"] is not None:
        f = min(1.0, act["p"] / 0.6)
        a_, b_ = (xs[act["i"]], yt + 10), (xs[act["j"]], yb - 10)
        head = (a_[0] + (b_[0] - a_[0]) * f, a_[1] + (b_[1] - a_[1]) * f)
        pygame.draw.line(surf, GR if f >= 1 else MG, a_, head, 3)
        pygame.draw.circle(surf, (255, 255, 255), head, 4)
    surf.blit(font.render("ENTRÉE", True, MG), (xs[0] - 8, yt - 32))
    surf.blit(font.render("SORTIE", True, GR), (xs[0] - 8, yb + 22))


# ---------- Grille (transposition) ----------
def draw_grid(surf, font, f_small, cx, cy, plan, el, act, caption=True):
    k, rows, n, mode = plan["k"], plan["rows"], len(plan["t"]), plan["mode"]
    if n == 0:
        return
    cell = max(10, min(400 // k, 270 // rows, 30))
    gw, gh = k * cell, rows * cell
    x0, y0 = cx - gw // 2, cy - gh // 2
    fnt = font if cell >= 18 else f_small

    written, read_done = set(), set()
    for st in plan["steps"]:
        if st["phase"] == "write" and el >= st["s"]:
            written.add(st["cell"])
        if st["phase"] == "read" and el >= st["s"] + st["d"]:
            read_done.add(st["cell"])

    for (r, c) in plan["cells"]:
        rect = pygame.Rect(x0 + c * cell, y0 + r * cell, cell, cell)
        if act and act["cell"] == (r, c):
            pygame.draw.rect(surf, TINT_IN if act["phase"] == "write" else TINT_OUT, rect)
        elif (r, c) in read_done:
            pygame.draw.rect(surf, TINT_DONE, rect)
        pygame.draw.rect(surf, LINE, rect, 1)
        if (r, c) in written:
            ch = plan["letters"][(r, c)]
            blit_center(surf, fnt, "·" if ch == " " else ch, TXT, rect.center)

    # mot-clé au-dessus des colonnes, ordre de lecture en dessous
    rang = {c: i + 1 for i, c in enumerate(plan["ordre"])}
    for c in range(k):
        mx = x0 + c * cell + cell // 2
        blit_center(surf, f_small, plan["mot"][c], CY, (mx, y0 - 9))
        blit_center(surf, f_small, str(rang[c]), GREY, (mx, y0 + gh + 9))

    if act and act["phase"] == "read":              # surligne la colonne (ou la ligne) lue
        r, c = act["cell"]
        if mode == 1:
            h = sum(1 for (rr, cc) in plan["cells"] if cc == c) * cell
            pygame.draw.rect(surf, GR, (x0 + c * cell, y0, cell, h), 2)
        else:
            w = sum(1 for (rr, cc) in plan["cells"] if rr == r) * cell
            pygame.draw.rect(surf, GR, (x0, y0 + r * cell, w, cell), 2)

    if not caption:
        return
    if 0 <= el < plan["total"]:
        rs = next((st["s"] for st in plan["steps"] if st["phase"] == "read"), 1e9)
        if el < rs:
            txt = "ÉCRITURE · " + ("ligne par ligne" if mode == 1 else "colonne par colonne")
            blit_center(surf, f_small, txt, MG, (cx, 114))
        else:
            txt = "LECTURE · " + ("colonne par colonne" if mode == 1 else "ligne par ligne")
            blit_center(surf, f_small, txt, GR, (cx, 114))
    else:
        blit_center(surf, f_small, f"GRILLE · {k} COLONNES", GREY, (cx, 114))


# ---------- Déchiffrement automatique : tableau des essais + jauge ----------
def draw_table(surf, f_xs, cands, n_show, idx, best, locked):
    """Un essai par ligne : la clé testée puis le texte obtenu (les 25 clés)."""
    for i in range(min(n_show, len(cands))):
        c = cands[i]
        col, row = divmod(i, 13)
        x, y = 490 + col * 200, 130 + row * 20
        rect = pygame.Rect(x - 4, y - 2, 196, 19)
        if locked and i == best:
            pygame.draw.rect(surf, TINT_OUT, rect)
            color = GR
        elif i == idx and not locked:
            pygame.draw.rect(surf, TINT_IN, rect)
            color = TXT
        else:
            color = GREY
        surf.blit(f_xs.render(f"{c['key']:02d} {c['text']}", True, color), (x, y))


def draw_meter(surf, f_xs, score, best_score, locked):
    """Jauge de lisibilité du texte testé ; le trait blanc marque le meilleur score jusqu'ici."""
    x, y, w = 560, 414, 290
    surf.blit(f_xs.render("LISIBILITÉ", True, GREY), (x - 88, y - 2))
    pygame.draw.rect(surf, LINE, (x, y, w, 8), 1)
    pygame.draw.rect(surf, GR if locked else MG, (x + 1, y + 1, int((w - 2) * score), 6))
    tx = x + 1 + int((w - 2) * best_score)
    pygame.draw.line(surf, (255, 255, 255), (tx, y - 3), (tx, y + 11), 2)


# ---------- Challenge : ce qui se passe à chaque couche ----------
def draw_layers(surf, f_xs, f_mid, msg, key, locked, sub, col):
    """Message intercepté puis résultat après chaque couche retirée (pour la clé César testée)."""
    rows = [("MESSAGE INTERCEPTÉ", "", msg)]
    if key is None:
        rows += [("COUCHE 3 · CÉSAR", "clé inconnue", "···"),
                 ("COUCHE 2 · SUBSTITUTION", "", "···"),
                 ("COUCHE 1 · TRANSPOSITION", "", "···")]
    else:
        rows += couches(msg, key, sub, col)
    x, y, w, h, gap = 60, 120, 400, 44, 6
    for n, (titre, detail, txt) in enumerate(rows):
        last = n == len(rows) - 1
        actif = last and key is not None
        rect = pygame.Rect(x, y, w, h)
        if actif:
            pygame.draw.rect(surf, TINT_OUT if locked else TINT_IN, rect, border_radius=6)
        pygame.draw.rect(surf, (GR if locked else MG) if actif else LINE, rect, 1, border_radius=6)
        surf.blit(f_xs.render(titre, True, CY if n else GREY), (x + 10, y + 3))
        if detail:
            d = f_xs.render(detail, True, GREY)
            surf.blit(d, (x + w - 10 - d.get_width(), y + 3))
        surf.blit(f_mid.render(txt, True, GR if (actif and locked) else TXT), (x + 10, y + 16))
        y += h
        if n in (2, 3):                             # place du champ de clé (dessiné par draw_key_box)
            y += 2 + SUB_BOX.height
        if n < len(rows) - 1:                       # petite flèche entre deux couches
            cx = x + w // 2
            pygame.draw.polygon(surf, GREY, [(cx - 5, y), (cx + 5, y), (cx, y + 5)])
            y += gap


def draw_vigenere(surf, f_sm, f_mid, cx, cy, plan, el, act):
    """Trois rangées alignées : texte, lettre de clé (qui n'avance que sur les lettres), résultat."""
    t, keys, steps = plan["t"], plan["keys"], plan["steps"]
    n = len(t)
    if n == 0:
        return
    cell = min(22, 440 // n)
    x0 = cx - n * cell // 2
    ys = {"in": cy - 50, "key": cy, "out": cy + 50}
    enc = plan["mode"] == 1
    for nom, lib, col in (("in", "TEXTE" if enc else "CHIFFRÉ", MG), ("key", "CLÉ " + plan["mot"], CY),
                          ("out", "CHIFFRÉ" if enc else "CLAIR", GR)):
        blit_center(surf, f_sm, lib, col, (cx, ys[nom] - 24))
    for idx, ch in enumerate(t):
        x = x0 + idx * cell + cell // 2
        en_cours = act is not None and act["inp"] == idx
        if en_cours:
            pygame.draw.rect(surf, TINT_IN, (x - cell // 2, ys["in"] - 14, cell, 128), border_radius=4)
        blit_center(surf, f_sm, ch, TXT, (x, ys["in"]))
        if keys[idx]:
            blit_center(surf, f_sm, keys[idx], CY, (x, ys["key"]))
        st = steps[idx]
        if el >= st["s"] + st["d"] and st["out"] is not None:
            blit_center(surf, f_sm, st["out"], GR, (x, ys["out"]))
    if act is not None and act["i"] is not None:
        sg = "+" if enc else "-"
        ki = A.index(act["kl"])
        blit_center(surf, f_sm, f"{A[act['i']]}({act['i']}) {sg} {act['kl']}({ki}) = {A[act['j']]}({act['j']})",
                    MG, (cx, cy + 112))
        if (act["i"] + (ki if enc else -ki)) not in range(26):
            blit_center(surf, f_sm, "mod 26", GREY, (cx, cy + 134))


def draw_btn(surf, font, rect, label, mouse, col, enabled=True):
    """Bouton simple avec survol."""
    if enabled and rect.collidepoint(mouse):
        pygame.draw.rect(surf, (0, 40, 30) if col == GR else (50, 10, 45), rect, border_radius=6)
    pygame.draw.rect(surf, col if enabled else DIM, rect, 1, border_radius=6)
    blit_center(surf, font, label, col if enabled else DIM, rect.center)


def draw_texte_panel(surf, f_sm, f_xs, titre, texte, scroll, col, sel=False):
    """Zone de lecture sur toute la largeur : le texte ENTIER, à faire défiler (molette, PgUp/PgDn, Début/Fin).
    Renvoie le défilement corrigé (pour ne pas dépasser le début ou la fin)."""
    rect = pygame.Rect(60, 122, 820, 282)
    cw = f_sm.size("M")[0]
    lignes = textwrap.wrap(texte, max(10, (rect.w - 44) // cw)) or [""]
    vis = (rect.h - 16) // 22
    scroll = max(0, min(scroll, max(0, len(lignes) - vis)))
    blit_center(surf, f_sm, titre, col, (W // 2, 112))
    pygame.draw.rect(surf, (0, 0, 0), rect, border_radius=8)
    pygame.draw.rect(surf, col, rect, 1, border_radius=8)
    for n, l in enumerate(lignes[scroll:scroll + vis]):
        if sel and texte:
            pygame.draw.rect(surf, SEL_BG, (rect.x + 12, rect.y + 6 + n * 22, f_sm.size(l)[0] + 4, 20))
        surf.blit(f_sm.render(l, True, TXT), (rect.x + 14, rect.y + 8 + n * 22))
    if len(lignes) > vis:                                  # barre de défilement + position
        haut = rect.h - 16
        thumb = max(20, haut * vis // len(lignes))
        y = rect.y + 8 + (haut - thumb) * scroll // (len(lignes) - vis)
        pygame.draw.rect(surf, DIM, (rect.right - 12, rect.y + 8, 4, haut), border_radius=2)
        pygame.draw.rect(surf, col, (rect.right - 12, y, 4, thumb), border_radius=2)
        pos = f_xs.render(f"lignes {scroll + 1}-{min(len(lignes), scroll + vis)} / {len(lignes)}", True, GREY)
        surf.blit(pos, (rect.right - pos.get_width(), rect.bottom + 6))
    return scroll


def draw_vig_essais(surf, f_xs, f_sm, an, idx, locked):
    """Longueur inconnue : un essai par ligne (L, clé trouvée, début du texte déchiffré)."""
    ess = an["essais"]
    if locked:
        blit_center(surf, f_sm, f"LONGUEUR TROUVÉE · L = {an['L']}", GR, (700, 112))
    else:
        blit_center(surf, f_sm, f"TEST · L = {ess[max(idx, 0)]['L']}", MG, (700, 112))
    for i in range(len(ess) if locked else idx + 1):
        e = ess[i]
        y = 134 + i * 24
        rect = pygame.Rect(480, y - 2, 400, 21)
        if locked and i == an["best"]:
            pygame.draw.rect(surf, TINT_OUT, rect)
            color = GR
        elif i == idx and not locked:
            pygame.draw.rect(surf, TINT_IN, rect)
            color = TXT
        else:
            color = GREY
        surf.blit(f_xs.render(f"L={e['L']:<2} {e['key']:<10} {e['text'][:24]}", True, color), (486, y))


def draw_vig_colonnes(surf, f_xs, f_sm, an, idx, frac, n_cle):
    """Une colonne à la fois : histogramme des lettres, la lettre en rose correspond à un E chiffré."""
    L, col = an["L"], an["cols"][idx]
    blit_center(surf, f_sm, f"COLONNE {idx + 1} / {L}", MG, (700, 112))
    base, hmax, x0 = 262, 110, 700 - 26 * 14 // 2
    mx = max(col["counts"]) or 1
    grow = ease(min(1.0, frac / 0.45))
    top = A.index(col["freq"])
    montre = frac >= 0.45
    for i, c in enumerate(A):
        h = int(hmax * col["counts"][i] / mx * grow)
        x = x0 + i * 14
        pygame.draw.rect(surf, MG if (i == top and montre) else (0, 110, 130), (x, base - h, 11, h))
        blit_center(surf, f_xs, c, MG if (i == top and montre) else GREY, (x + 5, base + 11))
    if montre:
        xe = x0 + A.index("E") * 14 + 5
        pygame.draw.polygon(surf, GR, [(xe - 4, base + 25), (xe + 4, base + 25), (xe, base + 19)])
        blit_center(surf, f_sm, f"{col['freq']} = E chiffré · décalage {col['shift']}", TXT, (700, 306))
    if frac >= 0.7:
        blit_center(surf, f_sm, f"lettre de clé : {col['key']}", GR, (700, 330))
    cle = " ".join(an["cle"][j] if j < n_cle else "_" for j in range(L))
    blit_center(surf, f_sm, "CLÉ : " + cle, GR if n_cle >= L else CY, (700, 372))


def draw_vig_fin(surf, f_sm, an, rev):
    """Fin : le texte déchiffré apparaît lettre par lettre, avec la clé trouvée."""
    blit_center(surf, f_sm, "TEXTE DÉCHIFFRÉ", GR, (700, 112))
    lignes = textwrap.wrap(an["clair"][:320], 40)[:10]
    reste = int(sum(len(l) for l in lignes) * rev)
    for n, l in enumerate(lignes):
        if reste <= 0:
            break
        surf.blit(f_sm.render(l[:reste], True, TXT), (500, 138 + n * 22))
        reste -= len(l)
    blit_center(surf, f_sm, f"CLÉ : {an['cle']}  ·  L = {an['L']}", GR, (700, 386))


def essai_rsa(an, x):
    """Diviseur essayé à l'avancement x (0..1) : accélère, et tombe sur p à la fin."""
    return 2 + int((an["p"] - 2) * x * x)


def sortie_rsa(an, rs, algo):
    """Texte de la grande zone de sortie pendant l'animation RSA."""
    ph = rs["phase"]
    if ph == "fact":
        return str(essai_rsa(an, rs["x"]))
    if ph == "verrou" or (ph == "calc" and rs["stage"] < 2):
        return f"{an['p']} x {an['q']}"
    if ph == "calc":
        return f"d = {an['d']}" if algo == 7 else f"e = {an['e']}"
    if ph == "dechiff":
        if an.get("enc"):                                  # chiffrement : les blocs déjà calculés
            return coupe(" ".join(map(str, an["cs"][:rs["nb"]])))
        return an["clair"][:rs["nb"]][-38:]
    if an.get("enc"):
        return coupe(an["sortie"])
    return flag_rsa(an) if algo == 6 else f"d = {an['d']}"


def draw_rsa(surf, f_xs, f_sm, f_mid, an, rs, algo=7):
    """RSA : divisions successives, puis phi et la clé manquante (e pour Flag RSA, d pour le Casseur),
    puis chiffrement (c = m^e mod n) ou déchiffrement (m = c^d mod n) bloc par bloc."""
    ph, cx = rs["phase"], 700
    n, p, q = an["n"], an["p"], an["q"]
    enc = an.get("enc", False)
    if ph == "fact":
        d = essai_rsa(an, rs["x"])
        blit_center(surf, f_sm, "FACTORISATION DE n", MG, (cx, 112))
        blit_center(surf, f_mid, f"n = {n}", TXT, (cx, 160))
        blit_center(surf, f_mid, f"essai d = {d}", MG, (cx, 208))
        blit_center(surf, f_sm, f"n mod d = {n % d}  (on cherche 0)", GREY, (cx, 240))
        pygame.draw.rect(surf, LINE, (560, 268, 280, 8), 1)
        pygame.draw.rect(surf, MG, (561, 269, int(278 * rs["x"]), 6))
        blit_center(surf, f_xs, f"on teste les diviseurs de 2 jusqu'à la racine de n ({math.isqrt(n)})",
                    GREY, (cx, 296))
        return
    titre = {"verrou": "FACTEURS TROUVÉS",
             "calc": "CALCUL DE LA CLÉ PRIVÉE" if algo == 7 else "CALCUL DE LA CLÉ PUBLIQUE",
             "dechiff": "CHIFFREMENT" if enc else "DÉCHIFFREMENT",
             "fin": "MESSAGE CHIFFRÉ" if enc else "TEXTE DÉCHIFFRÉ"}[ph]
    blit_center(surf, f_sm, titre, GR if ph in ("verrou", "fin") else MG, (cx, 112))
    blit_center(surf, f_sm, f"n = p x q :  {n} = {p} x {q}", GR, (cx, 146))
    if rs["stage"] >= 1:
        blit_center(surf, f_sm, f"phi(n) = (p-1)(q-1) = {an['phi']}", TXT, (cx, 176))
    if rs["stage"] >= 2:
        if algo == 7:
            blit_center(surf, f_sm, f"e = {an['e']}   d = e^-1 mod phi(n) = {an['d']}", TXT, (cx, 206))
        else:
            blit_center(surf, f_sm, f"d = {an['d']}   e = d^-1 mod phi(n) = {an['e']}", TXT, (cx, 206))
    if rs["stage"] >= 3:
        blit_center(surf, f_xs, f"verif : e x d mod phi(n) = {an['e'] * an['d'] % an['phi']}", GREY, (cx, 232))
    if ph == "dechiff":
        i = rs["nb"] - 1
        c = an["cs"][i]
        if enc:                                            # c = m^e mod n
            m = A.index(an["clair"][i])
            blit_center(surf, f_sm, "c = m^e mod n", MG, (cx, 272))
            blit_center(surf, f_sm, f"{an['clair'][i]}  ->  {m}  ->  {c}", TXT, (cx, 298))
            lignes = textwrap.wrap(" ".join(map(str, an["cs"][:rs["nb"]])), 44)[-3:]
        else:                                              # m = c^d mod n
            m = puissance_mod(c, an["d"], n)
            blit_center(surf, f_sm, "m = c^d mod n", MG, (cx, 272))
            blit_center(surf, f_sm, f"{c}  ->  {m}  ->  {an['clair'][i]}", TXT, (cx, 298))
            lignes = textwrap.wrap(an["clair"][:rs["nb"]], 44)[-3:]
        for k_, l in enumerate(lignes):
            surf.blit(f_sm.render(l, True, GR), (480, 326 + k_ * 22))
    if ph == "fin":
        lignes = textwrap.wrap(an["sortie"][:320], 44)[:4]
        reste = int(sum(len(l) for l in lignes) * rs["rev"])
        for k_, l in enumerate(lignes):
            if reste <= 0:
                break
            surf.blit(f_sm.render(l[:reste], True, GR), (480, 270 + k_ * 22))
            reste -= len(l)


def draw_key_box(surf, f_sm, f_xs, rect, label, val, actif, erreur, curseur, sel=False):
    """Champ de saisie d'une clé du challenge (sel = tout le contenu est sélectionné)."""
    pygame.draw.rect(surf, (0, 0, 0), rect, border_radius=6)
    pygame.draw.rect(surf, ERR if erreur else (MG if actif else LINE), rect, 1, border_radius=6)
    surf.blit(f_xs.render(label, True, MG if actif else GREY), (rect.x + 10, rect.y + 7))
    if sel and val:
        pygame.draw.rect(surf, SEL_BG, (rect.x + 78, rect.y + 2, f_sm.size(val)[0] + 4, 20))
    surf.blit(f_sm.render(val + ("_" if curseur else ""), True, TXT), (rect.x + 80, rect.y + 4))


# ---------- Menu : barre + grille de cartes rangées par catégorie ----------
MENU_BTN = pygame.Rect(60, 72, 820, 32)
CARD_W, CARD_H, CARD_GAP = 264, 54, 14        # 3 cartes = 820 px de large


def menu_layout():
    """Place de chaque titre de catégorie et de chaque carte : (titres, cartes)."""
    titres, cartes, y = [], [], 124
    for nom, idxs in GROUPES:
        titres.append((nom, y))
        y += 24
        for n, i in enumerate(idxs):
            col, lig = n % 3, n // 3
            cartes.append((i, pygame.Rect(60 + col * (CARD_W + CARD_GAP),
                                          y + lig * (CARD_H + 10), CARD_W, CARD_H)))
        y += -(-len(idxs) // 3) * (CARD_H + 10) + 12
    return titres, cartes


def draw_menu_btn(surf, f_sm, f_xs, algo, ouvert, mouse, enabled):
    r = MENU_BTN
    survol = enabled and r.collidepoint(mouse)
    pygame.draw.rect(surf, (0, 50, 60), r, border_radius=6)
    pygame.draw.rect(surf, CY if (ouvert or survol) else LINE, r, 2 if ouvert else 1, border_radius=6)
    surf.blit(f_sm.render("≡  " + ALGOS[algo], True, CY), (r.x + 14, r.y + 8))
    d = f_xs.render(ALGO_DESC[algo] + "   [F1]  " + ("▲" if ouvert else "▼"), True, GREY)
    surf.blit(d, (r.right - 14 - d.get_width(), r.y + 10))


def draw_menu(surf, f_sm, f_xs, algo, mouse, p=1.0):
    """Voile sombre + cartes rangées par catégorie. p = 0..1 : le menu descend de sous la barre."""
    e = ease(p)
    dy = -int((1 - e) * (H - 110))                       # décalage vertical pendant la glissade
    voile = pygame.Surface((W, H), pygame.SRCALPHA)
    voile.fill((7, 11, 22, int(238 * e)))
    surf.blit(voile, (0, 0))
    ancien_clip = surf.get_clip()
    surf.set_clip(pygame.Rect(0, 108, W, H - 108))       # les cartes sortent de dessous la barre
    titres, cartes = menu_layout()
    for nom, y in titres:
        y += dy
        surf.blit(f_xs.render(nom, True, MG), (60, y))
        pygame.draw.line(surf, LINE, (60 + f_xs.size(nom)[0] + 10, y + 7), (880, y + 7))
    for i, r in cartes:
        r = r.move(0, dy)
        actif, survol = i == algo, r.collidepoint(mouse)
        if actif or survol:
            pygame.draw.rect(surf, (0, 50, 60) if actif else (14, 28, 50), r, border_radius=8)
        pygame.draw.rect(surf, CY if actif else (MG if survol else LINE), r,
                         2 if actif else 1, border_radius=8)
        surf.blit(f_sm.render(ALGOS[i], True, CY if actif else TXT), (r.x + 14, r.y + 9))
        surf.blit(f_xs.render(ALGO_DESC[i], True, GREY), (r.x + 14, r.y + 31))
    surf.set_clip(ancien_clip)


# ---------- Interface : boutons + champ clé ----------
BRUTE_BTN = pygame.Rect(470, 432, 200, 28)     # bouton FORCE BRUTE (onglet César, déchiffrement)
MODE_BTN = pygame.Rect(680, 432, 200, 28)
RSA_MODE_BTN = pygame.Rect(470, 432, 200, 28)  # onglets RSA : CHIFFRER / DÉCHIFFRER
COPY_KEY_BTN = pygame.Rect(470, 432, 200, 28)  # casseur Vigenère : copier la clé
COPY_TXT_BTN = pygame.Rect(680, 432, 200, 28)  # casseurs : copier tout le texte
PASTE_BTN = pygame.Rect(680, 432, 200, 28)     # casseurs : coller le texte
README_BTN = pygame.Rect(470, 588, 200, 26)    # L'interro : enregistrer README_scores.md
COPYMD_BTN = pygame.Rect(680, 588, 200, 26)    # L'interro : copier le README
KEY_BOX = pygame.Rect(170, 430, 490, 30)       # champ de saisie de la clé (substitution / transposition)
INPUT_BOX = pygame.Rect(60, 470, 820, 44)
OUT_BOX = pygame.Rect(60, 530, 820, 50)
SUB_BOX = pygame.Rect(60, 266, 400, 26)        # Challenge : clé de la substitution, sous la couche 2
COL_BOX = pygame.Rect(60, 344, 400, 26)        # Challenge : mot-clé de la transposition, sous la couche 1
N_BOX = pygame.Rect(90, 430, 170, 30)          # RSA (Flag / Casseur) : champ n
X_BOX = pygame.Rect(305, 430, 150, 30)         # RSA : champ d (Flag RSA) ou e (Casseur RSA)
CHAMPS_NX = {"n": N_BOX, "x": X_BOX}


def separer_rsa(txt):
    """'n x c1 c2 ...' -> (n, x, 'c1 c2 ...')"""
    nb = re.findall(r"\d+", txt)
    return (nb[0] if nb else "", nb[1] if len(nb) > 1 else "", " ".join(nb[2:]))


def texte_plan(algo, cles, texte):
    """Texte envoyé à build_plan : pour le RSA, 'n x texte' reconstitué depuis les champs N et D/E ;
    pour L'interro, « trace | dossier | message » reconstitué depuis les champs."""
    if algo == 10:
        return texte_interro(cles["interro_mode"], cles, texte)
    if algo in RSA_ALGOS:
        return f"{cles['n'] or 0} {cles['x'] or 0} {texte}"
    return texte


def resultat_plan(p0, algo, texte, k, cle, eff):
    """Résultat final mémorisé quand on lance (copié par Ctrl+C, réutilisé par le bouton de mode)."""
    kind = p0["kind"]
    if kind == "crack":
        return p0["cands"][p0["best"]]["text"]
    if kind == "vigcrack":
        return p0["an"]["cle"]
    if kind == "rsacrack":
        an = p0["an"]
        return an["sortie"] if an.get("enc") else str(an["d"])
    if kind == "cadenas":
        return p0["sortie"]
    if kind == "interro":
        return coupe(p0["resultat"])
    if kind == "hash":
        if p0["sous_mode"] == "bonus":
            return p0["mot"] or "AUCUN"
        if p0["sous_mode"] == "comparer":
            return p0["verdict"]
        return p0["lignes"][-1][1]
    return chiffrer(algo, texte, k, cle, eff)


def draw_champs_nx(surf, f_sm, cles, focus, libre, now, algo, sel):
    """Les deux champs n et d/e des onglets RSA."""
    for nom, r in CHAMPS_NX.items():
        actif = focus == nom
        lab = "N" if nom == "n" else ("D" if algo == 6 else "E")
        surf.blit(f_sm.render(lab, True, MG if actif else GREY), (r.x - 24, r.y + 7))
        pygame.draw.rect(surf, (0, 0, 0), r, border_radius=6)
        pygame.draw.rect(surf, MG if actif else LINE, r, 1, border_radius=6)
        val = cles[nom]
        if sel == nom and val:
            pygame.draw.rect(surf, SEL_BG, (r.x + 8, r.y + 4, f_sm.size(val)[0] + 4, 20))
        curs = "_" if actif and libre and int(now * 2) % 2 == 0 else ""
        surf.blit(f_sm.render(val + curs, True, TXT), (r.x + 10, r.y + 7))


def cle_algo(algo, cles):
    """Clé envoyée à build_plan : pour le Cadenas RSA, c'est le texte « p q e » ;
    pour les Empreintes SHA-256, c'est le sous-mode (texte / fichier / comparer / bonus)."""
    if algo == 8:
        return " ".join(cles[c] for c in "pqe")
    if algo == 9:
        return cles.get("hash_mode", "texte")
    if algo == 10:
        return cles.get("interro_mode", "enquete")
    return cles.get(algo, "")


_presse = ""    # copie interne : sert de secours si le presse-papiers système est indisponible


def copier(txt):
    """Met le texte dans le presse-papiers système (et dans la copie interne)."""
    global _presse
    _presse = txt
    try:
        pygame.scrap.put_text(txt)
    except Exception:
        try:
            pygame.scrap.put(pygame.SCRAP_TEXT, txt.encode("utf-8"))
        except Exception:
            pass


def coller():
    """Lit le presse-papiers système ; retombe sur la copie interne si besoin."""
    try:
        t = pygame.scrap.get_text()
    except Exception:
        try:
            raw = pygame.scrap.get(pygame.SCRAP_TEXT)
            t = raw.decode("utf-8", "ignore") if raw else ""
        except Exception:
            t = _presse
    t = t or _presse            # presse-papiers système vide ou illisible : copie interne
    t = t.replace("\x00", "").replace("\r", " ").replace("\n", " ").replace("\t", " ")
    return "".join(c for c in t if c.isprintable())


def draw_mode_btn(surf, font, mode, mouse, enabled, rect=None):
    rect = rect or MODE_BTN
    label = "CHIFFRER" if mode == 1 else "DÉCHIFFRER"
    col = MG if enabled else DIM
    if enabled and rect.collidepoint(mouse):
        pygame.draw.rect(surf, (50, 10, 45), rect, border_radius=6)
    pygame.draw.rect(surf, col, rect, 1, border_radius=6)
    blit_center(surf, font, f"⇄  {label}" if enabled else "DÉCHIFFRER (auto)", col, rect.center)


def draw_brute_btn(surf, font, actif, mouse, enabled):
    """Bouton FORCE BRUTE : allumé = tableau des 25 clés, éteint = disque."""
    col = GR if actif else CY
    if not enabled:
        col = DIM
    if actif:
        pygame.draw.rect(surf, TINT_DONE, BRUTE_BTN, border_radius=6)
    elif enabled and BRUTE_BTN.collidepoint(mouse):
        pygame.draw.rect(surf, (0, 50, 60), BRUTE_BTN, border_radius=6)
    pygame.draw.rect(surf, col, BRUTE_BTN, 2 if actif else 1, border_radius=6)
    blit_center(surf, font, "FORCE BRUTE : " + ("OUI" if actif else "NON"), col, BRUTE_BTN.center)


def main():
    pygame.init()
    try:                                   # fenêtre agrandissable : le contenu suit (F11 = plein écran)
        screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
    except pygame.error:
        screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("CryptoBox")
    try:
        pygame.scrap.init()
    except Exception:
        pass
    clock = pygame.time.Clock()
    f_big = pygame.font.SysFont("consolas,couriernew,monospace", 34, bold=True)
    f_mid = pygame.font.SysFont("consolas,couriernew,monospace", 22)
    f_sm = pygame.font.SysFont("consolas,couriernew,monospace", 15)
    f_xs = pygame.font.SysFont("consolas,couriernew,monospace", 12)

    texte, k, mode, algo = "Bonjour CryptoBox", 3, 1, 0   # mode : 1 = chiffrer, -1 = déchiffrer
    lv = 0                           # casseur Vigenère : longueur de clé (0 = inconnue, essaie 2 à 10)
    cles = {1: "QWERTYUIOPASDFGHJKLZXCVBNM", 2: "PORTE", 4: "CLE",     # clé saisie pour chaque algo à clé
            "sub": CH_SUB, "col": CH_COL,                    # clés du challenge (couches 2 et 1)
            "p": "53", "q": "61", "e": "17",                 # Cadenas RSA : p, q premiers et e (n = p x q)
            "n": "", "x": "",                                # Flag / Casseur RSA : n et d (ou e)
            "hash_mode": "texte",                            # Empreintes SHA-256 : sous-mode actif
            "interro_mode": "enquete",                       # L'interro : sous-mode actif
            "i_trace": "", "i_dossier": "",                  # L'interro : image de la trace, dossier d'empreintes
            "i_memo": {}}                                    # L'interro : zone du bas mémorisée par sous-mode                            # Empreintes SHA-256 : sous-mode actif
    focus, flash = "texte", -9.0                           # champ qui reçoit le clavier · erreur clé
    sel = None                       # champ entièrement sélectionné (Ctrl+A) : "texte", "cle", "sub", "col", "n", "x" ou None
    brute = False                    # César déchiffrement : True = tableau des 25 clés
    menu = False                     # menu des algos ouvert ?
    menu_p = 0.0                     # avancement de la glissade du menu (0 = fermé, 1 = ouvert)
    state, t0 = "idle", 0.0          # idle · absorb · process · done
    result, shown = "", ""
    flies, ay = [], 0.0
    attend = False                   # L'interro : ENTRÉE pressée, on attend la fin du calcul des scores
    msg_md = ""                      # résultat du dernier « ENREGISTRER README »
    info_msg, info_t = "", -9.0      # petit message temporaire (dépôt de fichier, sélecteur…)

    def mode_interro(nouveau):
        """Change de sous-mode de L'interro ; chaque mode garde sa propre zone de saisie."""
        nonlocal texte, state, shown, attend, focus
        ancien = cles["interro_mode"]
        if nouveau == ancien:
            return
        cles["i_memo"][ancien] = texte
        cles["interro_mode"] = nouveau
        texte = cles["i_memo"].get(nouveau, INTERRO_DEFAUT[nouveau])
        attend = False
        state, shown = "idle", ""
        focus = "texte" if nouveau == "dechiffrer" else ("trace" if not cles["i_trace"] else
                                                       "dossier" if not cles["i_dossier"] else "texte")
    texte_clair = ""                 # casseurs : texte complet à copier (clair, ou blocs chiffrés en RSA)
    scroll, sk = 0, None             # défilement de la zone de lecture · ce qui l'a remis à 0
    copie = {"cle": -9.0, "txt": -9.0, "md": -9.0}   # instant du dernier clic sur COPIER (message « COPIÉ ! »)

    while True:
        now = time.time()
        dt = clock.tick(60) / 1000
        mouse = pygame.mouse.get_pos()
        libre = state in ("idle", "done")

        drops = []                                     # fichiers / dossiers lâchés dans la fenêtre pendant cette image
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); return

            if e.type == pygame.DROPFILE:
                if algo == 10 and cles["interro_mode"] != "dechiffrer":
                    drops.append(e.file)
                continue

            if e.type == pygame.MOUSEWHEEL and algo in BIG and not menu:
                scroll -= e.y * 3

            # ----- clics : menu, boutons, choix du champ -----
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and libre:
                sel = None                                # un clic annule la sélection
                cible = None
                if MENU_BTN.collidepoint(e.pos):          # la barre ouvre / ferme le menu
                    menu = not menu
                    continue
                if menu:                                  # clic dans le menu ouvert
                    for i, r in menu_layout()[1]:
                        if r.collidepoint(e.pos):
                            cible = i
                    menu = False
                    if cible is None:
                        continue                          # clic à côté : on referme seulement
                if cible is not None and cible != algo:
                    ancien = algo
                    algo, state, shown, result = cible, "idle", "", ""
                    if algo in PRESETS:
                        mode = -1
                        if algo in RSA_ALGOS:                       # on sépare n, d/e et les blocs
                            cles["n"], cles["x"], texte = separer_rsa(PRESETS[algo])
                        else:
                            texte = PRESETS[algo]                   # message du challenge / texte à casser
                    else:
                        if ancien in PRESETS:
                            mode = 1
                        if texte in PRESETS.values() or ancien in RSA_ALGOS or ancien == 10:
                            texte = DEMO_TXT
                        texte = texte[:4000 if algo in LONG else 22]
                    if not (algo in AVEC_CLE and focus == "cle"):
                        focus = "texte"
                    if algo == 10:
                        texte = cles["i_memo"].get(cles["interro_mode"], INTERRO_DEFAUT[cles["interro_mode"]])
                        attend = False
                        if cles["interro_mode"] != "dechiffrer":
                            focus = "trace" if not cles["i_trace"] else "dossier" if not cles["i_dossier"] else "texte"
                    if algo == 8:
                        mode = 1
                        texte = "9"
                        cles["p"], cles["q"], cles["e"] = "5", "11", "3"
                        state, shown, result = "idle", "", ""
                if algo in BIG:
                    if state == "done" and algo not in RSA_ALGOS and COPY_KEY_BTN.collidepoint(e.pos):
                        copier(result)
                        copie["cle"] = now
                    elif state == "done" and COPY_TXT_BTN.collidepoint(e.pos):
                        copier(texte_clair)
                        copie["txt"] = now
                    elif state != "done" and PASTE_BTN.collidepoint(e.pos):
                        col = coller()[:4000]
                        if col:
                            texte, state, shown = col, "idle", ""
                if algo == 10:
                    for m_, r_ in INTERRO_ONGLETS.items():
                        if r_.collidepoint(e.pos):
                            mode_interro(m_)
                    if cles["interro_mode"] != "dechiffrer":
                        if BTN_TRACE.collidepoint(e.pos):
                            ouvrir_dialogue("trace")
                        elif BTN_DOSS.collidepoint(e.pos):
                            ouvrir_dialogue("dossier")
                if algo == 10 and state == "done":
                    if COPYMD_BTN.collidepoint(e.pos):
                        copier(texte_clair)
                        copie["txt"] = now
                    elif README_BTN.collidepoint(e.pos) and plan.get("exportable"):
                        fichiers, err_md = exporter_readme(plan)
                        msg_md = "ÉCHEC : " + err_md[:40] if err_md else "ENREGISTRÉ : " + ", ".join(fichiers)
                        copie["md"] = now
                rect_mode = RSA_MODE_BTN if algo in RSA_ALGOS else MODE_BTN
                if rect_mode.collidepoint(e.pos) and algo not in AUTO and algo not in SANS_MODE:
                    if algo in RSA_ALGOS:                 # RSA : le résultat devient la nouvelle entrée
                        if state == "done" and texte_clair:
                            texte = texte_clair[:4000]    # clair -> à chiffrer · blocs -> à déchiffrer
                        elif mode == -1:
                            texte = "BONJOUR"             # on passe en chiffrement : un message d'exemple
                        else:
                            texte = separer_rsa(PRESETS[algo])[2]   # retour au déchiffrement : blocs d'exemple
                    elif algo == 8 and state == "done" and result:
                        # Le résultat chiffré devient l'entrée du déchiffrement (14 -> 9).
                        texte = result
                    elif state == "done" and result:
                        texte = result[:22]               # le résultat devient la nouvelle entrée
                    mode = -mode
                    state, shown = "idle", ""
                if algo == 0 and mode == -1 and BRUTE_BTN.collidepoint(e.pos):
                    brute = not brute             # disque <-> tableau des 25 clés
                    state, shown = "idle", ""
                if algo in AVEC_CLE and KEY_BOX.collidepoint(e.pos):
                    focus = "cle"
                elif algo == 3 and SUB_BOX.collidepoint(e.pos):
                    focus = "sub"
                elif algo == 3 and COL_BOX.collidepoint(e.pos):
                    focus = "col"
                elif algo == 10 and cles["interro_mode"] != "dechiffrer" and \
                        any(r.collidepoint(e.pos) for r in BOITES_PATH.values()):
                    focus = next(nom for nom, r in BOITES_PATH.items() if r.collidepoint(e.pos))
                elif algo == 8 and any(r.collidepoint(e.pos) for r in CHAMPS_RSA.values()):
                    focus = next(nom for nom, r in CHAMPS_RSA.items() if r.collidepoint(e.pos))
                elif algo in RSA_ALGOS and any(r.collidepoint(e.pos) for r in CHAMPS_NX.values()):
                    focus = next(nom for nom, r in CHAMPS_NX.items() if r.collidepoint(e.pos))
                elif algo in BIG and pygame.Rect(60, 122, 820, 282).collidepoint(e.pos):
                    focus = "texte"                   # clic dans la grande zone : le clavier y revient
                elif INPUT_BOX.collidepoint(e.pos):
                    focus = "texte"

            # ----- clavier -----
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                if e.key == pygame.K_F1 and libre:        # F1 : ouvre / ferme le menu
                    menu = not menu
                    continue
                if e.key == pygame.K_F2 and libre and algo == 10 and not menu:   # F2 : sous-mode suivant
                    mode_interro(INTERRO_MODES[(INTERRO_MODES.index(cles["interro_mode"]) + 1) % 3])
                    continue
                if e.key == pygame.K_ESCAPE:
                    menu = False
                    continue
                if menu:
                    continue                              # menu ouvert : le clavier ne tape rien
                if e.key in (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_LCTRL, pygame.K_RCTRL,
                             pygame.K_LALT, pygame.K_RALT, pygame.K_LMETA, pygame.K_RMETA,
                             pygame.K_CAPSLOCK):
                    continue                              # une touche de modification seule ne change rien
                eff = -1 if algo in AUTO else mode
                cle = cle_algo(algo, cles)
                kc = (algo if (algo in AVEC_CLE and focus == "cle")
                      else focus if (algo == 3 and focus in ("sub", "col"))
                      else focus if (algo == 8 and focus in CHAMPS_RSA)
                      else focus if (algo in RSA_ALGOS and focus in CHAMPS_NX)
                      else focus if (algo == 10 and focus in CHAMPS_PATH) else None)
                cle_act = (cles["i_" + kc] if kc in CHAMPS_PATH else cles[kc]) if kc is not None else ""   # champ actif
                ctrl = e.mod & (pygame.KMOD_CTRL | pygame.KMOD_META)
                dans_cle = kc is not None
                cible = focus if dans_cle else "texte"           # champ qui reçoit le clavier
                tout = sel == cible                              # ce champ est-il entièrement sélectionné ?
                if ctrl and e.key == pygame.K_a:                 # Ctrl+A : tout sélectionner
                    if libre:
                        sel = cible
                elif ctrl and e.key == pygame.K_c:        # Ctrl+C : résultat affiché, sinon champ actif
                    if state == "done" and result:
                        copier(texte_clair if (algo in BIG or algo == 10) else result)
                        copie["txt"] = now
                    else:
                        champ = cle_act if dans_cle else texte
                        if champ:
                            copier(champ)
                elif ctrl and e.key in (pygame.K_v, pygame.K_x) and libre:
                    if e.key == pygame.K_x:               # Ctrl+X : copie puis vide le champ
                        champ = cle_act if dans_cle else texte
                        if champ:
                            copier(champ)
                            if dans_cle:
                                cles["i_" + kc if kc in CHAMPS_PATH else kc] = ""
                            else:
                                texte = ""
                            state, shown = ("idle", "") if state == "done" else (state, shown)
                        sel = None
                    else:                                 # Ctrl+V : remplace le contenu du champ actif
                        col = coller()
                        if dans_cle:
                            if kc in CHAMPS_NX:
                                nb = re.findall(r"\d+", col)
                                if kc == "n" and len(nb) >= 3 and eff == -1:
                                    # une ligne complète « n x c1 c2 ... » collée dans N : on la répartit
                                    cles["n"], cles["x"], texte = nb[0][:13], nb[1][:13], " ".join(nb[2:])[:4000]
                                    col = "ok"
                                else:                     # sinon on garde le premier nombre collé
                                    col = (nb or [""])[0][:13]
                                    if col:
                                        cles[kc] = col
                            elif kc in CHAMPS_PATH:
                                col = col.strip().strip('"').strip("'")[:300]
                                if col:
                                    cles["i_" + kc] = col
                            elif kc in CHAMPS_RSA:
                                col = "".join(c for c in col if c in "0123456789")[:6]
                                if col:
                                    cles[kc] = col
                            else:
                                col = lettres(col)[:26]
                                if col:
                                    cles[kc] = col
                        else:
                            col = col[:4000 if algo in BIG or algo in LONG else 22]
                            if col:
                                texte = col
                        if col and state == "done":
                            state, shown = "idle", ""
                        sel = None
                elif ctrl:
                    pass                                  # autres raccourcis Ctrl : on ne tape rien
                elif not libre:
                    if e.key == pygame.K_RETURN:          # passer l'animation
                        state, shown = "done", result
                elif e.key == pygame.K_TAB:               # change de champ : texte -> clé(s)
                    sel = None
                    if algo in AVEC_CLE:
                        focus = "cle" if focus == "texte" else "texte"
                    elif algo == 3:
                        ordre_f = ["texte", "sub", "col"]
                        focus = ordre_f[(ordre_f.index(focus) + 1) % 3] if focus in ordre_f else "texte"
                    elif algo == 8:
                        ordre_f = ["texte", "p", "q", "e"]
                        focus = ordre_f[(ordre_f.index(focus) + 1) % 4] if focus in ordre_f else "texte"
                    elif algo in RSA_ALGOS:               # texte -> N -> D/E -> texte
                        ordre_f = ["texte", "n", "x"]
                        focus = ordre_f[(ordre_f.index(focus) + 1) % 3] if focus in ordre_f else "texte"
                    elif algo == 10:                      # L'interro : TAB passe d'un champ à l'autre
                        if cles["interro_mode"] != "dechiffrer":
                            ordre_f = ["trace", "dossier"] + (["texte"] if cles["interro_mode"] == "enquete" else [])
                            focus = ordre_f[(ordre_f.index(focus) + 1) % len(ordre_f)] if focus in ordre_f else "trace"
                    elif algo == 9:                       # Empreintes SHA-256 : TAB change de sous-mode
                        i = SOUS_MODES.index(cles["hash_mode"])
                        cles["hash_mode"] = SOUS_MODES[(i + 1) % len(SOUS_MODES)]
                        if cles["hash_mode"] == "bonus" and not texte.strip():
                            texte = "ENTRÉE"
                        if state == "done":
                            state, shown = "idle", ""
                elif e.key == pygame.K_RETURN:
                    sel = None
                    if not texte.strip() and not (algo == 9 and cles["hash_mode"] == "bonus") and algo != 10:
                        pass
                    elif algo == 3 and not lettres(cles["sub"]):
                        flash, focus = now, "sub"         # clé de substitution manquante
                    elif algo == 3 and len(lettres(cles["col"])) < 2:
                        flash, focus = now, "col"         # mot-clé trop court
                    elif not cle_valide(algo, cle):
                        flash = now                       # clé manquante : le champ clignote en rouge
                        focus = "cle"
                    else:
                        if algo == 10:
                            lancer_interro(cle, texte_plan(algo, cles, texte))   # démarre le calcul des scores (thread)
                        p0 = build_plan(algo, texte_plan(algo, cles, texte), lv if algo == 5 else k, eff, cle,
                                        (cles["sub"], cles["col"]))
                        if p0["kind"] == "interro" and p0["err"]:
                            flash = now                   # chemin invalide : le message rouge explique pourquoi
                            if p0.get("guide") is not None:
                                focus = "trace" if not p0["guide"][0] else "dossier"
                        elif p0["kind"] == "interro" and not p0["pret"]:
                            attend = True                 # scores en cours : l'animation démarre à la fin
                        elif p0["kind"] == "cadenas" and p0["err"]:
                            flash = now                   # p, q ou e invalides : le message rouge explique pourquoi
                        elif p0["kind"] == "rsacrack" and p0["an"]["err"]:
                            pass                          # texte RSA invalide : le message rouge est sur la ligne d'info
                        elif p0["kind"] == "hash" and p0["err"]:
                            flash = now                   # texte/chemin invalide : le message rouge explique pourquoi
                        else:
                            result = resultat_plan(p0, algo, texte, k, cle, eff)
                            texte_clair = (p0["an"]["clair"] if p0["kind"] == "vigcrack"
                                           else p0["an"]["sortie"] if p0["kind"] == "rsacrack"
                                           else p0["readme"] if p0["kind"] == "interro" else "")
                            state, t0 = "absorb", now
                            flies = [{"c": c, "x": 60 + i * 16, "d": i * 0.05} for i, c in enumerate(texte[:22])]
                else:
                    changed = True
                    if dans_cle:
                        if kc in CHAMPS_PATH:                            # chemins : texte libre, jusqu'à 300 caractères
                            if e.key in (pygame.K_BACKSPACE, pygame.K_DELETE):
                                cles["i_" + kc] = "" if tout else cle_act[:-1]
                            elif e.unicode and e.unicode.isprintable() and (tout or len(cle_act) < 300):
                                cles["i_" + kc] = ("" if tout else cle_act) + e.unicode
                            else:
                                changed = False
                        elif e.key in (pygame.K_BACKSPACE, pygame.K_DELETE):
                            cles[kc] = "" if tout else cle_act[:-1]      # sélection : tout effacer
                        else:
                            if kc in CHAMPS_RSA or kc in CHAMPS_NX:      # chiffres uniquement
                                ajout = "".join(c for c in e.unicode if c in "0123456789")
                                lim = 13 if kc in CHAMPS_NX else 6       # n peut aller jusqu'à 10^12
                            else:
                                ajout, lim = (lettres(e.unicode) if e.unicode else ""), 26
                            base = "" if tout else cle_act               # taper remplace la sélection
                            if ajout and len(base) < lim:
                                cles[kc] = (base + ajout)[:lim]
                            else:
                                changed = False
                    elif e.key in (pygame.K_BACKSPACE, pygame.K_DELETE):
                        texte = "" if tout else texte[:-1]               # sélection : tout effacer
                    elif e.key in (pygame.K_UP, pygame.K_DOWN):
                        if eff == 1 and algo == 0:         # le décalage César se règle avec ↑/↓
                            k = min(25, k + 1) if e.key == pygame.K_UP else max(1, k - 1)
                        elif algo == 5:                    # longueur de clé : auto, 2, 3, ... 20
                            lv = (2 if lv == 0 else min(20, lv + 1)) if e.key == pygame.K_UP else (0 if lv <= 2 else lv - 1)
                        else:
                            changed = False
                    elif algo in BIG and e.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_HOME, pygame.K_END):
                        scroll = {pygame.K_PAGEUP: scroll - 10, pygame.K_PAGEDOWN: scroll + 10,
                                  pygame.K_HOME: 0, pygame.K_END: 10 ** 6}[e.key]
                        changed = False
                    elif e.unicode and e.unicode.isprintable() and len("" if tout else texte) < (4000 if algo in BIG or algo in LONG else 22):
                        texte = ("" if tout else texte) + e.unicode      # taper remplace la sélection
                    else:
                        changed = False
                    if changed:
                        sel = None
                        if state == "done":
                            state, shown = "idle", ""

        if algo == 10 and libre:                      # glisser-déposer + sélecteur de fichiers
            if drops:
                info_msg, info_t = appliquer_depots(cles, drops), now
                state, shown, attend = "idle", "", False
                sel = None
            rd = lire_dialogue()
            if rd:
                cible_d, chemin_d, err_d = rd
                if chemin_d:
                    cles["i_" + cible_d] = chemin_d
                    state, shown, attend = "idle", "", False
                elif err_d:
                    info_msg, info_t = "sélecteur indisponible (tkinter) : glisse un fichier ou colle le chemin", now

        menu_p = min(1.0, menu_p + dt / 0.25) if menu else max(0.0, menu_p - dt / 0.18)

        eff_mode = -1 if algo in AUTO else mode
        cle = cle_algo(algo, cles)
        plan = build_plan(algo, texte_plan(algo, cles, texte), lv if algo == 5 else k, eff_mode, cle,
                          (cles["sub"], cles["col"]))
        montre_brute = algo == 0 and eff_mode == -1       # le bouton FORCE BRUTE est visible

        # ----- L'interro : l'animation démarre dès que les scores sont prêts -----
        if attend:
            if algo != 10 or plan["kind"] != "interro" or plan["err"] or not (plan["pret"] or plan["en_cours"]):
                attend = False
            elif plan["pret"]:
                attend = False
                result = resultat_plan(plan, algo, texte, k, cle, eff_mode)
                texte_clair = plan["readme"]
                state, t0 = "absorb", now
                flies = [{"c": c, "x": 60 + i * 16, "d": i * 0.05} for i, c in enumerate(texte[:22])]

        # ----- machine à états -----
        if state == "absorb" and now - t0 > 0.9 + min(len(texte), 22) * 0.05:
            state, t0 = "process", now
        if state == "process" and now - t0 >= plan["total"]:
            state, shown = "done", result
        if state == "done" and plan["kind"] == "crack":
            k = plan["cands"][plan["best"]]["key"]          # on retient la clé trouvée

        tt = (now - t0) if state == "process" else (1e9 if state == "done" else -1.0)
        if sk != (algo, texte, lv, state):
            scroll, sk = 0, (algo, texte, lv, state)
        act = None
        if state == "process":
            for st in plan["steps"]:
                if st["s"] <= tt < st["s"] + st["d"]:
                    act = dict(st, p=(tt - st["s"]) / st["d"])
                    break
        cs = crack_state(plan, tt) if plan["kind"] == "crack" else None
        vs = vigcrack_state(plan, tt) if plan["kind"] == "vigcrack" else None
        rs = rsacrack_state(plan, tt) if plan["kind"] == "rsacrack" else None

        busy = state in ("absorb", "process")
        color = MG if busy else (GR if state == "done" else CY)
        ay += (4.0 if state == "process" else 0.7) * dt

        # ----- dessin -----
        screen.fill(BG)
        for x in range(0, W, 40):
            pygame.draw.line(screen, (12, 20, 38), (x, 0), (x, H))
        for y in range(0, H, 40):
            pygame.draw.line(screen, (12, 20, 38), (0, y), (W, y))

        title = f_big.render("C R Y P T O B O X", True, CY)
        screen.blit(title, (W // 2 - title.get_width() // 2, 18))
        draw_menu_btn(screen, f_sm, f_xs, algo, menu, mouse, libre)

        if algo in BIG and state in ("idle", "done"):
            pass                                        # le texte prend toute la fenêtre
        elif algo == 8:
            pass                                        # Cadenas RSA : pas de cube, toute la place pour la scène
        elif algo == 10 and cles["interro_mode"] != "dechiffrer":
            pass                                        # L'interro : l'aperçu des images remplace le cube
        elif algo == 3:                                 # Challenge : le cube prend la place de l'ancien tableau
            draw_cube(screen, -0.5, ay, 700, 262, 60 + (6 * math.sin(now * 8) if busy else 0), color)
        else:
            draw_cube(screen, -0.5, ay, 270, 270, 85 + (8 * math.sin(now * 8) if busy else 0), color)

        if plan["kind"] == "crack":
            # ===== DÉCHIFFREMENT : le programme teste les décalages un par un =====
            idx, rb, locked, frac = cs
            cands, best = plan["cands"], plan["best"]
            cur = cands[idx] if idx >= 0 else None
            name = KEY_NAME[algo]
            if cur is None:
                blit_center(screen, f_sm, f"CLÉ ({name}) : ???", GREY, (700, 109))
            elif locked:
                blit_center(screen, f_sm, f"CLÉ TROUVÉE · {name} {cur['key']}", GR, (700, 109))
            else:
                blit_center(screen, f_sm, f"TEST · {name} {cur['key']}", MG, (700, 109))

            if algo == 0 and not brute:                     # le disque tourne de clé en clé
                def ang(c):
                    return -c["key"] * 360 / 26
                if idx < 0:
                    angle = 0.0
                elif locked:
                    p = min(1.0, (tt - plan["scan_end"]) / 0.6)
                    angle = ang(cands[-1]) + (ang(cands[best]) - ang(cands[-1])) * ease(p)
                else:
                    prev = ang(cands[idx - 1]) if idx > 0 else 0.0
                    angle = prev + (ang(cur) - prev) * ease(min(1.0, frac / 0.7))
                if cur is None:
                    center = [("?", f_mid, GREY)]
                elif locked:
                    center = [(str(cur["key"]), f_mid, GR), ("clé trouvée", f_sm, GREY)]
                else:
                    center = [(str(cur["key"]), f_mid, MG), ("essai", f_sm, GREY)]
                draw_disk(screen, f_sm, f_mid, 700, 270, angle, MG, None, center)
            elif algo == 0:                                 # César + FORCE BRUTE : tableau des 25 essais
                n_show = len(cands) if locked else idx + 1
                draw_table(screen, f_xs, cands, n_show, idx, best, locked)
            if algo == 3:                                   # les 3 couches pour la clé testée
                draw_layers(screen, f_xs, f_mid, plan["t"], cur["key"] if cur else None, locked,
                            cles["sub"], cles["col"])
            if cur is not None:
                draw_meter(screen, f_xs, cur["score"], cands[rb]["score"], locked)

        elif plan["kind"] == "wheel":
            s = plan["shift"]
            tgt = s * 360 / 26
            if state == "process":
                p = min(1.0, tt / SPIN)
                angle = tgt * (1 - (1 - p) ** 3)
            else:
                angle = 0.0 if state == "absorb" else tgt
            hi, center = None, [(f"{s:+d}", f_mid, color)]
            if act and act["i"] is not None:
                i, j = act["i"], act["j"]
                hi = dict(i=i, j=j, p=act["p"])
                center = [(f"{A[i]} → {A[j]}", f_mid, TXT), (f"{i}{s:+d}={j}", f_sm, GREY)]
                if not 0 <= i + s <= 25:
                    center.append(("mod 26", f_sm, GREY))
            draw_disk(screen, f_sm, f_mid, 700, 270, angle, MG, hi, center)
            legend(screen, f_sm, 560, 112, MG, "ENTRÉE")
            legend(screen, f_sm, 770, 112, GR, "SORTIE")
        elif plan["kind"] == "vigcrack":
            an_, ph = plan["an"], vs["phase"]
            if ph == "attente":
                if state == "idle":                     # le texte chiffré en entier, à lire avant de casser
                    nl_ = sum(c in A for c in plan["t"])
                    scroll = draw_texte_panel(screen, f_sm, f_xs, f"TEXTE CHIFFRÉ · {nl_} LETTRES", plan["t"], scroll, MG,
                                              sel == "texte")
            elif ph in ("essais", "verrou"):
                draw_vig_essais(screen, f_xs, f_sm, an_, vs["idx"], ph == "verrou")
                draw_meter(screen, f_xs, an_["essais"][vs["idx"]]["score"], an_["essais"][vs["rb"]]["score"],
                           ph == "verrou")
            elif ph == "colonnes":
                draw_vig_colonnes(screen, f_xs, f_sm, an_, vs["idx"], vs["frac"], vs["n_cle"])
            elif state == "done":                       # le texte déchiffré en entier
                scroll = draw_texte_panel(screen, f_sm, f_xs, f"TEXTE DÉCHIFFRÉ · CLÉ {an_['cle']} · L = {an_['L']}",
                                          an_["clair"], scroll, GR)
            else:
                draw_vig_fin(screen, f_sm, an_, vs["rev"])
        elif plan["kind"] == "rsacrack":
            an_, ph = plan["an"], rs["phase"]
            if ph == "attente":
                if state == "idle":                     # blocs (déchiffrer) ou message (chiffrer), à lire ou retaper
                    if eff_mode == 1:
                        titre = "MESSAGE À CHIFFRER · lettres A-Z"
                        if not an_["err"]:
                            titre += f" · {len(an_['clair'])} LETTRES"
                    elif an_["err"]:
                        titre = "BLOCS CHIFFRÉS : c1 c2 c3 ..."
                    elif algo == 6:
                        titre = f"CLÉ PRIVÉE n = {an_['n']} · d = {an_['d']} · {len(an_['cs'])} BLOCS CHIFFRÉS"
                    else:
                        titre = f"CLÉ PUBLIQUE n = {an_['n']} · e = {an_['e']} · {len(an_['cs'])} BLOCS CHIFFRÉS"
                    scroll = draw_texte_panel(screen, f_sm, f_xs, titre, texte, scroll, MG, sel == "texte")
            elif state == "done":                       # le résultat en entier
                if an_.get("enc"):
                    titre = f"MESSAGE CHIFFRÉ · n = {an_['p']} x {an_['q']} · e = {an_['e']}"
                else:
                    titre = f"TEXTE DÉCHIFFRÉ · n = {an_['p']} x {an_['q']} · d = {an_['d']}"
                scroll = draw_texte_panel(screen, f_sm, f_xs, titre, an_["sortie"], scroll, GR)
            else:
                draw_rsa(screen, f_xs, f_sm, f_mid, an_, rs, algo)
        elif plan["kind"] == "cadenas":
            draw_cadenas(screen, f_xs, f_sm, f_mid, plan, tt, act)
        elif plan["kind"] == "hash":
            draw_hash(screen, f_xs, f_sm, f_mid, plan, tt)
        elif plan["kind"] == "interro":
            draw_interro(screen, f_xs, f_sm, f_mid, plan, tt, mouse)
            if cles["interro_mode"] != "dechiffrer":
                draw_apercu(screen, f_xs, plan, tt, cles["i_trace"])
        elif plan["kind"] == "vig":
            draw_vigenere(screen, f_sm, f_mid, 700, 270, plan, tt, act)
        elif plan["kind"] == "wires":
            n_w = int(26 * min(1.0, tt / SPIN)) if state == "process" else (0 if state == "absorb" else 26)
            draw_wires(screen, f_sm, 700, plan["m"], n_w, act)
        else:
            draw_grid(screen, f_sm, f_xs, 700, 270, plan, tt, act)

        for fl in flies:                              # lettres aspirées par la boîte
            p = (now - t0 - fl["d"]) / 0.9
            if state == "absorb" and 0 <= p < 1:
                p2 = p * p
                x = fl["x"] + (270 - fl["x"]) * p2
                y = 560 + (270 - 560) * p2
                s_ = f_mid.render(fl["c"], True, CY)
                s_.set_alpha(int(255 * (1 - p2)))
                screen.blit(s_, (x, y))

        # ----- ligne d'info / champ de clé -----
        if algo in RSA_ALGOS:
            an_i = plan["an"]
            if state == "done":
                if an_i.get("enc"):
                    info_txt = f"n = {an_i['p']} x {an_i['q']} · e = {an_i['e']} · d = {an_i['d']}"
                elif algo == 6:
                    info_txt = f"FLAG : {flag_rsa(an_i)}"
                else:
                    info_txt = f"p = {an_i['p']} · q = {an_i['q']} · d = {an_i['d']}"
                screen.blit(f_sm.render(info_txt, True, GR), (60, 410))
            elif an_i["err"]:
                screen.blit(f_xs.render(an_i["err"], True, ERR), (60, 412))
            else:
                cle_txt = f"d = {an_i['d']}" if algo == 6 else f"e = {an_i['e']}"
                verbe = "chiffrer" if eff_mode == 1 else "casser"
                info_txt = f"{cle_txt} · {len(an_i['cs'])} blocs · TAB = champs · ENTRÉE = {verbe}"
                screen.blit(f_xs.render(info_txt, True, GREY), (60, 412))
            draw_champs_nx(screen, f_sm, cles, focus, libre, now, algo, sel)
        elif algo == 5:
            if state == "done":
                info_txt = f"FLAG : BSD{{{plan['an']['cle']}}}"
                screen.blit(f_sm.render(info_txt, True, GR), (60, 440))
            else:
                nl = sum(c in A for c in plan["t"])
                info_txt = f"{nl} lettres · L = {lv or 'auto'} · ↑/↓ = longueur"
                screen.blit(f_sm.render(info_txt, True, GREY), (60, 440))
        elif algo in AVEC_CLE:
            ok, msg = etat_cle(algo, cle)
            erreur = now - flash < 0.6
            screen.blit(f_sm.render("CLÉ [TAB]", True, MG if focus == "cle" else GREY), (60, 437))
            pygame.draw.rect(screen, (0, 0, 0), KEY_BOX, border_radius=6)
            bord = ERR if erreur else (MG if focus == "cle" else DIM)
            pygame.draw.rect(screen, bord, KEY_BOX, 1, border_radius=6)
            curs = "_" if focus == "cle" and libre and int(now * 2) % 2 == 0 else ""
            if sel == "cle" and focus == "cle" and cle:
                pygame.draw.rect(screen, SEL_BG, (KEY_BOX.x + 8, KEY_BOX.y + 4, f_sm.size(cle)[0] + 4, 20))
            screen.blit(f_sm.render(cle + curs, True, TXT), (KEY_BOX.x + 10, KEY_BOX.y + 6))
            screen.blit(f_xs.render(msg, True, ERR if (erreur or not ok) else GREY), (60, 412))
        elif algo == 8:
            if plan["err"]:
                msg_c, couleur_c = plan["err"], ERR
            elif state == "done":
                # Le résultat reste dans la grande zone verte ; cette ligne
                # affiche uniquement les clés pour éviter le chevauchement.
                msg_c = (
                    f"CLÉ PUBLIQUE e = {plan['cles']['e']}   ·   "
                    f"CLÉ PRIVÉE d = {plan['cles']['d']}"
                )
                couleur_c = GR
            else:
                msg_c = "p, q premiers · e premier avec phi · TAB = champs"
                couleur_c = GREY
            screen.blit(f_xs.render(msg_c, True, couleur_c), (60, 412))
            draw_champs(screen, f_sm, cles, focus, libre, now, now - flash < 0.6, sel, plan)
        elif algo == 10:
            if cles["interro_mode"] == "dechiffrer":
                screen.blit(f_xs.render(f"clé [| message chiffré]  ·  F2 = autre mode  ·  ENTRÉE = déchiffrer",
                                        True, ERR if plan.get("err") else GREY), (60, 440))
            else:
                draw_champs_interro(screen, f_xs, f_sm, cles, focus, libre, now, sel, mouse, now - flash < 0.6)
        elif algo == 9:
            mode_h = cles["hash_mode"]
            info_txt = f"[{mode_h.upper()}]  {SOUS_AIDE[mode_h]}  ·  TAB = changer de mode"
            screen.blit(f_sm.render(info_txt, True, ERR if plan.get("err") else GREY), (60, 440))
        elif eff_mode == 1:
            info_txt = f"{KEY_LABEL[algo]} : {k}  ·  ↑/↓ = clé  ·  ENTRÉE = lancer"
            screen.blit(f_sm.render(info_txt, True, GREY), (60, 440))
        elif state == "done":
            bc = plan["cands"][plan["best"]]
            if algo == 3:
                info_txt = f"Clé César : {bc['key']}  ·  FLAG : BSD{{{bc['text'][:8]}}}"
            else:
                info_txt = f"Clé trouvée : {bc['key']}  ·  {len(plan['cands'])} clés testées"
            screen.blit(f_sm.render(info_txt, True, GR), (60, 440))
        else:
            ok_c = True
            if algo == 3 and focus == "sub":
                ok_c, info_txt = etat_cle(1, cles["sub"])
            elif algo == 3 and focus == "col":
                ok_c, info_txt = etat_cle(2, cles["col"])
            elif algo == 3:
                info_txt = "25 clés x 3 couches  ·  TAB = clés  ·  ENTRÉE"
            else:
                info_txt = "Auto : teste les 25 clés  ·  ENTRÉE"
            screen.blit(f_sm.render(info_txt, True, GREY if ok_c else ERR), (60, 440))
        if algo == 3:                                       # champs des clés des couches 2 et 1
            erreur = now - flash < 0.6
            blink = libre and int(now * 2) % 2 == 0
            draw_key_box(screen, f_sm, f_xs, SUB_BOX, "CLÉ", cles["sub"],
                         focus == "sub", erreur and focus == "sub", blink and focus == "sub",
                         sel == "sub")
            draw_key_box(screen, f_sm, f_xs, COL_BOX, "MOT-CLÉ", cles["col"],
                         focus == "col", erreur and focus == "col", blink and focus == "col",
                         sel == "col")
        if montre_brute:
            draw_brute_btn(screen, f_sm, brute, mouse, libre)
        if algo == 10 and state == "done":                  # copier / enregistrer le README
            if plan.get("exportable"):
                draw_btn(screen, f_sm, README_BTN, "ENREGISTRÉ !" if now - copie["md"] < 1.2 else "ENREGISTRER README",
                         mouse, GR, libre)
            draw_btn(screen, f_sm, COPYMD_BTN, "COPIÉ !" if now - copie["txt"] < 1.2 else "COPIER README",
                     mouse, GR, libre)
            if msg_md and now - copie["md"] < 5:
                screen.blit(f_xs.render(msg_md[:62], True, GR if msg_md.startswith("ENREG") else ERR), (60, 594))
        if algo == 10 and info_msg and now - info_t < 4:
            screen.blit(f_xs.render(info_msg[:90], True, GOLD_I), (60, 594))
        if algo in RSA_ALGOS:                               # bouton CHIFFRER / DÉCHIFFRER à côté des champs
            draw_mode_btn(screen, f_sm, eff_mode, mouse, libre, RSA_MODE_BTN)
        if algo in BIG:
            if state == "done":
                if algo not in RSA_ALGOS:
                    draw_btn(screen, f_sm, COPY_KEY_BTN, "COPIÉ !" if now - copie["cle"] < 1.2 else "COPIER LA CLÉ",
                             mouse, GR, libre)
                draw_btn(screen, f_sm, COPY_TXT_BTN, "COPIÉ !" if now - copie["txt"] < 1.2 else "COPIER LE TEXTE",
                         mouse, GR, libre)
            elif state == "idle":
                draw_btn(screen, f_sm, PASTE_BTN, "COLLER UN TEXTE", mouse, MG, libre)
        elif algo not in SANS_MODE:
            draw_mode_btn(screen, f_sm, eff_mode, mouse, algo not in AUTO and libre)

        # ----- zone de saisie (la lettre en cours est entourée au chiffrement) -----
        if algo not in BIG and not (algo == 10 and cles["interro_mode"] == "scores"):   # (scores : pas de zone du bas)
            pygame.draw.rect(screen, (0, 0, 0), INPUT_BOX, border_radius=8)
            actif_texte = focus == "texte" or algo not in AVEC_CLE + (3, 8, 10)
            if algo == 10 and not texte:
                screen.blit(f_sm.render("message chiffré à déchiffrer (vide = celui de l'énoncé)", True, (70, 100, 125)),
                            (74, 484))
            pygame.draw.rect(screen, CY if actif_texte else DIM, INPUT_BOX, 1, border_radius=8)
            cursor = "_" if int(now * 2) % 2 == 0 and libre and actif_texte else ""
            aff = texte if len(texte) <= 56 else "…" + texte[-55:]          # texte long : on voit la fin
            if sel == "texte" and texte:
                pygame.draw.rect(screen, SEL_BG, (72, 478, f_mid.size(aff)[0] + 4, f_mid.get_height() + 4))
            screen.blit(f_mid.render(aff + cursor, True, TXT), (74, 480))
            if act and act.get("inp") is not None and texte:
                idx_i = min(act["inp"], len(texte) - 1)
                x = 74 + f_mid.size(texte[:idx_i])[0]
                w = f_mid.size(texte[idx_i])[0]
                pygame.draw.rect(screen, MG, (x - 1, 478, w + 2, f_mid.get_height() + 4), 2, border_radius=3)

        # ----- zone de sortie -----
        pygame.draw.rect(screen, color, OUT_BOX, 1, border_radius=8)
        out, out_col = "", GR
        if state == "process":
            if vs is not None:                      # la clé se construit lettre par lettre
                out = plan["an"]["cle"][:vs["n_cle"]]
            elif rs is not None:                    # RSA : diviseur testé, p x q, clé, texte, flag
                out = sortie_rsa(plan["an"], rs, algo) if rs["phase"] != "attente" else ""
            elif cs is not None:                    # on voit défiler chaque texte essayé
                out = cs[0] >= 0 and plan["cands"][cs[0]]["text"] or ""
                out_col = GR if cs[2] else SCAN
            else:
                out = "".join(st["out"] for st in plan["steps"]
                              if st["out"] is not None and tt >= st["s"] + st["d"])
        elif state == "done":
            out = shown
            if plan["kind"] == "rsacrack":
                an_o = plan["an"]
                if an_o.get("enc"):
                    out = coupe(an_o["sortie"])
                else:
                    out = flag_rsa(an_o) if algo == 6 else f"d = {an_o['d']}"
        screen.blit(f_big.render(out, True, out_col), (74, 536))

        # ----- menu des algos (par-dessus tout le reste ; il glisse vers le bas à l'ouverture) -----
        if menu_p > 0:
            draw_menu(screen, f_sm, f_xs, algo, mouse, menu_p)
            draw_menu_btn(screen, f_sm, f_xs, algo, menu, mouse, libre)   # la barre reste au-dessus du voile

        pygame.display.flip()


if __name__ == "__main__":
    main()