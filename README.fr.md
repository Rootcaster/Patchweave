<p align="center"><img src="patchweave/patchweave.svg" width="96" alt=""></p>

# Patchweave

[English](README.md) · **Français** · [Deutsch](README.de.md)

[Site](https://rootcaster.github.io/Patchweave/) · [Télécharger](https://github.com/Rootcaster/Patchweave/releases)

Patchweave pose **tes propres images sur les vêtements de tes mods Final Fantasy XIV** : un logo sur une chemise, un dessin sur une manche, un écusson sur une veste. Donne-lui un fichier image, fais-le glisser sur le vêtement, et il crée un nouveau pack Penumbra (`.pmp`) avec toutes les tailles de ton corps. Pas besoin de Blender ni de connaissances en 3D.

> [!WARNING]
> **Encore en développement, avec des bugs.** Regarde le résultat en mouvement avant de l’utiliser.
>
> Si une image s’affiche mal, [envoie-moi le lien du mod](https://github.com/Rootcaster/Patchweave/issues/new?template=mod.yml). Donne le lien de sa page, pas le fichier.

## Ce qu’il te faut

- Final Fantasy XIV et [Penumbra](https://github.com/xivdev/Penumbra).
- Un **vêtement moddé** : un fichier `.pmp`, `.ttmp2` ou `.zip`, ou un mod déjà installé dans Penumbra. Pour décorer un vêtement du jeu, adapte-le d’abord à ton corps avec [Gearweave](https://github.com/Rootcaster/Gearweave), puis ouvre le pack obtenu.
- Une image : PNG, JPEG, WebP, BMP ou GIF. Un PNG garde son fond transparent ; un JPEG est un rectangle plein.

Patchweave ne contient aucun mod, aucun corps et aucun fichier du jeu.

## Installer

Télécharge la dernière version sur la [page des versions](https://github.com/Rootcaster/Patchweave/releases/latest) :

| Système | Fichier |
|---|---|
| Windows | `Patchweave.exe` |
| Linux | `Patchweave-x86_64.AppImage` ou `Patchweave.flatpak` |

Le programme Windows n’est pas signé : SmartScreen peut afficher un avertissement.

## Poser une image sur un vêtement

1. **Premier lancement.** Vérifie les deux dossiers trouvés par Patchweave : tes mods Penumbra et le jeu.
2. **Ouvre un mod**, puis choisis le corps avec lequel tu joues. Seuls les corps de ce mod sont proposés.
3. **Choisis le vêtement.**
4. **Ajoute une image**, ou dépose le fichier dans la fenêtre. Fais-la glisser sur le vêtement. Un coin change sa taille, la poignée ronde la tourne, et un clic sur le tissu l’y amène.
5. **Regarde-la** de tous les côtés, sur les autres tailles et avec une animation.
6. **Exporte le pack** et importe-le dans Penumbra. Active-le à la place du mod d’origine, ou donne-lui une priorité plus haute.

Dans Penumbra, le groupe **Images** a une case par image. Les autres options du mod sont toujours là.

## Réglages d’une image

- **Taille** de 1 à 80 cm, rotation, opacité, miroir.
- **Finition** : tissu, brodé mat, vinyle brillant ou métallisé.
- **Relief du tissu** : les côtes, les coutures et les plis se voient plus ou moins à travers l’image. À 0 %, elle est lisse, comme une impression.
- **Les bords nets** conviennent aux logos et aux dessins. **Les bords doux** gardent les lueurs et les contours flous, mais peuvent mal s’afficher devant l’eau ou certains effets.
- **Seulement sur le tissu sous son centre** : laisse de côté les boutons, les sangles et les cols.
- Duplique une image, copie-la de l’autre côté, telle quelle ou en miroir, ou mets-la devant les autres. Un projet contient jusqu’à 24 images.

Tu peux tout annuler, et tes projets s’enregistrent tout seuls.

## Limites

- Un corps à la fois, avec toutes ses tailles.
- Une image ne prend pas la teinture : elle garde ses couleurs quelle que soit celle du vêtement.
- Près d’une manche, une image peut passer du torse à la manche si les deux sont le même tissu. Réduis-la ou déplace-la.
- Le jeu limite le nombre de matières d’un vêtement. S’il y a trop d’images dessus, Patchweave te le dit.
- Un pack créé par Patchweave se rouvre, mais ses images ne se modifient que dans leur projet d’origine.
- Les réglages annexes des mods TexTools (fichiers `.meta` d’un `.ttmp2`) ne sont pas repris. S’il manque quelque chose, importe le mod dans Penumbra et ouvre-le depuis là.

Le mod d’origine n’est jamais modifié, et un pack existant n’est jamais écrasé. Tout se passe sur ton ordinateur. Aucun de tes fichiers n’en sort. Une fois par jour, Patchweave demande à GitHub s’il existe une nouvelle version : tu peux le désactiver dans les réglages. Le Flatpak n’a pas accès à internet, il ne le demande donc jamais.

## Lancer depuis le code source

Python 3.12 ou plus récent :

```bash
pip install -r requirements.txt
python -m patchweave
```

Ce qui change à chaque version : [CHANGELOG.md](CHANGELOG.md) (en anglais).

## Respecter les auteurs

Le pack contient les fichiers du mod d’origine. Garde-le pour toi, sauf si son auteur autorise le partage. C’est pareil pour les images : prends les tiennes, ou celles que tu as le droit d’utiliser.

## Transparence

Patchweave est fait en vibe coding, avec Claude et Codex.

## Licence

[MIT](LICENSE), © 2026 RootCaster. Python, NumPy, PyOpenGL, Pillow et Qt for Python (LGPL) ont chacun leur licence.

Projet de fan, sans lien avec Square Enix, Penumbra ou les auteurs des mods. FINAL FANTASY XIV © SQUARE ENIX.
