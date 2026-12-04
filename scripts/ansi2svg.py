"""Render a tmux `capture-pane -e` dump as an SVG terminal screenshot.

Usage: ansi2svg.py SCREEN.ansi OUT.svg FIRST_LINE [LAST_LINE]
Lines are counted from 0, and LAST_LINE is excluded, as in a Python slice.
"""
import re
import sys
import unicodedata
from html import escape

BASE16 = ["#000000", "#cd3131", "#0dbc79", "#e5e510", "#2472c8", "#bc3fbc", "#11a8cd", "#e5e5e5",
          "#666666", "#f14c4c", "#23d18b", "#f5f543", "#3b8eea", "#d670d6", "#29b8db", "#ffffff"]
FG, BG = "#d4d4d4", "#1e1e1e"


def xterm(n):
    if n < 16:
        return BASE16[n]
    if n < 232:
        n -= 16
        lv = [0, 95, 135, 175, 215, 255]
        return "#%02x%02x%02x" % (lv[n // 36], lv[n // 6 % 6], lv[n % 6])
    v = 8 + (n - 232) * 10
    return "#%02x%02x%02x" % (v, v, v)


def width(ch):
    return 2 if unicodedata.east_asian_width(ch) in "WF" else 1


def parse(line):
    """Yield (col, char, style) for one line."""
    st = {"fg": None, "bg": None, "bold": False, "dim": False}
    col = 0
    for tok in re.split(r"(\x1b\[[0-9;]*m)", line):
        if tok.startswith("\x1b["):
            ps = [int(p) if p else 0 for p in tok[2:-1].split(";")]
            i = 0
            while i < len(ps):
                p = ps[i]
                if p == 0:
                    st = {"fg": None, "bg": None, "bold": False, "dim": False}
                elif p == 1:
                    st["bold"] = True
                elif p == 2:
                    st["dim"] = True
                elif p == 22:
                    st["bold"] = st["dim"] = False
                elif p in (38, 48):
                    key = "fg" if p == 38 else "bg"
                    if ps[i + 1] == 5:
                        st[key] = xterm(ps[i + 2]); i += 2
                    else:
                        st[key] = "#%02x%02x%02x" % tuple(ps[i + 2:i + 5]); i += 4
                elif p == 39:
                    st["fg"] = None
                elif p == 49:
                    st["bg"] = None
                elif 30 <= p <= 37:
                    st["fg"] = BASE16[p - 30]
                elif 90 <= p <= 97:
                    st["fg"] = BASE16[p - 82]
                elif 40 <= p <= 47:
                    st["bg"] = BASE16[p - 40]
                i += 1
            continue
        for ch in tok:
            yield col, ch, dict(st)
            col += width(ch)


def main(src, dst, first, last):
    lines = open(src, encoding="utf-8").read().split("\n")[first:last]
    cw, lh, pad, bar = 8.4, 19, 16, 30
    cols = max((c + width(ch) for l in lines for c, ch, _ in parse(l)), default=80)
    W = int(cols * cw + pad * 2)
    H = int(len(lines) * lh + pad * 2 + bar)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<rect width="{W}" height="{H}" rx="8" fill="{BG}"/>',
           '<circle cx="20" cy="15" r="6" fill="#ff5f57"/><circle cx="40" cy="15" r="6" fill="#febc2e"/>'
           '<circle cx="60" cy="15" r="6" fill="#28c840"/>',
           '<g font-family="\'JetBrains Mono\',\'DejaVu Sans Mono\',Menlo,Consolas,monospace" font-size="14">']
    for row, line in enumerate(lines):
        y = pad + bar + row * lh
        cells = list(parse(line))
        for c, ch, st in cells:
            if st["bg"]:
                out.append(f'<rect x="{pad + c * cw:.1f}" y="{y:.1f}" width="{cw * width(ch):.1f}" '
                           f'height="{lh}" fill="{st["bg"]}"/>')
        # One <text> per style run, with an x for every glyph so cells line up whatever the font.
        runs = []
        for c, ch, st in cells:
            k = (st["fg"], st["bold"], st["dim"])
            if not runs or runs[-1][0] != k:
                runs.append((k, []))
            runs[-1][1].append((c, ch))
        for (fg, bold, dim), chars in runs:
            chars = [(c, ch) for c, ch in chars if ch != " "]
            if not chars:
                continue
            xs = " ".join(f"{pad + c * cw + ((2 * cw - 14) / 2 if width(ch) == 2 else 0):.1f}" for c, ch in chars)
            attrs = f'fill="{fg or FG}"' + (' font-weight="bold"' if bold else "") + \
                    (' opacity="0.6"' if dim else "")
            out.append(f'<text x="{xs}" y="{y + 14:.1f}" {attrs}>{escape("".join(ch for _, ch in chars))}</text>')
    out.append("</g></svg>")
    open(dst, "w", encoding="utf-8").write("\n".join(out) + "\n")


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__.strip())
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else None)
