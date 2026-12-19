"""CryptoBox - fonctions : chiffrement, déchiffrement, score de lisibilité et plans d'animation (sans pygame)."""
import functools, math, re, unicodedata

A = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# ---------- Challenge (binôme 09) : couche 1 transposition, 2 substitution, 3 César ----------
CH_MSG = "OKZLVKOKVAEK"
CH_SUB = "ZVYXWCOJBQPHNMRLTDKEAUIGSF"
CH_COL = "DOUANE"

SPIN, STEP = 1.1, 0.42      # chiffrement : mise en place, durée d'une lettre (secondes)
CRACK_T0 = 0.3              # déchiffrement : délai avant le premier essai

# ---------- RSA : textes de démonstration (A = 0 ... Z = 25) ----------
# Flag RSA    : "n d c1 c2 ..."  (clé privée : n puis d, puis les blocs chiffrés)
# Casseur RSA : "n e c1 c2 ..."  (clé publique : n puis e, puis les blocs chiffrés)
RSA_FLAG_TXT = "13213 997 10501 5939 37 7119 344 6407 8192 5939"
RSA_DEMO_TXT = "10207 23 8608 1960 8759 4993 8975 8597 8676 4213"


def normaliser(t):
    if not isinstance(t, str):                 # sécurité : liste/tuple de morceaux -> une seule chaîne
        t = "".join(map(str, t)) if isinstance(t, (list, tuple)) else str(t)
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
    if algo == 4:
        return vigenere(texte, cle, dec)
    return transposition(texte, cle, dec)


def cle_valide(algo, cle):
    if algo in (1, 4):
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
    if algo == 4:
        n = len(mot)
        if n == 0:
            return False, "saisissez une clé (lettres A-Z)"
        return True, f"{n} lettre{'s' if n > 1 else ''} · la clé se répète et n'avance que sur les lettres"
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


# ---------- RSA (écrit à la main : Euclide, exponentiation rapide, divisions successives) ----------
RSA_MAX_N = 10 ** 12        # au-delà, factoriser par divisions successives serait trop long


def pgcd(a, b):
    while b:
        a, b = b, a % b
    return a


def inverse_mod(e, phi):
    """Euclide étendu : renvoie d tel que e x d = 1 (mod phi), ou None si e n'est pas inversible."""
    r0, r1, u0, u1 = phi, e % phi, 0, 1
    while r1:
        q = r0 // r1
        r0, r1 = r1, r0 - q * r1
        u0, u1 = u1, u0 - q * u1
    return u0 % phi if r0 == 1 else None


def puissance_mod(a, b, n):
    """a^b mod n par exponentiation rapide (même résultat que pow(a, b, n))."""
    r, a = 1, a % n
    while b:
        if b & 1:
            r = r * a % n
        a = a * a % n
        b >>= 1
    return r


def plus_petit_facteur(n):
    """Plus petit diviseur > 1 de n (divisions successives), ou None si n est premier."""
    if n % 2 == 0:
        return 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return d
        d += 2
    return None


def rsa_chiffrer(texte, e, n):
    """Chaque caractère devient son code, élevé à la puissance e modulo n."""
    return [puissance_mod(ord(c), e, n) for c in texte]


def rsa_dechiffrer(blocs, d, n):
    """Chaque bloc c donne m = c^d mod n ; m = 0..25 devient la lettre A..Z (A = 0 ... Z = 25).
    Sinon, on retombe sur le caractère de code m (si affichable), ou '?'."""
    out = []
    for c in blocs:
        m = puissance_mod(c, d, n)
        if 0 <= m < 26:
            out.append(A[m])
        elif m < 0x110000 and chr(m).isprintable():
            out.append(chr(m))
        else:
            out.append("?")
    return "".join(out)


# ---------- RSA « à la main » (consigne : ni bibliothèque RSA, ni pow(m, e, n)) ----------
CAD_MAX_N = 99999           # onglet Cadenas : au-dessus, les boucles « une par une » deviennent trop lentes


def est_premier(n):
    """Premier ? On essaie tous les diviseurs de 2 à la racine de n."""
    if n < 2:
        return False
    k = 2
    while k * k <= n:
        if n % k == 0:
            return False
        k += 1
    return True


def puissance_mod_simple(m, e, n):
    """m^e mod n comme dans la consigne : r = 1, puis e fois r = (r x m) mod n."""
    r = 1
    for _ in range(e):
        r = (r * m) % n
    return r


def diviseur_commun(e, phi):
    """Premier nombre de 2 à e qui divise à la fois e et phi (None si e est bon)."""
    for k in range(2, e + 1):
        if e % k == 0 and phi % k == 0:
            return k
    return None


def trouver_d(e, phi):
    """On essaie d = 1, 2, 3... jusqu'à (e x d) mod phi = 1."""
    for d in range(1, phi):
        if (e * d) % phi == 1:
            return d
    return None


@functools.lru_cache(maxsize=64)
def fabriquer_cles(p_txt, q_txt, e_txt):
    """Clés RSA à partir de p, q, e (saisis en texte). Renvoie dict(err=None, p, q, e, n, phi, d)
    ou dict(err="message") si quelque chose cloche."""
    try:
        p, q, e = int(p_txt), int(q_txt), int(e_txt)
    except ValueError:
        return dict(err="p, q et e doivent être des nombres entiers")
    if not est_premier(p):
        return dict(err=f"p = {p} n'est pas premier")
    if not est_premier(q):
        return dict(err=f"q = {q} n'est pas premier")
    if p == q:
        return dict(err="p et q doivent être différents")
    n, phi = p * q, (p - 1) * (q - 1)
    if n <= 25:
        return dict(err=f"n = {n} : il faut n > 25 pour chiffrer A..Z (0 à 25)")
    if n > CAD_MAX_N:
        return dict(err=f"n = {n} trop grand (max {CAD_MAX_N}) : la boucle serait trop longue")
    if e < 2 or e >= phi:
        return dict(err=f"e doit être compris entre 2 et phi - 1 = {phi - 1}")
    k = diviseur_commun(e, phi)
    if k is not None:
        return dict(err=f"e et phi = {phi} ont le diviseur commun {k} : choisis un autre e")
    d = trouver_d(e, phi)
    return dict(err=None, p=p, q=q, e=e, n=n, phi=phi, d=d)


def flag_rsa(an):
    """Le flag du défi : le message déchiffré, mis dans BSD{...}."""
    return f"BSD{{{an['clair']}}}"


def cles_depuis_n(n, x, algo):
    """Factorise n puis retrouve la clé manquante.
    algo 6 : x = d  -> on calcule e   ·   algo 7 : x = e -> on calcule d.
    Renvoie dict(err=None, n, e, d, p, q, phi) ou dict(err="message")."""
    if n < 4:
        return dict(err="n est trop petit")
    if n > RSA_MAX_N:
        return dict(err="n trop grand (max 10^12) : la factorisation serait trop longue")
    p = plus_petit_facteur(n)
    if p is None:
        return dict(err="n est premier : il n'y a rien à factoriser")
    q = n // p
    if plus_petit_facteur(q) is not None:
        return dict(err="n a plus de 2 facteurs premiers (RSA : n = p x q)")
    phi = p * (p - 1) if p == q else (p - 1) * (q - 1)
    if algo == 6:                                    # d donné -> on retrouve e
        d = x
        e = inverse_mod(d, phi) if 1 < d < phi else None
        if e is None:
            return dict(err="d n'est pas valide modulo phi(n)")
    else:                                            # e donné -> on retrouve d
        e = x
        d = inverse_mod(e, phi)
        if d is None:
            return dict(err="e n'est pas inversible modulo phi(n)")
    return dict(err=None, n=n, e=e, d=d, p=p, q=q, phi=phi)


@functools.lru_cache(maxsize=16)
def analyse_rsa(texte, algo=7):
    """DÉCHIFFRER.
    Flag RSA (algo 6)    : texte = 'n d c1 c2 ...'  (clé privée : on retrouve e)
    Casseur RSA (algo 7) : texte = 'n e c1 c2 ...'  (clé publique : on retrouve d)
    Les nombres peuvent être séparés par n'importe quoi (espaces, virgules...).
    Factorise n, calcule phi, puis déchiffre chaque bloc (A = 0 ... Z = 25).
    'err' contient un message si quelque chose cloche."""
    nb = [int(x) for x in re.findall(r"\d+", texte)]
    if len(nb) < 3:
        return dict(err="entre n, " + ("d" if algo == 6 else "e") + " et les blocs chiffrés c1 c2 ...")
    n, x, cs = nb[0], nb[1], nb[2:]
    k = cles_depuis_n(n, x, algo)
    if k["err"]:
        return k
    if any(c >= n for c in cs):
        return dict(err=f"chaque bloc doit être plus petit que n = {n}")
    clair = rsa_dechiffrer(cs, k["d"], n)
    return dict(err=None, n=n, e=k["e"], cs=cs, p=k["p"], q=k["q"], phi=k["phi"], d=k["d"],
                clair=clair, enc=False, sortie=clair)


@functools.lru_cache(maxsize=16)
def analyse_rsa_chiffrer(texte, algo=7):
    """CHIFFRER : texte = 'n x message' (x = d pour le Flag RSA, e pour le Casseur RSA).
    Chaque lettre A..Z devient m = 0..25, puis c = m^e mod n. Les autres caractères sont ignorés."""
    morceaux = texte.split(None, 2)
    if len(morceaux) < 2 or not re.fullmatch("[0-9]+", morceaux[0]) or not re.fullmatch("[0-9]+", morceaux[1]):
        return dict(err="entre n et " + ("d" if algo == 6 else "e") + " (des nombres)")
    n, x = int(morceaux[0]), int(morceaux[1])
    k = cles_depuis_n(n, x, algo)
    if k["err"]:
        return k
    if n <= 25:
        return dict(err=f"n = {n} : il faut n > 25 pour chiffrer A..Z (0 à 25)")
    msg = "".join(c for c in normaliser(morceaux[2] if len(morceaux) > 2 else "") if c in A)
    if not msg:
        return dict(err="écris un message à chiffrer (lettres A-Z)")
    cs = [puissance_mod(A.index(c), k["e"], n) for c in msg]
    return dict(err=None, n=n, e=k["e"], cs=cs, p=k["p"], q=k["q"], phi=k["phi"], d=k["d"],
                clair=msg, enc=True, sortie=" ".join(map(str, cs)))


def rsacrack_state(plan, tt):
    """Où en est le casseur RSA ? Phases : attente, fact (divisions), verrou (p et q trouvés),
    calc (phi puis d), dechiff (bloc par bloc), fin.
    x = avancement de la factorisation (0..1) · stage = lignes de calcul affichées (0..3)
    nb = blocs déjà traités · rev = part du texte révélée (0..1)."""
    an = plan["an"]
    if an["err"] or tt < CRACK_T0:
        return dict(phase="attente", x=0.0, stage=0, nb=0, rev=0.0)
    if tt < plan["f_end"]:
        return dict(phase="fact", x=(tt - CRACK_T0) / (plan["f_end"] - CRACK_T0), stage=0, nb=0, rev=0.0)
    if tt < plan["v_end"]:
        return dict(phase="verrou", x=1.0, stage=0, nb=0, rev=0.0)
    if tt < plan["c_end"]:
        return dict(phase="calc", x=1.0, stage=min(3, int((tt - plan["v_end"]) / 0.9) + 1), nb=0, rev=0.0)
    nbt = len(an["cs"])
    if tt < plan["d_end"]:
        return dict(phase="dechiff", x=1.0, stage=3, nb=min(nbt, int((tt - plan["c_end"]) / plan["tb"]) + 1), rev=0.0)
    return dict(phase="fin", x=1.0, stage=3, nb=nbt, rev=min(1.0, (tt - plan["d_end"]) / 1.2))


# ---------- Plan d'animation ----------
def build_plan(algo, texte, k, mode, cle="", ch=(CH_SUB, CH_COL)):
    # --- EMPREINTES SHA-256 (algo 9) : pas de normalisation (texte et chemins sont sensibles à la casse) ---
    if algo == 9:
        from cryptobox_hashage import plan_hash
        return plan_hash(cle, texte)

    # --- L'INTERRO (algo 10) : empreinte de doigt + Vigenère ; chemins sensibles à la casse, pas de normalisation ---
    if algo == 10:
        from cryptobox_interro import plan_interro
        return plan_interro(cle, texte)

    t = normaliser(texte)
    steps = []

    # --- CADENAS RSA (algo 8) : Bob, Alice et le cadenas ---
    if algo == 8:
        from cryptobox_cadenas import plan_cadenas
        return plan_cadenas(t, cle, mode)

    # --- CASSEUR DE VIGENÈRE : k = longueur de clé (0 = inconnue : essaie 2 à 10) ---
    if algo == 5:
        an = analyse_vigenere(t, k)
        auto, L = k == 0, an["L"]
        ct1, ct2 = 0.45, min(0.9, max(0.4, 5.0 / max(1, L)))
        p1_end = CRACK_T0 + (len(an["essais"]) * ct1 if auto else 0.0)
        p2_start = p1_end + (0.7 if auto else 0.2)
        p2_end = p2_start + L * ct2
        return dict(kind="vigcrack", algo=5, t=t, steps=[], an=an, auto=auto, ct1=ct1, ct2=ct2,
                    p1_end=p1_end, p2_start=p2_start, p2_end=p2_end, total=p2_end + 2.6)

    # --- RSA : algo 6 = Flag RSA ('n d ...'), algo 7 = Casseur RSA ('n e ...') ---
    #     mode -1 : déchiffrer les blocs 'c1 c2 ...' · mode 1 : chiffrer un message ---
    if algo in (6, 7):
        an = analyse_rsa_chiffrer(texte, algo) if mode == 1 else analyse_rsa(texte, algo)
        if an["err"]:
            return dict(kind="rsacrack", algo=algo, t=t, steps=[], an=an, total=1.0)
        nbt = len(an["cs"])
        tb = min(0.14, max(0.03, 4.0 / max(1, nbt)))
        f_end = CRACK_T0 + 3.2
        v_end = f_end + 0.7
        c_end = v_end + 3 * 0.9
        d_end = c_end + nbt * tb
        return dict(kind="rsacrack", algo=algo, t=t, steps=[], an=an, tb=tb,
                    f_end=f_end, v_end=v_end, c_end=c_end, d_end=d_end, total=d_end + 2.4)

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

    if algo == 4:                                         # Vigenère (clé saisie)
        mot = lettres(cle) or "A"
        sens = 1 if mode == 1 else -1
        cur, n, keys = SPIN + 0.2, 0, []
        for idx, ch in enumerate(t):
            if ch in A:
                kl = mot[n % len(mot)]
                n += 1                                    # la clé n'avance que sur les lettres
                i = A.index(ch)
                j = (i + sens * A.index(kl)) % 26
                keys.append(kl)
                steps.append(dict(s=cur, d=STEP, inp=idx, i=i, j=j, kl=kl, out=A[j]))
                cur += STEP
            else:
                keys.append(None)
                steps.append(dict(s=cur, d=0.1, inp=idx, i=None, j=None, kl=None, out=ch))
                cur += 0.1
        return dict(kind="vig", t=t, steps=steps, total=cur + 0.5, mot=mot, keys=keys, mode=mode)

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



# ---------- Vigenère (TP2 partie A) ----------
def vigenere(texte, cle, dechiffrer=False):
    """Vigenère : tout en majuscules sans accents ; espaces, chiffres et ponctuation sont recopiés
    tels quels ; la clé n'avance que sur les lettres."""
    t, mot = normaliser(texte), lettres(cle)
    if not mot:
        return t
    sens = -1 if dechiffrer else 1
    out, i = [], 0                                   # i = nombre de lettres déjà traitées
    for c in t:
        if c in A:
            out.append(A[(A.index(c) + sens * A.index(mot[i % len(mot)])) % 26])
            i += 1                                   # la clé n'avance que sur une lettre
        else:
            out.append(c)
    return "".join(out)


# ---------- Casseur de Vigenère (TP2 partie B) ----------
def colonnes_vigenere(texte, L):
    """Garde seulement les lettres, puis les range en L colonnes (lettres 1, 1+L, 1+2L... = colonne 1)."""
    lt = "".join(c for c in normaliser(texte) if c in A)
    return [lt[c::L] for c in range(L)]


def lettre_frequente(colonne):
    """Lettre la plus fréquente d'une colonne. Égalité : ordre alphabétique."""
    if not colonne:
        return "E"
    freq = {c: colonne.count(c) for c in set(colonne)}
    top = max(freq.values())
    return min(c for c in freq if freq[c] == top)


def decalage_colonne(colonne):
    """Décalage (0-25) d'une colonne : on teste les 26 lettres de clé possibles et on garde celle
    dont le texte déchiffré ressemble le plus à la répartition des lettres du français.
    (Plus fiable que « lettre la plus fréquente = E » quand la colonne est courte.)"""
    if not colonne:
        return 4
    comptes = [colonne.count(c) for c in A]
    meilleur, score_max = 0, -math.inf
    for k in range(26):
        # lettre claire i = lettre chiffrée (i + k) : vraisemblance sous la loi du français
        score = sum(comptes[(i + k) % 26] * math.log(FREQ_FR[A[i]] / 100) for i in range(26))
        if score > score_max:
            score_max, meilleur = score, k
    return meilleur


def lettre_cle(colonne):
    """Lettre de clé de la colonne = le décalage le plus vraisemblable pour du français."""
    return A[decalage_colonne(colonne)]


def casser_vigenere(texte, L):
    """Retrouve la clé (L lettres) d'un texte français assez long chiffré avec Vigenère."""
    return "".join(lettre_cle(col) for col in colonnes_vigenere(texte, L))


def choisir_longueur(scores, marge=0.35):
    """La plus petite longueur dont le texte est presque aussi lisible que le meilleur
    (un multiple de la vraie longueur donne aussi un texte lisible)."""
    meilleur = max(scores.values())
    return next(L for L in sorted(scores) if scores[L] >= meilleur - marge)


def longueur_cle(texte, maxi=10):
    """Bonus : essaie L = 2..maxi et garde la plus petite longueur qui donne un texte lisible."""
    scores = {}
    for L in range(2, maxi + 1):
        cle = casser_vigenere(texte, L)
        scores[L] = lisibilite(vigenere(texte, cle, True))
    return choisir_longueur(scores), scores


@functools.lru_cache(maxsize=16)
def analyse_vigenere(t, L=0):
    """Tout ce que l'interface montre pour casser Vigenère. L = 0 : longueur inconnue (essaie 2 à 10).
    Renvoie les essais par longueur, la longueur retenue, la clé, le texte clair et l'analyse de chaque colonne."""
    essais = []
    for l in ([L] if L else range(2, 11)):
        cle = casser_vigenere(t, l)
        clair = vigenere(t, cle, True)
        essais.append(dict(L=l, key=cle, text=clair, raw=lisibilite(clair)))
    lo, hi = min(e["raw"] for e in essais), max(e["raw"] for e in essais)
    for e in essais:                                  # score 0..1 pour la jauge
        e["score"] = (e["raw"] - lo) / (hi - lo) if hi > lo else 1.0
    best = 0 if L else essais.index(next(e for e in essais if e["L"] == choisir_longueur(
        {e["L"]: e["raw"] for e in essais})))
    ch = essais[best]
    cols = []
    for col in colonnes_vigenere(t, ch["L"]):
        sh = decalage_colonne(col)
        cols.append(dict(counts=[col.count(c) for c in A],
                         freq=A[(sh + 4) % 26],       # lettre chiffrée qui correspond à un E
                         shift=sh, key=A[sh]))
    return dict(essais=essais, best=best, L=ch["L"], cle=ch["key"], clair=ch["text"], cols=cols)


def vigcrack_state(plan, tt):
    """Où en est le casseur de Vigenère ? Phases : attente, essais (longueurs), verrou, colonnes, fin.
    n_cle = nombre de lettres de clé déjà trouvées ; rev = part du texte clair déjà révélée (0..1)."""
    an, L, ess = plan["an"], plan["an"]["L"], plan["an"]["essais"]
    if tt < CRACK_T0:
        return dict(phase="attente", idx=-1, frac=0.0, n_cle=0, rev=0.0, rb=-1)
    if plan["auto"] and tt < plan["p1_end"]:
        x = (tt - CRACK_T0) / plan["ct1"]
        idx = min(len(ess) - 1, int(x))
        rb = max(range(idx + 1), key=lambda i: ess[i]["raw"])
        return dict(phase="essais", idx=idx, frac=x - idx, n_cle=0, rev=0.0, rb=rb)
    if tt < plan["p2_start"]:
        if not plan["auto"]:                          # longueur donnée : rien à chercher
            return dict(phase="attente", idx=-1, frac=0.0, n_cle=0, rev=0.0, rb=-1)
        return dict(phase="verrou", idx=an["best"], frac=1.0, n_cle=0, rev=0.0, rb=an["best"])
    if tt < plan["p2_end"]:
        x = (tt - plan["p2_start"]) / plan["ct2"]
        idx = min(L - 1, int(x))
        return dict(phase="colonnes", idx=idx, frac=x - idx, n_cle=idx + (1 if x - idx >= 0.75 else 0),
                    rev=0.0, rb=an["best"])
    return dict(phase="fin", idx=L - 1, frac=1.0, n_cle=L, rb=an["best"],
                rev=min(1.0, (tt - plan["p2_end"]) / 1.5))