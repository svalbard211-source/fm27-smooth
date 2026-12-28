# FM27 Smooth

**Des matchs 3D plus fluides dans Football Manager 27, sur le PC que tu as déjà.**

Le programme allège ce que FM27 dessine pendant un match (projecteurs, reflets, ombres, pelouse, public lointain), choisit des réglages pour ta carte graphique et ton écran, et peut tout remettre comme avant.

## Mesuré

Un seul PC pour l'instant : Radeon 780M (puce graphique intégrée au processeur), Ryzen 7 8845HS, toujours la même rediffusion. Ce sont de vraies images, pas des images générées.

| Réglage | Sortie | Calcul 3D | Images par seconde |
| --- | --- | --- | --- |
| Fichiers du jeu avec seulement le public allégé | 4K | 50 % | 34-37 |
| Profil `quality` | 4K | 50 % | 48-49 |
| Profil `fast` | 4K | 50 % | 83-86 |
| Profil `fast` | 1440p | 75 % | 94-97 |

Tes chiffres seront différents. Aucune autre carte n'a encore été mesurée : [donne les tiens](../../issues).

**Ce que tu perds.** `quality` : les ombres sur le public, une partie des spectateurs, les brins d'herbe au loin. `fast` : aussi les reflets, les ombres douces et un peu de contraste sur la pelouse. Le match lui-même (résultats, tactique, sauvegarde) n'est pas touché.

## Installer

1. Sauvegarde et ferme Football Manager.
2. Télécharge **[FM27-Smooth.exe](../../releases/latest)** (sous *Assets*) et ouvre-le. Si Windows affiche « Windows a protégé votre ordinateur », clique sur **Informations complémentaires**, puis **Exécuter quand même** : le programme n'est pas signé.
3. Tape **1**, puis Entrée.
4. Dans les préférences du jeu, mets la qualité graphique sur **Custom** et les images par seconde sur **Automatic**.

S'il te demande de choisir Custom d'abord, fais l'étape 4, ferme le jeu et reprends à l'étape 2.

## L'adapter à ton PC

Joue un match et regarde le nombre d'images par seconde (Steam peut l'afficher). Rouvre FM27 Smooth, tape **2** et donne ce nombre. Il le compare à la fréquence de ton écran, puis avance d'un cran : plus léger si c'est trop lent, plus net s'il reste de la marge. Recommence jusqu'à ce qu'il n'y ait plus rien à changer.

## Revenir en arrière

Ferme le jeu, ouvre FM27 Smooth, tape **3**. Les fichiers d'origine reviennent, contrôlés octet par octet.

Tu peux aussi passer par Steam : clic droit sur le jeu > **Propriétés** > **Fichiers installés** > **Vérifier l'intégrité des fichiers du jeu**.

## Avant de commencer

- **Le programme modifie les fichiers du jeu sur ton PC.** Il n'est pas officiel, et le contrat de licence du jeu peut l'interdire. C'est ton choix et ton risque.
- **Après une mise à jour du jeu**, réinstalle. Si la mise à jour a trop changé les fichiers, le programme s'arrête sans rien écrire.
- **Les autres mods** qui remplacent les mêmes fichiers (packs de stades ou de public, par exemple) ne se mélangent pas avec lui : il refuse plutôt que de les écraser.
- Windows et version Steam seulement. Testé avec la version de FM27 construite sur Unity 6000.3.18f1.
- Aucun fichier du jeu n'est dans ce dépôt. Le programme modifie seulement la copie que tu possèdes. Il n'envoie rien sur Internet.

Licence MIT. Sans lien avec Sports Interactive ni SEGA.

[English version](README.md)
