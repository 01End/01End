"""Freezes the letters the pictures use into data/font.json, so build.py needs no font and every device shows the same thing.

    pip install fonttools brotli uharfbuzz
    python tools/font.py archivo-latin-standard-normal.woff2 jetbrains-mono-latin-wght-normal.woff2

Fonts: Archivo and JetBrains Mono (both SIL Open Font License), from the npm packages
@fontsource-variable/archivo and @fontsource-variable/jetbrains-mono.
"""
import io
import json
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

CHARS = [chr(c) for c in range(32, 127)] + list("’“”·→…²")
FACES = {"display": (0, dict(wght=780, wdth=112)), "text": (0, dict(wght=500, wdth=100)), "mono": (1, dict(wght=520)), "poster": (0, dict(wght=900, wdth=66))}

out = {}
for face, (which, axes) in FACES.items():
    font = TTFont(sys.argv[1 + which])
    font = instantiateVariableFont(font, axes)
    font.flavor = None
    k = 1000 / font["head"].unitsPerEm
    cmap, glyphs = font.getBestCmap(), font.getGlyphSet()
    have = [c for c in CHARS if ord(c) in cmap]
    paths, adv = {}, {}
    for c in have:
        pen = SVGPathPen(glyphs, ntos=lambda v: str(round(v)))
        glyphs[cmap[ord(c)]].draw(TransformPen(pen, (k, 0, 0, -k, 0, 0)))
        paths[c], adv[c] = pen.getCommands(), round(font["hmtx"][cmap[ord(c)]][0] * k)
    kern = {}
    if face != "mono":
        buf = io.BytesIO()
        font.save(buf)
        shaper = hb.Font(hb.Face(buf.getvalue()))
        for a in have:
            for b in have:
                run = hb.Buffer()
                run.add_str(a + b)
                run.guess_segment_properties()
                hb.shape(shaper, run, {"kern": True, "liga": False})
                if len(run.glyph_positions) == 2:
                    d = round(run.glyph_positions[0].x_advance * k) - adv[a]
                    if abs(d) > 2:
                        kern[a + b] = d
    out[face] = {"paths": paths, "adv": adv, "kern": kern}
    print(face, len(paths), "letters,", len(kern), "kerning pairs")
Path(__file__).resolve().parent.parent.joinpath("data", "font.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
