"""Plant investigation apparatus, before any reading. Pure, self-contained SVG."""
from html import escape

from .studio_plants import CASES

PAPER = '#f1f7f5'
INK = '#15554e'
GOLD = '#dc8734'
BLUE = '#477ca7'
EDGE = '#bdd7ce'
WHITE = '#ffffff'


def _path(d, fill='none', stroke='none', w=1):
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


def _rect(x, y, w, h, color, r=0, edge='none', line=1):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
            f'fill="{color}" stroke="{edge}" stroke-width="{line}"/>')


def _oval(x, y, rx, ry, color, edge='none', line=1):
    return (f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{color}" '
            f'stroke="{edge}" stroke-width="{line}"/>')


def _at(x, y, shapes, transform=''):
    return f'<g transform="translate({x} {y}) {transform}">{shapes}</g>'


def _text(x, y, s, size=15, color=INK):
    return (f'<text x="{x}" y="{y}" font-family="Microsoft YaHei,PingFang SC,sans-serif" '
            f'font-size="{size}" font-weight="600" fill="{color}" text-anchor="middle">'
            f'{escape(str(s))}</text>')


def _lamp(x, y, color, light, on=True, spread=44, length=41):
    # Bottom edge of the shade is the origin. Draw the beam behind the housing.
    ray = f'M-20 0H20L{spread} {length}H-{spread}Z'
    shape = _path(ray, light) if on else ''
    shape += _rect(-10, -24, 20, 10, '#507774', 3)
    shape += _path('M-16 -16H16L26 0H-26Z', INK)
    shape += _path('M-13 -12H12M-16 -8H-9', stroke='#83ae9d', w=2)
    shape += _rect(-24, -2, 48, 6, color if on else '#92a7a3', 3)
    if on:
        shape += _path('M-17 6l-6 12M0 6v14M17 6l6 12', stroke=color, w=1.7)
    else:
        shape += _path('M-7 8l14 13M7 8l-14 13', stroke='#6b8485', w=2.3)
    return _at(x, y, shape)


def _blade():
    # A broad blade, petiole at (0, 0), apex at (138, 0).
    return (_path('M0 0Q22 -45 85 -26Q121 -14 138 0Q116 3 90 17Q34 44 0 0Z',
                  '#76bc79', '#327b56', 1.6)
            + _path('M1 0Q65 -5 136 0Q110 5 90 16Q35 43 1 0Z', '#4a9a65')
            + _path('M-15 2Q46 -5 132 0M24 -2Q26 -14 41 -24M45 -2L66 -23'
                    'M74 -2L90 -16M27 -2L43 17M50 -2L71 18M81 -2L95 9',
                    stroke='#ddedb3', w=1.8))


def _clock(x, y, late):
    face = _oval(0, 0, 19, 19, WHITE, INK, 2)
    face += _path('M0 -15v2M0 15v-2M-15 0h2M15 0h-2', stroke=BLUE, w=1.6)
    face += _path('M0 -10V0L9 7' if late else 'M0 -10V0L9 -6', stroke=INK, w=2.4)
    face += _oval(0, 0, 2.6, 2.6, GOLD)
    return _at(x, y, face)


def _carbon(x, y, high):
    molecule = (_rect(-10, -2, 20, 4, '#83a9b5') + _oval(0, 0, 5, 5, INK)
                + _oval(-10, 0, 4, 4, BLUE) + _oval(10, 0, 4, 4, BLUE))
    s = _at(0, 0, molecule, 'rotate(-22)')
    if high:
        s += _at(-20, -14, molecule, 'rotate(15)') + _at(20, 14, molecule, 'rotate(15)')
    return _at(x, y, s)


def _seeds(first, second, autumn):
    s = _rect(10, 92, 226, 46, '#bfdcd7', 12, INK, 1.6)
    s += _rect(14, 94, 218, 38, WHITE, 10, '#8bb5b1')
    seed = (_path('M-7 0Q2 -6 7 0Q4 6 -7 0Z', '#d8b073', '#8b622d', 1)
            + _path('M-4 0H4', stroke='#a07a46'))
    for i in range(20):
        s += _at(29+i%10*21, 105+i//10*16, seed, 'rotate(19)' if i%2 else 'rotate(-27)')
    for x, name, red in ((63, '首次', first), (184, '末次', second)):
        color = '#c44735' if red else '#85396a'
        s += _text(x, 22, name+' '+('红光' if red else '远红光'), 15, color)
        s += _lamp(x, 58, color, '#f8dbcf' if red else '#ecd9eb', length=33)
    s += _path('M104 48h35m-7 -7 8 7-8 7', stroke=INK, w=2.5)
    s += _rect(260, 24, 82, 102, '#f8e8c8', 7, '#bd884a', 1.5)
    s += _path('M261 37H341M261 113H341', stroke='#c39e65', w=1.5)
    s += _oval(301, 63, 20, 20, WHITE)
    s += _at(290, 64, seed, 'rotate(-58) scale(1.25)')
    s += _at(304, 55, seed, 'rotate(12) scale(1.25)')
    s += _at(307, 72, seed, 'rotate(49) scale(1.25)')
    return s + _text(301, 103, '秋季批' if autumn else '春季批', 16)


def _photograph(bright, contact, high):
    s = _rect(9, 9, 145, 111, '#fff8e1' if bright else '#dce7e8', 12)
    s += _lamp(79, 46, GOLD, '#ffe6a5', bright, 67, 52)
    s += _text(79, 140, '亮区' if bright else '暗区')
    s += _at(32, 93, _blade(), 'scale(1.13 .74)')
    s += _path('M139 92l30 14H194', stroke=INK, w=1.6)
    s += _rect(264, 9, 87, 131, WHITE, 10, EDGE)
    s += _text(307, 33, '供碳')
    s += _carbon(307, 74, high)
    s += _text(307, 121, '充足' if high else '偏少')
    glass = ('<g fill-opacity=".44">' +
             _path('M-36 12l14 -30H35L21 12Z', '#c9edff', BLUE, 1.8) + '</g>'
             + _path('M-36 12v4H21l14 -30v-4M21 16v-4', stroke=BLUE, w=1.6)
             + _path('M-23 2l9 -12M-13 1l5 -7', stroke=WHITE, w=2.6))
    if contact:
        s += _at(93, 94, glass)
        s += _path('M110 78l39 -37h50', stroke=BLUE, w=1.7)
        s += _oval(110, 78, 3, 3, BLUE)
    else:
        s += _at(209, 65, glass)
    return s + _text(204, 28, '薄片轻贴' if contact else '薄片移开', 15, BLUE)


def _pot(large, porous, humid):
    s = _oval(172, 138, 58, 5, '#ccdfd8')
    s += _path('M172 95V13', stroke=INK, w=3)
    # Identical stylised leaves allow area to double without increasing blade size.
    for h, x, tilt in [(24, 1, -12), (35, -1, -12), (62, 1, -8), (74, -1, -8)] + (
            [(44, 1, -9), (54, -1, -10), (80, 1, -6), (16, -1, -5)] if large else []):
        s += _at(172, h, _blade(), f'scale({x} 1) rotate({tilt}) scale(.42 .29)')
    color, outline = ('#d99d6b','#955c31') if porous else ('#7cabb8','#376779')
    s += _path('M135 95H209L201 135Q171 142 143 135Z', color, outline, 1.5)
    s += _rect(130, 87, 84, 12, color, 4, outline, 1.5)
    s += _oval(172, 88, 41, 5, '#dfeced', outline, 1.5)
    s += _path('M172 87V80', stroke=INK, w=3)
    if porous:
        s += ''.join(_oval(149+13*i+4*(j%2), 106+10*j, 1.8, 1.8, outline)
                     for i in range(4) for j in range(3))
    else:
        s += _path('M145 106l4 20m2 -20 2 8', stroke='#d0e4ee', w=2.4)
    s += _text(56, 42, '总叶面积')
    for i in range(2 if large else 1):
        s += _rect(30+i*28 if large else 44, 54, 23, 23, '#97cd8b', 3, '#42885d')
    s += _text(56, 100, '400 cm²' if large else '200 cm²', 16)
    drop = (_path('M0 -14Q-11 0 -9 6A10 10 0 0 0 9 6Q11 0 0 -14Z', '#81b6d8', BLUE, 1.5)
            + _path('M-5 3q0 5 4 6', stroke=WHITE, w=1.7))
    s += _at(295, 37, drop)
    if humid:
        s += _at(272, 42, drop, 'scale(.7)') + _at(318, 42, drop, 'scale(.7)')
    s += _text(295, 80, '空气较湿' if humid else '空气较干')
    s += _path('M197 117h25l9 8h12', stroke=outline, w=1.6)
    return s + _text(291, 131, '透水盆壁' if porous else '不透水盆壁', 15, outline)


def _stomata(blue, red, late):
    s = _rect(9, 8, 234, 134, '#e0edeb', 12)
    s += _lamp(74, 61, '#3477ca', '#c2def7', blue, 55, 45)
    s += _lamp(178, 61, '#c44735', '#f9d4c7', red, 55, 45)
    s += _text(74, 28, '弱蓝光 '+('开' if blue else '关'), 15, '#305c8c')
    s += _text(178, 28, '红光 '+('开' if red else '关'), 15, '#9c402b')
    s += _rect(22, 126, 208, 7, INK, 3)
    s += _at(46, 108, _blade(), 'scale(1.27 .56)')
    s += _clock(299, 53, late)
    return s + _text(299, 100, '较晚读图' if late else '较早读图')


def _chamber(strong, high, warm):
    s = _rect(12, 50, 195, 80, '#e0f0ef', 14, '#7cafab', 1.6)
    s += _rect(8, 125, 203, 9, INK, 4)
    s += _text(40, 32, '强光' if strong else '中光', 16)
    if strong:
        s += _lamp(88, 36, GOLD, '#ffdf88', True, 46, 63)
        s += _lamp(151, 36, GOLD, '#ffdf88', True, 46, 63)
    else:
        s += _lamp(119, 36, GOLD, '#fceec6', True, 75, 63)
    s += _at(41, 101, _blade(), 'scale(1.12 .69)')
    s += _path('M116 117v8', stroke='#328563', w=3)
    s += _rect(236, 15, 13, 37, WHITE, 6.5, INK, 1.7)
    hue = GOLD if warm else BLUE
    s += _oval(242.5, 54, 9, 9, hue, INK, 1.6)
    s += _path('M242.5 53V26' if warm else 'M242.5 53V42', stroke=hue, w=5)
    s += _path('M252 19h6m-6 9h3m-3 9h6', stroke=INK, w=1.4)
    s += _text(306, 45, '叶温适中' if warm else '叶温较低')
    s += _path('M219 75H344', stroke=EDGE, w=1.5)
    s += _at(246, 108, _carbon(0,0,high), 'scale(.78)')
    return s + _text(314, 114, '供碳高档' if high else '供碳低档')


def _shoot(tip, lower, late):
    s = _at(42, 70, _lamp(0,0,GOLD,'#fff1c8',True,40,55), 'rotate(-90)')
    s += _text(46, 124, '单侧光')
    for center, lit in ((46,tip), (94,lower)):
        stop = 157 if lit else 106
        for y in (center-7,center+7):
            s += _path(f'M80 {y}H{stop}m-6 -4 6 4-6 4', stroke=GOLD, w=2)
        if not lit:
            s += _rect(111, center-23, 9, 46, '#345967', 2)
            s += _path(f'M113 {center-18}v36', stroke='#7999a3', w=1.7)
    # A straight coleoptile at the start of observation, no curvature outcome.
    s += _path('M160 129L163 50Q164 32 173 22Q181 35 181 50L185 129Z',
               '#9acc71', '#327b56', 1.8)
    s += _path('M178 125L174 39M166 126L169 54', stroke='#598d46', w=1.7)
    s += _path('M155 70H191', stroke=INK, w=1.3)
    s += _path('M128 141Q136 120 159 125Q174 112 196 125Q213 123 218 141Z', '#aa8256')
    s += _path('M148 131l6 -2m18 6 5 -3m14 1 4 -2', stroke='#e7c895', w=2.5)
    for y,name,lit in [(46,'尖端',tip),(95,'下段',lower)]:
        s += _path(f'M189 {y}h11', stroke=INK, w=1.5)
        s += _text(236, y+5, name+('受光' if lit else '遮光'))
    s += _clock(313, 58, late)
    return s + _text(313, 101, '较晚' if late else '较早')


_DRAW = {'J21':_seeds, 'J24':_photograph, 'J57':_pot, 'J64':_stomata, 'H10':_chamber, 'H43':_shoot}


def diagram(code, n):
    """n is the binary condition index, first factor most significant."""
    if not isinstance(code, str) or code not in _DRAW or type(n) is not int or not 0 <= n < 8:
        raise ValueError('请选择植物课题及有效的比较条件。')
    bits = (n >> 2, n >> 1 & 1, n & 1)
    label = '、'.join(f'{f[0]}为{f[b+1]}' for f,b in zip(CASES[code]['factors'],bits))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 150" width="100%" '
            f'role="img" aria-label="{escape(label)}">' + _rect(0,0,360,150,PAPER,12)
            + _DRAW[code](*bits) + '</svg>')
