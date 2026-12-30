"""Turns the Arabic lines of profile.toml into outlines (data/arabic.json). Run it again after changing one of them.

    pip install fonttools brotli uharfbuzz
    python tools/arabic.py alexandria-arabic-wght-normal.woff2     # npm: @fontsource-variable/alexandria (OFL)
"""
import io
import json
import sys
import tomllib
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

root = Path(__file__).resolve().parent.parent
cfg = tomllib.loads((root / "profile.toml").read_text(encoding="utf-8"))
font = instantiateVariableFont(TTFont(sys.argv[1]), {"wght": 480})
font.flavor = None
buf = io.BytesIO()
font.save(buf)
shaper, glyphs, k = hb.Font(hb.Face(buf.getvalue())), font.getGlyphSet(), 1000 / font["head"].unitsPerEm
out = {}
for line in (cfg["arabic"]["ask"], *cfg["arabic"]["say"]):
    run = hb.Buffer()
    run.add_str(line)
    run.guess_segment_properties()
    hb.shape(shaper, run)
    x, d = 0, ""
    for info, pos in zip(run.glyph_infos, run.glyph_positions):
        if info.codepoint == 0:
            raise SystemExit(f"The font has no letter for part of: {line}")
        pen = SVGPathPen(glyphs, ntos=lambda v: str(round(v)))
        glyphs[font.getGlyphName(info.codepoint)].draw(TransformPen(pen, (k, 0, 0, -k, (x + pos.x_offset) * k, -pos.y_offset * k)))
        d, x = d + pen.getCommands(), x + pos.x_advance
    out[line] = {"d": d, "advance": round(x * k)}
(root / "data" / "arabic.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(len(out), "lines")
