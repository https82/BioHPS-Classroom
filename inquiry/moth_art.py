"""Procedural tree bark and paper cutouts for the observation activity."""
from base64 import b64encode
from functools import lru_cache
from io import BytesIO
from math import sin
from random import Random

from PIL import Image, ImageDraw


@lru_cache(maxsize=2)
def bark(light):
    """One texture with two tonal ranges. Reuse it across learners and replays."""
    rng = Random(9412)
    tone = (191, 182, 151) if light else (79, 72, 58)
    img = Image.new('RGB', (900, 600), tone)
    d = ImageDraw.Draw(img, 'RGBA')

    def ink(v, alpha=255):
        return tuple(max(0, min(255, k+v)) for k in tone) + (alpha,)

    def stream(x, y):
        return int(x + 9*sin(y/76+x*.024) + 4*sin(y/21+x*.014) + 2*sin(y*.15+x*.008))

    for x in range(-30, 940, 6):
        path = [(stream(x, y), y) for y in range(-5, 615, 4)]
        d.line(path, ink(rng.randint(-25, 22), 190), rng.randint(6, 19))
    for _ in range(1200):
        x, y = rng.randint(-40, 910), rng.randint(-130, 590)
        w, h = rng.randint(4, 36), rng.randint(20, 172)
        offsets = list(range(0, h, 4))
        edge = [(stream(x, y+j)+rng.randint(-3, 3), y+j) for j in offsets]
        other = [(stream(x+w, y+j)+rng.randint(-4, 4), y+j+rng.randint(1, 9))
                 for j in reversed(offsets)]
        d.polygon(edge+other, ink(rng.randint(-34, 33), rng.randint(45, 150)))
        if rng.random() < .6:
            d.line(edge, ink(-60, 90), rng.randint(1, 4))
            d.line([(x+2, y) for x, y in edge], ink(57, 120), 1)
    for _ in range(320):
        x, y = rng.randint(-12, 912), rng.randint(-80, 613)
        path = [(stream(x, y+j)+rng.randint(-2, 2), y+j)
                for j in range(0, rng.randint(14, 130), 5)]
        d.line(path, ink(-90, 98), rng.choice((1, 1, 2, 3)))
        for a, b in path[::5]:
            d.line([(a, b), (a+4, b-8), (a+3, b-15)], ink(-70, 90))
    for _ in range(54):
        x, y = rng.randint(0, 900), rng.randint(0, 600)
        moss = (140, 154, 106) if light else (106, 119, 75)
        for _ in range(rng.randint(30, 110)):
            a, b = int(rng.gauss(x, 12)), int(rng.gauss(y, 16))
            r = rng.randint(1, 6)
            shift = rng.randint(-22, 22)
            fill = tuple(n+shift for n in moss)+(rng.randint(42, 150),)
            d.ellipse((a-r, b-r, a+r, b+r), fill, ink(55, 60))
    for _ in range(24000):
        x, y = rng.randint(0, 900), rng.randint(0, 600)
        d.line((x, y, x+rng.randint(-1, 1), y+rng.randint(1, 6)), ink(rng.choice((-72, 65)), 77))
    stream_io = BytesIO()
    img.save(stream_io, 'JPEG', quality=86, subsampling=0)
    return 'data:image/jpeg;base64,' + b64encode(stream_io.getvalue()).decode('ascii')


def paper(pale):
    base, dust, vein, hi = (('#cfc4a7','#b6aa88','#897c5e','#f7edd2') if pale else
                            ('#51493e','#615846','#2f2c23','#958369'))
    half = f"""
    <path d="M1 0 Q35 -10 33 8 Q30 26 10 28 Q3 29 1 18Z" fill="{dust}"/>
    <path d="M4 18Q22 25 29 10 M9 25L23 13" fill="none" stroke="{vein}" opacity=".7"/>
    <path d="M2 -13 Q24 -19 46 -8 Q44 3 34 12 L30 10 26 16 22 14 18 19 4 13Z" fill="{base}" stroke="{vein}" stroke-width=".8"/>
    <path d="M6 -12 Q24 -16 44 -7 L36 -6 30 -9 28 -6 21 -10 17 -6Z" fill="{hi}" opacity=".55"/>
    <path d="M20 -13L25 -4 21 -2 22 3 15 7 16 12 M31 -12L34 -4 29 0 30 4 23 6 22 13"
          stroke="{vein}" stroke-width="2.6" fill="none" opacity=".62"/>
    <path d="M2 -10L40 3 M3 -9L28 12 M3 -9L17 17" stroke="{vein}" fill="none" opacity=".46"/>
    <ellipse cx="17" cy="-3" rx="3.5" ry="2.2" fill="{vein}"/>
    <path d="M2 -17Q5 -29 14 -30" stroke="{vein}" stroke-width="1.65" fill="none"/>
    <path d="M14 10l2 -3m15 -5 1 -2m-9 11 2 -3m13 -11 1 1" stroke="{hi}" stroke-width="2"/>"""
    return (half + '<g transform="scale(-1 1)">'+half+'</g>' +
            f'<ellipse cy="6" rx="4.1" ry="20" fill="{vein}"/><ellipse cy="-6" rx="5" ry="10" fill="{dust}"/>'
            f'<circle cy="-16" r="4" fill="{vein}"/><path d="M-2 -10L-1 4M-3 8H3M-3 13H3M-2 18H2" stroke="{hi}" opacity=".6"/>')


def scene(b, ids=(), *, transparent=False):
    """The same geometry is used for observation, the click targets and the archive."""
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 600">',
           '' if transparent else f'<image width="900" height="600" href="{bark(b["light"])}"/>',
           '<defs><g id="p">'+paper(True)+'</g><g id="d">'+paper(False)+'</g></defs>']
    for spot in b['spots']:
        icon = 'p' if spot['pale'] else 'd'
        out.append(f'<use href="#{icon}" transform="translate({spot["x"]} {spot["y"]}) rotate({spot["angle"]})"/>')
    for n, i in enumerate(ids, 1):
        x, y = b['spots'][i]['x'], b['spots'][i]['y']
        out.append(f'<g transform="translate({x} {y})"><circle r="49" stroke="#ffdf75" stroke-width="5" fill="none"/>'
                   f'<circle cx="37" cy="-32" r="20" fill="#fff3bf"/><text x="37" y="-20" text-anchor="middle" '
                   f'font-size="34" font-family="sans-serif" font-weight="bold" fill="#173a31">{n}</text></g>')
    out.append('</svg>')
    return 'data:image/svg+xml;base64,'+b64encode(''.join(out).encode()).decode('ascii')
