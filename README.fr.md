<p align="center"><img src="docs/banner.jpg" alt="FM27 Smooth : des matchs 3D plus fluides sur le PC que tu as déjà"></p>

<p align="center">
  <a href="../../releases/latest"><b>Télécharger</b></a> ·
  <a href="#installer">Installer</a> ·
  <a href="#est-ce-fiable-">Est-ce fiable ?</a> ·
  <a href="docs/DETAILS.md">Fonctionnement (en anglais)</a> ·
  <a href="README.md">English</a>
</p>

FM27 Smooth allège ce que Football Manager 27 dessine pendant un match 3D : projecteurs, reflets, ombres, pelouse, public lointain. Il choisit des réglages pour ta carte graphique et ton écran, et remet tout comme avant quand tu veux.

## Ce que ça donne

Un seul PC pour l'instant : Radeon 780M (puce graphique intégrée au processeur), Ryzen 7 8845HS, écran 160 Hz, toujours la même rediffusion de nuit. Ce sont de vraies images, pas des images générées, avec tout le public.

| Réglage | Sortie | Calcul 3D | Images par seconde |
| --- | --- | --- | --- |
| Avant (seulement le public allégé) | 4K | 50 % | 34-37 |
| Profil `fast` | 4K | 50 % | **environ 160** |

Tes chiffres seront différents. [Donne-les](../../issues/new/choose) : aucun autre ordinateur n'a encore été mesuré, ni aucun match de jour.

**Ce que tu perds.** Avec `quality` : les ombres sur le public et les brins d'herbe au loin. Avec `fast` : aussi les reflets, le halo autour des lumières, un peu de netteté sur les contours et les ombres des projecteurs dans les tribunes (les joueurs gardent la leur). Résultats, tactique et sauvegardes ne sont pas touchés.

## Installer

D'abord, dans les préférences du jeu : qualité graphique **Custom**, anti-aliasing **Disabled**, images par seconde **240**. Puis sauvegarde et ferme Football Manager.

### Windows

1. Télécharge **FM27-Smooth-Windows.zip** depuis la [dernière version](../../releases/latest).
2. Clic droit dessus > **Extraire tout**.
3. Ouvre **FM27 Smooth** dans le dossier extrait, tape **1**, puis Entrée.

Compte quelques minutes, 600 Mo de disque pour les originaux, et environ 1,5 Go de mémoire pendant le travail.

### Mac (expérimental)

Écrit pour la version Mac, mais **pas encore essayé sur un vrai Mac avec le jeu**. Si les fichiers ne sont pas ceux attendus, il s'arrête sans rien changer.

1. Installe [Python](https://www.python.org/downloads/) si ton Mac ne l'a pas.
2. Télécharge **FM27-Smooth-Mac.zip** depuis la [dernière version](../../releases/latest) et ouvre-le.
3. Ouvre **FM27 Smooth**. Si macOS le bloque : **Réglages Système > Confidentialité et sécurité > Ouvrir quand même**.
4. Tape **1**, puis Entrée.

Le gain devrait être plus petit que sur Windows : la pelouse et le public allégés n'existent que pour Windows.

## L'adapter à ton ordinateur

Joue un match et regarde le nombre d'images par seconde (Steam peut l'afficher). Rouvre FM27 Smooth, tape **2** et donne ce nombre. Il avance d'un cran : plus léger si le match est trop lent pour ton écran, plus net s'il reste de la marge. Recommence jusqu'à ce qu'il n'y ait plus rien à changer.

- **Relance le jeu après avoir changé une préférence graphique.** Sinon, les matchs restent plus lents (142 images par seconde sont tombées à 119 dans notre essai).
- **Si l'image paraît coupée en deux quand la caméra bouge**, remets les images par seconde sur **Automatic**. La coupure disparaît, et les matchs sont un peu plus lents.

## Revenir en arrière

Ferme le jeu, ouvre FM27 Smooth, tape **3**. Les fichiers d'origine reviennent, contrôlés octet par octet. Steam peut aussi le faire : clic droit sur le jeu > **Propriétés** > **Fichiers installés** > **Vérifier l'intégrité des fichiers du jeu**.

## Est-ce fiable ?

Tu n'as pas à nous croire sur parole : tout peut être lu et contrôlé.

- **Rien de caché.** Le téléchargement contient des scripts Python lisibles. Sur Windows, il contient aussi Python lui-même, tel que publié et signé par la Python Software Foundation.
- **Pas de droits administrateur, pas d'accès à Internet, rien qui reste ouvert.** Il modifie des fichiers du jeu (21 au plus) et une préférence du jeu, et garde les originaux.
- **Il contrôle avant d'écrire.** Une version du jeu inconnue ou un fichier changé par un autre mod l'arrête. Si une écriture échoue, les fichiers déjà changés sont remis.
- **Fabriqué en public.** GitHub fabrique chaque téléchargement à partir de ce code, contrôle les signatures et l'analyse avec Microsoft Defender. `SHA256SUMS.txt` permet de contrôler ta copie.
- **Un avertissement reste possible.** Windows et macOS préviennent quand un script vient d'Internet sans signature payante. Si ton antivirus nomme une menace, ne passe pas outre : [dis-le](../../issues/new/choose).

Le code a été écrit avec l'aide d'une IA (Claude), puis testé sur des copies des vrais fichiers du jeu. [Comment il est testé](docs/DETAILS.md#tests) (en anglais).

## Bon à savoir

- **Il n'est pas officiel et modifie les fichiers du jeu sur ton ordinateur.** Le contrat de licence du jeu peut l'interdire. C'est ton choix et ton risque.
- **Après une mise à jour du jeu**, réinstalle.
- **Les autres mods** qui remplacent les mêmes fichiers (packs de stades ou de public, par exemple) ne se mélangent pas avec lui.
- Fait pour la version Steam, construite sur Unity 6000.3.18f1. La version Epic Games devrait être trouvée aussi, mais n'a pas été essayée.
- Aucun fichier du jeu n'est dans ce dépôt, et aucun ne doit y être ajouté.

Licence MIT. Sans lien avec Sports Interactive ni SEGA.
