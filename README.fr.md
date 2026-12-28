<p align="center"><img src="docs/banner.jpg" alt="FM27 Smooth"></p>

[Télécharger](../../releases/latest) · [English](README.md) · [Détails techniques (en anglais)](docs/DETAILS.md)

FM27 Smooth rend les matchs 3D de Football Manager 27 plus fluides. C'est un petit script qui modifie les fichiers graphiques du jeu pour que ton PC ait moins de choses à dessiner pendant un match. Il choisit les réglages selon ta carte graphique et ton écran, et il peut remettre les fichiers d'origine.

Pour l'instant je ne l'ai mesuré que sur un seul PC, un mini PC sans vraie carte graphique (Radeon 780M, Ryzen 7 8845HS, écran 160 Hz). Toujours la même rediffusion d'un match de nuit, tribunes pleines, sans images générées :

| | Avant | Après |
| --- | --- | --- |
| 4K | 10 images/s (High) | environ 160 images/s |
| 1080p | 58 images/s (Custom, déjà baissé) | 164 images/s |

En 4K, le match est calculé en demi-résolution puis agrandi, et une bonne partie du gain vient de là. En 1080p il reste en pleine résolution.

L'image y perd, il faut le savoir. Sur une puce lente comme celle-ci, les tribunes sont plus plates et plus claires, les contours sont moins propres (ça se voit sur les escaliers) et en 4K le texte des panneaux de pub devient flou. Les cartes plus rapides gardent mieux l'image d'origine. Si tu l'essaies, [dis-moi ce que ça donne](../../issues/new/choose), j'aimerais avoir des chiffres d'autres PC.

## Installer sur Windows

1. Ferme le jeu.
2. Télécharge `FM27-Smooth-Windows.zip` dans la [dernière version](../../releases/latest) et extrais-le.
3. Ouvre `Turn on` dans le dossier extrait et attends quelques minutes.

Il faut environ 600 Mo de place, parce qu'il garde une copie des fichiers d'origine.

Pour l'enlever, ferme le jeu et ouvre `Turn off`. Si tu n'as plus le dossier, « Vérifier l'intégrité des fichiers du jeu » dans Steam remet aussi les fichiers du jeu.

Si tu veux une image plus nette ou un peu plus de vitesse, change Render Scale dans les préférences du jeu. Après une mise à jour du jeu, relance `Turn on`.

## Mac

Il y a une version Mac, mais personne ne l'a encore essayée avec le jeu, donc attends-toi à des surprises. Il te faut [Python](https://www.python.org/downloads/), ensuite c'est pareil avec `FM27-Smooth-Mac.zip`. macOS va sûrement le bloquer la première fois : Réglages Système > Confidentialité et sécurité > Ouvrir quand même. Le gain devrait être plus petit que sur Windows.

## À savoir avant

- Ce n'est pas officiel et ça modifie les fichiers du jeu, ce que le contrat de licence peut interdire. À toi de voir.
- Ça ne touche pas à tes sauvegardes, à ta tactique ni aux résultats.
- Ça ne se mélange pas avec les mods qui remplacent les mêmes fichiers, comme certains packs de stades ou de public. S'il tombe sur un fichier qu'il ne connaît pas, il s'arrête et laisse le jeu comme il est.
- Windows peut afficher un avertissement parce que les scripts ne sont pas signés. C'est du Python lisible, et le zip est fabriqué par GitHub à partir de ce code. Si ton antivirus donne le nom d'une vraie menace, ne passe pas outre et [ouvre un ticket](../../issues/new/choose).
- C'est fait pour la version Steam. Epic devrait marcher aussi, mais je n'ai pas essayé.

Le code a été écrit en grande partie avec Claude, une IA, et testé sur des copies des vrais fichiers du jeu.

Licence MIT. Aucun lien avec Sports Interactive ni SEGA.
