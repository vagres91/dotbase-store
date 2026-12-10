#!/usr/bin/env python3
"""Builds registry/icons/*.svg for the first apps.

Section icons use the same Lucide paths and colors as the DotBase home screen
(src/icons.js and CATS in src/app.js). DotBase uses the hand-drawn DotBase logo,
DotKick the green DotBase mark. Run again after changing a color or a logo:

    tools/gen-icons.py --dotbase ~/Documents/Dotbase-ios/DotBaseV3.2/v61
"""
import argparse, base64, io, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICONS = ROOT / "registry" / "icons"


def mix(a, b, t):
    """CSS color-mix(in srgb, a t, b)."""
    a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * t + y * (1 - t)):02x}" for x, y in zip(a, b))


def tile_gradient(color):
    """The DotBase home tile: color-mix(c 95%, #fff) → color-mix(c 52%, #05060a)."""
    return [mix(color, "#ffffff", .95), mix(color, "#05060a", .52)]


def frame(g1, g2, inner, uid):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 256 256" width="256" height="256">
  <defs>
    <linearGradient id="g{uid}" x1="0.2" y1="0" x2="0.8" y2="1"><stop offset="0" stop-color="{g1}"/><stop offset="1" stop-color="{g2}"/></linearGradient>
    <radialGradient id="h{uid}" cx="0.28" cy="0.18" r="0.62"><stop offset="0" stop-color="#fff" stop-opacity=".30"/><stop offset=".5" stop-color="#fff" stop-opacity=".08"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
  </defs>
  <rect width="256" height="256" rx="60" fill="url(#g{uid})"/>
  <rect width="256" height="256" rx="60" fill="url(#h{uid})"/>
{inner}
</svg>
'''


def lucide(paths, scale=5.4, color="#fff"):
    off = 128 - 12 * scale
    return (f'  <g transform="translate({off:.1f} {off:.1f}) scale({scale})" fill="none" stroke="{color}" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{paths}</g>')


def png_inner(png_path, size, plate=None, crop=True):
    from PIL import Image
    im = Image.open(png_path).convert("RGBA")
    if im.getchannel("A").getextrema()[0] == 255:
        # Opaque picture on black (the DotKick mark): black becomes transparent.
        lum = im.convert("L")
        im.putalpha(lum.point(lambda v: 0 if v < 40 else 255))
    if crop:
        bbox = im.getchannel("A").getbbox()
        if bbox:
            im = im.crop(bbox)
    im.thumbnail((size * 2, size * 2))
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True)
    data = base64.b64encode(buf.getvalue()).decode()
    w, h = im.size
    s = size / max(w, h); w, h = w * s, h * s
    x, y = 128 - w / 2, 128 - h / 2
    out = ""
    if plate:
        out += f'  <rect x="40" y="40" width="176" height="176" rx="44" fill="{plate}"/>\n'
    return out + f'  <image x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" xlink:href="data:image/png;base64,{data}"/>'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dotbase", required=True, help="DotBase source folder (with src/icons.js)")
    ap.add_argument("--kick-logo", default=str(Path.home() / "Documents/Dotbasekicklogo.png"))
    a = ap.parse_args()
    src = Path(a.dotbase).expanduser()
    icons_js = (src / "src/icons.js").read_text()
    app_js = (src / "src/app.js").read_text()
    paths = dict(re.findall(r"^\s+(\w+): '(.*)',?$", icons_js, re.M))
    cats = {k: (ic, col) for k, ic, col in re.findall(r"^\s+(\w+): \{ label: '[^']*', suffix: '[^']*', icon: '(\w+)', color: '(#[0-9a-f]{6})'", app_js, re.M)}
    ICONS.mkdir(parents=True, exist_ok=True)
    made = {}

    # DotBase sections: same icon and color as the home screen tiles.
    for app_id, cat in [("edu", "edu"), ("music", "music"), ("tv", "tv"), ("media", "photos"), ("star", "star"), ("link", "link"), ("iptv", "iptv")]:
        ic, col = cats[cat]
        g = tile_gradient(col)
        (ICONS / f"{app_id}.svg").write_text(frame(*g, lucide(paths[ic]), app_id))
        made[app_id] = {"gradient": g, "color": col}

    # DotBase Store (part of DotBase): its own color.
    g = tile_gradient("#e2449a")
    (ICONS / "store.svg").write_text(frame(*g, lucide(paths["bag"]), "store"))
    made["store"] = {"gradient": g}

    # DotBase itself: the hand-drawn DotBase logo, black on a white plate (like the home logo).
    g = ["#2b2f3d", "#0a0b0f"]
    (ICONS / "dotbase.svg").write_text(frame(*g, png_inner(src / "src/assets/logo.png", 136, plate="#ffffff"), "dotbase"))
    made["dotbase"] = {"gradient": g}

    # Pdev (PDF / Word / Excel): a document with a table, in the free gold of the palette.
    g = tile_gradient("#f2b01e")
    pdev = '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M8 12h8"/><path d="M8 16h8"/><path d="M12 12v6"/>'
    (ICONS / "pdev.svg").write_text(frame(*g, lucide(pdev), "pdev"))
    made["pdev"] = {"gradient": g}

    # DB Music on the TV: a screen with a music note, Music orange into TV purple.
    g = [mix(cats["music"][1], "#ffffff", .95), mix(cats["tv"][1], "#05060a", .6)]
    dbm = '<rect x="2" y="4" width="20" height="14" rx="2.5"/><path d="M8 21h8"/><path d="M11 14.2V8.3l5-1.1v5.6"/><circle cx="9.6" cy="14.2" r="1.6"/><circle cx="14.6" cy="12.8" r="1.6"/>'
    (ICONS / "dbmusic-tv.svg").write_text(frame(*g, lucide(dbm), "dbmusictv"))
    made["dbmusic-tv"] = {"gradient": g}

    # DotKick: the green DotBase mark (not Kick's logo).
    kick = Path(a.kick_logo).expanduser()
    g = ["#1f8f3a", "#04130a"]
    if kick.is_file():
        inner = png_inner(kick, 150)
    else:
        inner = lucide('<rect x="2" y="5" width="20" height="14" rx="2.5"/><circle cx="12" cy="12" r="3"/><path d="M5.5 9a8 8 0 0 0 0 6M18.5 9a8 8 0 0 1 0 6"/>')
    (ICONS / "dotkick-tv.svg").write_text(frame(*g, inner, "dotkick"))
    made["dotkick-tv"] = {"gradient": g}

    json.dump(made, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
