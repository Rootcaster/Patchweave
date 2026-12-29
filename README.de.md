<p align="center"><img src="patchweave/patchweave.svg" width="96" alt=""></p>

# Patchweave

[English](README.md) · [Français](README.fr.md) · **Deutsch**

[Website](https://rootcaster.github.io/Patchweave/) · [Herunterladen](https://github.com/Rootcaster/Patchweave/releases)

Patchweave setzt **deine eigenen Bilder auf die Kleidung deiner Final-Fantasy-XIV-Mods**: ein Logo auf ein Hemd, eine Zeichnung auf einen Ärmel, einen Aufnäher auf eine Jacke. Gib ihm eine Bilddatei, zieh sie auf das Kleidungsstück, und es erstellt ein neues Penumbra-Paket (`.pmp`) mit allen Größen deines Körpers. Du brauchst weder Blender noch 3D-Kenntnisse.

> [!WARNING]
> **Noch in Entwicklung, mit Fehlern.** Sieh dir das Ergebnis in Bewegung an, bevor du es benutzt.
>
> Wenn ein Bild falsch aussieht, [schick mir den Link zum Mod](https://github.com/Rootcaster/Patchweave/issues/new?template=mod.yml). Gib den Link zu seiner Seite an, nicht die Datei.

## Was du brauchst

- Final Fantasy XIV und [Penumbra](https://github.com/xivdev/Penumbra).
- Ein **gemoddetes Kleidungsstück**: eine `.pmp`-, `.ttmp2`- oder `.zip`-Datei oder ein Mod, der schon in Penumbra installiert ist. Kleidung aus dem Spiel passt du zuerst mit [Gearweave](https://github.com/Rootcaster/Gearweave) an deinen Körper an und öffnest dann das erstellte Paket.
- Ein Bild: PNG, JPEG, WebP, BMP oder GIF. Ein PNG behält seinen transparenten Hintergrund; ein JPEG ist ein volles Rechteck.

Patchweave enthält keinen Mod, keinen Körper und keine Spieldatei.

## Installieren

Lade die neueste Version von der [Release-Seite](https://github.com/Rootcaster/Patchweave/releases/latest) herunter:

| System | Datei |
|---|---|
| Windows | `Patchweave.exe` |
| Linux | `Patchweave-x86_64.AppImage` oder `Patchweave.flatpak` |

Das Windows-Programm ist nicht signiert: SmartScreen zeigt eventuell eine Warnung.

## Ein Bild auf ein Kleidungsstück setzen

1. **Erster Start.** Prüfe die beiden Ordner, die Patchweave gefunden hat: deine Penumbra-Mods und das Spiel.
2. **Öffne einen Mod** und wähle den Körper, mit dem du spielst. Nur die Körper dieses Mods werden angeboten.
3. **Wähle das Kleidungsstück.**
4. **Füge ein Bild hinzu** oder zieh die Datei ins Fenster. Zieh es auf das Kleidungsstück. Eine Ecke ändert die Größe, der runde Griff dreht es, und ein Klick auf den Stoff setzt es dorthin.
5. **Sieh es dir an**: von allen Seiten, in den anderen Größen und mit einer Animation.
6. **Exportiere das Paket** und importiere es in Penumbra. Aktiviere es anstelle des ursprünglichen Mods oder gib ihm eine höhere Priorität.

In Penumbra hat die Gruppe **Bilder** ein Häkchen pro Bild. Die übrigen Optionen des Mods sind weiterhin da.

## Einstellungen eines Bildes

- **Größe** von 1 bis 80 cm, Drehung, Deckkraft, Spiegelung.
- **Oberfläche**: Stoff, matte Stickerei, glänzendes Vinyl oder metallisch.
- **Stoffstruktur**: wie stark Rippen, Nähte und Falten durch das Bild zu sehen sind. Bei 0 % wirkt es glatt, wie ein Druck.
- **Scharfe Kanten** passen zu Logos und Zeichnungen. **Weiche Kanten** erhalten Leuchten und unscharfe Umrisse, können aber vor Wasser oder manchen Effekten falsch aussehen.
- **Nur auf dem Stoff unter der Bildmitte**: lässt Knöpfe, Riemen und Kragen aus.
- Dupliziere ein Bild, kopiere es unverändert oder gespiegelt auf die andere Seite oder leg es vor die anderen. Ein Projekt enthält bis zu 24 Bilder.

Alles lässt sich rückgängig machen, und deine Projekte werden von selbst gespeichert.

## Grenzen

- Ein Körper auf einmal, mit allen seinen Größen.
- Ein Bild nimmt keine Färbung an: Es behält seine Farben, egal wie das Kleidungsstück gefärbt ist.
- In der Nähe eines Ärmels kann ein Bild vom Oberkörper auf den Ärmel laufen, wenn beide aus demselben Stoff sind. Verkleinere oder verschiebe es.
- Das Spiel begrenzt die Zahl der Materialien eines Kleidungsstücks. Sind zu viele Bilder darauf, sagt Patchweave es dir.
- Ein von Patchweave erstelltes Paket lässt sich wieder öffnen, seine Bilder ändern sich aber nur im ursprünglichen Projekt.
- Die Zusatzeinstellungen von TexTools-Mods (`.meta`-Dateien in einer `.ttmp2`) werden nicht übernommen. Wenn etwas fehlt, importiere den Mod in Penumbra und öffne ihn von dort.

Der ursprüngliche Mod wird nie verändert, und ein vorhandenes Paket wird nie überschrieben. Alles läuft auf deinem Computer. Keine deiner Dateien verlässt ihn. Einmal am Tag fragt Patchweave bei GitHub nach einer neuen Version: Das kannst du in den Einstellungen abschalten. Das Flatpak hat keinen Internetzugang und fragt daher nie.

## Aus dem Quellcode starten

Python 3.12 oder neuer:

```bash
pip install -r requirements.txt
python -m patchweave
```

Was sich in jeder Version ändert: [CHANGELOG.md](CHANGELOG.md) (auf Englisch).

## Respekt vor den Autoren

Das Paket enthält die Dateien des ursprünglichen Mods. Behalte es für dich, außer sein Autor erlaubt das Teilen. Dasselbe gilt für die Bilder: Nimm deine eigenen oder solche, die du verwenden darfst.

## Transparenz

Patchweave entsteht durch Vibe Coding, mit Claude und Codex.

## Lizenz

[MIT](LICENSE), © 2026 RootCaster. Python, NumPy, PyOpenGL, Pillow und Qt for Python (LGPL) haben jeweils ihre eigene Lizenz.

Fanprojekt, nicht verbunden mit Square Enix, Penumbra oder den Autoren der Mods. FINAL FANTASY XIV © SQUARE ENIX.
