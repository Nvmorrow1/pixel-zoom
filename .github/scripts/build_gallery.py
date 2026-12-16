"""Builds the site from the art/ folder.

Each folder inside art/ is an album. Optional text files add titles:

  site.txt                  Title / Description for the whole site
  art/<album>/album.txt     Title / Description / Cover / Order for an album
  art/<album>/<image>.txt   Title / Description / Artist / Date for one image

A folder inside an album is a layered piece (see the Layers setting in the
viewer). Put one image per layer in it, named in order bottom to top
(01-sky.png, 02-hills.png...), and optionally:

  art/<album>/<piece>.txt          Title / Description / Artist / Date / Scale, as for an image
  art/<album>/<piece>/layers.txt   one line per layer, bottom to top:
                                   file | name | on/off | opacity | depth
                                   plus "Canvas: 256x160" to set the canvas size

Every part after the file name is optional. Depth runs from 0 (farthest) to 1
(nearest) and drives parallax; it's spread evenly when left out. Layers larger
than the canvas are centered on it, and the extra art around the edges is shown
when parallax shifts the layer. The build writes each layer at 1x plus a
flattened composite.png, which is what thumbnails, shelves and the plain viewer
show.

The script scans those folders, writes gallery.json, and copies the site
into an output folder that GitHub Pages serves. It also catches common
upload mistakes and explains them in plain English.

Art exported larger than 1x (each art pixel drawn as a 4x4 or 4.17x4.17 block
of file pixels) is detected and rebuilt at 1x, so the viewer's zoom, grid and
pixel readout match the real art pixels. This needs Pillow and NumPy
(pip install pillow numpy); without them, images are published as uploaded.
Add "Scale: 1" to an image's .txt to skip this, or "Scale: 4" to set it.

  python3 .github/scripts/build_gallery.py            # check only
  python3 .github/scripts/build_gallery.py --out _site # check and build
"""
import argparse
import math
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "art"
IMAGE_EXT = {".png", ".gif", ".webp"}
TIFF_EXT = {".tif", ".tiff"}  # converted to PNG at build; CMYK values kept for the inspector
BLURRY_EXT = {".jpg", ".jpeg"}
WARN_MB, MAX_MB = 25, 50
KEYS = {"title", "description", "cover", "order", "artist", "date", "scale"}
IN_ACTIONS = "GITHUB_ACTIONS" in os.environ

warnings, errors = [], []

try:
    import io
    import numpy as np
    from PIL import Image, ImageCms
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False


def warn(msg):
    warnings.append(msg)


def error(msg):
    errors.append(msg)


def read_info(path):
    """Read a simple text file of 'Key: value' lines.

    Lines that don't start with a known key continue the previous value, so a
    description can run over several lines. A file with no known keys at all
    is read as: first line = title, the rest = description.
    """
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    info, last = {}, None
    for raw in text.splitlines():
        line = raw.strip()
        m = re.match(r"^([A-Za-z]+)\s*:\s*(.*)$", line)
        if m and m.group(1).lower() in KEYS:
            last = m.group(1).lower()
            info[last] = m.group(2).strip()
        elif line and last:
            info[last] = (info[last] + " " + line).strip()
    if not info:
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if lines:
            info["title"] = lines[0]
            if len(lines) > 1:
                info["description"] = " ".join(lines[1:])
    return info


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "item"


def nice_title(stem):
    words = re.sub(r"[-_]+", " ", stem).strip()
    return words[:1].upper() + words[1:] if words else stem


def image_size(path):
    """Width and height from the file header (PNG, GIF, WebP), or None."""
    try:
        with path.open("rb") as f:
            head = f.read(64)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", head[6:10])
        if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            chunk = head[12:16]
            if chunk == b"VP8X":
                w = int.from_bytes(head[24:27], "little") + 1
                h = int.from_bytes(head[27:30], "little") + 1
                return w, h
            if chunk == b"VP8L":
                b = int.from_bytes(head[21:25], "little")
                return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
            if chunk == b"VP8 ":
                w, h = struct.unpack("<HH", head[26:30])
                return w & 0x3FFF, h & 0x3FFF
    except OSError:
        pass
    return None


def added_date(path):
    """Date the file was first committed, falling back to its modified time."""
    try:
        out = subprocess.run(
            ["git", "log", "--diff-filter=A", "--follow", "--format=%cI", "--", str(path.relative_to(ROOT))],
            cwd=ROOT, capture_output=True, text=True, timeout=20,
        ).stdout.split()
        if out:
            return out[-1][:10]
    except (OSError, subprocess.SubprocessError):
        pass
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d")


def scan_album(folder, album_id):
    rel = folder.relative_to(ROOT).as_posix()
    info = read_info(folder / "album.txt")
    if not (folder / "album.txt").is_file():
        warn(f'"{rel}" has no album.txt, so the album is titled "{nice_title(folder.name)}".')

    pieces, used = [], set()
    for f in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
        frel = f.relative_to(ROOT).as_posix()
        if f.name.startswith("."):
            continue
        if f.is_dir():
            piece = scan_layered(f, used)
            if piece:
                pieces.append(piece)
            continue
        ext = f.suffix.lower()
        if ext == ".txt" or f.stem.lower().endswith("-thumb"):
            continue
        if ext in TIFF_EXT and not HAVE_PIL:
            warn(f'"{frel}" is a TIFF, which needs Pillow to convert (pip install pillow numpy). Skipped.')
            continue
        if ext in BLURRY_EXT:
            warn(f'"{frel}" is a JPEG, which blurs pixel edges. It was included, but PNG keeps pixels sharp.')
        elif ext not in IMAGE_EXT | TIFF_EXT:
            warn(f'"{frel}" isn\'t an image the site shows (.png, .gif, .webp, .tif), so it was skipped.')
            continue
        mb = f.stat().st_size / 1_048_576
        if mb > MAX_MB:
            error(f'"{frel}" is {mb:.1f} MB. Keep images under {MAX_MB} MB (was it exported at 1x scale?).')
            continue
        if mb > WARN_MB:
            warn(f'"{frel}" is {mb:.1f} MB. Was it exported at 1x scale?')
        if f.name != f.name.strip() or "#" in f.name or "?" in f.name:
            warn(f'"{frel}" has spaces at the ends or a # or ? in its name, which can break links. Consider renaming it.')

        meta = read_info(f.with_suffix(".txt"))
        pid, n = slug(f.stem), 2
        while pid in used:
            pid, n = f"{slug(f.stem)}-{n}", n + 1
        used.add(pid)
        size = image_size(f)
        piece = {
            "id": pid,
            "title": meta.get("title") or nice_title(f.stem),
            "file": frel,
            "date": meta.get("date") or added_date(f),
            "_stem": frel.rsplit(".", 1)[0],
        }
        if size:
            piece["width"], piece["height"] = size
        for k in ("description", "artist"):
            if meta.get(k):
                piece[k] = meta[k]
        if meta.get("scale"):
            piece["_scale"] = meta["scale"]
        thumb = next((t for t in folder.glob(f"{f.stem}-thumb.*") if t.suffix.lower() in IMAGE_EXT | BLURRY_EXT), None)
        if thumb:
            piece["thumb"] = thumb.relative_to(ROOT).as_posix()
        pieces.append(piece)

    for t in folder.glob("*.txt"):
        if t.name != "album.txt" and not any(p["_stem"] == t.with_suffix("").relative_to(ROOT).as_posix() for p in pieces):
            warn(f'"{t.relative_to(ROOT).as_posix()}" doesn\'t match any image name in its folder, so it was ignored.')

    if not pieces:
        warn(f'"{rel}" has no images yet, so the album is hidden.')
        return None

    pieces.sort(key=lambda p: (p["date"], p["title"].lower()), reverse=True)

    cover = pieces[0]
    if info.get("cover"):
        want = info["cover"].strip().lower()
        match = next((p for p in pieces if p["file"].rsplit("/", 1)[-1].lower() == want or p["id"] == slug(Path(want).stem)), None)
        if match:
            cover = match
        else:
            warn(f'Cover "{info["cover"]}" in {rel}/album.txt doesn\'t match an image in that folder. Using the newest image.')

    album = {
        "id": album_id,
        "title": info.get("title") or nice_title(folder.name),
        "cover": cover.get("thumb") or cover["file"],
        "updated": pieces[0]["date"],
        "art": pieces,
    }
    if info.get("description"):
        album["description"] = info["description"]
    if info.get("order"):
        try:
            album["order"] = float(info["order"])
        except ValueError:
            warn(f'Order "{info["order"]}" in {rel}/album.txt should be a number, like 1 or 2. Ignored.')
    return album


# ---------- layered pieces ----------

def layer_name(stem):
    """'03-far_hills' -> 'Far hills'."""
    return nice_title(re.sub(r"^[\d\s._-]+", "", stem) or stem)


def natural(name):
    return [int(s) if s.isdigit() else s.lower() for s in re.split(r"(\d+)", name)]


def scan_layered(folder, used):
    """A folder inside an album: one image per layer, bottom to top."""
    rel = folder.relative_to(ROOT).as_posix()
    imgs = sorted((g for g in folder.iterdir() if g.is_file() and not g.name.startswith(".")
                   and g.suffix.lower() in IMAGE_EXT | TIFF_EXT | BLURRY_EXT), key=lambda g: natural(g.name))
    if not imgs:
        warn(f'"{rel}" is a folder with no images in it, so it was skipped. A folder inside an album is a layered piece: put one image per layer in it.')
        return None
    for g in folder.iterdir():
        if g.is_dir():
            warn(f'"{g.relative_to(ROOT).as_posix()}" is a folder inside a layered piece. Layers are images, so it was skipped.')
    for g in imgs:
        if g.suffix.lower() in BLURRY_EXT:
            warn(f'"{g.relative_to(ROOT).as_posix()}" is a JPEG, which blurs pixel edges. PNG keeps them sharp.')
        if g.suffix.lower() in TIFF_EXT and not HAVE_PIL:
            error(f'"{g.relative_to(ROOT).as_posix()}" is a TIFF, which needs Pillow to convert (pip install pillow numpy).')

    # layers.txt: file | name | on/off | opacity | depth, plus Canvas: WxH
    spec, order, canvas = {}, [], None
    lt = folder / "layers.txt"
    if lt.is_file():
        by_name = {g.name.lower(): g for g in imgs}
        for n, raw in enumerate(lt.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            m = re.match(r"^canvas\s*:\s*(\d+)\s*[x×]\s*(\d+)$", line, re.I)
            if m:
                canvas = (int(m.group(1)), int(m.group(2)))
                continue
            parts = [s.strip() for s in line.split("|")]
            g = by_name.get(parts[0].lower())
            if not g:
                warn(f'Line {n} of {rel}/layers.txt names "{parts[0]}", which isn\'t an image in that folder. Ignored.')
                continue
            L = {}
            if len(parts) > 1 and parts[1]:
                L["name"] = parts[1]
            if len(parts) > 2 and parts[2]:
                v = parts[2].lower()
                if v in {"on", "yes", "visible", "show", "shown", "true"}:
                    L["visible"] = True
                elif v in {"off", "no", "hidden", "hide", "false"}:
                    L["visible"] = False
                else:
                    warn(f'Line {n} of {rel}/layers.txt: "{parts[2]}" should be on or off. Ignored.')
            for k, i, lo, hi, pct in (("opacity", 3, 0, 1, True), ("depth", 4, 0, 1, False)):
                if len(parts) > i and parts[i]:
                    try:
                        v = float(parts[i].rstrip("%"))
                        if pct and (parts[i].endswith("%") or v > 1):
                            v /= 100
                        L[k] = min(hi, max(lo, v))
                    except ValueError:
                        warn(f'Line {n} of {rel}/layers.txt: {k} "{parts[i]}" should be a number. Ignored.')
            spec[g] = L
            if g not in order:
                order.append(g)
        rest = [g for g in imgs if g not in order]
        if order and rest:
            warn(f'{rel}/layers.txt doesn\'t list {", ".join(g.name for g in rest)}, so they were put on top.')
        imgs = order + rest

    meta = read_info(folder.with_suffix(".txt"))
    pid, n = slug(folder.name), 2
    while pid in used:
        pid, n = f"{slug(folder.name)}-{n}", n + 1
    used.add(pid)
    count = len(imgs)
    layers = []
    for i, g in enumerate(imgs):
        L = spec.get(g, {})
        layers.append({
            "src": g.relative_to(ROOT).as_posix(),
            "name": L.get("name") or layer_name(g.stem),
            "visible": L.get("visible", True),
            "opacity": round(L.get("opacity", 1.0), 3),
            "depth": round(L.get("depth", i / (count - 1) if count > 1 else 0.0), 3),
        })
    piece = {
        "id": pid,
        "title": meta.get("title") or nice_title(folder.name),
        "file": f"{rel}/composite.png",
        "date": meta.get("date") or max(added_date(g) for g in imgs),
        "_stem": rel,
        "_layers": layers,
    }
    if canvas:
        piece["_canvas"] = canvas
    for k in ("description", "artist"):
        if meta.get(k):
            piece[k] = meta[k]
    if meta.get("scale"):
        piece["_scale"] = meta["scale"]
    return piece


# ---------- pixel-scale cleanup ----------

def _exact_grid(a, axis):
    """Exact block size along one axis, for clean integer upscales (or 0)."""
    if axis == 1:
        diff = np.any(a[:, 1:] != a[:, :-1], axis=2).any(axis=0)
    else:
        diff = np.any(a[1:] != a[:-1], axis=2).any(axis=1)
    pos = np.nonzero(diff)[0] + 1  # boundary sits before index pos
    if len(pos) < 2:
        return 0, 0
    k = 0
    for v in np.unique(pos - pos[0]):
        k = math.gcd(k, int(v))
    return k, int(pos[0] % k) if k else 0


def _comb(profile, periods):
    x = np.arange(len(profile))
    total = profile.sum() or 1.0
    best = (0.0, 0.0, 0.0)
    for per in periods:
        z = (profile * np.exp(2j * np.pi * x / per)).sum()
        s = abs(z) / total
        if s > best[0]:
            best = (s, per, float(np.angle(z)))
    return best


def _fuzzy_grid(a, axis, forced=None):
    """Block size and phase for blurred or fractional upscales (e.g. 4.17x)."""
    d = np.abs(np.diff(a.astype(np.int16), axis=axis)).sum(axis=2).astype(np.float64)
    profile = d.sum(axis=0) if axis == 1 else d.sum(axis=1)
    if forced:
        return _comb(profile, [forced])
    s, per, ang = _comb(profile, np.arange(2.5, 24.0, 0.02))
    return _comb(profile, np.arange(per - 0.03, per + 0.03, 0.001))


def _centres(n, per, ang):
    first = (ang * per / (2 * math.pi)) % per + 1  # first boundary
    c = first - per / 2
    while c < -0.01:
        c += per
    while c - per >= 0:
        c -= per
    return np.arange(c, n, per)


def detect_grid(a, override, label):
    """Find how art pixels map to file pixels. Returns (sample, scale) or None.

    sample(arr) takes any array with the same height and width (RGBA, CMYK,
    palette indices) and returns it at 1x, so every layer stays aligned.
    """
    h, w = a.shape[:2]
    forced = None
    if override:
        o = override.strip().lower().rstrip("x")
        if o in {"1", "off", "no", "none"}:
            return None
        try:
            forced = float(o)
        except ValueError:
            warn(f'"Scale: {override}" for {label} should be a number like 4. Ignored.')
        if forced is not None and forced < 1.5:
            return None

    if not forced:
        kx, ox = _exact_grid(a, 1)
        ky, oy = _exact_grid(a, 0)
        if kx >= 2 and ky >= 2:
            xs = np.array(sorted({0, *range(ox, w, kx)}))
            ys = np.array(sorted({0, *range(oy, h, ky)}))
            return (lambda arr: arr[ys][:, xs]), (kx + ky) / 2

    sx, px, ax = _fuzzy_grid(a, 1, forced)
    sy, py, ay = _fuzzy_grid(a, 0, forced)
    if not forced and (sx < 0.5 or sy < 0.5 or abs(px - py) > 0.05 * max(px, py)):
        return None
    cx, cy = _centres(w, px, ax), _centres(h, py, ay)
    rx, ry = int(px * 0.2), int(py * 0.2)
    offsets = [(dy, dx) for dy in sorted({-ry, 0, ry}) for dx in sorted({-rx, 0, rx})]

    def sample(arr):
        # median of a small patch around each block centre skips blurred edges
        stack = []
        for dy, dx in offsets:
            ix = np.clip(np.round(cx + dx).astype(int), 0, w - 1)
            iy = np.clip(np.round(cy + dy).astype(int), 0, h - 1)
            stack.append(arr[iy][:, ix])
        return np.median(np.stack(stack), axis=0).astype(arr.dtype)

    return sample, (px + py) / 2


def load_art(path):
    """Open an image. Returns (RGBA array for display, CMYK array or None, note)."""
    im = Image.open(path)
    label = path.relative_to(ROOT).as_posix()
    if im.mode != "CMYK":
        return np.asarray(im.convert("RGBA")), None, None
    cmyk = np.asarray(im)
    icc = im.info.get("icc_profile")
    if icc:
        try:
            src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            dst = ImageCms.createProfile("sRGB")
            flags = ImageCms.Flags.BLACKPOINTCOMPENSATION if hasattr(ImageCms, "Flags") else 0
            rgb = ImageCms.profileToProfile(im, src, dst, renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
                                            outputMode="RGB", flags=flags)
            return np.asarray(rgb.convert("RGBA")), cmyk, "profile"
        except Exception as e:
            warn(f'Couldn\'t use the color profile in "{label}" ({e}). Screen colors are approximate.')
    else:
        warn(f'"{label}" has no embedded color profile, so its screen colors are approximate. '
             'In Illustrator\'s TIFF options, check "Embed ICC Profile".')
    return np.asarray(im.convert("RGB").convert("RGBA")), cmyk, "approx"


def cmyk_table(cmyk, rgba):
    """Palette of the original CMYK values, plus a run-length index of every pixel."""
    h, w = cmyk.shape[:2]
    flat = cmyk.reshape(-1, 4)
    pal, inv = np.unique(flat, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    rgb_flat = rgba.reshape(-1, 4)
    first = np.zeros(len(pal), dtype=np.int64)
    first[inv[::-1]] = np.arange(len(inv))[::-1]
    palette = [{"cmyk": [round(int(v) / 255 * 100, 1) for v in pal[i]],
                "rgb": [int(v) for v in rgb_flat[first[i]][:3]]} for i in range(len(pal))]
    change = np.flatnonzero(np.diff(inv)) + 1
    starts = np.concatenate(([0], change))
    lengths = np.diff(np.concatenate((starts, [len(inv)])))
    runs = np.stack((inv[starts], lengths), axis=1).reshape(-1).tolist()
    return {"width": w, "height": h, "palette": palette, "runs": runs}


def build_layered(p, out, override):
    """Clean every layer to 1x at one shared scale, place them on the canvas,
    and write the layers plus a flattened composite.png."""
    rel = p["file"].rsplit("/", 1)[0]
    arrays = [load_art(ROOT / L["src"])[0] for L in p["_layers"]]
    grids = [detect_grid(a, override, L["src"]) for a, L in zip(arrays, p["_layers"])]
    found = sorted(g[1] for g in grids if g)
    scale = None
    if found:
        scale = found[len(found) // 2]
        if found[-1] - found[0] > 0.05 * scale:
            warn(f'The layers in "{rel}" look like they were exported at different scales '
                 f'({", ".join(f"{v:.2f}" for v in found)}). All were rebuilt at {scale:.2f}. '
                 'Export every layer at the same size, or set "Scale:" in its .txt.')
        for i, a in enumerate(arrays):
            g = grids[i] if grids[i] and abs(grids[i][1] - scale) <= 0.05 * scale else detect_grid(a, f"{scale}", p["_layers"][i]["src"])
            if g:
                arrays[i] = g[0](a)
    sizes = [(a.shape[1], a.shape[0]) for a in arrays]
    cw, ch = p.pop("_canvas", None) or (min(w for w, _ in sizes), min(h for _, h in sizes))
    comp = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    meta, names = [], set()
    for L, a, (w, h) in zip(p["_layers"], arrays, sizes):
        ox, oy = (cw - w) // 2, (ch - h) // 2   # bigger layers are centered: the extra is overscan for parallax
        stem = slug(Path(L["src"]).stem)
        while stem in names or stem == "composite":
            stem += "-layer"
        names.add(stem)
        dest = out / rel / f"{stem}.png"
        dest.parent.mkdir(parents=True, exist_ok=True)
        im = Image.fromarray(np.ascontiguousarray(a), "RGBA")
        im.save(dest)
        if L["visible"] and L["opacity"] > 0:
            lay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            lay.paste(im, (ox, oy))
            if L["opacity"] < 1:
                al = np.asarray(lay).copy()
                al[..., 3] = (al[..., 3] * L["opacity"]).round().astype(np.uint8)
                lay = Image.fromarray(al, "RGBA")
            comp = Image.alpha_composite(comp, lay)
        meta.append({"file": f"{rel}/{stem}.png", "name": L["name"], "visible": L["visible"],
                     "opacity": L["opacity"], "depth": L["depth"], "x": ox, "y": oy, "width": w, "height": h})
    comp.save(out / rel / "composite.png")
    p["width"], p["height"], p["layers"] = cw, ch, meta
    if scale:
        p["scale"] = round(scale, 2)
    del p["_layers"]
    print(f'Built layered piece "{rel}": {len(meta)} layers on a {cw}x{ch} canvas' + (f', rebuilt at 1x from {scale:.2f}.' if scale else '.'))


def build():
    site = read_info(ROOT / "site.txt")
    if not ART.is_dir():
        error('There\'s no "art" folder. Create it and add a folder for each album.')
        return None

    albums, used = [], set()
    loose = [f for f in ART.iterdir() if f.is_file() and not f.name.startswith(".") and f.suffix.lower() in IMAGE_EXT | BLURRY_EXT]
    for f in loose:
        warn(f'"{f.relative_to(ROOT).as_posix()}" is directly in art/, not in an album folder, so it won\'t appear. Move it into a folder.')

    for folder in sorted((d for d in ART.iterdir() if d.is_dir() and not d.name.startswith(".")), key=lambda p: p.name.lower()):
        aid, n = slug(folder.name), 2
        while aid in used:
            aid, n = f"{slug(folder.name)}-{n}", n + 1
        used.add(aid)
        album = scan_album(folder, aid)
        if album:
            albums.append(album)

    # Albums with an Order come first (lowest number first); the rest by most recent update.
    albums.sort(key=lambda a: a["updated"], reverse=True)
    albums.sort(key=lambda a: a.get("order", float("inf")))

    if not albums:
        warn("No albums with images yet. Add a folder inside art/ and put PNGs in it.")
    version = ""
    vfile = ROOT / "VERSION"
    if vfile.is_file():
        version = vfile.read_text(encoding="utf-8").strip()
        if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?", version):
            warn(f'VERSION should look like 1.4.0, but it says "{version}".')
    build_id = os.environ.get("GITHUB_SHA", "")[:7]
    if not build_id:
        try:
            build_id = subprocess.run(["git", "rev-parse", "--short=7", "HEAD"], cwd=ROOT,
                                      capture_output=True, text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            build_id = ""
    return {
        "version": version,
        "build": build_id,
        "title": site.get("title") or "Pixel art",
        "description": site.get("description", ""),
        "albums": albums,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="folder to build the site into (omit to only check)")
    args = ap.parse_args()

    data = build()
    for w in warnings:
        print(f"::warning::{w}" if IN_ACTIONS else f"WARNING: {w}")
    for e in errors:
        print(f"::error::{e}" if IN_ACTIONS else f"ERROR: {e}")
    if errors or data is None:
        sys.exit(1)

    count = sum(len(a["art"]) for a in data["albums"])
    len_before = len(warnings)
    if args.out:
        out = (ROOT / args.out).resolve()
        if out == ROOT or ROOT not in out.parents:
            sys.exit("ERROR: --out must be a folder inside the repository, like _site.")
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        shutil.copy2(ROOT / "index.html", out / "index.html")
        (out / ".nojekyll").touch()
        if not HAVE_PIL:
            warn("Pillow and NumPy aren't installed, so upscaled art is published as uploaded. Run: pip install pillow numpy")
        for album in data["albums"]:
            renamed = {}
            kept = []
            for p in album["art"]:
                override = p.pop("_scale", None)
                p.pop("_stem", None)
                if p.get("_layers"):
                    if not HAVE_PIL:
                        warn(f'"{p["file"].rsplit("/", 1)[0]}" is a layered piece, which needs Pillow to build (pip install pillow numpy). Skipped.')
                        continue
                    try:
                        build_layered(p, out, override)
                        kept.append(p)
                    except Exception as e:  # a bad piece should never stop the site
                        warn(f'Couldn\'t build the layered piece "{p["file"].rsplit("/", 1)[0]}" ({e}). Skipped.')
                    continue
                kept.append(p)
                if p.get("thumb"):
                    dest = out / p["thumb"]
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ROOT / p["thumb"], dest)
                src = ROOT / p["file"]
                is_tiff = src.suffix.lower() in TIFF_EXT
                done = False
                if HAVE_PIL:
                    try:
                        rgba, cmyk, note = load_art(src)
                        grid = detect_grid(rgba, override, p["file"])
                        if grid:
                            sample, scale = grid
                            rgba = sample(rgba)
                            cmyk = sample(cmyk) if cmyk is not None else None
                        if grid or is_tiff or cmyk is not None:
                            new = Path(p["file"]).with_suffix(".png").as_posix()
                            dest = out / new
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            Image.fromarray(np.ascontiguousarray(rgba), "RGBA").save(dest)
                            renamed[p["file"]] = new
                            p["source"] = "CMYK" if cmyk is not None else src.suffix.lstrip(".").upper()
                            if grid:
                                p["scale"] = round(scale, 2)
                                print(f'Rebuilt "{p["file"]}" at 1x: each art pixel was {scale:.2f} file pixels, now {rgba.shape[1]}x{rgba.shape[0]}.')
                            if cmyk is not None:
                                cmyk_path = Path(p["file"]).with_suffix(".cmyk.json").as_posix()
                                table = cmyk_table(cmyk, rgba)
                                (out / cmyk_path).write_text(json.dumps(table, separators=(",", ":")), encoding="utf-8")
                                p["cmyk"] = cmyk_path
                                if note == "approx":
                                    p["cmykApprox"] = True
                                print(f'Converted "{p["file"]}" from CMYK: {len(table["palette"])} color(s) kept for the inspector.')
                            p["file"], p["width"], p["height"] = new, int(rgba.shape[1]), int(rgba.shape[0])
                            done = True
                    except Exception as e:  # a bad image should never stop the site
                        warn(f'Couldn\'t process "{p["file"]}" ({e}). Published as uploaded.')
                if not done:
                    dest = out / p["file"]
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dest)
            album["art"] = kept
            album["cover"] = renamed.get(album["cover"], album["cover"])
        for w in warnings[len_before:]:
            print(f"::warning::{w}" if IN_ACTIONS else f"WARNING: {w}")
        (out / "gallery.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Built {len(data['albums'])} album(s), {count} piece(s) into {out.relative_to(ROOT)}/")
    else:
        for album in data["albums"]:
            for p in album["art"]:
                for k in ("_scale", "_stem", "_layers", "_canvas"):
                    p.pop(k, None)
        print(f"OK: {len(data['albums'])} album(s), {count} piece(s).")


if __name__ == "__main__":
    main()
