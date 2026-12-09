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
