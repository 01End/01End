"""Draws the chat in README.md, in black and white.

    python build.py

Reads profile.toml and data/, writes assets/*.svg. Standard library only. Every letter is a vector outline,
so the chat looks the same on every device. All pictures are 843 wide and join into one long chat window.
"""
import base64
import json
import random
import tomllib
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CFG = tomllib.loads((ROOT / "profile.toml").read_text(encoding="utf-8"))
FONT = json.loads((ROOT / "data" / "font.json").read_text(encoding="utf-8"))
ARABIC = json.loads((ROOT / "data" / "arabic.json").read_text(encoding="utf-8"))

FONT["poster"]["adv"][" "] += 95  # the condensed letters need a clearer gap between words

BLACK, WHITE, GREY, DIM = "#000", "#fff", "#8a8a8a", "#333"
ASK = "#2b2b2b"  # the bubbles of whoever is asking; mine are white
W, EDGE, FROM = 843, 26, 96  # width, margin, where my bubbles start (my logo sits left of them)


class Picture:
    def __init__(self, h, label, fill=BLACK, round_top=False, round_bottom=False, w=W):
        self.w = w
        self.h, self.label, self.used, self.css, self.body, self.ids = h, label, {}, "", "", 0
        a, b = 22 * round_top, 22 * round_bottom
        self.body = (f'<path fill="{fill}" d="M{a} 0H{w - a}a{a} {a} 0 0 1 {a} {a}V{h - b}a{b} {b} 0 0 1 -{b} {b}H{b}a{b} {b} 0 0 1 -{b} -{b}V{a}a{a} {a} 0 0 1 {a} -{a}Z"/>')

    def add(self, s):
        self.body += s

    def width(self, s, face, size):
        f = FONT[face]
        return sum(f["adv"][c] + f["kern"].get(s[i:i + 2], 0) for i, c in enumerate(s)) * size / 1000

    def text(self, x, y, s, face, size, fill, attr=""):
        f, out, at = FONT[face], "", 0
        missing = set(s) - set(f["paths"])
        if missing:
            raise SystemExit(f"data/font.json has no {sorted(missing)} (in: {s!r})")
        for i, c in enumerate(s):
            if f["paths"][c]:
                name = self.used.setdefault((face, c), f"g{len(self.used)}")
                out += f'<use href="#{name}" x="{at}"/>'
            at += f["adv"][c] + f["kern"].get(s[i:i + 2], 0)
        return f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 1000:g})" fill="{fill}"{attr}>{out}</g>'

    def wrap(self, s, face, size, room):
        lines = [""]
        for word in s.split():
            longer = f"{lines[-1]} {word}".strip()
            if lines[-1] and self.width(longer, face, size) > room:
                lines.append(word)
            else:
                lines[-1] = longer
        # no single word left alone on the last line
        if len(lines) > 1 and " " not in lines[-1] and lines[-2].count(" ") > 1:
            head, tail = lines[-2].rsplit(" ", 1)
            if self.width(f"{tail} {lines[-1]}", face, size) <= room:
                lines[-2:] = [head, f"{tail} {lines[-1]}"]
        return lines

    # -- motion: everything is visible by default and animations only delay it, so reduced motion shows the finished chat

    def pop(self, at, inner, origin):
        """A message arriving."""
        self.ids += 1
        n = f"m{self.ids}"
        self.css += f".{n}{{animation:pop .32s {at:.2f}s cubic-bezier(.2,1.3,.5,1) both;transform-origin:{origin[0]:.0f}px {origin[1]:.0f}px}}"
        self.add(f'<g class="{n}">{inner}</g>')

    def typing(self, x, y, start, end, fill, dot):
        """The three dots, there only between start and end."""
        self.ids += 1
        n = f"m{self.ids}"
        self.css += f".{n}{{opacity:0;animation:on {end - start:.2f}s {start:.2f}s step-end}}"
        dots = "".join(f'<circle class="d" style="animation-delay:{i * .16:.2f}s" cx="{x + 27 + i * 17}" cy="{y + 27}" r="5.5" fill="{dot}"/>' for i in range(3))
        self.add(f'<g class="{n}">{bubble(x, y, 88, 54, fill, True)}{dots}</g>')

    def loop(self, total, frames, css=""):
        """A class whose look repeats every `total` seconds; frames are (second, css)."""
        self.ids += 1
        n = f"k{self.ids}"
        self.css += (f".{n}{{animation:{n} {total:g}s infinite both;{css}}}@keyframes {n}{{"
                     + "".join(f"{100 * s / total:.2f}%{{{c}}}" for s, c in frames) + "}")
        return n

    def later(self, total, at, move="none"):
        """A class that shows up at second `at` of every round."""
        return self.loop(total, [(0, f"opacity:0;transform:{move}"), (at, f"opacity:0;transform:{move}"), (at + .2, "opacity:1;transform:none"),
                                 (total - .6, "opacity:1;transform:none"), (total - .3, "opacity:0;transform:none"), (total, "opacity:0;transform:none")])

    def save(self, name):
        css = ("@keyframes pop{from{opacity:0;transform:translateY(14px) scale(.9)}}@keyframes on{from,to{opacity:1}}"
               "@keyframes dot{0%,60%,to{transform:none}30%{transform:translateY(-6px)}}.d{animation:dot 1s infinite}"
               "@keyframes blink{0%,49%{opacity:1}50%,to{opacity:0}}.c{animation:blink 1.1s infinite}"
               + self.css + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
        defs = "".join(f'<path id="{n}" d="{FONT[f]["paths"][c]}"/>' for (f, c), n in self.used.items())
        out = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" '
               f'aria-label="{escape(self.label, quote=True)}"><style>{css}</style><defs>{defs}</defs>{self.body}</svg>\n')
        (ROOT / "assets" / f"{name}.svg").write_text(out, encoding="utf-8")
        used = f"assets/{name}.svg" in (ROOT / "README.md").read_text(encoding="utf-8")
        print(f"{name:14}{self.h:5} high {len(out) / 1024:6.1f} KB{'' if used else '   (not in README.md yet)'}")


# ---------------------------------------------------------------- bubbles

def bubble(x, y, w, h, fill, mine, r=27):
    """Round on three corners; the fourth points at whoever is talking."""
    a, b = (7, r) if mine else (r, 7)
    return (f'<path fill="{fill}" d="M{x + r:.1f} {y:.1f}H{x + w - r:.1f}a{r} {r} 0 0 1 {r} {r}V{y + h - b:.1f}a{b} {b} 0 0 1 -{b} {b}'
            f'H{x + a:.1f}a{a} {a} 0 0 1 -{a} -{a}V{y + r:.1f}a{r} {r} 0 0 1 {r} -{r}Z"/>')


LOGO = "M0 100L100 0H122V42L164 0V31.11L145.11 50L164 68.89V100L122 58V100H100V31.11L31.11 100Z"


def logo(p, y, at):
    """My mark next to my first message."""
    x, k = EDGE + 27, .235
    p.pop(at, f'<circle cx="{x}" cy="{y + 28}" r="28" fill="{WHITE}"/><g transform="translate({x - 82 * k - .6:.2f} {y + 28 - 50 * k:.2f}) scale({k})">'
              f'<path d="{LOGO}"/><circle cx="79.82" cy="79.82" r="15.18"/></g>', (x, y + 56))


def exchange(p, ask, say, size=27, draw_ask=None, draw_say=None):
    """A question on the right, then my typing dots, then my answers on the left. Returns (bottom, time)."""
    y, t, pad = 24, .25, 24
    h = 56
    w = (p.width(ask, "text", size) if not draw_ask else draw_ask[0]) + 2 * pad
    x = W - EDGE - w
    inner = draw_ask[1](x + pad, y + 37) if draw_ask else p.text(x + pad, y + 37, ask, "text", size, WHITE)
    p.pop(t, bubble(x, y, w, h, ASK, False) + inner, (W - EDGE, y + h))
    y, t = y + h + 22, t + .75
    logo(p, y, t - .1)
    for i, s in enumerate(say):
        lines = p.wrap(s, "text", size, 640) if not draw_say else [s]
        w = max(p.width(line, "text", size) for line in lines) + 2 * pad if not draw_say else draw_say[i][0] + 2 * pad
        h = 56 + 35 * (len(lines) - 1)
        p.typing(FROM, y, t, t + .9, WHITE, BLACK)
        t += .9
        inner = draw_say[i][1](FROM + pad, y + 37) if draw_say else "".join(p.text(FROM + pad, y + 37 + 35 * k, line, "text", size, BLACK) for k, line in enumerate(lines))
        p.pop(t, bubble(FROM, y, w, h, WHITE, True) + inner, (FROM, y + h))
        y, t = y + h + 10, t + .3
    return y, t


def talk(name, key, **frame):
    c = CFG[key]
    p = Picture(1, f'{c["ask"]} {" ".join(c["say"])}', **frame)
    y, _ = exchange(p, c["ask"], c["say"])
    finish(p, y - 2, frame)
    p.save(name)


def finish(p, h, frame):
    """The height is known only once the messages are set."""
    fresh = Picture(round(h), p.label, **frame)
    old = Picture(1, p.label, **frame)
    p.body, p.h = fresh.body + p.body[len(old.body):], fresh.h


def card(name, draw):
    """A project, sent as a message with a drawing."""
    c, H, pad, size = CFG["card"][name], 232, 26, 23.5
    p = Picture(H, f'{c["title"]}. {c["text"]}')
    x, w, h, iw = FROM, W - EDGE - FROM, H - 10, 284
    lines = p.wrap(c["text"], "text", size, w - iw - pad - 34)
    if len(lines) > 5:
        raise SystemExit(f'The text of card "{name}" is too long: {len(lines)} lines, room for 5')
    top = (h - 12 - 42 - 29 * len(lines)) / 2 + 34
    inner = p.text(x + pad, top, c["title"], "display", 31, BLACK)
    for i, line in enumerate(lines):
        inner += p.text(x + pad, top + 38 + 29 * i, line, "text", size, BLACK)
    ix, iy = x + w - iw - 12, 12
    inner += f'<rect x="{ix}" y="{iy}" width="{iw}" height="{h - 24}" rx="17" fill="{BLACK}"/>'
    p.pop(.15, bubble(x, 0, w, h, WHITE, True) + inner + f'<g transform="translate({ix} {iy})">{draw(p)}</g>', (x, h))
    p.save(name)


# ---------------------------------------------------------------- drawings, each 284 x 198

def ask_tailix(p):
    T, out = 11, ""
    things = [
        f'<path d="M-30 -104H30L37 -90V0H-37V-90Z"/><path d="M-30 -90H30" stroke="{BLACK}" stroke-width="3.4"/><path d="M-22 -64q15 -19 31 0q-16 19 -31 0M7 -64l14 -11v22z" fill="{BLACK}"/>',
        f'<path d="M-35 -52a35 10 0 0 1 70 0V-10a35 10 0 0 1 -70 0Z"/><path d="M-35 -51a35 10 0 0 0 70 0M-35 -15a35 10 0 0 0 70 0" fill="none" stroke="{BLACK}" stroke-width="3.4"/>',
        f'<circle cy="-34" r="34"/><path d="M-30 -50Q4 -44 15 -3M-15 -64Q18 -53 30 -19M-34 -31Q-15 -28 -8 -1" fill="none" stroke="{BLACK}" stroke-width="3.8"/>',
    ]
    for i, d in enumerate(things):
        a, b = p.later(T, .5 + i * .35, "translateY(10px)"), p.later(T, 2.1 + i * .35, "translate(12px,-12px) scale(1.3)")
        out += (f'<g transform="translate({52 + i * 83} 152)"><g class="{a}" fill="{WHITE}">{d}</g><g class="{b}">'
                f'<path d="M-6 -30L8 -44H46V-16H8Z" fill="{BLACK}" stroke="{WHITE}" stroke-width="3" stroke-linejoin="round"/><circle cx="8" cy="-30" r="3.4" fill="{WHITE}"/>'
                f'{p.text(15, -25, "QAR", "display", 12.5, WHITE)}</g></g>')
    return out + f'<path d="M20 154H264" stroke="{WHITE}" stroke-width="5" stroke-linecap="round"/>'


def search(p):
    """Two rankings and their Reciprocal Rank Fusion, worked out here with the usual k = 60."""
    T, left, right, out = 12, "BADCE", "ACBED", ""
    score = {c: 1 / (61 + left.index(c)) + 1 / (61 + right.index(c)) for c in left}
    best = sorted(left, key=lambda c: -score[c])
    w, h, gap, y0 = 58, 24, 31, 24
    xl, xm, xr = 20, 113, 206
    for i, c in enumerate(best):
        a, b, m = (y0 + s.index(c) * gap + h / 2 for s in (left, right, best))
        n = p.later(T, .8 + i * .6)
        out += (f'<g class="{n}" fill="none" stroke="{WHITE}" stroke-width="{4.4 - i * .6:.1f}"><path d="M{xl + w} {a}C{xl + w + 20} {a} {xm - 20} {m} {xm} {m}"/>'
                f'<path d="M{xr} {b}C{xr - 20} {b} {xm + w + 20} {m} {xm + w} {m}"/></g>')
    for x, order in ((xl, left), (xr, right)):
        for r, c in enumerate(order):
            y = y0 + r * gap
            out += f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" fill="{BLACK}" stroke="{GREY}" stroke-width="2"/>{p.text(x + w / 2 - 6, y + 18, c, "display", 17, WHITE)}'
    for r, c in enumerate(best):
        y, n = y0 + r * gap, p.later(T, 1 + r * .6)
        out += f'<g class="{n}"><rect x="{xm}" y="{y}" width="{w}" height="{h}" fill="{WHITE}"/>{p.text(xm + w / 2 - 6, y + 18, c, "display", 17, BLACK)}</g>'
    return out


def photo(p):
    T = 9
    can = (f'<path d="M-40 -62a40 12 0 0 1 80 0V30a40 12 0 0 1 -80 0Z" fill="{WHITE}"/><path d="M-40 -61a40 12 0 0 0 80 0" fill="none" stroke="{BLACK}" stroke-width="4"/>'
           f'<rect x="-40" y="-32" width="80" height="44" fill="{BLACK}"/><path d="M-24 -10q17 -21 34 0q-17 21 -34 0M8 -10l16 -13v26z" fill="{WHITE}"/>')
    scan = p.loop(T, [(0, "transform:translateY(0)"), (1.3, "transform:translateY(132px)"), (2.6, "transform:translateY(0);opacity:1"), (2.7, "opacity:0"), (T, "opacity:0;transform:translateY(0)")])
    hit = p.later(T, 2.7, "scale(.4)")
    p.css += f".{hit}{{transform-origin:186px 150px}}"
    corners = "".join(f'<path d="M{x} {y + 26 * b}V{y}H{x + 26 * a}"/>' for x, y, a, b in ((58, 28, 1, 1), (226, 28, -1, 1), (58, 170, 1, -1), (226, 170, -1, -1)))
    return (f'<g transform="translate(142 116)">{can}</g><g fill="none" stroke="{WHITE}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">{corners}</g>'
            f'<g class="{scan}"><path d="M70 33H214" stroke="{BLACK}" stroke-width="13"/><path d="M70 33H214" stroke="{WHITE}" stroke-width="4"/></g>'
            f'<g class="{hit}"><circle cx="186" cy="150" r="24" fill="{WHITE}" stroke="{BLACK}" stroke-width="7"/><path d="M176 151l7 8l13 -17" fill="none" stroke="{BLACK}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></g>')


def impound(p):
    T = 11
    roads = "M-10 52H294M-10 142H294M70 -10V208M206 -10V208M22 208L120 90L300 96"
    ring = p.loop(2.4, [(0, "transform:scale(.55);opacity:1"), (2, "transform:scale(1.25);opacity:0"), (2.4, "transform:scale(1.25);opacity:0")], "transform-origin:206px 98px")
    route = "M22 142H70V52H206V98"
    draw = p.loop(T, [(0, "stroke-dashoffset:1"), (.4, "stroke-dashoffset:1"), (2.8, "stroke-dashoffset:0;opacity:1"), (T - .5, "stroke-dashoffset:0;opacity:1"), (T - .2, "stroke-dashoffset:0;opacity:0"), (T, "stroke-dashoffset:1;opacity:0")])
    lock = p.later(T, 2.8, "translateY(-14px)")
    return (f'<svg width="284" height="198"><path d="{roads}" fill="none" stroke="{DIM}" stroke-width="13"/>'
            f'<path class="{draw}" d="{route}" pathLength="1" stroke-dasharray="1" fill="none" stroke="{WHITE}" stroke-width="6" stroke-linejoin="round"/><circle cx="22" cy="142" r="9" fill="{WHITE}"/>'
            f'<circle class="{ring}" cx="206" cy="98" r="56" fill="none" stroke="{WHITE}" stroke-width="4"/>'
            f'<g class="{lock}"><circle cx="206" cy="98" r="35" fill="{WHITE}" stroke="{BLACK}" stroke-width="6"/><path d="M196 95v-8a10 10 0 0 1 20 0v8" fill="none" stroke="{BLACK}" stroke-width="5"/>'
            f'<rect x="189" y="94" width="34" height="25" rx="4" fill="{BLACK}"/><circle cx="206" cy="106" r="4" fill="{WHITE}"/></g></svg>')


def horses(p):
    """100 horses that would miss the cutoff: how many of them each version catches."""
    T, out, order = 12, "", list(range(100))
    random.Random(4).shuffle(order)
    first, second = order[:9], order[:44]
    gap = 16.6
    spot = lambda i: (24 + i % 10 * gap, 25 + i // 10 * gap)
    out += f'<g fill="none" stroke="#5a5a5a" stroke-width="1.5">' + "".join(f'<circle cx="{spot(i)[0]:.1f}" cy="{spot(i)[1]:.1f}" r="5"/>' for i in range(100)) + "</g>"
    out += f'<g fill="{GREY}">' + "".join(f'<circle cx="{spot(i)[0]:.1f}" cy="{spot(i)[1]:.1f}" r="6"/>' for i in first) + "</g>"
    for k in range(7):
        n = p.later(T, 2 + k * .22)
        out += f'<g class="{n}" fill="{WHITE}">' + "".join(f'<circle cx="{spot(i)[0]:.1f}" cy="{spot(i)[1]:.1f}" r="6"/>' for i in second[k::7]) + "</g>"
    big = p.later(T, 3.4, "translateY(8px)")
    out += p.text(195, 78, "8.6%", "display", 26, GREY)
    return out + f'<g class="{big}">{p.text(195, 122, "44%", "display", 32, WHITE)}</g>'


def firewatch(p):
    """20 pictures, 6 of them (30%) near-copies: found, then thrown out."""
    T, out, copies = 12, "", [1, 6, 8, 12, 15, 19]
    flame = "M0 -13C3 -7 9 -4 9 4A9 9 0 0 1 -9 4C-9 0 -6 -2 -5 -6C-3 -4 -1 -5 0 -13Z"
    for i in range(20):
        x, y = 20 + i % 5 * 50, 20 + i // 5 * 41
        tile = f'<rect x="{x}" y="{y}" width="44" height="35" fill="{WHITE}"/><path transform="translate({x + 22} {y + 19})" d="{flame}" fill="{BLACK}"/>'
        if i in copies:
            k = copies.index(i)
            gone = p.loop(T, [(0, "opacity:1"), (3.6 + k * .1, "opacity:1"), (3.9 + k * .1, "opacity:.0"), (T - .4, "opacity:0"), (T, "opacity:1")])
            mark = p.loop(T, [(0, "opacity:0"), (1 + k * .3, "opacity:0"), (1.05 + k * .3, "opacity:1"), (3.6 + k * .1, "opacity:1"), (3.9 + k * .1, "opacity:0"), (T, "opacity:0")])
            out += (f'<rect x="{x + 1}" y="{y + 1}" width="42" height="33" fill="none" stroke="{DIM}" stroke-width="2"/><g class="{gone}">{tile}'
                    f'<g class="{mark}"><rect x="{x + 1.5}" y="{y + 1.5}" width="41" height="32" fill="{BLACK}" stroke="{WHITE}" stroke-width="3"/><path d="M{x + 14} {y + 10}l16 16M{x + 30} {y + 10}l-16 16" stroke="{WHITE}" stroke-width="4.5" stroke-linecap="round"/></g></g>')
        else:
            out += tile
    return out


def clv(p):
    T = 11
    points = [(24, 158), (58, 128), (92, 140), (126, 96), (160, 110), (194, 62), (228, 78), (262, 36)]
    line = "M" + "L".join(f"{x} {y}" for x, y in points)
    strike = p.loop(T, [(0, "stroke-dashoffset:1"), (1.6, "stroke-dashoffset:1"), (2, "stroke-dashoffset:0;opacity:1"), (T - .5, "stroke-dashoffset:0;opacity:1"), (T - .2, "opacity:0;stroke-dashoffset:0"), (T, "opacity:0;stroke-dashoffset:1")])
    tag = p.later(T, 2.2, "scale(1.5) rotate(-6deg)")
    p.css += f".{tag}{{transform-origin:200px 150px}}"
    w = p.width("0.999", "display", 84)
    return (f'<path d="{line}" fill="none" stroke="{DIM}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"/>{p.text((284 - w) / 2, 116, "0.999", "display", 84, "#b4b4b4")}'
            f'<g class="{strike}" stroke-dasharray="1"><path d="M12 104L272 72" pathLength="1" stroke="{BLACK}" stroke-width="19"/><path d="M12 104L272 72" pathLength="1" stroke="{WHITE}" stroke-width="8"/></g>'
            f'<g class="{tag}"><g transform="rotate(-6 200 150)"><rect x="140" y="129" width="122" height="44" fill="{WHITE}" stroke="{BLACK}" stroke-width="6" paint-order="stroke"/>{p.text(201 - p.width("leak", "display", 30) / 2, 161, "leak", "display", 30, BLACK)}</g></g>')


# ---------------------------------------------------------------- the opening, the tools, the end

def hero():
    """My photo fading into the dark, my name, and a strip of what I do that never stops."""
    c, H, strip = CFG["hero"], 510, 58
    top = H - strip
    p = Picture(H, f'{c["hi"]} {c["name"]}, {" ".join(c["title"])}. {", ".join(c["fields"])}.', BLACK, True, True)
    photo = "data:image/jpeg;base64," + base64.b64encode((ROOT / "data" / "photo.jpg").read_bytes()).decode()
    size, px, py = 524, 366, -12  # the square photo: its size and its place
    p.add(f'<defs><linearGradient id="side" gradientUnits="userSpaceOnUse" x1="{px}" x2="{px + 330}">'
          f'<stop offset="0"/><stop offset=".22" stop-opacity=".86"/><stop offset=".55" stop-opacity=".36"/><stop offset="1" stop-opacity="0"/></linearGradient>'
          f'<linearGradient id="foot" x2="0" y2="1"><stop offset="0" stop-opacity=".28"/><stop offset=".25" stop-opacity="0"/><stop offset=".62" stop-opacity="0"/><stop offset="1" stop-opacity=".6"/></linearGradient>'
          f'<clipPath id="page"><path d="M22 0H{W - 22}a22 22 0 0 1 22 22V{top}H0V22a22 22 0 0 1 22 -22Z"/></clipPath></defs>')
    p.add(f'<g clip-path="url(#page)"><image x="{px}" y="{py}" width="{size}" height="{size}" href="{photo}"/>'
          f'<rect x="{px - 1}" width="{W - px + 1}" height="{top}" fill="url(#side)"/><rect x="{px - 1}" width="{W - px + 1}" height="{top}" fill="url(#foot)"/></g>')
    name, x = c["name"].upper(), 38
    fs = min(112, 112 * 512 / p.width(name, "poster", 112))
    y = 147 + fs * .686
    p.add(p.text(x + 1, 126, c["hi"], "display", 25, WHITE))
    p.add(p.text(x - fs * .01, y, name, "poster", fs, WHITE))
    for line in c["title"]:  # the job in outline, as tall as the name
        y += fs * .686 + 15
        p.add(p.text(x - fs * .01, y, line.upper(), "poster", fs, "none", f' stroke="{WHITE}" stroke-width="{1000 / fs * 1.7:.1f}" stroke-linejoin="round"'))
    # the strip: one set is exactly as wide as the page, so it can run round without a seam
    fields = [f.upper() for f in c["fields"]]
    fsize = min(34, 34 * (W - 46 * len(fields)) / sum(p.width(f, "poster", 34) for f in fields))
    if fsize < 22:
        raise SystemExit("The strip is full: take out one of the fields or shorten them")
    widths = [p.width(f, "poster", fsize) for f in fields]
    gap = (W - sum(widths)) / len(widths)
    one, at = "", gap / 2
    for f, w in zip(fields, widths):
        one += p.text(at, top + 29 + fsize * .343, f, "poster", fsize, BLACK) + f'<circle cx="{at + w + gap / 2:.1f}" cy="{top + 29}" r="5"/>'
        at += w + gap
    p.css += f".run{{animation:run 20s linear infinite}}@keyframes run{{to{{transform:translateX(-{W}px)}}}}"
    p.add(f'<clipPath id="strip"><path d="M0 {top}H{W}V{H - 22}a22 22 0 0 1 -22 22H22a22 22 0 0 1 -22 -22Z"/></clipPath><g clip-path="url(#strip)"><rect y="{top}" width="{W}" height="{strip}" fill="{WHITE}"/>'
          f'<g class="run">{one}<g transform="translate({W} 0)">{one}</g></g></g>'
          f'<path d="M.5 {top}V{H - 22}a21.5 21.5 0 0 0 21.5 21.5H{W - 22}a21.5 21.5 0 0 0 21.5 -21.5V{top}" fill="none" stroke="#d4d4d4"/>')  # an edge for GitHub's light mode
    p.save("hero")


def tools():
    c = CFG["tools"]
    p = Picture(1, f'{c["ask"]} {", ".join(c["list"])}.')
    size, pad, room = 23, 22, W - EDGE - FROM
    rows, x = [[]], 0
    for s in c["list"]:
        w = p.width(s, "text", size) + 32
        if x + w > room - 2 * pad:
            rows.append([])
            x = 0
        rows[-1].append((x, s, w))
        x += w + 9
    chips = lambda x0, y0: "".join(f'<g><rect x="{x0 + x:.1f}" y="{y0 + r * 51}" width="{w:.1f}" height="42" rx="21" fill="{BLACK}"/>{p.text(x0 + x + 16, y0 + r * 51 + 29, s, "text", size, WHITE)}</g>'
                                   for r, row in enumerate(rows) for x, s, w in row)
    y, t = exchange(p, c["ask"], [])
    p.typing(FROM, y, t, t + .9, WHITE, BLACK)
    h = 2 * pad + 51 * len(rows) - 9
    w = max(row[-1][0] + row[-1][2] for row in rows) + 2 * pad
    p.pop(t + .9, bubble(FROM, y, w, h, WHITE, True) + chips(FROM + pad, y + pad), (FROM, y + h))
    finish(p, y + h + 8, {})
    p.save("tools")


def arabic():
    c, size = CFG["arabic"], 29
    for line in (c["ask"], *c["say"]):
        if line not in ARABIC:
            raise SystemExit("An Arabic line changed: run tools/arabic.py first")
    k = size / 1000
    put = lambda s, fill: (ARABIC[s]["advance"] * k, lambda x, y: f'<path transform="translate({x:.1f} {y - 1:.1f}) scale({k:g})" fill="{fill}" d="{ARABIC[s]["d"]}"/>')
    p = Picture(1, " ".join((c["ask"], *c["say"])))
    y, _ = exchange(p, "", c["say"], draw_ask=put(c["ask"], WHITE), draw_say=[put(s, BLACK) for s in c["say"]])
    finish(p, y - 2, {})
    p.save("arabic")


def box():
    """Where you type. The questions write themselves, in turn, for ever."""
    qs, H, size, each = CFG["box"]["questions"], 136, 27, 4.6
    total = each * len(qs)
    p = Picture(H, "Ask me something else, on my portfolio", round_bottom=True)
    p.add(f'<rect x="{EDGE}" y="30" width="{W - 2 * EDGE}" height="78" rx="39" fill="{WHITE}"/>')
    x, stops = EDGE + 34, []
    for q, s in enumerate(qs):
        begin = q * each
        stops.append((begin, 0))
        for i, ch in enumerate(s):
            on = begin + .3 + i * .045
            still = "" if q == 0 else ' opacity="0"'  # without animation the first line stands there
            p.add(p.text(x + p.width(s[:i], "text", size), 78.5, ch, "text", size, BLACK, f'{still} class="q{q}_{i}"'))
            p.css += (f".q{q}_{i}{{animation:q{q}_{i} {total:g}s step-end infinite both}}@keyframes q{q}_{i}{{0%{{opacity:0}}"
                      f"{100 * on / total:.2f}%{{opacity:1}}{100 * (begin + each - .35) / total:.2f}%,to{{opacity:0}}}}")
            stops.append((on, p.width(s[:i + 1], "text", size)))
        stops.append((begin + each - .35, 0))
    p.css += (f".v{{animation:go {total:g}s step-end infinite both}}@keyframes go{{" + "".join(f"{100 * a / total:.2f}%{{transform:translateX({b:.1f}px)}}" for a, b in stops)
              + "to{transform:none}}.s{display:none}@media (prefers-reduced-motion:reduce){.s{display:inline}.v{display:none}}")
    caret = f'<rect x="{x + 3}" y="55" width="4" height="29" fill="{BLACK}" class="c"/>'
    p.add(f'<g class="s" transform="translate({p.width(qs[0], "text", size):.1f} 0)">{caret}</g><g class="v">{caret}</g>')
    cx = W - EDGE - 39
    p.add(f'<circle cx="{cx}" cy="69" r="30" fill="{BLACK}"/><path d="M{cx} 82V57M{cx - 11} 67L{cx} 56L{cx + 11} 67" fill="none" stroke="{WHITE}" '
          'stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>')
    p.save("box")


# ---------------------------------------------------------------- the buttons

def button(name, label, w, primary):
    H = 62
    p = Picture(H, label, "none", w=w)
    p.add(f'<rect x="1" y="1" width="{w - 2}" height="{H - 2}" rx="{H / 2 - 1}" fill="{WHITE if primary else BLACK}" stroke="{"#c9c9c9" if primary else "#4a4a4a"}" stroke-width="1.6"/>')
    return p


def portfolio_button():
    """The big one: three lines take turns, the eye of the logo beats, the arrow leaves and comes back."""
    c, w, H, each = CFG["buttons"], 378, 62, 3.0
    p = button("portfolio", "See my portfolio", w, True)
    k = .25
    p.add(f'<g transform="translate(26 {H / 2 - 50 * k}) scale({k})"><path d="{LOGO}"/><circle class="eye" cx="79.82" cy="79.82" r="15.18"/></g>')
    p.css += ".eye{transform-box:fill-box;transform-origin:center;animation:eye 1.6s ease-in-out infinite}@keyframes eye{50%{transform:scale(.45)}}"
    lines = c["portfolio"]
    total = each * len(lines)
    p.add(f'<clipPath id="slot"><rect x="78" y="8" width="{w - 150}" height="{H - 16}"/></clipPath><g clip-path="url(#slot)">')
    for i, line in enumerate(lines):
        size = min(22, 22 * (w - 158) / p.width(line, "display", 22))
        at = i * each
        up, here, down = "transform:translateY(-44px)", "transform:none", "transform:translateY(44px)"
        frames = ([(0, here), (each - .35, here), (each, up), (each + .01, down), (total - .35, down), (total, here)] if i == 0 else
                  [(0, down), (at - .35, down), (at, here), (at + each - .35, here), (min(at + each, total), up), (total, up)])
        n = p.loop(total, frames)
        p.add(f'<g class="{n}{"" if i == 0 else " rest"}">{p.text(82, 39, line, "display", size, BLACK)}</g>')
    p.css += "@media (prefers-reduced-motion:reduce){.rest{display:none}}"
    go = p.loop(2.4, [(0, "transform:none"), (.9, "transform:none"), (1.25, "transform:translate(30px,-30px)"), (1.26, "transform:translate(-30px,30px)"), (1.65, "transform:none"), (2.4, "transform:none")])
    p.add(f'</g><circle cx="{w - 32}" cy="31" r="21"/><clipPath id="disc"><circle cx="{w - 32}" cy="31" r="20"/></clipPath><g clip-path="url(#disc)">'
          f'<path class="{go}" d="M{w - 39} 38L{w - 25} 24M{w - 36} 24H{w - 25}V35" fill="none" stroke="{WHITE}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></g>')
    p.save("button-portfolio")


ICONS = {  # 24 x 24, drawn for this page
    "people": (f'<g fill="{WHITE}"><circle cx="8.5" cy="7.5" r="4"/><path d="M1 21a7.5 7.5 0 0 1 15 0Z"/></g>'
               f'<g class="move" stroke="{WHITE}" stroke-width="2.8" stroke-linecap="round"><path d="M19.5 7v8M15.5 11h8"/></g>',
               ".move{transform-box:fill-box;transform-origin:center;animation:move 3s infinite}@keyframes move{0%,55%{transform:none}75%,to{transform:rotate(180deg)}}"),
    "bars": (f'<g fill="{WHITE}"><rect class="b" x="1" y="11" width="6" height="11" rx="1.4"/><rect class="b" style="animation-delay:.25s" x="9" y="3" width="6" height="19" rx="1.4"/>'
             f'<rect class="b" style="animation-delay:.5s" x="17" y="14" width="6" height="8" rx="1.4"/></g>',
             ".b{transform-box:fill-box;transform-origin:bottom;animation:b 2.4s ease-in-out infinite}@keyframes b{0%,to{transform:none}50%{transform:scaleY(.4)}}"),
    "code": (f'<g fill="none" stroke="{WHITE}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path class="l" d="M7 6L1.5 12L7 18"/><path class="r" d="M17 6L22.5 12L17 18"/><path d="M13.6 4L10.4 20"/></g>',
             ".l{animation:l 2.2s ease-in-out infinite}.r{animation:r 2.2s ease-in-out infinite}@keyframes l{50%{transform:translateX(3px)}}@keyframes r{50%{transform:translateX(-3px)}}"),
}


def small_button(name, label, icon, wait):
    """A light runs round the edge while the icon moves."""
    w, H, size = 150, 62, 15.4
    p = button(name, label, w, False)
    art, css = ICONS[icon]
    p.css += css + (f".edge{{animation:edge 4.5s {wait:g}s linear infinite}}@keyframes edge{{to{{stroke-dashoffset:-1}}}}"
                    "@media (prefers-reduced-motion:reduce){.edge{display:none}}")
    p.add(f'<rect class="edge" x="5" y="5" width="{w - 10}" height="{H - 10}" rx="{H / 2 - 5}" fill="none" stroke="{WHITE}" stroke-width="2.4" stroke-linecap="round" pathLength="1" stroke-dasharray=".16 .84"/>')
    size = min(size, size * (w - 24 - 9 - 20) / p.width(label, "display", size))
    x = (w - 24 - 9 - p.width(label, "display", size)) / 2
    p.add(f'<g transform="translate({x:.1f} 19)">{art}</g>{p.text(x + 33, 36.4, label, "display", size, WHITE)}')
    p.save(f"button-{name}")


if __name__ == "__main__":
    (ROOT / "assets").mkdir(exist_ok=True)
    hero()
    portfolio_button()
    small_button("linkedin", "LinkedIn", "people", 0)
    small_button("kaggle", "Kaggle", "bars", -1.5)
    small_button("codeforces", "Codeforces", "code", -3)
    talk("tailix", "tailix", round_top=True)
    card("ask-tailix", ask_tailix)
    card("search", search)
    card("photo", photo)
    talk("mekdam", "mekdam")
    card("impound", impound)
    card("horses", horses)
    card("firewatch", firewatch)
    talk("fooled", "fooled")
    card("clv", clv)
    tools()
    arabic()
    box()
