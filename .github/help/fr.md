# Aide

Le premier lancement du jeu après l'installation prend quelques minutes et demande une connexion internet. C'est normal, laisse-le finir.

Après une mise à jour du jeu, rouvre `Install`. Pour enlever le mod, ferme le jeu et ouvre `Uninstall`.

Install ajoute dans le dossier du jeu le mod et BepInEx, le programme qui le charge. Si tu as déjà BepInEx, il garde le tien. Les fichiers du jeu et tes sauvegardes ne sont pas modifiés.

L'intro n'est passée qu'une fois que tu l'as regardée en entier. Si tu veux la garder, ouvre `BepInEx\config\fm27smooth.cfg` dans le dossier du jeu et mets `SkipIntro` à `false`. Avec Continue, le jeu fait toujours les mêmes calculs, donc quand ils sont longs tu ne verras pas beaucoup de différence. Sur mes parties, ça devrait faire gagner 5 à 10 minutes sur une saison entière.

Le mod choisit la résolution de la 3D selon ta carte graphique et ton écran, l'ajuste un peu pendant le match, puis agrandit l'image. Au niveau `Custom`, il utilise ton propre Render Scale. Sur mon PC en 4K, High tourne à 8 à 10 images par seconde avec le jeu d'origine et à 140 à 160 avec le mod, avec la 3D calculée un peu en dessous de la 1080p. Sharper Image n'apparaît pas en `Custom`, ni quand la 3D est déjà en pleine résolution.

Si les tribunes se vident quand tu passes en `Custom` pendant un match, repasse en High. Le jeu le fait aussi sans le mod.

Windows peut afficher un avertissement parce que le mod n'est pas signé, et certains antivirus n'aiment pas BepInEx parce qu'il charge du code dans le jeu. Si le tien donne le nom d'une vraie menace, arrête-toi là et [dis-le moi](https://github.com/svalbard211-source/fm27-smooth/issues/new/choose).

Ça peut se marcher dessus avec d'autres mods qui changent les stades ou le public.

Il ne marche que sur Windows. Ce n'est pas officiel, et la licence du jeu peut l'interdire.

Écrit en grande partie avec Claude. Aucun lien avec Sports Interactive ni SEGA.
