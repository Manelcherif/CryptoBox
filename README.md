CryptoBox

CryptoBox is a small educational pygame app (in French) for exploring classic and modern cryptography: Caesar/substitution/transposition ciphers, Vigenère (with a key-cracker), RSA ("Cadenas RSA" and two RSA challenge tabs), and a SHA-256 "fingerprint" (Empreintes) tab with a built-in password cracker.

Requirements
Python 3
pygame

pip install pygame
Running it
python cryptobox_interface.py
Files

cryptobox_interface.py	Main window: event loop, drawing, menu, all the non-RSA/non-hash animations
cryptobox_fonctions.py	Shared helpers: alphabet A, key validation, RSA key generation, the build_plan dispatcher
cryptobox_cadenas.py	"Cadenas RSA" tab — Alice/Bob RSA encrypt/decrypt animation
cryptobox_hashage.py	"Empreintes SHA-256" tab — hashing, file comparison, and the password cracker
Tabs

Classiques	César	Rotating-disk cipher: shift the alphabet by k (1–25). Has a "force brute" mode that tries all 25 shifts and scores each result for how much it looks like French.
Classiques	Substitution	A user-supplied keyword expands into a full 26-letter substitution alphabet; shown as "wiring" between an input and output row of letters.
Classiques	Transposition	Text is written into a grid row by row and read back out column by column, in the order given by a keyword.
Classiques	Vigenère	Classic polyalphabetic cipher: the keyword repeats and only advances on letters (spaces/punctuation pass through unchanged).
Casseurs & Challenges	Challenge	A message encrypted with 3 stacked layers (Transposition → Substitution → César with fixed keys, decided by a hidden shift). Brute-forces the César shift, undoing all 3 layers for each guess, and scores readability to find the flag.
Casseurs & Challenges	Casseur Vig.	Given only ciphertext, recovers the Vigenère key: splits the text into L columns, picks the most likely shift per column by comparing letter frequencies to French, and (if the key length isn't given) tries lengths 2–10 and picks whichever gives the most readable plaintext.
RSA	Flag RSA	You're given n, the private key d, and encrypted blocks. The app factors n, derives e from d, decrypts, and wraps the plaintext as BSD{...} — can also encrypt a message with the matching public key.
RSA	Casseur RSA	Same idea, but you're given the public key (n, e) and have to break it: factor n into p × q, compute φ(n), then derive the private key d to decrypt.
RSA	Cadenas RSA	A narrative animation of Alice encrypting a message with Bob's public key (n, e), sending it past an eavesdropper (Ève), and Bob decrypting it with his private key d. You supply p, q, e directly and can switch between chiffrer/déchiffrer.
Empreintes	Empreintes SHA-256	See below.

All the RSA here is "textbook RSA" done by hand (trial division to factor n, extended Euclid for the modular inverse, repeated multiplication for m^e mod n) rather than a real cryptographic library — intentionally slow and transparent, with small bounds (n ≤ 99 999 for Cadenas RSA, n ≤ 10^12 for the two RSA-cracking tabs) so the brute-force steps stay fast enough to animate.

Cadenas RSA tab, in detail

This tab is the "story" version of RSA: Alice, Bob and an eavesdropper Ève, with a little animated lock (cadenas) travelling between them. Unlike Flag RSA/Casseur RSA (where you're handed n and have to factor it), here you choose the keys directly.

Keys. Three fields, cycled with TAB (texte → p → q → e → texte):

p, q — two distinct prime numbers; n = p × q must be > 25 (so every letter A–Z has a code) and ≤ 99 999 (CAD_MAX_N), because d is found by trying d = 1, 2, 3… one at a time until e × d ≡ 1 (mod φ(n)) — a real brute-force loop, kept fast by capping n.
e — the public exponent; must satisfy 2 ≤ e < φ(n) and share no common factor with φ(n) = (p-1)(q-1).

Whenever the three are valid, the app shows you both keys at once: the public key (n, e) and the private key d — this tab is for seeing how the keys relate, not for keeping d secret.

Input, and the two things you can type. Press the mode button to switch between CHIFFRER (encrypt) and DÉCHIFFRER (decrypt), then type into the text field:

A plain word (letters A–Z) to encrypt. Each letter is mapped to a number 1–26 (A=1 … Z=26), then raised to e mod n one block at a time. The result you get back starts with M: followed by the space-separated encrypted blocks, e.g. M: 12045 998 ... — copy that.
That same M: ... string, pasted back in while in DÉCHIFFRER mode: the app recognizes the M: prefix, raises each block to d mod n, and maps the numbers back to letters.
Or just raw numbers (any length, separated by anything non-numeric), in either mode, treated as individual blocks to encrypt/decrypt directly — each block must stay smaller than n. Spaces and punctuation in the input are copied through unchanged.

The animation, once you press Enter, plays one block at a time (about 4.5s each, after a 2.5s intro): Alice picks the public key, the message block is locked and shown going through m^e mod n = c, the locked box travels across to Bob while Ève (who only ever sees the box, never the private key) looks on, and finally Bob unlocks it with d to reveal the result. Press Enter again to skip straight to the full result if you don't want to wait block by block.


Empreintes SHA-256 tab, in detail

Four sous-modes, cycled with TAB:

texte — SHA-256 of whatever you type.
fichier — SHA-256 of a file on disk (type its path).
comparer — compares the SHA-256 of two files (chemin1 | chemin2).
bonus — cracks a password from its SHA-256 digest, format HASH | LONGUEUR | ALPHABET (or just HASH, which defaults to 4 uppercase letters A–Z).

Auto-crack in "texte" mode: if what you paste into the plain texte field is itself a 64-character hex SHA-256 digest, the app doesn't just re-hash that string — it automatically tries to crack it as a password, without needing to switch to "bonus":

it tries lengths 1 to 6, across digits, lowercase, uppercase, and their combinations (0-9, A-Z, a-z, A-Z0-9, a-z0-9, A-Za-z, A-Za-z0-9);
it checks the smallest, cheapest search spaces first and stops at the first match;
it's capped at ~40 million attempts total (a few seconds, up to ~20s worst case) so it doesn't freeze the app — this comfortably covers passwords up to 5 letters (single case) or 6 digits, but not longer/mixed-alphabet ones.

Controls (general)
TAB — move between fields; on the SHA-256 tab, cycles the sous-mode instead.
ENTER — launch the animation, or skip straight to the end if one is already playing.
↑ / ↓ — adjust the César shift, Vigenère key-length guess, etc. (where applicable).
Ctrl+A / Ctrl+C / Ctrl+V — select all / copy / paste in the active field.
F1 or the menu button (top-left) — switch tabs.
Buttons appear contextually for copying the key/result, pasting long text, running a forced brute-force pass, or switching chiffrer/déchiffrer on tabs that support it.


<img width="1400" height="960" alt="image" src="https://github.com/user-attachments/assets/d5555992-395e-4005-8e71-5cd71724452e" />

<img width="1403" height="973" alt="image" src="https://github.com/user-attachments/assets/da5ea231-ca7e-4a8c-82bd-e4cf59281320" />


## Lancement
```
python cryptobox_interface.py
```
Ouvrir le menu (F1) puis choisir **L'interro**.

## Fichiers

| Fichier | Rôle dans L'interro |
|---|---|
| `cryptobox_interro.py` | scores, suspects et clés, affichage de l'enquête, export du rapport |
| `cryptobox_interface.py` | champs TRACE et DOSSIER, clavier, souris, glisser-déposer, boutons |
| `cryptobox_fonctions.py` | chiffrement de Vigenère et nettoyage des clés |

## Utilisation
1. Donner l'image de la **trace** et le **dossier** des empreintes : bouton CHOISIR, glisser-déposer ou chemin collé.
2. Appuyer sur **ENTRÉE**.

| Sous-mode (F2 ou clic) | Ce qu'il fait |
|---|---|
| ENQUÊTE | compare, désigne le coupable, déchiffre le message et affiche le code. La zone du bas accepte un autre message chiffré. |
| SCORES | affiche tous les suspects avec leur score, classés à la fin |
| VIGENÈRE | déchiffre avec une clé saisie : `CLE` ou `CLE \| message` |

## Fonctionnement

### 1. Suspects et clés
Chaque image du dossier est un suspect. Sa clé vient du nom du fichier (`LAVANDE.png` ou `team10_LAVANDE.png`) ou d'un fichier `cles.txt` (`team10.png ; LAVANDE`), qui est prioritaire. La trace est exclue de la liste.

### 2. Score
1. La trace et l'empreinte sont lues en niveaux de gris et réduites de moitié.
2. La trace est tournée de -60° à +60° par pas de 3°, soit 41 angles.
3. Le centre de la trace tournée est cherché dans l'empreinte avec `cv2.matchTemplate` (`TM_CCOEFF_NORMED`).
4. Le score est le meilleur résultat, et l'angle correspondant est conservé.

Les 41 rotations sont calculées une seule fois pour tous les suspects. Le calcul tourne dans un thread, donc la fenêtre ne se fige pas. Une image illisible n'arrête pas les autres comparaisons.

### 3. Coupable
Le meilleur suspect est coupable si son score est strictement supérieur à **0,60**. Sinon la réponse est INCONNU. Entre 0,40 et 0,60, les suspects sont affichés en jaune comme simple repère.

### 4. Déchiffrement
Le message est déchiffré par Vigenère avec la clé du coupable. La clé n'avance que sur les lettres. Le code est le texte qui suit « LE CODE EST ».

### 5. Rapport
Le coupable est montré à côté de la trace, avec un rectangle rouge à l'endroit où elle a été prise. ENREGISTRER README produit `README_scores.md` et `coupable_annote.png` ; COPIER README copie le rapport.

## Tableau des scores

Seuil utilisé : **0,60** (le score doit être strictement supérieur).

| Rang | Suspect | Clé | Score | Meilleur angle | Verdict |
|---:|---|---|---:|---:|---|
| 1 | FRAMBOISE | FRAMBOISE | 0,709 | -39° | **Coupable** |
| 2 | CYPRES | CYPRES | 0,465 | -57° | écarté |
| 3 | POIVRIER | POIVRIER | 0,433 | -9° | écarté |
| 4 | LILAS | LILAS | 0,427 | -15° | écarté |
| 5 | BAMBOU | BAMBOU | 0,422 | -60° | écarté |
| 6 | PIVOINE | PIVOINE | 0,418 | -15° | écarté |
| 7 | CUMIN | CUMIN | 0,417 | -57° | écarté |
| 8 | TULIPE | TULIPE | 0,401 | -24° | écarté |
| 9 | NOYER | NOYER | 0,395 | -6° | écarté |
| 10 | ROMARIN | ROMARIN | 0,393 | -12° | écarté |
| 11 | BOULEAU | BOULEAU | 0,382 | -30° | écarté |
| 12 | MELEZ | MELEZ | 0,367 | -48° | écarté |
| 13 | MELEZE | MELEZE | 0,367 | -48° | écarté |
| 14 | GLYCINE | GLYCINE | 0,365 | -24° | écarté |
| 15 | GINGEMBRE | GINGEMBRE | 0,365 | -48° | écarté |
| 16 | CORIANDRE | CORIANDRE | 0,355 | -54° | écarté |
| 17 | LAVANDE | LAVANDE | 0,351 | -24° | écarté |
| 18 | CHENE | CHENE | 0,350 | -27° | écarté |
| 19 | MIMOSA | MIMOSA | 0,338 | -42° | écarté |
| 20 | BASILIC | BASILIC | 0,325 | -24° | écarté |
| 21 | ERABLE | ERABLE | 0,323 | -24° | écarté |
| 22 | SAPIN | SAPIN | 0,321 | -36° | écarté |
| 23 | SEQUOIA | SEQUOIA | 0,318 | -42° | écarté |
| 24 | PIMENT | PIMENT | 0,316 | -24° | écarté |
| 25 | SAFRAN | SAFRAN | 0,316 | -9° | écarté |
| 26 | MUSCADE | MUSCADE | 0,313 | -27° | écarté |
| 27 | TILLEUL | TILLEUL | 0,313 | -57° | écarté |
| 28 | JASMIN | JASMIN | 0,312 | -6° | écarté |
| 29 | CERISIER | CERISIER | 0,310 | -27° | écarté |
| 30 | AMANDE | AMANDE | 0,310 | -60° | écarté |
| 31 | FIGUIER | FIGUIER | 0,310 | -27° | écarté |
| 32 | PEUPLIER | PEUPLIER | 0,297 | -12° | écarté |
| 33 | EBENE | EBENE | 0,272 | -33° | écarté |
| 34 | ORCHIDEE | ORCHIDEE | 0,269 | -3° | écarté |
| 35 | ACACIA | ACACIA | 0,267 | -30° | écarté |
| 36 | ANIS | ANIS | 0,265 | -12° | écarté |
| 37 | PLATANE | PLATANE | 0,261 | -18° | écarté |
| 38 | FUSAIN | FUSAIN | 0,255 | -6° | écarté |
| 39 | MENTHE | MENTHE | 0,249 | -27° | écarté |
| 40 | VANILLE | VANILLE | 0,246 | -18° | écarté |
| 41 | TAMARIN | TAMARIN | 0,237 | -36° | écarté |
| 42 | NOISETTE | NOISETTE | 0,233 | -15° | écarté |
| 43 | PECHER | PECHER | 0,227 | -30° | écarté |
| 44 | COTON | COTON | 0,226 | -12° | écarté |
| 45 | CANNELLE | CANNELLE | 0,225 | -15° | écarté |
| 46 | ORANGER | ORANGER | 0,206 | -3° | écarté |
| 47 | MYRTILLE | MYRTILLE | 0,201 | -15° | écarté |
| 48 | OLIVIER | OLIVIER | 0,193 | -9° | écarté |
| 49 | CITRON | CITRON | 0,139 | -9° | écarté |

## Coupable trouvé

**FRAMBOISE**, avec un score de **0,709**. C'est le seul suspect au-dessus du seuil. Sa clé Vigenère est **FRAMBOISE**.

Message déchiffré :

> CHIFFRER, C'EST BIEN. REVISER, C'EST MIEUX. LE SUJET RESTE DANS MON TIROIR. LE CODE EST CORNICHON.

Code : **CORNICHON**, réponse : `BSD{CORNICHON}`

## Piège rencontré

Nous n'avons pas eu de faux doigt, puisqu'un score dépasse le seuil.

Le candidat au rôle de faux jumeau est **CYPRES**, deuxième avec **0,465**. Son score est plus bas que celui du coupable, mais il n'en est pas vraiment proche : il y a 0,244 d'écart avec FRAMBOISE et il reste 0,135 sous le seuil. Le résultat n'est donc pas ambigu.

On remarque aussi que plusieurs empreintes obtiennent autour de 0,40 à 0,47 sans être celle du coupable. Un score qui arrive deuxième, ou qui semble « assez haut », ne suffit pas : il faut le comparer au seuil.


For the empreintes of other teams we take theme from the drive our classmates create but the images are under the name of the key without the team number   "CLE.png". So, we worked without knowing the team just the key is enough. the drive only has 49 images (not all teams are there) so we just compared it with those 49 images and had the score of themes.
We had a little problem with the interface to make it functioning with animation and make it visible and pretty and show every result .  


<img width="1405" height="932" alt="image" src="https://github.com/user-attachments/assets/2b548668-8975-4ca4-b0ba-c1ace0f91662" />
<img width="1392" height="915" alt="image" src="https://github.com/user-attachments/assets/ef63a633-6f1e-4cb7-b95d-d3f16edaa8c5" />
<img width="440" height="560" alt="image" src="https://github.com/user-attachments/assets/0da54a27-c637-4700-97df-efd7caf1805a" />


