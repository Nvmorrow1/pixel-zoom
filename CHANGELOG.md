# Changelog

Versions follow [semantic versioning](https://semver.org): **MAJOR.MINOR.PATCH**.

- **MAJOR:** changes that break how you publish, such as a new folder layout or a renamed setting
- **MINOR:** new features
- **PATCH:** fixes and tweaks

The current version is in `VERSION` and shows at the bottom of the viewer's ⚙ settings panel.

## 1.8.0 (2026-12-16)
- Layers, Explode: zoom the exploded stack. Pinch, the scroll wheel, double-tap (shift: out), the − + buttons, the zoom slider and the + − 0 1 keys all zoom it, and two fingers or a sideways scroll move it. Fit and 1:1 reset it. The zoom label shows the stack's zoom while it's exploded. Zooming enlarges the layers themselves, so pixel edges stay sharp.
- Explode: fixed the exploded view covering the top bar and toolbar. The back button, title and zoom controls now stay on top, and the minimap hides while the stack is open.

## 1.7.3 (2026-12-16)
- Layers: the panel now sits on the left, so it no longer overlaps the ⚙ settings panel on the right, and both can be open at once. While it's open, the pixel info card moves beside it, and the exploded view centers in the space to its right. On phones it stays a sheet along the bottom.

## 1.7.2 (2026-12-16)
- Layers: fixed layered pieces not showing on iPad. Each layer used to be copied into its own full-size canvas for the pixel inspector, and the exploded view built ten more, which went past iPad Safari's limit on canvas memory (a ten-layer 1300×1750 piece used about 180 MB). Layers now use only their images: the inspector reads single pixels on demand, and the exploded view shows the layer images directly. Canvas memory for layers is now about 2 MB.
- Layers: if a layer image fails to load, it's skipped instead of blocking the piece, and if none load, the flattened image shows with a message.

## 1.7.1 (2026-12-16)
- Layers, Use tilt: parallax now follows the device's rotation with the gyroscope, like a phone's wallpaper parallax, so turning left and right while holding the device upright moves the layers too. Readings are turned to match the screen's rotation, so an iPad held sideways moves the right way. The view eases back to center when you hold still and re-centers when you rotate the device. Devices without a gyroscope use gravity.

## 1.7.0 (2026-12-16)
- Layered art: a folder inside an album is a piece made of layers, one image per layer, with an optional `layers.txt` for names, starting visibility, opacity, depth and canvas size. The build cleans every layer to 1× at one shared scale and writes a flattened `composite.png` for shelves, thumbnails and the plain viewer.
- Layers (experimental, off by default in ⚙ → Experimental): a ◫ button opens a panel to show, hide and set the opacity of each layer, and to view them All, Solo or Build up while stepping through. Pixel info names a pixel's layer and tapping selects it.
- Explode: the layers spread apart in a tilted 3D stack you can turn with momentum.
- Parallax: layers shift by depth as you pan or tilt, in whole screen pixels so they glide and stay crisp. Layers larger than the canvas supply the edge art that parallax reveals.
- New sample album, Mountains, with a six-layer scene.

## 1.6.0 (2026-12-16)
- Sound (experimental), Music box: rebuilt around a read head. It sweeps the view one pixel column at a time, like a stylus, and reads the whole column the same way everywhere, with no shape detection:
  - the filled heights in the column are a chord (higher on screen is higher in pitch; color nudges each note)
  - a column broken into many short pieces is plucked and strummed; one or two solid runs ring warm
  - only what changed from the last column is struck; anything that carries on, like a horizontal line, is held as one long note
  - empty background is silent
- The light is exactly the column being read, drawn as crisp art pixels, and timed from the audio clock so it matches what you hear.
- The sweep holds its place while you pan or zoom, then moves to the new view once it settles.
- New moods: Moody is now Phrygian dominant, and Dark (Phrygian, minor) is added. Each mood has its own undertones.
- Warmer undertones that step through root, fifth and octave as you zoom.
- Tempo range is much wider: 10 to 600 BPM.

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
