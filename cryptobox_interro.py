"""CryptoBox - onglet L'interro : « L'interro a fuité ».

Trois sous-modes (TAB pour en changer) :
  enquete     trace | dossier [| message]   scores + coupable + déchiffrement Vigenère + code
  scores      trace | dossier               scores seulement (ou  trace | une_empreinte.png)
  dechiffrer  CLE [| message]               Vigenère seul, avec la clé de ton choix

Convention pour retrouver la clé d'un suspect (au choix) :
  - nom de fichier  « LAVANDE.png »  (le nom du fichier est la clé)
    ou « team10_LAVANDE.png »  (la clé est alors le dernier mot du nom)
  - fichier « cles.txt » dans le dossier, une ligne par empreinte :  team10.png ; LAVANDE

Les scores se calculent dans un thread : la fenêtre ne se fige pas.
Nécessite :  pip install opencv-python
"""

import os
import re
import subprocess
import sys
import textwrap
import threading

import pygame

from cryptobox_fonctions import lettres, vigenere

CY, MG, GR = (0, 229, 255), (255, 43, 214), (57, 255, 136)
BG, GREY, LINE, TXT, GOLD = (
    (7, 11, 22), (127, 163, 184), (40, 70, 110),
    (216, 246, 255), (255, 200, 60)
)
ERR = (255, 90, 90)
TINT_IN, TINT_OUT = (90, 15, 80), (10, 90, 45)

# --------------------------------------------------
# Paramètres de l'énoncé
# --------------------------------------------------

SEUIL = 0.60                 # score > SEUIL  =>  c'est le coupable
PROCHE_MIN = 0.40            # entre PROCHE_MIN et SEUIL : « faux jumeau ? » (simple repère d'affichage)
ANGLES = range(-60, 61, 3)   # rotations testées sur la trace
EXT_IMAGES = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp")

# >>> REMPLACE par le message chiffré de TA team (les retours à la ligne ne sont pas des lettres) <<<
MESSAGE_VOLE = ("HYIRGFMJ, G'JJT NJSV. JIAZSQS, Q'MKX RZEGY. "
                "ZM KYOVT DFGBW HFES YPB BAVTZR. XF QWVI JJT OPFVAGMFN.")

INTERRO_MODES = ["enquete", "scores", "dechiffrer"]
INTERRO_LABEL = {
    "enquete": "ENQUÊTE · TRACE, SCORES, CODE",
    "scores": "SCORES DE LA TRACE",
    "dechiffrer": "DÉCHIFFRER LE MESSAGE (VIGENÈRE)",
}
INTERRO_AIDE = {
    "enquete": "trace | dossier [| message]",
    "scores": "trace | dossier (ou empreinte)",
    "dechiffrer": "CLE [| message]",
}
INTERRO_DEFAUT = {            # contenu de la zone de saisie du bas, par sous-mode
    "enquete": "",              # message chiffré (vide = MESSAGE_VOLE)
    "scores": "",
    "dechiffrer": "CLE",
}
INTERRO_ONGLETS = {            # petits onglets cliquables en haut du panneau de droite
    "enquete": pygame.Rect(472, 108, 140, 20),
    "scores": pygame.Rect(620, 108, 140, 20),
    "dechiffrer": pygame.Rect(768, 108, 140, 20),
}
INTERRO_ONGLET_TXT = {"enquete": "ENQUÊTE", "scores": "SCORES", "dechiffrer": "VIGENÈRE"}
CHAMPS_PATH = ("trace", "dossier")
TRACE_BOX = pygame.Rect(120, 408, 570, 26)
DOSS_BOX = pygame.Rect(120, 438, 570, 26)
BTN_TRACE = pygame.Rect(700, 408, 180, 26)
BTN_DOSS = pygame.Rect(700, 438, 180, 26)
BOITES_PATH = {"trace": TRACE_BOX, "dossier": DOSS_BOX}

CRACK_T0 = 0.3


# --------------------------------------------------
# Le programme de score de l'énoncé (tel quel)
# --------------------------------------------------

def _cv():
    try:
        import cv2
        return cv2
    except ImportError:
        return None


def score(trace, empreinte):
    """Score de l'énoncé : images en niveaux de gris (cv2.imread(fichier, 0))."""
    import cv2
    t = cv2.resize(trace, None, fx=0.5, fy=0.5)
    e = cv2.resize(empreinte, None, fx=0.5, fy=0.5)
    h, w = t.shape
    meilleur = -1
    for angle in range(-60, 61, 3):
        M = cv2.getRotationMatrix2D((w/2, h/2), angle, 1)
        r = cv2.warpAffine(t, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
        centre = r[h//4:3*h//4, w//4:3*w//4]
        res = cv2.matchTemplate(e, centre, cv2.TM_CCOEFF_NORMED)
        meilleur = max(meilleur, res.max())
    return meilleur


def preparer_trace(trace):
    """Même calcul que score(), mais les 41 rotations de la trace sont faites UNE seule fois
    puis réutilisées pour chaque suspect (beaucoup plus rapide avec toute la promo)."""
    cv2 = _cv()
    t = cv2.resize(trace, None, fx=0.5, fy=0.5)
    h, w = t.shape
    centres = []
    for angle in ANGLES:
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
        r = cv2.warpAffine(t, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
        centres.append((angle, r[h // 4:3 * h // 4, w // 4:3 * w // 4]))
    return centres


def score_prepare(centres, empreinte):
    """Renvoie (score, angle, (x, y), (largeur, hauteur)) ; position et taille à l'échelle 0.5."""
    cv2 = _cv()
    e = cv2.resize(empreinte, None, fx=0.5, fy=0.5)
    meilleur = (-1.0, 0, (0, 0), (0, 0))
    for angle, centre in centres:
        res = cv2.matchTemplate(e, centre, cv2.TM_CCOEFF_NORMED)
        _, vmax, _, loc = cv2.minMaxLoc(res)
        if vmax > meilleur[0]:
            meilleur = (float(vmax), angle, loc, (centre.shape[1], centre.shape[0]))
    return meilleur


# --------------------------------------------------
# Suspects : dossier d'empreintes et clés
# --------------------------------------------------

_MOTS_NON_CLE = {"empreinte", "empreintes", "trace", "team", "equipe", "finger", "fingerprint", "img", "image",
                   "suspect", "suspects", "doigt", "photo", "scan"}   # noms génériques : ce ne sont pas des clés


def _nom_et_cle(stem):
    """'team10_LAVANDE' -> ('team10', 'LAVANDE') ; sans clé dans le nom -> (stem, None)."""
    if stem.isalpha() and len(stem) >= 2 and lettres(stem) and stem.lower() not in _MOTS_NON_CLE:
        return stem, lettres(stem)                               # « LAVANDE.png » : le nom du fichier EST la clé
    jetons = [j for j in re.split(r"[_\-\s]+", stem) if j]
    while len(jetons) > 1 and jetons[-1].lower() in ("cle", "clef", "key"):
        jetons.pop()
    if len(jetons) >= 2 and jetons[-1].isalpha() and len(jetons[-1]) >= 3 \
            and jetons[-1].lower() not in _MOTS_NON_CLE:
        return " ".join(jetons[:-1]), jetons[-1].upper()
    return stem.replace("_", " "), None


def _table_cles(dossier):
    """Lit cles.txt / cles.csv : une ligne « fichier ; CLE » par empreinte."""
    table = {}
    for nom in ("cles.txt", "cles.csv", "clés.txt"):
        p = os.path.join(dossier, nom)
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8", errors="replace") as f:
            for ligne in f:
                ligne = ligne.strip()
                if not ligne or ligne.startswith("#"):
                    continue
                parts = re.split(r"\s*[;:=,\t|]\s*", ligne, maxsplit=1)
                if len(parts) != 2:
                    continue
                fichier, cle = parts
                cle = lettres(re.sub(r"^(cl[eé]f?)\s+", "", cle.strip(), flags=re.I))
                if cle:
                    table[fichier.lower()] = cle
                    table[os.path.splitext(fichier)[0].lower()] = cle
    return table


def lister_suspects(dossier, exclure=None):
    """Toutes les images du dossier (ou l'unique fichier donné), avec nom affichable et clé."""
    if os.path.isfile(dossier):
        fichiers, base = [os.path.basename(dossier)], os.path.dirname(dossier) or "."
    else:
        base = dossier
        fichiers = sorted(f for f in os.listdir(dossier) if f.lower().endswith(EXT_IMAGES))
    table = _table_cles(base)
    res = []
    for f in fichiers:
        chemin = os.path.join(base, f)
        if exclure and os.path.abspath(chemin) == exclure:
            continue
        if os.path.splitext(f)[0].lower() in ("trace", "trace_usb"):
            continue
        stem = os.path.splitext(f)[0]
        nom, cle = _nom_et_cle(stem)
        cle = table.get(f.lower()) or table.get(stem.lower()) or cle
        res.append(dict(nom=nom, fichier=f, chemin=chemin, cle=cle))
    return res


def _signature(trace, suspects):
    def st(p):
        s = os.stat(p)
        return (p, s.st_mtime_ns, s.st_size)
    return tuple(st(p) for p in [trace] + [s["chemin"] for s in suspects])


# --------------------------------------------------
# Calcul des scores en arrière-plan
# --------------------------------------------------

_RESULTATS = {}      # (trace, dossier) -> dict(sig, scores, fait, total, fini, err, thread)
_PLANS = {}          # cache des plans assemblés


def _worker(r, trace, suspects):
    try:
        cv2 = _cv()
        img = cv2.imread(trace, 0)
        if img is None:
            raise ValueError(f"image illisible : {trace}")
        centres = preparer_trace(img)
        for s in suspects:
            ligne = dict(s, score=None, angle=0, loc=(0, 0), taille=(0, 0), erreur=None)
            try:
                emp = cv2.imread(s["chemin"], 0)
                if emp is None:
                    raise ValueError("image illisible")
                sc, ang, loc, taille = score_prepare(centres, emp)
                ligne.update(score=sc, angle=ang, loc=loc, taille=taille)
            except Exception as exc:                      # une empreinte cassée ne bloque pas les autres
                ligne["erreur"] = str(exc).splitlines()[0][:60]
            r["scores"].append(ligne)
            r["fait"] += 1
        r["fini"] = True
    except Exception as exc:
        r["err"] = str(exc)


class Guide(ValueError):
    """Champ pas encore rempli : ce n'est pas une erreur, on affiche un guide."""
    def __init__(self, msg, etat):
        super().__init__(msg)
        self.etat = etat


def texte_interro(sous_mode, cles, texte):
    """Assemble les champs de l'interface (TRACE, DOSSIER, zone du bas) en une seule chaîne."""
    if sous_mode == "dechiffrer":
        return texte
    base = f"{cles.get('i_trace', '')} | {cles.get('i_dossier', '')}"
    return base + (f" | {texte}" if sous_mode == "enquete" else "")


def _analyser_chemins(texte):
    """-> (trace, dossier, suspects, message_perso) ou lève ValueError avec un message clair."""
    parts = [p.strip() for p in texte.split("|")]
    parts += [""] * (2 - len(parts)) if len(parts) < 2 else []
    champs = [p.strip('"').strip("'") for p in parts[:2]]
    if not champs[0] or not champs[1]:
        raise Guide("choisis la trace et le dossier d'empreintes", (bool(champs[0]), bool(champs[1])))
    trace, dossier = (os.path.abspath(os.path.expanduser(c)) for c in champs)
    if _cv() is None:
        raise ValueError("OpenCV est absent : pip install opencv-python")
    if not os.path.isfile(trace):
        raise ValueError(f"trace introuvable : {champs[0]}")
    if not (os.path.isdir(dossier) or os.path.isfile(dossier)):
        raise ValueError(f"dossier ou empreinte introuvable : {champs[1]}")
    suspects = lister_suspects(dossier, exclure=trace)
    if not suspects:
        raise ValueError(f"aucune image dans : {champs[1]}")
    message = parts[2] if len(parts) > 2 and parts[2] else ""
    return trace, dossier, suspects, message


def lancer_interro(sous_mode, texte):
    """Appelé quand on appuie sur ENTRÉE : démarre le calcul des scores (si besoin)."""
    if sous_mode == "dechiffrer":
        return
    try:
        trace, dossier, suspects, _ = _analyser_chemins(texte)
    except (ValueError, OSError):
        return
    key = (trace, dossier)
    sig = _signature(trace, suspects)
    r = _RESULTATS.get(key)
    if r and r["sig"] == sig and not r["err"] and (r["fini"] or r["thread"].is_alive()):
        return                                            # déjà calculé (ou en cours) pour ces fichiers
    r = dict(sig=sig, scores=[], fait=0, total=len(suspects), fini=False, err=None)
    r["thread"] = threading.Thread(target=_worker, args=(r, trace, suspects), daemon=True)
    _RESULTATS[key] = r
    _PLANS.clear()
    r["thread"].start()


# --------------------------------------------------
# Vigenère : phrase et code
# --------------------------------------------------

def extraire_code(clair):
    """Le code est écrit après « LE CODE EST ». Renvoie None si la phrase n'apparaît pas."""
    m = re.search(r"LE\s+CODE\s+EST\b", clair)
    if not m:
        return None
    reste = clair[m.end():].strip(" :")
    code = " ".join(re.split(r"[.!?\n]", reste)[0].split())
    return code or None


def _fmt(s):
    return "illisible" if s is None else f"{s:.3f}".replace(".", ",")


def _fmt_seuil():
    return f"{SEUIL:.2f}".replace(".", ",")


# --------------------------------------------------
# README (tableau des scores, seuil, piège)
# --------------------------------------------------

def _classe(s, coupable):
    if s["score"] is None:
        return "illisible"
    if coupable is not None and s is coupable:
        return "**COUPABLE**"
    if s["score"] > SEUIL:
        return "> seuil"
    if s["score"] >= PROCHE_MIN:
        return "proche du seuil (faux jumeau ?)"
    return "écarté"


def _readme(plan, avec_image=False):
    cl, coupable = plan["classement"], plan["coupable"]
    L = ["# Enquête · L'interro a fuité", "",
         "## Tableau des scores", "",
         f"Seuil utilisé : **{_fmt_seuil()}** (un score strictement supérieur désigne le coupable).",
         f"Score = `matchTemplate` (TM_CCOEFF_NORMED) du centre de la trace, testé de -60° à +60° "
         f"par pas de 3°, meilleur angle conservé.", "",
         "| Rang | Suspect | Clé | Score | Meilleur angle | Verdict |",
         "|---:|---|---|---:|---:|---|"]
    for i, s in enumerate(cl, 1):
        ang = "" if s["score"] is None else f"{s['angle']}°"
        L.append(f"| {i} | {s['nom']} | {s['cle'] or '?'} | {_fmt(s['score'])} | {ang} | {_classe(s, coupable)} |")
    L += ["", "## Résultat", ""]
    if coupable is None:
        L.append("Aucun score ne dépasse le seuil : la trace n'appartient à personne de la promo.")
        L.append("")
        L.append("Réponse à « Enquête ; Le code » : **INCONNU**")
    else:
        L.append(f"Coupable : **{coupable['nom']}** (score {_fmt(coupable['score'])}, "
                 f"clé Vigenère **{coupable['cle'] or 'inconnue'}**).")
        if plan.get("clair"):
            L += ["", f"Message déchiffré : `{plan['clair']}`", "",
                  f"Code : **{plan['code'] or '?'}** → réponse `BSD{{{plan['code'] or '?'}}}`"]
        if avec_image:
            L += ["", "### Empreinte du coupable annotée", "",
                  "Le rectangle rouge montre où la trace a été prise.", "",
                  "![Empreinte du coupable annotée](coupable_annote.png)"]
    L += ["", "## Piège rencontré (brouillon à reformuler avec tes mots)", ""]
    valides = [s for s in cl if s["score"] is not None]
    if coupable is None:
        meilleur = valides[0] if valides else None
        txt = (f"**Faux doigt** : le meilleur score est {_fmt(meilleur['score'])} ({meilleur['nom']}), "
               f"sous le seuil de {_fmt_seuil()}. La trace n'appartient à personne, donc rien à déchiffrer "
               f"et la réponse est INCONNU.") if meilleur else "Aucune empreinte lisible."
    else:
        autres = [s for s in valides if s is not coupable]
        jumeau = next((s for s in autres if s["score"] >= PROCHE_MIN), None)
        if jumeau:
            txt = (f"**Faux jumeau** : {jumeau['nom']} ressemble beaucoup à la trace "
                   f"(score {_fmt(jumeau['score'])}) mais reste sous le seuil, alors que "
                   f"{coupable['nom']} atteint {_fmt(coupable['score'])}. Se fier à « la plus ressemblante »"
                   f" à l'œil aurait pu donner la mauvaise clé ; le seuil de {_fmt_seuil()} tranche.")
        else:
            txt = (f"Pas de faux jumeau net ici : le meilleur des autres suspects n'obtient que "
                   f"{_fmt(autres[0]['score']) if autres else 'n/a'}, loin de {_fmt(coupable['score'])}.")
        if len([s for s in valides if s["score"] > SEUIL]) > 1:
            txt += " Attention : plusieurs scores dépassent le seuil, on garde le plus élevé."
    L.append(txt)
    return "\n".join(L) + "\n"


def annoter_coupable(plan, sortie="coupable_annote.png"):
    """Bonus : dessine sur l'empreinte du coupable le rectangle où la trace a été prise."""
    cv2 = _cv()
    c = plan["coupable"]
    emp = cv2.imread(c["chemin"])
    if emp is None:
        raise ValueError("empreinte du coupable illisible")
    (x, y), (w, h) = c["loc"], c["taille"]
    p1, p2 = (x * 2, y * 2), ((x + w) * 2, (y + h) * 2)       # retour à l'échelle réelle (le score travaille à 0.5)
    cv2.rectangle(emp, p1, p2, (0, 0, 255), 3)
    legende = f"trace ici - angle {c['angle']} deg - score {c['score']:.3f}"
    cv2.putText(emp, legende, (p1[0], max(18, p1[1] - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    if not cv2.imwrite(sortie, emp):
        raise ValueError(f"impossible d'écrire {sortie}")
    return sortie


def exporter_readme(plan, dossier="."):
    """Écrit README_scores.md (et coupable_annote.png s'il y a un coupable). -> (fichiers, erreur)."""
    fichiers = []
    try:
        avec_image = False
        if plan.get("coupable") is not None:
            try:
                fichiers.append(annoter_coupable(plan, os.path.join(dossier, "coupable_annote.png")))
                avec_image = True
            except Exception:
                avec_image = False
        chemin = os.path.join(dossier, "README_scores.md")
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(_readme(plan, avec_image))
        fichiers.insert(0, chemin)
        return fichiers, None
    except Exception as exc:
        return fichiers, str(exc)


# --------------------------------------------------
# Construction du plan
# --------------------------------------------------

def _plan(sous_mode, err=None, total=1.0, **extra):
    base = dict(kind="interro", sous_mode=sous_mode, err=err, total=total, steps=[],
                pret=False, en_cours=False, prog=(0, 0), scores=[], classement=[], coupable=None,
                suspects=[], clair="", code=None, reponse="", resultat="", readme="",
                exportable=False, guide=None, scan_end=0.0, v_end=0.0, d_end=0.0, cle="", message="", note="")
    base.update(extra)
    return base


def _plan_dechiffrer(texte):
    parts = [p.strip() for p in texte.split("|")]
    cle = lettres(parts[0])
    if not cle:
        return _plan("dechiffrer", err="tapez la clé de Vigenère (lettres A-Z)")
    message = parts[1] if len(parts) > 1 and parts[1] else MESSAGE_VOLE
    clair = vigenere(message, cle, dechiffrer=True)
    code = extraire_code(clair)
    d_end = CRACK_T0 + 2.5
    return _plan("dechiffrer", pret=True, total=d_end + 1.0, scan_end=CRACK_T0, v_end=CRACK_T0, d_end=d_end,
                 cle=cle, message=message, clair=clair, code=code,
                 note="" if code else "pas de « LE CODE EST » : ce n'est sans doute pas la bonne clé",
                 reponse=code or "?", resultat=f"CODE : {code}" if code else clair,
                 readme=f"Clé : {cle}\nMessage déchiffré : {clair}\n"
                        + (f"Code : {code} -> BSD{{{code}}}\n" if code else ""))


def _assembler(sous, r, message_perso):
    """Plan complet une fois tous les scores calculés."""
    scores = list(r["scores"])
    valides = sorted((s for s in scores if s["score"] is not None), key=lambda s: -s["score"])
    classement = valides + [s for s in scores if s["score"] is None]
    coupable = valides[0] if valides and valides[0]["score"] > SEUIL else None

    clair, code, note = "", None, ""
    if sous == "enquete" and coupable is not None:
        if coupable["cle"]:
            message = message_perso or MESSAGE_VOLE
            clair = vigenere(message, coupable["cle"], dechiffrer=True)
            code = extraire_code(clair)
            if not code:
                note = "phrase « LE CODE EST » absente du déchiffrement"
        else:
            note = (f"clé de {coupable['nom']} introuvable : nomme le fichier equipe_CLE.png "
                    f"ou ajoute cles.txt")

    n = max(1, len(scores))
    tr = min(0.35, max(0.05, 3.5 / n))
    scan_end = CRACK_T0 + n * tr
    v_end = scan_end + 1.2
    d_end = v_end + (2.5 if clair else 0.0)

    if coupable is None:
        reponse, resultat = "INCONNU", "INCONNU"
    elif sous == "scores":
        reponse, resultat = coupable["nom"], f"COUPABLE : {coupable['nom']}"
    elif code:
        reponse, resultat = code, f"CODE : {code}"
    else:
        reponse, resultat = "?", f"COUPABLE : {coupable['nom']}"

    plan = _plan(sous, pret=True, total=d_end + 1.2, tr=tr, scan_end=scan_end, v_end=v_end, d_end=d_end,
                 prog=(r["fait"], r["total"]), scores=scores, classement=classement, coupable=coupable,
                 clair=clair, code=code, note=note, reponse=reponse, resultat=resultat,
                 cle=(coupable or {}).get("cle") or "", exportable=True)
    plan["readme"] = _readme(plan)
    return plan


def plan_interro(sous_mode, texte):
    """Plan de l'onglet (appelé à chaque image : ne fait aucun calcul lourd)."""
    if sous_mode not in INTERRO_MODES:
        sous_mode = "enquete"
    if sous_mode == "dechiffrer":
        return _plan_dechiffrer(texte)
    try:
        trace, dossier, suspects, message_perso = _analyser_chemins(texte)
    except Guide as exc:
        return _plan(sous_mode, err=str(exc), guide=exc.etat)
    except (ValueError, OSError) as exc:
        return _plan(sous_mode, err=str(exc))

    base = dict(trace=trace, dossier=dossier, suspects=suspects, prog=(0, len(suspects)),
                message=message_perso)
    r = _RESULTATS.get((trace, dossier))
    if r is None:
        return _plan(sous_mode, **base)                      # pas encore lancé : on montre la liste des suspects
    if r["err"]:
        return _plan(sous_mode, err=r["err"], **base)
    if not r["fini"]:
        base["prog"] = (r["fait"], r["total"])
        return _plan(sous_mode, en_cours=True, **base)

    cle_cache = (sous_mode, message_perso, id(r))
    if cle_cache not in _PLANS:
        _PLANS[cle_cache] = _assembler(sous_mode, r, message_perso)
    p = dict(_PLANS[cle_cache])
    p.update(trace=trace, dossier=dossier, suspects=suspects, message=message_perso)
    return p


def interro_state(plan, tt):
    """Phase de l'animation : attente, scan (suspects comparés un par un), verdict, decrypt, fin."""
    n = len(plan["scores"])
    if tt < CRACK_T0:
        return dict(phase="attente", nb=0, rev=0.0)
    if plan["sous_mode"] != "dechiffrer" and tt < plan["scan_end"]:
        return dict(phase="scan", nb=min(n, int((tt - CRACK_T0) / plan["tr"]) + 1), rev=0.0)
    if tt < plan["v_end"]:
        return dict(phase="verdict", nb=n, rev=0.0)
    if tt < plan["d_end"]:
        return dict(phase="decrypt", nb=n, rev=(tt - plan["v_end"]) / (plan["d_end"] - plan["v_end"]))
    return dict(phase="fin", nb=n, rev=1.0)


# --------------------------------------------------
# Affichage
# --------------------------------------------------

def _txt(surf, font, s, color, pos):
    img = font.render(str(s), True, color)
    surf.blit(img, img.get_rect(center=pos))


def _barre(surf, cx, y, frac, col=MG):
    w = 280
    pygame.draw.rect(surf, LINE, (cx - w // 2, y, w, 8), 1)
    pygame.draw.rect(surf, col, (cx - w // 2 + 1, y + 1, int((w - 2) * max(0.0, min(1.0, frac))), 6))


def _couleur(s):
    if s["score"] is None:
        return ERR
    if s["score"] > SEUIL:
        return GR
    return GOLD if s["score"] >= PROCHE_MIN else GREY


def _ligne(surf, f_xs, y, s, couleur, fond=None):
    x0 = 470
    if fond:
        pygame.draw.rect(surf, fond, (x0 - 6, y - 3, 448, 20))
    surf.blit(f_xs.render(s["nom"][:13], True, couleur), (x0, y))
    surf.blit(f_xs.render((s["cle"] or "?")[:9], True, GREY), (x0 + 100, y))
    bx, bw = x0 + 175, 150
    pygame.draw.rect(surf, LINE, (bx, y + 2, bw, 9), 1)
    if s["score"] is not None:
        pygame.draw.rect(surf, couleur, (bx + 1, y + 3, int((bw - 2) * max(0.0, min(1.0, s["score"]))), 7))
    tx = bx + int(bw * SEUIL)
    pygame.draw.line(surf, GOLD, (tx, y - 1), (tx, y + 13), 1)       # repère du seuil
    surf.blit(f_xs.render(_fmt(s["score"]), True, couleur), (bx + bw + 8, y))


def _entete_table(surf, f_xs, y=134):
    surf.blit(f_xs.render("SUSPECT", True, GREY), (470, y))
    surf.blit(f_xs.render("CLÉ", True, GREY), (570, y))
    surf.blit(f_xs.render(f"SCORE  (trait jaune = seuil {_fmt_seuil()})", True, GREY), (645, y))


def _texte_revele(surf, f_xs, lignes, x, y, rev, col, pas=17, maxi=5):
    """Affiche des lignes déjà découpées, lettre par lettre selon rev (0..1)."""
    lignes = lignes[:maxi]
    reste = int(sum(len(l) for l in lignes) * rev)
    for i, l in enumerate(lignes):
        if reste <= 0:
            break
        surf.blit(f_xs.render(l[:reste], True, col), (x, y + i * pas))
        reste -= len(l)


def _draw_dechiffrer(surf, f_xs, f_sm, plan, tt):
    st = interro_state(plan, tt)
    surf.blit(f_sm.render(f"CLÉ : {plan['cle']}  ({len(plan['cle'])} lettres)", True, CY), (470, 134))
    surf.blit(f_xs.render("CHIFFRÉ", True, GREY), (470, 164))
    _texte_revele(surf, f_xs, textwrap.wrap(plan["message"], 62), 470, 182, 1.0, MG, maxi=4)
    if st["phase"] == "attente":
        _txt(surf, f_xs, "ENTRÉE : déchiffrer avec cette clé", MG, (700, 300))
        return
    surf.blit(f_xs.render("DÉCHIFFRÉ", True, GREY), (470, 262))
    _texte_revele(surf, f_xs, textwrap.wrap(plan["clair"], 62), 470, 280, st["rev"], GR)
    if st["phase"] == "fin":
        if plan["code"]:
            _txt(surf, f_sm, f"CODE : {plan['code']}  ·  BSD{{{plan['code']}}}", GR, (700, 392))
        else:
            _txt(surf, f_xs, plan["note"], ERR, (700, 392))


def draw_onglets(surf, f_xs, sous, mouse):
    for m, r in INTERRO_ONGLETS.items():
        actif = m == sous
        if actif:
            pygame.draw.rect(surf, (0, 50, 60), r, border_radius=6)
        elif r.collidepoint(mouse):
            pygame.draw.rect(surf, (14, 28, 50), r, border_radius=6)
        pygame.draw.rect(surf, CY if actif else LINE, r, 2 if actif else 1, border_radius=6)
        _txt(surf, f_xs, INTERRO_ONGLET_TXT[m], CY if actif else GREY, r.center)


def _grille_pleine(plan):
    """Onglet SCORES avec des suspects : le tableau prend toute la largeur (les images sont masquées)."""
    return (plan["sous_mode"] == "scores" and plan.get("guide") is None and not plan.get("err")
            and not plan.get("en_cours") and bool(plan.get("suspects")))


def _draw_tous_scores(surf, f_xs, f_sm, plan, tt):
    """Tous les suspects à l'écran, en colonnes : liste avant ENTRÉE, scan, puis classement complet."""
    lance = plan["pret"] and tt >= CRACK_T0
    st = interro_state(plan, tt) if lance else None
    if not lance:
        liste = plan["suspects"]
    elif st["phase"] == "scan":
        liste = plan["scores"][:st["nb"]]                    # le tableau se remplit un par un
    else:
        liste = plan["classement"]                           # trié du meilleur au moins bon

    n = len(plan["suspects"])
    cols = 3 if n <= 45 else 4
    lignes = max(1, -(-n // cols))
    x0, y0, largeur = 60, 148, 820
    cw = largeur // cols
    pas = min(18, 238 // lignes)

    titre = f"{n} suspect{'s' if n > 1 else ''} · seuil {_fmt_seuil()} (trait jaune)"
    _txt(surf, f_xs, titre, GREY, (x0 + largeur // 2, 138))

    for i, s in enumerate(liste):
        col, lig = divmod(i, lignes)                         # on remplit colonne par colonne
        x, y = x0 + col * cw, y0 + lig * pas
        score_s = s.get("score")
        couleur = _couleur(s) if lance else TXT
        if lance:
            if st["phase"] == "scan" and i == len(liste) - 1:
                pygame.draw.rect(surf, TINT_IN, (x, y - 1, cw - 8, pas))
                couleur = MG
            elif st["phase"] != "scan" and s is plan["coupable"]:
                pygame.draw.rect(surf, TINT_OUT, (x, y - 1, cw - 8, pas))
        surf.blit(f_xs.render(f"{i + 1:>2}", True, GREY), (x + 3, y))
        surf.blit(f_xs.render(s["nom"][:12], True, couleur), (x + 26, y))
        if not lance:
            surf.blit(f_xs.render((s["cle"] or "clé ?")[:12], True, GREY if s["cle"] else ERR), (x + 130, y))
            continue
        bx, bw = x + 112, cw - 112 - 62
        pygame.draw.rect(surf, LINE, (bx, y + 2, bw, 8), 1)
        if score_s is not None:
            pygame.draw.rect(surf, couleur, (bx + 1, y + 3, int((bw - 2) * max(0.0, min(1.0, score_s))), 6))
        tx = bx + int(bw * SEUIL)
        pygame.draw.line(surf, GOLD, (tx, y), (tx, y + 11), 1)
        surf.blit(f_xs.render(_fmt(score_s)[:7], True, couleur), (bx + bw + 6, y))

    bas = (x0 + largeur // 2, 395)
    if not lance:
        _txt(surf, f_sm, "ENTRÉE : comparer la trace à chaque suspect", MG, bas)
    elif st["phase"] == "scan":
        _txt(surf, f_sm, f"comparaison {st['nb']} / {len(plan['scores'])}", GREY, bas)
    elif plan["coupable"] is None:
        _txt(surf, f_sm, f"AUCUN SCORE > {_fmt_seuil()} · FAUX DOIGT", GOLD, bas)
    else:
        c = plan["coupable"]
        _txt(surf, f_sm, f"COUPABLE : {c['nom']} · clé {c['cle'] or '?'} · {_fmt(c['score'])}", GR, bas)


def draw_interro(surf, f_xs, f_sm, f_mid, plan, tt, mouse=(0, 0)):
    """Dessine l'onglet L'interro (panneau de droite, comme l'onglet Empreintes)."""
    sous, cx = plan["sous_mode"], 700
    draw_onglets(surf, f_xs, sous, mouse)

    if plan.get("guide") is not None:                        # champs vides : guide pas à pas
        ok_t, ok_d = plan["guide"]
        _txt(surf, f_sm, "COMMENT FAIRE", CY, (cx, 170))
        _txt(surf, f_sm, f"[{'x' if ok_t else ' '}] 1 · l'image de la TRACE", GR if ok_t else TXT, (cx, 214))
        _txt(surf, f_sm, f"[{'x' if ok_d else ' '}] 2 · le DOSSIER des empreintes", GR if ok_d else TXT, (cx, 244))
        _txt(surf, f_sm, "3 · ENTRÉE", TXT, (cx, 274))
        _txt(surf, f_xs, "Glisse-dépose un fichier ou un dossier dans la fenêtre,", GREY, (cx, 322))
        _txt(surf, f_xs, "ou clique sur CHOISIR, ou colle le chemin dans le champ.", GREY, (cx, 340))
        _txt(surf, f_xs, "Plusieurs images déposées d'un coup = leur dossier.", GREY, (cx, 358))
        return

    if plan.get("err"):
        for i, l in enumerate(textwrap.wrap(plan["err"], 58)[:4]):
            _txt(surf, f_xs, l, ERR, (cx, 262 + i * 18))
        return

    if sous == "dechiffrer":
        _draw_dechiffrer(surf, f_xs, f_sm, plan, tt)
        return

    if _grille_pleine(plan):
        _draw_tous_scores(surf, f_xs, f_sm, plan, tt)
        return

    if plan.get("en_cours"):
        fait, total = plan["prog"]
        _txt(surf, f_sm, "CALCUL DES SCORES…", MG, (cx, 230))
        _barre(surf, cx, 256, fait / max(1, total))
        _txt(surf, f_xs, f"{fait} / {total} empreintes comparées (41 rotations chacune)", GREY, (cx, 282))
        return

    if not plan["pret"] or tt < CRACK_T0:                    # avant de lancer : liste des suspects trouvés
        sus = plan["suspects"]
        _txt(surf, f_xs, f"{len(sus)} suspect{'s' if len(sus) > 1 else ''} trouvé{'s' if len(sus) > 1 else ''}"
                         f" · seuil {_fmt_seuil()}", GREY, (cx, 140))
        for i, s in enumerate(sus[:9]):
            surf.blit(f_xs.render(s["nom"][:20], True, TXT), (500, 164 + i * 20))
            surf.blit(f_xs.render(s["cle"] or "clé ?", True, GREY if s["cle"] else ERR), (700, 164 + i * 20))
        if len(sus) > 9:
            _txt(surf, f_xs, f"… et {len(sus) - 9} autres", GREY, (cx, 164 + 9 * 20 + 6))
        _txt(surf, f_sm, "ENTRÉE : comparer la trace à chaque suspect", MG, (cx, 392))
        return

    st = interro_state(plan, tt)
    ph = st["phase"]
    n = len(plan["scores"])
    _entete_table(surf, f_xs)

    if ph == "scan":
        vus = plan["scores"][:st["nb"]][-9:]
        for i, s in enumerate(vus):
            dernier = i == len(vus) - 1
            _ligne(surf, f_xs, 156 + i * 22, s, MG if dernier else _couleur(s), TINT_IN if dernier else None)
        _txt(surf, f_xs, f"comparaison {st['nb']} / {n} · rotations de -60° à +60°", GREY, (cx, 372))
        return

    avec_clair = bool(plan["clair"]) and ph in ("decrypt", "fin")
    nlig = 3 if plan["clair"] else 9
    for i, s in enumerate(plan["classement"][:nlig]):
        _ligne(surf, f_xs, 156 + i * 22, s, _couleur(s), TINT_OUT if s is plan["coupable"] else None)
    vy = 156 + min(nlig, n) * 22 + 18
    if n > nlig:
        _txt(surf, f_xs, f"… + {n - nlig} autres (Ctrl+C = tableau complet)", GREY, (cx, vy - 6))
        vy += 12

    if plan["coupable"] is None:
        _txt(surf, f_sm, f"AUCUN SCORE > {_fmt_seuil()} · FAUX DOIGT", GOLD, (cx, vy + 8))
        if ph == "fin" and sous == "enquete":
            _txt(surf, f_mid, "RÉPONSE : INCONNU", GR, (cx, vy + 48))
        return
    c = plan["coupable"]
    _txt(surf, f_sm, f"COUPABLE : {c['nom']} · clé {c['cle'] or '?'} · {_fmt(c['score'])}", GR, (cx, vy + 8))
    if avec_clair:
        surf.blit(f_xs.render(f"DÉCHIFFRÉ AVEC LA CLÉ {c['cle']}", True, GREY), (470, vy + 28))
        _texte_revele(surf, f_xs, textwrap.wrap(plan["clair"], 62), 470, vy + 46, st["rev"], TXT, maxi=4)
        bas = vy + 46 + 4 * 17 + 14
        if ph == "fin" and plan["code"]:
            _txt(surf, f_sm, f"CODE : {plan['code']}  ·  BSD{{{plan['code']}}}", GR, (cx, bas))
        elif ph == "fin" and plan["note"]:
            _txt(surf, f_xs, plan["note"], ERR, (cx, bas))
    elif plan["note"] and ph in ("verdict", "decrypt", "fin"):
        for i, l in enumerate(textwrap.wrap(plan["note"], 58)[:2]):
            _txt(surf, f_xs, l, ERR, (cx, vy + 30 + i * 16))


# --------------------------------------------------
# Champs TRACE / DOSSIER, sélecteur de fichiers, glisser-déposer
# --------------------------------------------------

def _etat_chemin(nom, val):
    """None = vide, True = valide, False = introuvable."""
    v = val.strip().strip('"').strip("'")
    if not v:
        return None
    v = os.path.expanduser(v)
    return os.path.isfile(v) if nom == "trace" else (os.path.isdir(v) or os.path.isfile(v))


def _resume_chemin(nom, val):
    v = os.path.expanduser(val.strip().strip('"').strip("'"))
    if nom == "trace" or not os.path.isdir(v):
        return ""
    try:
        n = sum(1 for f in os.listdir(v) if f.lower().endswith(EXT_IMAGES))
    except OSError:
        return ""
    return f"{n} image{'s' if n > 1 else ''}"


def draw_champs_interro(surf, f_xs, f_sm, cles, focus, libre, now, sel, mouse, flash=False):
    """Deux lignes : TRACE et DOSSIER, chacune avec un bouton CHOISIR."""
    for nom, r in BOITES_PATH.items():
        val = cles.get("i_" + nom, "")
        etat = _etat_chemin(nom, val)
        actif = focus == nom
        col = ERR if (etat is False or (flash and etat is None)) else (GR if etat else (MG if actif else LINE))
        surf.blit(f_xs.render("TRACE" if nom == "trace" else "DOSSIER", True, MG if actif else GREY), (60, r.y + 8))
        pygame.draw.rect(surf, (0, 0, 0), r, border_radius=6)
        pygame.draw.rect(surf, col, r, 2 if actif else 1, border_radius=6)
        if not val:
            ph = "glisse l'image ici, ou CHOISIR, ou colle le chemin" if nom == "trace" \
                else "glisse le dossier ici, ou CHOISIR, ou colle le chemin"
            surf.blit(f_sm.render(ph, True, (70, 100, 125)), (r.x + 10, r.y + 5))
        else:
            aff = val if len(val) <= 58 else "…" + val[-57:]
            if sel == nom:
                pygame.draw.rect(surf, (0, 90, 160), (r.x + 8, r.y + 3, f_sm.size(aff)[0] + 4, 20))
            curs = "_" if actif and libre and int(now * 2) % 2 == 0 else ""
            surf.blit(f_sm.render(aff + curs, True, TXT), (r.x + 10, r.y + 5))
        if actif and not val and libre and int(now * 2) % 2 == 0:
            surf.blit(f_sm.render("_", True, TXT), (r.x + 10, r.y + 5))
        res = _resume_chemin(nom, val) if etat else ""
        if res:
            t = f_xs.render(res, True, GR)
            surf.blit(t, (r.right - t.get_width() - 8, r.y + 8))
    for nom, r, lab in (("trace", BTN_TRACE, "CHOISIR L'IMAGE"), ("dossier", BTN_DOSS, "CHOISIR LE DOSSIER")):
        if libre and r.collidepoint(mouse):
            pygame.draw.rect(surf, (50, 10, 45), r, border_radius=6)
        pygame.draw.rect(surf, MG if libre else LINE, r, 1, border_radius=6)
        _txt(surf, f_xs, lab, MG if libre else LINE, r.center)


_DIALOGUE = {"thread": None, "res": None}


def ouvrir_dialogue(cible):
    """Ouvre le sélecteur de fichiers du système (tkinter, dans un sous-processus : la fenêtre reste fluide)."""
    t = _DIALOGUE["thread"]
    if t is not None and t.is_alive():
        return
    if cible == "trace":
        appel = ("fd.askopenfilename(title='Choisis la trace', filetypes=[('Images', "
                 "'*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp'), ('Tous', '*.*')])")
    else:
        appel = "fd.askdirectory(title='Choisis le dossier des empreintes')"
    code = ("import tkinter as tk\nfrom tkinter import filedialog as fd\n"
            "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True)\n"
            f"p = {appel}\nprint(p or '')\n")

    def run():
        try:
            out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=900)
            lignes = out.stdout.strip().splitlines()
            _DIALOGUE["res"] = (cible, lignes[-1] if lignes else "", out.returncode != 0)
        except Exception:
            _DIALOGUE["res"] = (cible, "", True)

    _DIALOGUE["thread"] = threading.Thread(target=run, daemon=True)
    _DIALOGUE["thread"].start()


def lire_dialogue():
    """-> (cible, chemin, erreur) une fois le sélecteur fermé, sinon None."""
    r, _DIALOGUE["res"] = _DIALOGUE["res"], None
    return r


def appliquer_depots(cles, chemins):
    """Fichiers / dossiers lâchés dans la fenêtre. Renvoie un message ou ''."""
    chemins = [c for c in chemins if os.path.exists(c)]
    if not chemins:
        return ""
    dossiers = [c for c in chemins if os.path.isdir(c)]
    fichiers = [c for c in chemins if os.path.isfile(c)]
    if dossiers:
        cles["i_dossier"] = dossiers[0]
        return "dossier ajouté"
    if len(fichiers) >= 2:
        cles["i_dossier"] = os.path.dirname(os.path.abspath(fichiers[0]))
        return "dossier ajouté (dossier des images déposées)"
    if fichiers:
        if not fichiers[0].lower().endswith(EXT_IMAGES):
            return "ce fichier n'est pas une image"
        cles["i_trace"] = fichiers[0]
        return "trace ajoutée"
    return ""


# --------------------------------------------------
# Aperçu des images (à la place du cube)
# --------------------------------------------------

_MINIS = {}
SLOT_W, SLOT_H = 175, 235
SLOT_TRACE = pygame.Rect(70, 128, SLOT_W, SLOT_H)
SLOT_SUSP = pygame.Rect(262, 128, SLOT_W, SLOT_H)


def miniature(chemin):
    """-> (surface réduite, largeur d'origine, hauteur d'origine) ou None."""
    cv2 = _cv()
    if cv2 is None or not chemin:
        return None
    try:
        cle = (chemin, os.stat(chemin).st_mtime_ns)
    except OSError:
        return None
    if cle in _MINIS:
        return _MINIS[cle]
    img = cv2.imread(chemin, 0)
    if img is None:
        _MINIS[cle] = None
        return None
    h, w = img.shape
    f = min(SLOT_W / w, SLOT_H / h)
    pt = cv2.resize(img, (max(1, int(w * f)), max(1, int(h * f))), interpolation=cv2.INTER_AREA)
    rgb = cv2.cvtColor(pt, cv2.COLOR_GRAY2RGB)
    surf = pygame.image.frombuffer(rgb.tobytes(), (rgb.shape[1], rgb.shape[0]), "RGB").copy()
    if len(_MINIS) > 120:
        _MINIS.clear()
    _MINIS[cle] = (surf, w, h)
    return _MINIS[cle]


def _cadre(surf, f_xs, rect, mini, titre, col, marque=None, sous_titre=""):
    pygame.draw.rect(surf, (0, 0, 0), rect, border_radius=4)
    if mini:
        im, w, h = mini
        x, y = rect.x + (rect.w - im.get_width()) // 2, rect.y + (rect.h - im.get_height()) // 2
        surf.blit(im, (x, y))
        if marque:                                           # rectangle où la trace a été prise
            mx, my, mw, mh = marque
            k = im.get_width() / w
            pygame.draw.rect(surf, ERR, (x + int(mx * 2 * k), y + int(my * 2 * k),
                                         max(3, int(mw * 2 * k)), max(3, int(mh * 2 * k))), 2)
    pygame.draw.rect(surf, col, rect, 1, border_radius=4)
    _txt(surf, f_xs, titre, col, (rect.centerx, rect.bottom + 14))
    if sous_titre:
        _txt(surf, f_xs, sous_titre, GREY, (rect.centerx, rect.bottom + 32))


def draw_apercu(surf, f_xs, plan, tt, chemin_trace):
    """Trace à gauche ; à droite le suspect en cours de comparaison, puis le coupable (zone encadrée)."""
    if _grille_pleine(plan):                                  # le tableau complet occupe cette place
        return
    mini_t = miniature(os.path.expanduser(chemin_trace.strip().strip('"').strip("'")))
    _cadre(surf, f_xs, SLOT_TRACE, mini_t, "TRACE", MG)
    if not plan.get("pret") or tt < CRACK_T0 or not plan["scores"]:
        sus = plan.get("suspects") or []
        _cadre(surf, f_xs, SLOT_SUSP, miniature(sus[0]["chemin"]) if sus else None,
               "SUSPECTS" if sus else "DOSSIER", GREY,
               sous_titre=f"{len(sus)} empreintes" if sus else "")
        return
    st = interro_state(plan, tt)
    if st["phase"] == "scan":
        s = plan["scores"][max(0, st["nb"] - 1)]
        _cadre(surf, f_xs, SLOT_SUSP, miniature(s["chemin"]), s["nom"][:20], MG, sous_titre=f"score {_fmt(s['score'])}")
    elif plan["coupable"] is not None:
        c = plan["coupable"]
        _cadre(surf, f_xs, SLOT_SUSP, miniature(c["chemin"]), "COUPABLE : " + c["nom"][:12], GR,
               marque=(c["loc"][0], c["loc"][1], c["taille"][0], c["taille"][1]),
               sous_titre=f"score {_fmt(c['score'])}")
    else:
        b = plan["classement"][0] if plan["classement"] else None
        _cadre(surf, f_xs, SLOT_SUSP, miniature(b["chemin"]) if b else None, "AUCUN COUPABLE", GOLD,
               sous_titre=f"meilleur : {_fmt(b['score'])}" if b else "")
