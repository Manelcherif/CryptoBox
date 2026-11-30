CryptoBox
Outil de chiffrement et de déchiffrement avec animation (Python + pygame). Algorithmes : César, Substitution, Transposition, Challenge (3 couches) et, depuis le TP2, Vigenère avec un casseur automatique. Chaque algorithme a son onglet et son animation.
Onglet Vigenère
Lancer l'outil:
Il faut Python 3 et pygame 

pip install pygame

python cryptobox_interface.py

Organisation du code:
cryptobox_fonctions.py	:Toute la logique : algorithmes, casseur, score de lisibilité, plans d'animation. Il n'utilise pas pygame.
cryptobox_interface.py	:Fenêtre pygame : onglets, champs de saisie, dessin, animation. C'est le fichier à lancer.

Utiliser l'interface
.Cliquer sur un onglet pour choisir l'algorithme.
.Taper le texte dans le champ du bas (22 caractères au maximum, 4000 pour le casseur de Vigenère).
.Les onglets à clé ont un champ de clé au-dessus ; TAB passe d'un champ à l'autre.
.Le bouton ⇄ CHIFFRER / ⇄ DÉCHIFFRER change le sens. Quand un résultat est affiché, ce bouton le reprend comme nouveau texte d'entrée.
.ENTRÉE lance l'animation ; un second ENTRÉE la saute.
.↑ / ↓ : décalage de César (1 à 25), ou longueur de clé dans le casseur de Vigenère.
.Ctrl+A sélectionne tout le champ actif, Ctrl+C copie, Ctrl+X coupe, Ctrl+V colle. Ctrl+C copie le résultat s'il est affiché, sinon le champ actif.
.La fenêtre est agrandissable (on la tire ou on la maximise, le contenu suit) et F11 passe en plein écran.
.Une clé invalide fait clignoter le champ en rouge au lieu de lancer l'animation.

Les algorithmes

Tous les algorithmes commencent par normaliser : majuscules, accents retirés (Clé à l'école devient CLE A L'ECOLE). Les espaces, chiffres et ponctuation sont recopiés tels quels. lettres(cle) ne garde que A-Z d'une clé saisie.

César

Chaque lettre est décalée de k positions, avec retour au début de l'alphabet :
CODE
A[(A.index(c) + k) % 26]

Exemple : Bonjour avec k = 3 donne ERQMRXU. Pour déchiffrer sans connaître la clé, voir « Déchiffrement automatique » plus bas.

Substitution

La clé est un alphabet mélangé que l'utilisateur écrit lui-même. Une clé plus courte est complétée par les lettres qui manquent (cle_substitution) : HELLO devient HELOABCDFGIJKMNPQRSTUVWXYZ. Le texte est traduit lettre à lettre avec str.maketrans, et la table est inversée pour déchiffrer.

Exemple avec la clé QWERTYUIOPASDFGHJKLZXCVBNM : BONJOUR donne WGFPGXK.

Transposition par mot-clé
Le texte est écrit ligne par ligne dans une grille dont les colonnes sont les lettres du mot-clé. La dernière ligne est complétée par des X.
Les colonnes sont lues dans l'ordre alphabétique des lettres du mot-clé (ordre_colonnes).

Exemple : BONJOUR avec PORTE (ordre des colonnes : 4, 1, 0, 2, 3) :

P O R T E
B O N J O
U R X X X        lecture : OX + OR + BU + NX + JX  =  OXORBUNXJX

Pour déchiffrer, on calcule la longueur de chaque colonne, on découpe le texte chiffré en colonnes, puis on relit ligne par ligne.

Vigenère

Chaque lettre est décalée de la valeur de la lettre de clé correspondante (A = 0, B = 1, ..., Z = 25). La clé est répétée en boucle, et elle n'avance que sur les lettres : un espace, une virgule ou un chiffre ne consomme pas de lettre de clé.

texte :  A T T A Q U E   A   L ' A U B E
clé   :  C L E C L E C   L   E C L E C L
résultat C E X C B Y G   L   P ' C F F G
CODE
def vigenere(texte, cle, dechiffrer=False):
    t, mot = normaliser(texte), lettres(cle)
    sens = -1 if dechiffrer else 1
    out, i = [], 0
    for c in t:
        if c in A:
            out.append(A[(A.index(c) + sens * A.index(mot[i % len(mot)])) % 26])
            i += 1                      # la clé n'avance que sur une lettre
        else:
            out.append(c)               # espaces, chiffres, ponctuation : recopiés
    return "".join(out)

Tests : clé CLE, ATTAQUE A L'AUBE donne CEXCBYG L P'CFFG ; clé TP, LA CLE, 14H donne EP VAX, 14W.

Déchiffrement automatique de César : le score de lisibilité

Pour casser César, le programme essaie les 25 décalages et note chaque texte avec lisibilite : est-ce que ça ressemble à du français ? Le score additionne trois indices :

la fréquence des lettres (E, A, S sont fréquents ; W et K sont rares), en moyenne de logarithmes ;
la part des paires de lettres courantes en français (ES, LE, EN, DE...) ;
la part du texte qui forme des mots français connus (une liste d'environ 250 mots).

candidats garde les 25 essais avec leur score, ramené entre 0 et 1 pour la jauge de lisibilité. Le meilleur est celui qui est « verrouillé » à la fin de l'animation.

Challenge (3 couches)

Le message intercepté OKZLVKOKVAEK est passé par trois chiffrements. Pour chaque décalage de César testé, couches retire les couches dans l'ordre inverse :

Couche 3 : César. Chaque lettre recule de key.
Couche 2 : substitution. Lettre de la clé vers alphabet (la clé est modifiable dans l'interface).
Couche 1 : transposition. Mot-clé modifiable lui aussi (DOUANE au départ).

Le bourrage X de la dernière ligne de la grille est un bon signe : candidats ajoute un petit bonus au score quand le texte se termine par des X.

Vigenère : le casseur
Principe

Une clé de longueur L revient à chiffrer chaque colonne du texte avec un simple César. En français, la lettre la plus fréquente est le E, donc la lettre la plus fréquente d'une colonne est probablement un E chiffré.

Étapes (casser_vigenere(texte, L))
Garder seulement les lettres du texte chiffré.
Découper en L colonnes : lettres 1, 1+L, 1+2L... dans la colonne 1, lettres 2, 2+L... dans la colonne 2, etc. (lt[c::L] en Python).
Lettre la plus fréquente de chaque colonne (en cas d'égalité, l'ordre alphabétique).
Décalage = cette lettre - E, modulo 26.
Lettre de clé = lettre de rang décalage (A = 0, B = 1...).
Assembler les L lettres : c'est la clé.
CODE:
def lettre_cle(colonne):
    return A[(A.index(lettre_frequente(colonne)) - A.index("E")) % 26]

def casser_vigenere(texte, L):
    return "".join(lettre_cle(col) for col in colonnes_vigenere(texte, L))

La vérification se fait avec vigenere(texte, cle, True) : le texte doit être lisible.

Longueur de clé inconnue

longueur_cle essaie L = 2 à 10 : pour chaque L, elle casse la clé, déchiffre le texte et le note avec lisibilite. La bonne longueur est la plus petite qui donne un texte lisible, car un multiple de la vraie longueur (2L, 3L...) donne aussi un texte lisible. choisir_longueur garde donc la plus petite longueur dont le score est proche du meilleur.

Limites
Il faut un texte français assez long (environ 450 mots). Avec L colonnes, chaque colonne n'a que n / L lettres : si elle est trop courte, la lettre la plus fréquente n'est plus forcément un E.
Le casseur suppose que le texte est en français.
Dans l'interface (onglet « Casseur Vig. »)

Casseur de Vigenère

Au lancement, un texte de démonstration (du français chiffré avec la clé SECRET) est déjà chargé. On peut le remplacer par un texte long, jusqu'à 4000 caractères, avec COLLER UN TEXTE ou Ctrl+V.
Avant le lancement, le texte chiffré en entier est affiché dans une grande zone de lecture.
↑ / ↓ règlent la longueur de clé : auto (essaie 2 à 10), puis 2, 3, 4... jusqu'à 20.
L'animation se déroule en trois temps :
Longueur inconnue (auto) : un tableau avec un essai par ligne (L, clé trouvée, début du texte déchiffré) et la jauge de lisibilité. La longueur retenue est surlignée en vert.
Colonne par colonne : l'histogramme des 26 lettres, la barre la plus haute est la lettre la plus fréquente. En dessous : G (le plus fréquent) - E = 2, puis la lettre de clé. La clé se construit dans la zone de sortie.
Fin : le texte déchiffré en entier occupe toute la fenêtre, avec la clé et le flag BSD{CLE}.
Pour un long texte, on le fait défiler à la molette, avec PgUp / PgDn ou Début / Fin. La barre à droite et lignes 1-12 / 29 indiquent la position.
Deux boutons copient le résultat en entier : COPIER LA CLÉ et COPIER LE TEXTE (le bouton affiche « COPIÉ ! »). Ctrl+C copie aussi le texte déchiffré complet.

<img width="1399" height="924" alt="image" src="https://github.com/user-attachments/assets/3645fd0a-3e29-49a4-a061-46d443be9e33" />

<img width="1401" height="961" alt="image" src="https://github.com/user-attachments/assets/7462f52a-0547-429e-8bba-64b2e7a558d8" />

