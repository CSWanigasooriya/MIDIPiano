#!/usr/bin/env python3
"""Generates the launcher icon as Android vector drawables and an HTML page for the store icon.

Usage (repo root):  python3 tools/make_icon.py .   [ICON_STYLE=cute|flat|3d]
Then render the 512px store icon:  Chrome --headless=new --window-size=512,512 --screenshot=store-listing/app-icon-512.png file://$PWD/store-listing/src/icon.html
and convert to store-listing/upload/app-icon-512.jpg with sips.
"""
import sys, os

OUT = sys.argv[1]  # repo root

# ---- geometry (108 x 108 adaptive-icon viewport) -------------------------------------------------
TX, TY, TS = 26.0, 26.0, 56.0   # keyboard tile
TR = 9.0                         # tile corner radius
WHITE = 5
KW = TS / WHITE                  # white key pitch
BLACK_AT = [1, 2, 4]             # black key sits on the boundary after white key k-1
PRESSED = 2                      # the lit (teal) white key
STRIP = 5.0                      # fallboard strip along the top
BLACK_W, BLACK_TOP, BLACK_BOT = 6.8, TY, TY + 31.0
LIP, LIP_PRESSED = 2.0, 1.0

def rrect(x, y, w, h, tl=0, tr=0, br=0, bl=0):
    return (f"M{x+tl:.2f},{y:.2f}H{x+w-tr:.2f}"
            + (f"A{tr:.2f},{tr:.2f} 0 0 1 {x+w:.2f},{y+tr:.2f}" if tr else "")
            + f"V{y+h-br:.2f}"
            + (f"A{br:.2f},{br:.2f} 0 0 1 {x+w-br:.2f},{y+h:.2f}" if br else "")
            + f"H{x+bl:.2f}"
            + (f"A{bl:.2f},{bl:.2f} 0 0 1 {x:.2f},{y+h-bl:.2f}" if bl else "")
            + f"V{y+tl:.2f}"
            + (f"A{tl:.2f},{tl:.2f} 0 0 1 {x+tl:.2f},{y:.2f}" if tl else "") + "Z")

# ---- element list: dicts with path, and fill / stroke ---------------------------------------------
# fill: ("solid", "#RRGGBB", alpha)  or ("grad", (x1,y1,x2,y2), [(offset,"#RRGGBB"),...])
def solid(c, a=1.0): return ("solid", c, a)
def grad(x1, y1, x2, y2, stops): return ("grad", (x1, y1, x2, y2), stops)

def build(mono=False):
    els = []
    clip = rrect(TX, TY, TS, TS, TR, TR, TR, TR)
    if mono:
        # tile outline, key dividers and solid black keys: reads as a keyboard in any tint
        outer = rrect(TX, TY, TS, TS, TR, TR, TR, TR)
        inner = rrect(TX + 2.2, TY + 2.2, TS - 4.4, TS - 4.4, TR - 2.2, TR - 2.2, TR - 2.2, TR - 2.2)
        els.append(dict(path=outer + inner, fill=solid("#FFFFFF"), evenodd=True))
        for k in range(1, WHITE):
            x = TX + k * KW
            els.append(dict(path=rrect(x - 0.6, TY + 2, 1.2, TS - 4), fill=solid("#FFFFFF")))
        for k in BLACK_AT:
            x = TX + k * KW
            els.append(dict(path=rrect(x - BLACK_W / 2, TY + 2, BLACK_W, BLACK_BOT - TY - 2, 0, 0, 1.6, 1.6), fill=solid("#FFFFFF")))
        return els, None

    # soft drop shadow from a single light at the top-left: it falls to the bottom-right and leaves the top-left edges clean
    N, SPREAD, DX, DY = 10, 1.6, 1.0, 1.5
    for i in range(N):
        g = SPREAD * (N - i) / N
        els.append(dict(path=rrect(TX - g + DX, TY - g + DY, TS + 2 * g, TS + 2 * g, TR + g, TR + g, TR + g, TR + g),
                        fill=solid("#1D3F73", 0.03), noclip=True))
    # dark body: shows through as the gaps between keys
    els.append(dict(path=clip, fill=solid("#04100E"), noclip=True))

    # white keys
    for i in range(WHITE):
        first, last = i == 0, i == WHITE - 1
        x = TX + i * KW + (0 if first else 0.45)
        w = KW - (0.45 if first or last else 0.9)
        top = TY
        h = TS
        lit = (i == PRESSED)
        lip = LIP_PRESSED if lit else LIP
        # outer keys carry the tile's rounded corners themselves, so no clip path is needed
        body = rrect(x, top, w, h, TR if first else 0, TR if last else 0, TR if last else 2.2, TR if first else 2.2)
        if lit:
            els.append(dict(path=body, fill=grad(0, TY, 0, TY + TS, [(0, "#9DF6E0"), (0.55, "#3FD4B6"), (1, "#0EAE8D")])))
        else:
            els.append(dict(path=body, fill=grad(0, TY, 0, TY + TS, [(0, "#B9C6C2"), (0.5, "#F6F9F8"), (1, "#E1E9E6")])))
        # side shading
        els.append(dict(path=body, fill=grad(x, 0, x + w, 0, [(0, "#000000", 0.20), (0.14, "#000000", 0.0), (0.86, "#000000", 0.0), (1, "#000000", 0.20)])))
        # front lip: face of the key
        ly = top + h - lip
        o = (ly - TY) / TS
        band, a = ("#00301F", 0.28) if lit else ("#000000", 0.16)
        els.append(dict(path=body, fill=grad(0, TY, 0, TY + TS, [(0, band, 0.0), (round(o, 4), band, 0.0), (round(o, 4), band, a), (1, band, a)])))
        hl = 0.25 / TS
        els.append(dict(path=body, fill=grad(0, TY, 0, TY + TS, [(0, "#FFFFFF", 0.0), (round(o - hl, 4), "#FFFFFF", 0.0), (round(o - hl, 4), "#FFFFFF", 0.7),
                                                                 (round(o + hl, 4), "#FFFFFF", 0.7), (round(o + hl, 4), "#FFFFFF", 0.0), (1, "#FFFFFF", 0.0)])))

    # shadows of the black keys on the white keys
    for k in BLACK_AT:
        cx = TX + k * KW
        for g, a in [(1.3, 0.05), (0.7, 0.07)]:
            els.append(dict(path=rrect(cx - BLACK_W / 2 - g + 0.9, BLACK_TOP, BLACK_W + 2 * g, BLACK_BOT - BLACK_TOP + 0.8 + g, 0, 0, 2.2, 2.2),
                            fill=solid("#000000", a)))

    # black keys: body, glossy inset face, light rim
    for k in BLACK_AT:
        cx = TX + k * KW
        x = cx - BLACK_W / 2
        body = rrect(x, BLACK_TOP, BLACK_W, BLACK_BOT - BLACK_TOP, 0, 0, 1.4, 1.4)
        els.append(dict(path=body, fill=grad(0, TY, 0, BLACK_BOT, [(0, "#2A3A3C"), (1, "#020807")])))
        els.append(dict(path=body, fill=solid("#FFFFFF", 0.0), stroke=("#FFFFFF", 0.28, 0.4)))
        fx, fw = x + 0.7, BLACK_W - 1.4
        face = rrect(fx, BLACK_TOP, fw, BLACK_BOT - BLACK_TOP - 1.4, 0, 0, 1.0, 1.0)
        els.append(dict(path=face, fill=grad(fx, 0, fx + fw, 0, [(0, "#0C1414"), (0.5, "#3A4B4E"), (1, "#0C1414")])))
        els.append(dict(path=face, fill=grad(0, TY, 0, BLACK_BOT - 1.4, [(0, "#000000", 0.0), (1, "#000000", 0.5)])))
        els.append(dict(path=face, fill=solid("#FFFFFF", 0.0), stroke=("#FFFFFF", 0.38, 0.45)))

    return els, None


def build_flat():
    """Material-style flat version: no baked shadow, gloss or gradients; a navy body shows as the outline and key gaps."""
    NAVY, TEAL = "#16253D", "#27C4A5"
    B, GAP = 1.0, 0.9
    els = [dict(path=rrect(TX, TY, TS, TS, TR, TR, TR, TR), fill=solid(NAVY))]
    pitch = (TS - 2 * B) / WHITE
    for i in range(WHITE):
        first, last = i == 0, i == WHITE - 1
        x = TX + B + i * pitch + (0 if first else GAP / 2)
        w = pitch - (GAP / 2 if first or last else GAP)
        r = TR - B
        body = rrect(x, TY + B, w, TS - 2 * B, r if first else 0, r if last else 0, r if last else 1.6, r if first else 1.6)
        els.append(dict(path=body, fill=solid(TEAL if i == PRESSED else "#FFFFFF")))
    for k in BLACK_AT:
        cx = TX + B + k * pitch
        els.append(dict(path=rrect(cx - BLACK_W / 2, TY + B, BLACK_W, BLACK_BOT - TY - B, 0, 0, 1.6, 1.6), fill=solid(NAVY)))
    return els, None


def ell(cx, cy, rx, ry):
    return f"M{cx-rx:.2f},{cy:.2f}A{rx:.2f},{ry:.2f} 0 1 0 {cx+rx:.2f},{cy:.2f}A{rx:.2f},{ry:.2f} 0 1 0 {cx-rx:.2f},{cy:.2f}Z"

def build_cute():
    """Cute and soft-3D, like the germ and hamster: chubby rounded keys, gradients and gloss, a happy face on the pressed key."""
    NAVY, PINK = "#2B2350", "#FFB0C6"
    B, GAP, R = 1.1, 1.0, 9.0
    Y0, Y1 = TY, TY + TS
    els = []
    # tight contact shadow, light from the top-left
    N, SPREAD, DX, DY = 10, 1.6, 1.0, 1.5
    for i in range(N):
        g = SPREAD * (N - i) / N
        els.append(dict(path=rrect(TX - g + DX, TY - g + DY, TS + 2 * g, TS + 2 * g, R + g, R + g, R + g, R + g),
                        fill=solid("#1D3F73", 0.03), noclip=True))
    els.append(dict(path=rrect(TX, TY, TS, TS, R, R, R, R), fill=grad(0, Y0, 0, Y1, [(0, "#3A3068"), (1, "#1C1640")])))
    pitch = (TS - 2 * B) / WHITE
    bodies = []
    for i in range(WHITE):
        first, last = i == 0, i == WHITE - 1
        x = TX + B + i * pitch + (0 if first else GAP / 2)
        w = pitch - (GAP / 2 if first or last else GAP)
        r = R - B
        body = rrect(x, TY + B, w, TS - 2 * B, r if first else 0, r if last else 0, r if last else (1.8 if first else 4.2), r if first else (1.8 if last else 4.2))
        bodies.append((body, x, w))
        if i == PRESSED:
            els.append(dict(path=body, fill=grad(0, Y0, 0, Y1, [(0, "#B4F8E6"), (0.5, "#6FE3C6"), (1, "#3CC7A6")])))
        else:
            els.append(dict(path=body, fill=grad(0, Y0, 0, Y1, [(0, "#FFFFFF"), (0.55, "#FFFFFF"), (1, "#D5DFF4")])))
        # soft side shading so each key reads as a plump pillow
        els.append(dict(path=body, fill=grad(x, 0, x + w, 0, [(0, "#2B2350", 0.10), (0.18, "#2B2350", 0.0), (0.82, "#2B2350", 0.0), (1, "#2B2350", 0.10)])))
        # glossy highlight along the bottom lip
        els.append(dict(path=body, fill=grad(0, Y0, 0, Y1, [(0, "#FFFFFF", 0.0), (0.86, "#FFFFFF", 0.0), (0.88, "#FFFFFF", 0.65), (0.905, "#FFFFFF", 0.0), (1, "#FFFFFF", 0.0)])))
    # black keys: flush with the top border, soft shadow on the white keys, glossy plump bodies
    for k in BLACK_AT:
        cx = TX + B + k * pitch
        x = cx - BLACK_W / 2
        h = BLACK_BOT - TY
        for g, a in [(1.2, 0.05), (0.6, 0.07)]:
            els.append(dict(path=rrect(x - g + 0.5, TY + B, BLACK_W + 2 * g, h - B + g + 0.8, 0, 0, 3.2 + g, 3.2 + g), fill=solid("#2B2350", a)))
        body = rrect(x, TY, BLACK_W, h, 0, 0, 3.2, 3.2)
        els.append(dict(path=body, fill=grad(0, Y0, 0, BLACK_BOT, [(0, "#2B2350"), (1, "#16113A")])))
        els.append(dict(path=body, fill=grad(x, 0, x + BLACK_W, 0, [(0, "#FFFFFF", 0.0), (0.22, "#FFFFFF", 0.16), (0.5, "#FFFFFF", 0.0), (1, "#000000", 0.18)])))
        gl = rrect(x + 1.0, TY + B + 0.6, 1.3, h - 9.0, 0.65, 0.65, 0.65, 0.65)
        els.append(dict(path=gl, fill=solid("#FFFFFF", 0.30)))
    return els, None

# ---- Android vector writers ----------------------------------------------------------------------
def hex_argb(c, a):
    return "#%02X%s" % (round(a * 255), c.lstrip("#"))

def vec_path(el):
    d = el["path"]
    out = []
    attrs = f'android:pathData="{d}"'
    if el.get("evenodd"): attrs += ' android:fillType="evenOdd"'
    f = el["fill"]
    stroke = el.get("stroke")
    extra = ""
    if stroke:
        attrs += f' android:strokeColor="{hex_argb(stroke[0], stroke[1])}" android:strokeWidth="{stroke[2]}" android:strokeLineCap="round"'
        # transparent fill
        attrs += ' android:fillColor="#00000000"'
        return f'        <path {attrs} />'
    if f[0] == "solid":
        attrs += f' android:fillColor="{hex_argb(f[1], f[2])}"'
        return f'        <path {attrs} />'
    (x1, y1, x2, y2), stops = f[1], f[2]
    items = "\n".join(
        f'                    <item android:offset="{s[0]}" android:color="{hex_argb(s[1], s[2] if len(s) > 2 else 1.0)}" />' for s in stops)
    return (f'        <path {attrs}>\n            <aapt:attr name="android:fillColor">\n'
            f'                <gradient android:type="linear" android:startX="{x1:.2f}" android:startY="{y1:.2f}" android:endX="{x2:.2f}" android:endY="{y2:.2f}">\n'
            f'{items}\n                </gradient>\n            </aapt:attr>\n        </path>')

def write_foreground(els, clip):
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             '<vector xmlns:android="http://schemas.android.com/apk/res/android"',
             '    xmlns:aapt="http://schemas.android.com/aapt"',
             '    android:width="108dp" android:height="108dp"',
             '    android:viewportWidth="108" android:viewportHeight="108">']
    lines.append(f'    <group android:scaleX="{ICON_SCALE}" android:scaleY="{ICON_SCALE}" android:pivotX="54" android:pivotY="54">')
    for e in els: lines.append(vec_path(e))
    lines.append('    </group>')
    lines.append('</vector>')
    return "\n".join(lines) + "\n"

def write_mono(els):
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             '<vector xmlns:android="http://schemas.android.com/apk/res/android"',
             '    android:width="108dp" android:height="108dp"',
             '    android:viewportWidth="108" android:viewportHeight="108">']
    lines.append(f'    <group android:scaleX="{ICON_SCALE}" android:scaleY="{ICON_SCALE}" android:pivotX="54" android:pivotY="54">')
    for e in els: lines.append(vec_path(e))
    lines.append('    </group>')
    lines.append('</vector>')
    return "\n".join(lines) + "\n"

ICON_SCALE = 0.88   # keyboard size inside the adaptive icon: leaves padding to the circular mask
BG_STOPS = [(0, "#F7FBFF"), (1, "#D3E6FA")]
def write_background():
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    xmlns:aapt="http://schemas.android.com/aapt"\n'
            '    android:width="108dp" android:height="108dp"\n'
            '    android:viewportWidth="108" android:viewportHeight="108">\n'
            '    <path android:pathData="M0,0H108V108H0Z">\n'
            '        <aapt:attr name="android:fillColor">\n'
            '            <gradient android:type="linear" android:startX="0" android:startY="0" android:endX="108" android:endY="108">\n'
            f'                <item android:offset="0" android:color="{BG_STOPS[0][1]}" />\n'
            f'                <item android:offset="1" android:color="{BG_STOPS[1][1]}" />\n'
            '            </gradient>\n'
            '        </aapt:attr>\n'
            '    </path>\n'
            '</vector>\n')

# ---- SVG writer (store icon) -----------------------------------------------------------------------
def svg_fill(el, defs, n):
    f = el["fill"]
    if el.get("stroke"):
        s = el["stroke"]
        return f'fill="none" stroke="{s[0]}" stroke-opacity="{s[1]}" stroke-width="{s[2]}" stroke-linecap="round"'
    if f[0] == "solid":
        return f'fill="{f[1]}" fill-opacity="{f[2]}"'
    (x1, y1, x2, y2), stops = f[1], f[2]
    gid = f"g{n}"
    st = "".join(f'<stop offset="{s[0]}" stop-color="{s[1]}" stop-opacity="{s[2] if len(s) > 2 else 1}"/>' for s in stops)
    defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}">{st}</linearGradient>')
    return f'fill="url(#{gid})"'

def write_html(els, clip):
    defs, shapes = [], []
    for n, e in enumerate(els):
        shapes.append(f'<path d="{e["path"]}" {svg_fill(e, defs, n)}/>')
    # Play crops its own mask over a full-bleed 512 square, so the keyboard is drawn larger than in the adaptive icon.
    view = "17 17 74 74"
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#D3E6FA}'
            'svg{display:block;width:512px;height:512px}</style></head><body>'
            f'<svg viewBox="{view}" xmlns="http://www.w3.org/2000/svg"><defs>'
            f'<linearGradient id="bg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="108" y2="108"><stop offset="0" stop-color="{BG_STOPS[0][1]}"/><stop offset="1" stop-color="{BG_STOPS[1][1]}"/></linearGradient>'
            + "".join(defs) + '</defs>'
            '<rect x="0" y="0" width="108" height="108" fill="url(#bg)"/>'
            + "".join(shapes) + '</svg></body></html>')

if __name__ == "__main__":
    style = os.environ.get('ICON_STYLE', 'cute')   # cute (default), flat, or 3d
    els, clip = build_cute() if style == 'cute' else build_flat() if style == 'flat' else build()
    mels, _ = build(mono=True)
    res = os.path.join(OUT, "app/src/main/res/drawable")
    open(os.path.join(res, "ic_launcher_foreground.xml"), "w").write(write_foreground(els, clip))
    open(os.path.join(res, "ic_launcher_monochrome.xml"), "w").write(write_mono(mels))
    open(os.path.join(res, "ic_launcher_background.xml"), "w").write(write_background())
    open(os.path.join(OUT, "store-listing/src/icon.html"), "w").write(write_html(els, clip))
    print("ok")
