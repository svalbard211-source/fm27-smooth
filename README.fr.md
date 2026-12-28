<p align="center"><img src="docs/banner.jpg" alt="FM27 Smooth : des matchs 3D plus fluides sur le PC que tu as déjà"></p>

<p align="center">
  <a href="../../releases/latest"><b>Télécharger</b></a> ·
  <a href="#installer">Installer</a> ·
  <a href="#est-ce-fiable-">Est-ce fiable ?</a> ·
  <a href="docs/DETAILS.md">Fonctionnement (en anglais)</a> ·
  <a href="README.md">English</a>
</p>

FM27 Smooth allège ce que Football Manager 27 dessine pendant un match 3D : projecteurs, reflets, ombres, pelouse, public lointain. **Un fichier à ouvrir pour l'activer, un autre pour le désactiver. Rien à taper.** Il vise toutes les images que ton écran peut afficher, avec la plus belle image qui le permet.

## Ce que ça donne

Un seul PC pour l'instant : Radeon 780M (puce graphique intégrée au processeur), Ryzen 7 8845HS, écran 160 Hz, toujours la même rediffusion de nuit. Ce sont de vraies images, pas des images générées, avec tout le public.

| Taille d'image | Réglage | Calcul 3D | Images par seconde |
| --- | --- | --- | --- |
| 4K | Jeu d'origine, qualité High | 100 % | 10 |
| 4K | **FM27 Smooth activé**, réglé tout seul (`fast`) | 50 % | **158-160** |
| 1080p | Jeu d'origine, qualité Custom déjà baissée | 100 % | 58 |
| 1080p | **FM27 Smooth activé**, réglé tout seul (`fast`) | 100 % | **164** |
| 1080p | Pareil, profil `balanced` | 100 % | 150 |
| 1080p | Pareil, profil `quality` | 100 % | 66 |

Tes chiffres seront différents. [Donne-les](../../issues/new/choose) : aucun autre ordinateur n'a encore été mesuré, ni aucun match de jour, autre stade ou match en direct.

**Ce que tu perds.** FM27 Smooth échange de la finesse et des ombres contre de la vitesse. Ça dépend de ta carte graphique :

- `quality`, pour les cartes rapides : les ombres sur le public, et les brins d'herbe au loin.
- `balanced` : aussi les reflets et les ombres dans les tribunes, qui paraissent plus claires et plus plates. Les joueurs gardent leur ombre.
- `fast` : aussi un halo plus grossier autour des lumières et des contours moins lisses, ça se voit sur les escaliers. En 4K à 50 %, les tribunes et les textes des panneaux sont nettement moins fins.

Les résultats, la tactique et les sauvegardes ne sont pas touchés.

## Installer

Sauvegarde et ferme d'abord Football Manager. Il n'y a rien à régler dans le jeu.

### Windows

1. Télécharge **FM27-Smooth-Windows.zip** depuis la [dernière version](../../releases/latest).
2. Clic droit dessus > **Extraire tout**.
3. Dans le dossier extrait, ouvre **Turn on** (activer). Compte quelques minutes, il te dit quand c'est fini.

Il garde les fichiers d'origine (600 Mo) et utilise environ 1,5 Go de mémoire pendant le travail.

### Mac (expérimental)

Écrit pour la version Mac, mais **pas encore essayé sur un vrai Mac avec le jeu**. Si les fichiers ne sont pas ceux attendus, il s'arrête sans rien changer.

1. Installe [Python](https://www.python.org/downloads/) si ton Mac ne l'a pas.
2. Télécharge **FM27-Smooth-Mac.zip** depuis la [dernière version](../../releases/latest) et ouvre-le.
3. Ouvre **Turn on** (activer). Si macOS le bloque : **Réglages Système > Confidentialité et sécurité > Ouvrir quand même**.

Le gain devrait être plus petit que sur Windows : la pelouse et le public allégés n'existent que pour Windows.

## Ensuite

- **Plus net ou plus rapide ?** Bouge **Render Scale** dans les préférences du jeu. C'est le seul réglage utile.
- **Le désactiver :** ferme le jeu et ouvre **Turn off** (désactiver). Les fichiers d'origine reviennent, contrôlés octet par octet.
- **Envie de retrouver une bonne partie de l'image d'origine un moment ?** Choisis la qualité **High** dans le jeu, puis **Custom** pour revenir à la fluidité. Sans relancer.
- **Vérifie que Windows utilise toute la vitesse de ton écran :** Paramètres > Système > Affichage > Affichage avancé. FM27 Smooth te prévient si ce n'est pas le cas.
- **Si l'image paraît coupée en deux quand la caméra bouge**, mets les images par seconde sur **Automatic** dans le jeu. La coupure disparaît, et les matchs sont un peu plus lents.

Steam peut aussi remettre les fichiers d'origine : clic droit sur le jeu > **Propriétés** > **Fichiers installés** > **Vérifier l'intégrité des fichiers du jeu**.

## Est-ce fiable ?

Tu n'as pas à nous croire sur parole : tout peut être lu et contrôlé.

- **Rien de caché.** Le téléchargement contient des scripts Python lisibles. Sur Windows, il contient aussi Python lui-même, tel que publié et signé par la Python Software Foundation.
- **Pas de droits administrateur, pas d'accès à Internet, rien qui reste ouvert.** Il modifie des fichiers du jeu (21 au plus) et quatre préférences graphiques du jeu (qualité, anti-aliasing, échelle 3D et images par seconde), et garde les originaux.
- **Il contrôle avant d'écrire.** Une version du jeu inconnue ou un fichier changé par un autre mod l'arrête. Si une écriture échoue, les fichiers déjà changés sont remis.
- **Fabriqué en public.** GitHub fabrique chaque téléchargement à partir de ce code, contrôle les signatures et l'analyse avec Microsoft Defender. `SHA256SUMS.txt` permet de contrôler ta copie.
- **Un avertissement reste possible.** Windows et macOS préviennent quand un script vient d'Internet sans signature payante. Si ton antivirus nomme une menace, ne passe pas outre : [dis-le](../../issues/new/choose).

Le code a été écrit avec l'aide d'une IA (Claude), puis testé sur des copies des vrais fichiers du jeu. [Comment il est testé](docs/DETAILS.md#tests) (en anglais).

## Bon à savoir

- **Il n'est pas officiel et modifie les fichiers du jeu sur ton ordinateur.** Le contrat de licence du jeu peut l'interdire. C'est ton choix et ton risque.
- **Après une mise à jour du jeu**, ouvre de nouveau **Turn on**.
- **Les autres mods** qui remplacent les mêmes fichiers (packs de stades ou de public, par exemple) ne se mélangent pas avec lui.
- Fait pour la version Steam, construite sur Unity 6000.3.18f1. La version Epic Games devrait être trouvée aussi, mais n'a pas été essayée.
- Aucun fichier du jeu n'est dans ce dépôt, et aucun ne doit y être ajouté.

Licence MIT. Sans lien avec Sports Interactive ni SEGA.
