"""CryptoBox - interface : fenêtre pygame, dessin et gestion des événements."""
import math, time
import pygame
from cryptobox_fonctions import (A, CH_MSG, CH_SUB, CH_COL, SPIN, lettres, etat_cle, cle_valide,
                                 build_plan, chiffrer, crack_state, couches)

W, H = 940, 620
CY, MG, GR = (0, 229, 255), (255, 43, 214), (57, 255, 136)
BG, DIM, TXT = (7, 11, 22), (20, 34, 60), (216, 246, 255)
GREY, LINE = (127, 163, 184), (40, 70, 110)
SCAN = (150, 170, 190)
ERR = (255, 90, 90)
TINT_IN, TINT_OUT, TINT_DONE = (90, 15, 80), (10, 90, 45), (8, 40, 25)

ALGOS = ["César", "Substitution", "Transposition", "Challenge"]
KEY_LABEL = ["Décalage", "Clé", "Clé", "Décalage"]
KEY_NAME = ["décalage", "clé", "clé", "décalage"]
DEMO_TXT = "Bonjour CryptoBox"


def ease(p):
    return 1 - (1 - p) ** 3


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


def draw_key_box(surf, f_sm, f_xs, rect, label, val, actif, erreur, curseur):
    """Champ de saisie d'une clé du challenge."""
    pygame.draw.rect(surf, (0, 0, 0), rect, border_radius=6)
    pygame.draw.rect(surf, ERR if erreur else (MG if actif else LINE), rect, 1, border_radius=6)
    surf.blit(f_xs.render(label, True, MG if actif else GREY), (rect.x + 10, rect.y + 7))
    surf.blit(f_sm.render(val + ("_" if curseur else ""), True, TXT), (rect.x + 80, rect.y + 4))


# ---------- Interface : onglets + boutons + champ clé ----------
TAB_RECTS = [pygame.Rect(60 + i * 207, 72, 199, 32) for i in range(4)]
BRUTE_BTN = pygame.Rect(470, 432, 200, 28)     # bouton FORCE BRUTE (onglet César, déchiffrement)
MODE_BTN = pygame.Rect(680, 432, 200, 28)
KEY_BOX = pygame.Rect(170, 430, 490, 30)       # champ de saisie de la clé (substitution / transposition)
INPUT_BOX = pygame.Rect(60, 470, 820, 44)
OUT_BOX = pygame.Rect(60, 530, 820, 50)
SUB_BOX = pygame.Rect(60, 266, 400, 26)        # Challenge : clé de la substitution, sous la couche 2
COL_BOX = pygame.Rect(60, 344, 400, 26)        # Challenge : mot-clé de la transposition, sous la couche 1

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


def draw_tabs(surf, font, algo, mouse, enabled):
    for i, r in enumerate(TAB_RECTS):
        actif = i == algo
        survol = r.collidepoint(mouse) and enabled
        if actif:
            pygame.draw.rect(surf, (0, 50, 60), r, border_radius=6)
        pygame.draw.rect(surf, CY if (actif or survol) else DIM, r, 2 if actif else 1, border_radius=6)
        blit_center(surf, font, ALGOS[i], CY if actif else GREY, r.center)


def draw_mode_btn(surf, font, mode, mouse, enabled):
    label = "CHIFFRER" if mode == 1 else "DÉCHIFFRER"
    col = MG if enabled else DIM
    if enabled and MODE_BTN.collidepoint(mouse):
        pygame.draw.rect(surf, (50, 10, 45), MODE_BTN, border_radius=6)
    pygame.draw.rect(surf, col, MODE_BTN, 1, border_radius=6)
    blit_center(surf, font, f"⇄  {label}" if enabled else "DÉCHIFFRER (auto)", col, MODE_BTN.center)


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
    cles = {1: "QWERTYUIOPASDFGHJKLZXCVBNM", 2: "PORTE",     # clé saisie pour chaque algo à clé
            "sub": CH_SUB, "col": CH_COL}                    # clés du challenge (couches 2 et 1)
    focus, flash = "texte", -9.0                           # champ qui reçoit le clavier · erreur clé
    brute = False                    # César déchiffrement : True = tableau des 25 clés
    state, t0 = "idle", 0.0          # idle · absorb · process · done
    result, shown = "", ""
    flies, ay = [], 0.0

    while True:
        now = time.time()
        dt = clock.tick(60) / 1000
        mouse = pygame.mouse.get_pos()
        libre = state in ("idle", "done")

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); return

            # ----- clics : onglets, boutons, choix du champ -----
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and libre:
                for i, r in enumerate(TAB_RECTS):
                    if r.collidepoint(e.pos) and i != algo:
                        ancien = algo
                        algo, state, shown, result = i, "idle", "", ""
                        if algo == 3:
                            mode = -1
                            texte = CH_MSG                 # le message intercepté du challenge
                        else:
                            if ancien == 3:
                                mode = 1
                            if texte == CH_MSG:
                                texte = DEMO_TXT
                        if not (algo in (1, 2) and focus == "cle"):
                            focus = "texte"
                if MODE_BTN.collidepoint(e.pos) and algo != 3:
                    if state == "done" and result:
                        texte = result[:22]       # le résultat devient la nouvelle entrée
                    mode = -mode
                    state, shown = "idle", ""
                if algo == 0 and mode == -1 and BRUTE_BTN.collidepoint(e.pos):
                    brute = not brute             # disque <-> tableau des 25 clés
                    state, shown = "idle", ""
                if algo in (1, 2) and KEY_BOX.collidepoint(e.pos):
                    focus = "cle"
                elif algo == 3 and SUB_BOX.collidepoint(e.pos):
                    focus = "sub"
                elif algo == 3 and COL_BOX.collidepoint(e.pos):
                    focus = "col"
                elif INPUT_BOX.collidepoint(e.pos):
                    focus = "texte"

            # ----- clavier -----
            if e.type == pygame.KEYDOWN:
                eff = -1 if algo == 3 else mode
                cle = cles.get(algo, "")
                kc = (algo if (algo in (1, 2) and focus == "cle")
                      else focus if (algo == 3 and focus in ("sub", "col")) else None)
                cle_act = cles[kc] if kc is not None else ""     # contenu du champ de clé actif
                ctrl = e.mod & (pygame.KMOD_CTRL | pygame.KMOD_META)
                dans_cle = kc is not None
                if ctrl and e.key == pygame.K_c:          # Ctrl+C : résultat affiché, sinon champ actif
                    if state == "done" and result:
                        copier(result)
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
                                cles[kc] = ""
                            else:
                                texte = ""
                            state, shown = ("idle", "") if state == "done" else (state, shown)
                    else:                                 # Ctrl+V : remplace le contenu du champ actif
                        col = coller()
                        if dans_cle:
                            col = lettres(col)[:26]
                            if col:
                                cles[kc] = col
                        else:
                            col = col[:22]
                            if col:
                                texte = col
                        if col and state == "done":
                            state, shown = "idle", ""
                elif not libre:
                    if e.key == pygame.K_RETURN:          # passer l'animation
                        state, shown = "done", result
                elif e.key == pygame.K_TAB:               # change de champ : texte -> clé(s)
                    if algo in (1, 2):
                        focus = "cle" if focus == "texte" else "texte"
                    elif algo == 3:
                        ordre_f = ["texte", "sub", "col"]
                        focus = ordre_f[(ordre_f.index(focus) + 1) % 3] if focus in ordre_f else "texte"
                elif e.key == pygame.K_RETURN:
                    if not texte.strip():
                        pass
                    elif algo == 3 and not lettres(cles["sub"]):
                        flash, focus = now, "sub"         # clé de substitution manquante
                    elif algo == 3 and len(lettres(cles["col"])) < 2:
                        flash, focus = now, "col"         # mot-clé trop court
                    elif not cle_valide(algo, cle):
                        flash = now                       # clé manquante : le champ clignote en rouge
                        focus = "cle"
                    else:
                        p0 = build_plan(algo, texte, k, eff, cle, (cles["sub"], cles["col"]))
                        result = (p0["cands"][p0["best"]]["text"] if p0["kind"] == "crack"
                                  else chiffrer(algo, texte, k, cle, eff))
                        state, t0 = "absorb", now
                        flies = [{"c": c, "x": 60 + i * 16, "d": i * 0.05} for i, c in enumerate(texte)]
                else:
                    changed = True
                    if dans_cle:
                        if e.key == pygame.K_BACKSPACE:
                            cles[kc] = cle_act[:-1]
                        else:
                            ajout = lettres(e.unicode) if e.unicode else ""
                            if ajout and len(cle_act) < 26:
                                cles[kc] = (cle_act + ajout)[:26]
                            else:
                                changed = False
                    elif e.key == pygame.K_BACKSPACE:
                        texte = texte[:-1]
                    elif e.key in (pygame.K_UP, pygame.K_DOWN):
                        if eff == 1 and algo == 0:         # le décalage César se règle avec ↑/↓
                            k = min(25, k + 1) if e.key == pygame.K_UP else max(1, k - 1)
                        else:
                            changed = False
                    elif e.unicode and e.unicode.isprintable() and len(texte) < 22:
                        texte += e.unicode
                    else:
                        changed = False
                    if changed and state == "done":
                        state, shown = "idle", ""

        eff_mode = -1 if algo == 3 else mode
        cle = cles.get(algo, "")
        plan = build_plan(algo, texte, k, eff_mode, cle, (cles["sub"], cles["col"]))
        montre_brute = algo == 0 and eff_mode == -1       # le bouton FORCE BRUTE est visible

        # ----- machine à états -----
        if state == "absorb" and now - t0 > 0.9 + len(texte) * 0.05:
            state, t0 = "process", now
        if state == "process" and now - t0 >= plan["total"]:
            state, shown = "done", result
        if state == "done" and plan["kind"] == "crack":
            k = plan["cands"][plan["best"]]["key"]          # on retient la clé trouvée

        tt = (now - t0) if state == "process" else (1e9 if state == "done" else -1.0)
        act = None
        if state == "process":
            for st in plan["steps"]:
                if st["s"] <= tt < st["s"] + st["d"]:
                    act = dict(st, p=(tt - st["s"]) / st["d"])
                    break
        cs = crack_state(plan, tt) if plan["kind"] == "crack" else None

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
        draw_tabs(screen, f_sm, algo, mouse, libre)

        if algo == 3:                                   # Challenge : le cube prend la place de l'ancien tableau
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
        if algo in (1, 2):
            ok, msg = etat_cle(algo, cle)
            erreur = now - flash < 0.6
            screen.blit(f_sm.render("CLÉ [TAB]", True, MG if focus == "cle" else GREY), (60, 437))
            pygame.draw.rect(screen, (0, 0, 0), KEY_BOX, border_radius=6)
            bord = ERR if erreur else (MG if focus == "cle" else DIM)
            pygame.draw.rect(screen, bord, KEY_BOX, 1, border_radius=6)
            curs = "_" if focus == "cle" and libre and int(now * 2) % 2 == 0 else ""
            screen.blit(f_sm.render(cle + curs, True, TXT), (KEY_BOX.x + 10, KEY_BOX.y + 6))
            screen.blit(f_xs.render(msg, True, ERR if (erreur or not ok) else GREY), (60, 412))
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
                         focus == "sub", erreur and focus == "sub", blink and focus == "sub")
            draw_key_box(screen, f_sm, f_xs, COL_BOX, "MOT-CLÉ", cles["col"],
                         focus == "col", erreur and focus == "col", blink and focus == "col")
        if montre_brute:
            draw_brute_btn(screen, f_sm, brute, mouse, libre)
        draw_mode_btn(screen, f_sm, eff_mode, mouse, algo != 3 and libre)

        # ----- zone de saisie (la lettre en cours est entourée au chiffrement) -----
        pygame.draw.rect(screen, (0, 0, 0), INPUT_BOX, border_radius=8)
        actif_texte = focus == "texte" or algo not in (1, 2, 3)
        pygame.draw.rect(screen, CY if actif_texte else DIM, INPUT_BOX, 1, border_radius=8)
        cursor = "_" if int(now * 2) % 2 == 0 and libre and actif_texte else ""
        screen.blit(f_mid.render(texte + cursor, True, TXT), (74, 480))
        if act and act.get("inp") is not None and texte:
            idx_i = min(act["inp"], len(texte) - 1)
            x = 74 + f_mid.size(texte[:idx_i])[0]
            w = f_mid.size(texte[idx_i])[0]
            pygame.draw.rect(screen, MG, (x - 1, 478, w + 2, f_mid.get_height() + 4), 2, border_radius=3)

        # ----- zone de sortie -----
        pygame.draw.rect(screen, color, OUT_BOX, 1, border_radius=8)
        out, out_col = "", GR
        if state == "process":
            if cs is not None:                      # on voit défiler chaque texte essayé
                out = cs[0] >= 0 and plan["cands"][cs[0]]["text"] or ""
                out_col = GR if cs[2] else SCAN
            else:
                out = "".join(st["out"] for st in plan["steps"]
                              if st["out"] is not None and tt >= st["s"] + st["d"])
        elif state == "done":
            out = shown
        screen.blit(f_big.render(out, True, out_col), (74, 536))

        pygame.display.flip()


if __name__ == "__main__":
    main()