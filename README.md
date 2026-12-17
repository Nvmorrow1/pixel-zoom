# Pixel art gallery

A small site for sharing high-resolution pixel art in albums. Visitors pick an album, then open any piece in a Google Maps–style viewer: scroll, pinch or double-tap to zoom up to 64×, drag to pan, and use the minimap to jump around. Pixels stay crisp squares at every zoom level.

**Publishing is just uploading files.** Each folder in `art/` is an album. Drop PNGs into it and the site rebuilds itself. There's no list to edit and nothing to install.

```
site.txt                          site title and description
art/
  islands/                        an album (the folder name is its link: #islands)
    album.txt                     album title and description (optional)
    island.png                    a piece
    island.txt                    title and description for island.png (optional)
    archipelago.png               a piece; with no .txt its title is "Archipelago"
  more-islands/
    album.txt
    ...
index.html                        the gallery and zoom viewer
.github/workflows/deploy.yml      rebuilds and publishes the site on every change
.github/scripts/build_gallery.py  scans art/, checks for mistakes, builds the site
```

## One-time setup

1. Create a new repository on GitHub (for example `pixel-art`). On a free account it must be public for Pages to work.
2. Upload everything in this folder. In the web UI, choose **Add file → Upload files** and drag the folder contents in. The `.github` folder is hidden on some computers. Make sure it comes along, because it's what builds the site.
3. Go to **Settings → Pages**. Under **Build and deployment**, set **Source** to **GitHub Actions**.
4. Open the **Actions** tab. If the first run happened before step 3 and failed, open it and click **Re-run all jobs**.
5. After a minute or two the site is live at `https://YOUR-USERNAME.github.io/pixel-art/`.

Then edit `site.txt` with your own title, and delete the sample albums.

## Publishing

All of this works on github.com. No Git knowledge needed.

**Add a piece to an album:** open the album's folder, choose **Add file → Upload files**, drag in PNGs, and commit. That's it.

**Create an album:** GitHub has no "new folder" button. Instead, open `art/`, choose **Add file → Create new file**, and type `my-album/album.txt` as the name. The slash creates the folder. Fill in the text (below), commit, then upload images into the new folder.

The site updates a minute or two after each commit. The **Actions** tab shows a green check when it's live, or a red ✗ with a plain-English reason if something's wrong.

## The text files

All three use the same simple format: one `Key: value` per line. Every file and every line is optional.

**site.txt** (repository root)
```
Title: Pixel art
Description: Tap any piece to zoom in on the details.
```

**album.txt** (in an album folder)
```
Title: Night markets
Description: Street scenes from a city that never sleeps.
Cover: lantern-alley.png
Order: 1
```
- **Title** defaults to the folder name ("night-markets" → "Night markets").
- **Cover** is the image shown on the album card. It defaults to the newest piece.
- **Order** pins albums to the front, lowest number first. Albums without it follow, most recently updated first.

**<image name>.txt** (next to the image, same name: `lantern-alley.png` → `lantern-alley.txt`)
```
Title: Lantern alley
Description: Every lantern has a different pattern. Zoom in.
Artist: Terry
Date: 2026-12-10
```
- **Title** defaults to the file name ("lantern-alley" → "Lantern alley").
- **Date** defaults to the day the image was first committed. Within an album, newest pieces come first.
- **Scale** controls the 1× cleanup described under "Exporting art". `Scale: 1` publishes the image exactly as uploaded. `Scale: 4` says each art pixel is 4 file pixels wide, for when detection misses it.

A long description can continue onto the next lines. A file with no `Key:` lines at all is read as title on the first line, description on the rest.

## Links

- Album: `https://YOUR-USERNAME.github.io/pixel-art/#night-markets`
- Piece: `https://YOUR-USERNAME.github.io/pixel-art/#night-markets/lantern-alley`

Links come from folder and file names, so renaming a file changes its link. If there's only one album, the site skips the album list and opens it directly.

## Exporting art

- **Use PNG** for RGB art (GIF and WebP also work). JPEG smears pixel edges. JPEGs are shown, but the build warns about them.
- **Use TIFF for CMYK art** to keep the original CMYK numbers. See "CMYK art (TIFF)" below.
- **Export at 1× scale if you can**, one image pixel per art pixel, and the viewer does the scaling. Look for an export setting like *Scale 100%*, *1×* or *Actual size*. Avoid settings that resize by DPI (for example 300 DPI on a 72 DPI canvas). Those enlarge the art by an awkward 4.17× and blur the edges.
- **If art arrives upscaled anyway, the build fixes it.** It detects when each art pixel is drawn as a block of file pixels, either a clean block like 4×4 or a blurred, fractional one like 4.17, and publishes a rebuilt 1× copy. Your original in the repo is never changed. The Actions log lists each image it rebuilt and the scale it found. Clean integer upscales come back pixel-perfect. Blurred ones come back very close, but exporting at 1× is still best. If a piece comes out wrong, add `Scale: 1` to its `.txt` to turn the cleanup off.
- Images up to about 8,000 px on a side work well. The build rejects files over 50 MB, and GitHub blocks anything over 100 MB.
- For big pieces, add a smaller copy named `<name>-thumb.png` (like `lantern-alley-thumb.png`). The gallery uses it for the card, and it isn't shown as a separate piece.
- Stick to letters, numbers and hyphens in file and folder names. They become links.

## CMYK art (TIFF)

Upload a CMYK TIFF like any other image. The build:

1. Converts it to RGB for screens using the TIFF's embedded color profile, the same way Photoshop and Illustrator display it, and publishes it as a PNG.
2. Keeps every pixel's original CMYK value. In the viewer, the pixel inspector shows that exact CMYK, followed by the HEX, RGB and HSB it converts to on screen.

Your TIFF in the repo is never changed. Album cards mark these pieces "CMYK".

**Illustrator export settings** (File → Export → Export As → TIFF):

- **Color Model:** CMYK
- **Resolution:** 72 ppi, for one file pixel per art pixel
- **Anti-aliasing:** None
- **Compression:** LZW
- **Embed ICC Profile:** on. Without it, the CMYK numbers are still exact, but screen colors are approximate and the build warns.

CMYK values are shown as whole percentages. TIFF stores ink in 256 steps, so 50% can come back as 49.8% and display as 50.

## Layered art

A folder inside an album is a **layered piece**. Put one image per layer in it, named in order from bottom to top:

```
art/mountains/
  album.txt
  sunset-town.txt            optional: Title, Description, Artist, Date, Scale (as for an image)
  sunset-town/
    01-sky.png
    02-clouds.png
    03-mountains.png
    04-hills.png
    05-town.png
    06-foreground.png
    layers.txt               optional
```

Everywhere except the viewer's Layers panel, the piece looks like a single image: the build flattens the layers into a `composite.png` for shelves, thumbnails and the plain viewer.

**layers.txt** sets each layer's name, whether it starts shown, its opacity, and its depth, one line per layer from bottom to top. Everything after the file name is optional:

```
# file | name | on/off | opacity | depth
Canvas: 256x160
01-sky.png        | Sky        | on  | 100% | 0
02-clouds.png     | Clouds     | on  | 100% | 0.12
06-foreground.png | Foreground | off | 80%  | 1
```

- **Depth** runs from 0 (farthest) to 1 (nearest) and drives parallax. Left out, depths are spread evenly from back to front.
- **Canvas** is the size of the finished piece in art pixels. Left out, it's the smallest layer. Layers bigger than the canvas are centered on it, and the extra art around the edges shows when parallax shifts them, so a layer never reveals an empty edge.
- Without a layers.txt, the layers are stacked in file-name order and all start shown.

Every layer is cleaned up to 1× at the same scale, and CMYK TIFF layers are converted to RGB. To check the result, the sample album `art/mountains` holds a six-layer scene you can replace with your own.

## What the build checks

Every commit is checked, and the reason shows in the Actions tab:

- Images sitting directly in `art/` instead of an album folder (skipped, with a warning)
- Folders inside albums with no images in them (skipped, with a warning)
- A `layers.txt` line that names a missing file or has a value it can't read (warning)
- Layers that look exported at different scales (rebuilt at one scale, with a warning)
- Non-image files, or JPEGs (warning)
- Files over 50 MB (the build fails, so nothing broken goes live)
- A `.txt` that doesn't match any image name, usually a typo (warning)
- A `Cover:` that doesn't match an image, or an `Order:` that isn't a number (warning)
- Empty album folders (hidden, with a warning)

## Letting others publish

- **Settings → Collaborators → Add people** gives someone write access. They follow the same steps above.
- To approve everything before it goes live, add a branch protection rule (**Settings → Branches**) on `main` that requires a pull request. Collaborators' uploads then wait for your review, and the build checks each one before you merge.
- Write access covers the whole repository, including `index.html`. Pull-request review is the simplest way to keep that in check.

## Things to know

- Anything shown in a browser can be saved by a visitor. If that matters, publish a reduced master and keep originals offline, or add a signature to the art.
- Git keeps every version forever. Deleting an image removes it from the site but not from the repository's history.
- GitHub Pages limits: the published site can be up to 1 GB, with a soft limit of 100 GB of bandwidth a month.

## Experimental features

Experimental features are **off by default**. Each visitor can turn them on under ⚙ → Experimental, and the choice is saved in their browser.

**Sound.** Plays the art as music, synthesized live in the browser with no audio files:

- **Solid color areas** hum a warm, pure tone set by their hue.
- **Detailed areas** (checkers, dots, thin lines) plink. The more intricate the area, the more notes and overtones.
- **The undertone follows zoom,** stepping between in-tune notes as you pinch.
- **Music box mode** reads the view like a score, left to right and back. Higher on screen plays higher notes, and the pixels of each sounding shape light up. Zoomed in, every art pixel is read. **Drift mode** plays the colors more loosely, by chance.
- **Settings:** Mode, Mood (three five-note scales that never clash), Tempo, Volume and an optional Pulse.

Turning Sound on adds a ♪ button to the toolbar. Browsers only allow audio after a tap, so it never starts by itself. On iPhone the ringer switch must be on.

**Layers.** For layered pieces (see [Layered art](#layered-art)), adds a ◫ button that opens the Layers panel:

- **Show and hide** each layer, set its opacity, and pick a layer. Double-tap a layer to show it alone.
- **All, Solo, Build up:** show the layers that are switched on, only the selected one, or the selected one and everything under it. Step through with ◀ ▶ to watch the piece build up.
- **Pixel info** names the layer of the pixel you read, and tapping a pixel selects its layer.
- **Explode** spreads the layers apart in a tilted 3D stack. Drag to turn it (a flick keeps it turning), pinch or scroll to zoom it (double-tap zooms in), move it with two fingers, use Gap to spread it, and tap a layer to select it. While it's open, the zoom controls and keys zoom the stack, and Fit resets it.
- **Parallax** shifts layers by their depth as you pan, including during a flick's glide. Nearer layers slide more. **Focus on selected** makes the selected layer the still one, **Strength** sets how far layers move, and **Use tilt** moves them as you turn or tip a phone or tablet, like its wallpaper parallax, and eases back to center when you hold still. Shifts land on whole screen pixels, so layers glide smoothly and stay crisp.

## Versioning

The site uses [semantic versioning](https://semver.org). The current version is in `VERSION`, and the history is in `CHANGELOG.md`. The ⚙ settings panel shows it, along with the build (the commit it was published from), so you can tell at a glance which version a visitor is seeing.

With each update to the viewer or build, raise the number in `VERSION` and add a line to `CHANGELOG.md`:

- **PATCH** (1.4.0 → 1.4.1) for fixes and tweaks
- **MINOR** (1.4.0 → 1.5.0) for new features
- **MAJOR** (1.4.0 → 2.0.0) for changes to how art is published, such as a new folder layout

Adding or changing art doesn't need a new version. The build ID changes on every publish anyway.

## Previewing locally

```
pip install pillow numpy   # once, for the 1× cleanup
python3 .github/scripts/build_gallery.py --out _site
python3 -m http.server -d _site
```

Then open http://localhost:8000. Run the script without `--out` to only check for problems.

## Viewer controls

| Action | Mouse / trackpad | Touch | Keyboard |
| --- | --- | --- | --- |
| Zoom | Scroll, pinch, double-click (shift: out) | Pinch, double-tap | `+` / `-` |
| Pan | Drag | Drag | Arrow keys |
| Fit / actual size | Fit, 1:1 buttons | Fit, 1:1 buttons | `0` / `1` |
| Pan with momentum | Drag and release (flick) | Flick | |
| Settings | ⚙ button | ⚙ button | `Esc` closes |
| Pixel grid | ⚙ → Pixel grid | ⚙ → Pixel grid | `G` |
| Previous / next piece | ‹ › buttons | ‹ › buttons | `[` / `]` |
| Read a pixel's color | Hover | Tap | |
| Pin a pixel | Click (again to unpin) | Tap | `Esc` unpins |
| Copy a value | Click HEX / RGB / HSB / CMYK | Tap the value | |
| Back to album | ← button | ← button | `Esc` |
| Layers panel (experimental) | ◫ button | ◫ button | `L`; `,` / `.` step; `E` explode; `P` parallax |

The ⚙ settings panel turns **momentum panning** on or off (with Short, Medium, Long or Endless glide; Endless settles into a slow drift that continues until an edge or a touch), shows or hides **pixel info**, and toggles the **pixel grid**. Settings are saved in each visitor's browser. Momentum applies to dragging only; trackpad zoom keeps the device's own momentum. With the system "reduce motion" setting on, panning never glides.

The pixel inspector shows each pixel's position and its color as HEX, RGB, HSB and CMYK, plus alpha for see-through pixels. For CMYK TIFFs, CMYK is the original value from the file. For other images it's a simple conversion without a print profile, so it's marked ≈ and can differ from Photoshop's numbers.
