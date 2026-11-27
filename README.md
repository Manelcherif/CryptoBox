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

