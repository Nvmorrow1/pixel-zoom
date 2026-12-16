# Changelog

Versions follow [semantic versioning](https://semver.org): **MAJOR.MINOR.PATCH**.

- **MAJOR:** changes that break how you publish, such as a new folder layout or a renamed setting
- **MINOR:** new features
- **PATCH:** fixes and tweaks

The current version is in `VERSION` and shows at the bottom of the viewer's ⚙ settings panel.

## 1.6.0 (2026-12-16)
- Sound (experimental): light and sound are locked together. Highlights are timed from the audio clock, so each flash appears in the frame its note is heard.
- A soft scan glow glides smoothly across the view with the music box, lighting every colored pixel it passes.
- Sounding shapes give a sharp white-hot flash that falls off in about a tenth of a second, with a faint glow along the shape while the note rings.

## 1.5.1 (2026-12-16)
- Sound: the music box and hums now re-check the view on every tick, so they follow any pan, glide or zoom, including momentum, without needing another touch.
- Safari trackpad pinch (iPad and Mac) now zooms the art itself, with a short zoom glide after release, instead of zooming the whole page.

## 1.5.0 (2026-12-16)
- New **Experimental** section in the settings panel. Experimental features are off by default.
- Experimental **Sound**: hear the art. Solid colors hum, detailed areas plink, and zoom moves the undertone through in-tune steps. In Music box mode the view is read like a score, and each sounding shape's pixels light up. Turning it on adds a ♪ button to play and stop. Mode, mood, tempo, volume and an optional pulse live in settings.

## 1.4.1 (2026-12-15)
- Endless glide carries further before settling (Long's slowdown) and drifts about twice as fast (8% of the flick speed, up to 100 px a second).

## 1.4.0 (2026-12-15)
- The settings panel shows the site version and the build it came from.
- Added `VERSION` and this changelog.

## 1.3.1 (2026-12-15)
- Endless glide now eases into a slow drift instead of keeping the full flick speed.

## 1.3.0 (2026-12-15)
- New Endless glide length: a flick keeps drifting until an edge or a touch.
- Fixed: starting a pan while a zoom was still moving (for example, trackpad zoom momentum) made the view jump.

## 1.2.0 (2026-12-15)
- Momentum panning: flick to glide, touch to stop.
- Settings panel (⚙): momentum on/off and glide length, pixel info on/off, pixel grid on/off. Saved per browser.

## 1.1.1 (2026-12-15)
- Smooth panning and zooming on very large images, drawn as tiles with pre-shrunk copies.

## 1.1.0 (2026-12-14)
- Pixel inspector: HEX, RGB, HSB and CMYK for any pixel, with pin and copy.
- Art exported larger than 1× is rebuilt at 1× automatically.
- CMYK TIFF support: converted for screens with the file's color profile, original CMYK shown in the inspector.

## 1.0.0 (2026-12-10)
- Albums from folders, with optional `album.txt` and per-image `.txt` captions.
- Gallery and zoom viewer with minimap, pixel grid and keyboard controls.
- Automatic build and publish to GitHub Pages.
