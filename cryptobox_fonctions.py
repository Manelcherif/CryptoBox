"""CryptoBox - fonctions : chiffrement, déchiffrement, score de lisibilité et plans d'animation (sans pygame)."""
import functools, math, re, unicodedata

A = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# ---------- Challenge (binôme 09) : couche 1 transposition, 2 substitution, 3 César ----------
CH_MSG = "OKZLVKOKVAEK"
CH_SUB = "ZVYXWCOJBQPHNMRLTDKEAUIGSF"
CH_COL = "DOUANE"

SPIN, STEP = 1.1, 0.42      # chiffrement : mise en place, durée d'une lettre (secondes)
CRACK_T0 = 0.3              # déchiffrement : délai avant le premier essai


def normaliser(t):
    t = unicodedata.normalize("NFD", t)
    return "".join(c for c in t if unicodedata.category(c) != "Mn").upper()


def lettres(cle):
    """Ne garde que les lettres A-Z d'une clé saisie."""
    return "".join(c for c in normaliser(cle) if c in A)


def cesar(texte, k):
    return "".join(A[(A.index(c) + k) % 26] if c in A else c for c in normaliser(texte))


# ---------- Substitution : la clé est écrite par l'utilisateur ----------
def cle_substitution(cle):
    """26 lettres distinctes. Une clé plus courte (mot-clé) est complétée par le reste de l'alphabet."""
    debut = "".join(dict.fromkeys(lettres(cle)))
    return debut + "".join(c for c in A if c not in debut)


def substitution(texte, cle, dechiffrer=False):
    s = cle_substitution(cle)
    table = str.maketrans(s, A) if dechiffrer else str.maketrans(A, s)
    return normaliser(texte).translate(table)


# ---------- Transposition : la clé est un mot-clé ----------
def ordre_colonnes(mot):
    """Indices des colonnes dans l'ordre alphabétique des lettres du mot-clé."""
    return sorted(range(len(mot)), key=lambda i: (mot[i], i))


def transposition(texte, cle, dechiffrer=False):
    t, mot = normaliser(texte), lettres(cle)
    k = len(mot)
    if k < 2 or not t:
        return t
    ordre = ordre_colonnes(mot)
    if not dechiffrer:
        t += "X" * (-len(t) % k)                 # la dernière ligne est complétée par des X
        return "".join(t[c::k] for c in ordre)
    n = len(t)
    longueurs = [n // k + (1 if c < n % k else 0) for c in range(k)]
    cols, pos = {}, 0
    for c in ordre:
        cols[c] = t[pos:pos + longueurs[c]]
        pos += longueurs[c]
    return "".join(cols[c][r] for r in range(n // k + 1) for c in range(k) if r < len(cols[c]))


def chiffrer(algo, texte, k, cle, mode=1):
    dec = mode == -1
    if algo == 0:
        return cesar(texte, k)
    if algo == 1:
        return substitution(texte, cle, dec)
    return transposition(texte, cle, dec)


def cle_valide(algo, cle):
    if algo == 1:
        return len(lettres(cle)) >= 1
    if algo == 2:
        return len(lettres(cle)) >= 2
    return True


def etat_cle(algo, cle):
    """(clé utilisable ?, message affiché sous le texte)."""
    mot = lettres(cle)
    if algo == 1:
        d = len(set(mot))
        if d == 0:
            return False, "saisissez une clé (lettres A-Z)"
        if d == 26:
            return True, "26 lettres · clé complète"
        return True, f"{d} lettre{'s' if d > 1 else ''} · complétée avec l'alphabet"
    n = len(mot)
    if n < 2:
        return False, "au moins 2 lettres pour les colonnes"
    msg = f"{n} colonnes"
    if n <= 8:
        rang = {c: i + 1 for i, c in enumerate(ordre_colonnes(mot))}
        msg += " · lecture " + "-".join(str(rang[i]) for i in range(n))
    return True, msg


# ---------- Score de lisibilité : "est-ce que ça ressemble à du français ?" ----------
FREQ_FR = dict(E=14.7, A=7.6, S=7.9, I=7.5, T=7.2, N=7.1, R=6.6, U=6.3, L=5.5, O=5.3, D=3.7,
               C=3.2, M=3.0, P=3.0, V=1.8, Q=1.4, G=1.1, F=1.1, B=0.9, H=0.7, J=0.6, X=0.4,
               Y=0.3, Z=0.1, K=0.05, W=0.05)
BIGRAMMES = set("""ES LE EN DE RE NT ON ER TE EL AN SE ET LA AI IT ME OU EM IE ED UR IS AR NE TI CE
RA OR ND AT QU UE US IN TR EC NS TA CO DI PA PO SS OI PR SO UN AV CH RO RS LI NO MA ST DA VE AL OM
OS VO NA UT AS CA LL EU RI IL DU CT UI TO EA LO IR EP RT SI PE SA MI LU""".split())
MOTS = {normaliser(w) for w in """le la les un une des de du et est je tu il elle nous vous ils elles
on ce cet cette ces mon ma mes ton ta tes son sa ses qui que quoi dans sur sous avec sans pour par pas
ne ni ou au aux en mais donc car si se me te lui leur tout tous toute toutes bien tres plus moins comme
ici oui non bonjour bonsoir salut merci secret message code cle clef cesar texte mot mots lettre lettres
chiffre chiffres alphabet crypto boite cache cachee amis ami amie maison chat chien jour nuit soir
matin demain hier heure temps vie monde ville pays france paris python programme ordinateur mystere
fort faible suis es sont sommes etes etait avoir etre fait faire dit dire va vais aller peux peut
veux veut sais sait voir vu venir viens aime aimer parle parler pense penser donne donner prend
prendre trouve trouver cherche chercher beaucoup trop peu jamais toujours encore deja aussi alors
apres avant pendant depuis vers chez entre contre bon bonne bonnes bons grand grande petit petite
nouveau belle beau journee soiree semaine mois annee ans coucou allo bienvenue bravo joyeux joyeuse
noel anniversaire cadeau chance rendez voici voila quel quelle comment pourquoi quand ou rien
quelque quelques autre autres meme tres moi toi eux elles notre votre nos vos mon fete pere mere
frere soeur enfant fils fille homme femme nom prenom adresse numero mail porte fenetre table livre
ecole travail argent pain eau cafe the vin sel sucre soleil pluie vent ciel mer terre feu""".split()}


def lisibilite(texte):
    """Plus le score est haut, plus le texte ressemble à du français."""
    t = normaliser(texte)
    lt = [c for c in t if c in A]
    if not lt:
        return -99.0
    n = len(lt)
    freq = sum(math.log(FREQ_FR[c] / 100) for c in lt) / n        # lettres fréquentes ?
    mots = re.findall("[A-Z]+", t)
    nb_bi = sum(max(0, len(m) - 1) for m in mots) or 1
    bi = sum(1 for m in mots for i in range(len(m) - 1) if m[i:i + 2] in BIGRAMMES)
    mots_ok = sum(len(m) * (1.0 if len(m) >= 3 else 0.5) for m in mots if m in MOTS)
    return freq + 2.0 * bi / nb_bi + 4.0 * mots_ok / n


def couches(t, key, sub=CH_SUB, col=CH_COL):
    """Challenge : retire les 3 couches pour un décalage donné. Renvoie (titre, explication, texte obtenu)."""
    c3 = cesar(t, -key)
    c2 = substitution(c3, sub, True)
    c1 = transposition(c2, col, True)
    mot = lettres(col)
    rang = {c: i + 1 for i, c in enumerate(ordre_colonnes(mot))}
    ordre = "-".join(str(rang[i]) for i in range(len(mot)))
    return [("COUCHE 3 · CÉSAR", f"chaque lettre recule de {key}", c3),
            ("COUCHE 2 · SUBSTITUTION", "lettre de la clé → alphabet", c2),
            ("COUCHE 1 · TRANSPOSITION", f"{mot or '?'} · ordre {ordre}", c1)]


@functools.lru_cache(maxsize=32)
def candidats(algo, t, sub=CH_SUB, col=CH_COL):
    """César : essaie TOUS les décalages (1 à 25) et note chaque résultat.
    Challenge (algo 3) : pour chaque décalage, retire aussi la substitution puis la transposition."""
    out = []
    for key in range(1, 26):
        txt = cesar(t, -key)
        if algo == 3:                                   # couche 3 (César) -> 2 -> 1
            txt = couches(t, key, sub, col)[-1][2]
        if algo == 3:                                   # bourrage X de la dernière ligne = bon signe
            nx = len(txt) - len(txt.rstrip("X"))
            raw = lisibilite(txt.rstrip("X") or txt) + 1.5 * min(nx, 5)
        else:
            raw = lisibilite(txt)
        out.append(dict(key=key, text=txt, raw=raw))
    lo, hi = min(c["raw"] for c in out), max(c["raw"] for c in out)
    for c in out:                                   # score 0..1 pour la jauge
        c["score"] = (c["raw"] - lo) / (hi - lo) if hi > lo else 0.5
    return tuple(out)


# ---------- Plan d'animation ----------
def build_plan(algo, texte, k, mode, cle="", ch=(CH_SUB, CH_COL)):
    t = normaliser(texte)
    steps = []

    # --- DÉCHIFFREMENT : le programme teste tous les décalages ---
    if algo == 3 or (algo == 0 and mode == -1):
        cands = candidats(algo, t, *ch) if algo == 3 else candidats(algo, t)
        n = len(cands)
        ct = min(0.3, max(0.12, 6.0 / n))
        scan_end = CRACK_T0 + n * ct
        best = max(range(n), key=lambda i: cands[i]["raw"])
        return dict(kind="crack", algo=algo, t=t, steps=[], cands=cands, best=best, ct=ct,
                    scan_end=scan_end, total=scan_end + 1.3)

    # --- CHIFFREMENT César ---
    if algo == 0:                                         # disque de César
        s = k
        cur = SPIN
        for idx, ch in enumerate(t):
            if ch in A:
                i = A.index(ch)
                j = (i + s) % 26
                steps.append(dict(s=cur, d=STEP, inp=idx, i=i, j=j, out=A[j]))
                cur += STEP
            else:
                steps.append(dict(s=cur, d=0.1, inp=idx, i=None, j=None, out=ch))
                cur += 0.1
        return dict(kind="wheel", t=t, steps=steps, total=cur + 0.5, shift=s)

    if algo == 1:                                         # câblage de substitution (clé saisie)
        mel = cle_substitution(cle)
        m = dict(zip(A, mel)) if mode == 1 else dict(zip(mel, A))
        cur = SPIN + 0.2
        for idx, ch in enumerate(t):
            if ch in A:
                o = m[ch]
                steps.append(dict(s=cur, d=STEP, inp=idx, i=A.index(ch), j=A.index(o), out=o))
                cur += STEP
            else:
                steps.append(dict(s=cur, d=0.1, inp=idx, i=None, j=None, out=ch))
                cur += 0.1
        return dict(kind="wires", t=t, steps=steps, total=cur + 0.5, m=m)

    return grid_plan(t, lettres(cle), mode)              # transposition (mot-clé saisi)


def grid_plan(t, mot, mode):
    """Grille de transposition à mot-clé.
    mode 1 : écrire par lignes (complété par des X), lire les colonnes dans l'ordre du mot-clé ; -1 : l'inverse."""
    mot = mot or "·"
    k = len(mot)
    if mode == 1 and k >= 2:
        t = t + "X" * (-len(t) % k)
    ordre = ordre_colonnes(mot)
    n = len(t)
    rows = max(1, -(-n // k))
    rm = [(r, c) for r in range(rows) for c in range(k) if r * k + c < n]        # ligne par ligne
    cm = [(r, c) for c in ordre for r in range(rows) if r * k + c < n]           # colonne par colonne
    wo, ro = (rm, cm) if mode == 1 else (cm, rm)
    letters, cur, steps = {}, 0.6, []
    for idx, cell in enumerate(wo):
        letters[cell] = t[idx]
        steps.append(dict(s=cur, d=0.13, inp=idx, out=None, cell=cell, phase="write"))
        cur += 0.13
    cur += 0.4
    for cell in ro:
        steps.append(dict(s=cur, d=0.16, inp=None, out=letters[cell], cell=cell, phase="read"))
        cur += 0.16
    return dict(kind="grid", t=t, steps=steps, total=cur + 0.5, k=k, rows=rows, mot=mot,
                ordre=ordre, letters=letters, cells=rm, mode=mode)


def crack_state(plan, tt):
    """Où en est le programme dans la liste des clés à tester ?
    Renvoie (indice testé, meilleur indice jusqu'ici, verrouillé ?, avancement 0..1)."""
    cands, n = plan["cands"], len(plan["cands"])
    if tt < CRACK_T0:
        return -1, -1, False, 0.0
    if tt >= plan["scan_end"]:
        return plan["best"], plan["best"], True, 1.0
    x = (tt - CRACK_T0) / plan["ct"]
    idx = min(n - 1, int(x))
    rb = max(range(idx + 1), key=lambda i: cands[i]["raw"])
    return idx, rb, False, x - idx

