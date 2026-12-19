"""Static drawings of settings only. Never read a result, claim or answer."""
from html import escape
from math import cos, pi, sin

from .studio_structure import CASES

BG, INK, ORANGE, BLUE = '#f1f7f5', '#15554e', '#dc8734', '#477ca7'
PAPER, MINT, SKY, GRID = '#ffffff', '#bce4d5', '#dceef8', '#c8ddd6'


def _box(x, y, w, h, color, r=3, stroke='none', sw=1):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
            f'fill="{color}" stroke="{stroke}" stroke-width="{sw}"/>')


def _disc(x, y, r, color, stroke='none', sw=1):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>')


def _line(d, stroke=INK, sw=1.5, fill='none', dash=False):
    dots = ' stroke-dasharray="4 4"' if dash else ''
    return (f'<path d="{d}" stroke="{stroke}" stroke-width="{sw}" fill="{fill}"'
            f' stroke-linejoin="round" stroke-linecap="round"{dots}/>')


def _text(x, y, label, size=12, color=INK):
    return (f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="middle" '
            f'font-family="Microsoft YaHei, PingFang SC, sans-serif" '
            f'font-weight="600" fill="{color}">{escape(str(label))}</text>')


def _microscope(a, b, c):
    obj, field, r = (10, 20)[a], (16, 20)[c], (20, 40)[b]
    # The screen contains a reticle only, no countable specimen or scale.
    parts = [
        _line('M28 101H107M47 99C8 86 20 36 58 33', INK, 10),
        _line('M47 97C18 82 26 42 52 38', MINT, 2),
        _disc(31, 54, 9, PAPER, INK, 3), _disc(31, 54, 4, BLUE),
        _box(60, 21, 22, 25, INK), _box(71-field, 6, 2*field, 18, BLUE),
        _text(71, 19, f'FN{field}', 10, PAPER),
        _box(53, 37, 36, 22, MINT, 4, INK, 2), _text(71, 52, f'{obj}×', 13),
        _box(60, 59, 22, 9+5*a, BLUE, 1),
        _box(63, 68+5*a, 16, 4, ORANGE, 1),
        _box(43, 84, 64, 6, INK), _box(48, 79, 45, 4, SKY, 1, BLUE),
        _line('M108 56H149M143 51L149 56 143 61', BLUE, 2),
        _text(127, 47, '显示'),
        _box(161, 7, 178, 91, INK, 8), _box(166, 12, 168, 81, '#244947', 5),
        _box(242, 97, 16, 9, INK), _box(224, 105, 52, 4, INK),
        _disc(250, 52.5, r, PAPER), _disc(250, 52.5, r-2, 'none', MINT, 2),
        _line(f'M{250-r+3} 52.5h{2*r-6}M250 {55.5-r}v{2*r-6}', BLUE, 1),
        _disc(250, 52.5, 2, ORANGE),
    ]
    return ''.join(parts), (f'物镜 {obj}×', f'显示 {b+1}×', f'视场数 {field} mm')


def _breath(a, b, c):
    pressure = (6, 12)[a]
    parts = [
        _disc(52, 49, 37, PAPER, INK, 2),
        _line('M26 59A28 28 0 1 1 78 59', MINT, 6),
    ]
    for i in range(7):
        t = pi*(1.125-i*1.25/6)
        def point(r):
            return f'{52+r*cos(t):.2f} {49+r*sin(t):.2f}'
        parts.append(_line('M'+point(26)+'L'+point(30), INK, 2))
        if i == (2, 4)[a]:
            parts.append(_line('M52 49L'+point(24), ORANGE, 3))
    bore = (14, 7)[b]
    parts.extend([
        _disc(52, 49, 4, ORANGE), _text(52, 72, pressure, 15), _text(52, 104, '压差表'),
        _line('M262 51H273C284 51 282 21 310 21C348 21 352 94 311 94'
              'C282 94 284 67 273 67H262Z', INK, 2, MINT),
        _line('M290 45Q298 26 316 31', PAPER, 4),
        _box(108, 47, 157, 24, BLUE, 4),
        _box(108, 59-bore/2, 157, bore, PAPER, 0),
        _line('M108 45V73', INK, 3), _text(146, 34, '模型管道'),
        _text(311, 62, '气囊', 14),
    ])
    if c:
        parts += [_box(196, 42, 38, 34, ORANGE, 5),
                  _box(196, 57, 38, 4, PAPER, 0),
                  _line('M201 44V52M229 44V52M201 66V74M229 66V74', PAPER, 2)]
    else:
        parts.append(_line('M196 41H234V77H196Z', BLUE, 1.3, dash=True))
    parts.append(_text(215, 98, '串联接头' if c else '无接头'))
    return ''.join(parts), (f'压差 {pressure} 格', f'管阻 {b+1} 格', '附加阻力 1 格' if c else '无附加阻力')


def _eye(a, b, c):
    u, f, screen = (30, 60)[a], (10, 15)[b], (15, 20)[c]
    obj, panel, curve = 224-u*3, 224+screen*3, (25, 13)[b]
    # Three drawing units per centimetre along the optical bench.
    parts = [
        _line('M15 61H345', BLUE, 1.2, dash=True),
        _box(15, 95, 330, 7, INK),
        _line(''.join(f'M{x} 96v3' for x in range(29, 345, 15)), MINT, 1),
        _line(f'M{obj} 35H224M{obj} 35L224 61', ORANGE, 1.4),
        _line(f'M{obj} 61V35l-6 9m6 -9l6 9', INK, 4),
        _text(obj, 21, '物体'),
        _line(f'M224 29Q{224-curve} 61 224 93Q{224+curve} 61 224 29Z', BLUE, 2, SKY),
        _text(224, 20, '透镜'),
        _box(panel-4, 30, 8, 64, ORANGE, 2, '#a85913'),
        _text(panel, 20, '光屏'),
    ]
    for x in (obj, 224, panel):
        parts.append(_box(x-10, 91, 20, 8, BLUE))
    parts += [_line(f'M{obj} 67V92', INK, 2),
              _line(f'M{obj} 106v6m0 -3H224m0 -3v6m0 -3H{panel}m0 -3v6', BLUE)]
    return ''.join(parts), (f'物距 {u} cm', f'焦距 {f} cm', f'屏距 {screen} cm')


def _channel(a, b, c):
    centers = (36, 84) if not a else (20, 36, 52, 68, 84, 100)
    parts = [_box(14, 9, 255, 101, SKY, 10, BLUE, 1.5),
             _box(130, 9, 23, 101, '#fbe5c8', 0)]
    for y in range(13, 110, 8):
        if any(abs(y-center) < 7 for center in centers):
            continue
        parts += [_disc(x, y, 3.2, INK) for x in (131, 152)]
        parts.append(_line(f'M134 {y-1}h5m5 0h5M134 {y+1}h5m5 0h5', INK, 1))
    for y in centers:
        parts += [_box(124, y-6, 35, 12, ORANGE, 5),
                  _line(f'M124 {y}h35', PAPER, 3)]
    # Potential is a dial, not the water level or a flow arrow.
    for x, label, active in ((72, '左侧水势', 2+b), (212, '右侧水势', 2)):
        parts.append(_text(x, 42, label))
        for i in range(3):
            parts.append(_box(x-27+19*i, 55, 16, 15, BLUE if i<active else PAPER, 3, BLUE))
    parts += [_disc(315, 52, 24, PAPER, INK, 2),
              _box(310, 20, 10, 7, INK, 2),
              _line('M315 34A18 18 0 0 1 315 70' if c else 'M315 34A18 18 0 0 1 333 52', ORANGE, 4),
              _line('M315 52V66' if c else 'M315 52H329', INK, 2.5),
              _disc(315, 52, 3, INK), _text(315, 99, '计时')]
    return ''.join(parts), (f'水通道 {len(centers)} 个', '左高 1 格' if b else '水势相等', f'观察 {c+1} 拍')


def _plasmolysis(a, b, c):
    # One schematic crop is held fixed. No generated field or count is shown.
    parts = [
        _box(10, 9, 136, 101, '#d3e7f5' if a else '#e4f1f8', 9),
        _box(27, 20, 102, 61, PAPER, 10, INK, 4),
        _line('M36 53C36 14 65 37 83 35S114 27 118 47Q122 73 87 70'
              'C68 66 40 83 36 53Z', INK, 2, MINT),
        _line('M51 48C55 37 73 46 89 42S112 42 109 56S89 60 72 62Q43 66 51 48Z', BLUE, 1, SKY),
        _disc(44, 50, 5, BLUE), _disc(45, 49, 1.6, PAPER),
        _box(98, 15, 21, 24, 'none', 3, ORANGE, 2.5),
        _line('M120 17L160 36M120 37L160 65', ORANGE, 1.5, dash=True),
        _text(78, 101, '局部示意'),
        _text(201, 24, '判读门槛'),
    ]
    for i in range(5):
        parts.append(_box(163+15*i, 39, 14, 23, ORANGE if i < 1+2*b else PAPER, 1, '#a05d21', 1))
    size = 14+30*b
    parts += [_line(f'M163 68v5h{size}v-5', INK), _text(200, 97, '每格 1 像素', 11),
              _text(302, 24, '读图时刻'),
              _box(257, 36, 90, 33, INK, 4)]
    for i in range(4):
        x=262+i*21
        parts.append(_box(x, 43, 17, 19, MINT if i in (0, 3) else PAPER, 2))
        parts.append(_line(f'M{x+2} 39h3m5 0h3M{x+2} 66h3m5 0h3', BG, 1.6))
    x = 270+63*c
    parts += [_line(f'M{x-5} 82l5 -8 5 8Z', ORANGE, 1, ORANGE),
              _text(269, 100, '早'), _text(333, 100, '晚')]
    return ''.join(parts), ('外液水势更低' if a else '外液水势较低', f'门槛 ≥{1+2*b} 像素', '晚帧' if c else '早帧')


def _clock(a, b, c):
    parts = [_text(56, 22, '抽样卡'), _text(303, 22, '循环状态')]
    for i in range(a+1):
        x, y = 22+13*i, 34+10*i
        parts += [_box(x, y, 57, 55, PAPER, 5, INK, 1.6),
                  _box(x+1, y+1, 55, 13, MINT), _text(x+28, y+40, '100', 18)]
    # The 20 equal clock sectors show the configured duration only.
    for i in range(20):
        points = []
        for step, radius in ((i+.06, 46), (i+.94, 46), (i+.94, 31), (i+.06, 31)):
            angle = (step/10-.5)*pi
            points.append(f'{179+radius*cos(angle):.2f} {58+radius*sin(angle):.2f}')
        parts.append(_line('M'+'L'.join(points)+'Z', 'none', 0, ORANGE if i<2+2*b else '#54a78c'))
    parts += [_text(179, 56, '周期', 12), _text(179, 75, '20 格', 13)]
    for i in range(4):
        x,y = 282 + (i%2)*42, 45 + (i//2)*39
        pause = c and i%2
        color = BLUE if pause else INK
        parts.append(_disc(x, y, 15, SKY if pause else MINT, color))
        if pause:
            parts.append(_line(f'M{x-3} {y-5}v10m6 -10v10', BLUE, 3))
        else:
            parts.append(_line(f'M{x+7} {y}a7 7 0 1 1 -4 -6l-1 -4m1 4l-4 1', INK, 1.8))
    return ''.join(parts), (f'计数 {100*(a+1)} 个', f'分裂期 {2+2*b} 格', '一半暂停' if c else '无暂停')


_DRAW = {'J01': _microscope, 'J34': _breath, 'J47': _eye, 'H06': _channel,
         'H07': _plasmolysis, 'H40': _clock}


def diagram(code, n):
    if code not in _DRAW or type(n) is not int or not 0 <= n < 8:
        raise ValueError('请核对实验编号和条件组。')
    levels = (n >> 2, (n >> 1) & 1, n & 1)
    body, labels = _DRAW[code](*levels)
    description = '，'.join(f[0] + f[i+1] for f, i in zip(CASES[code]['factors'], levels))
    footer = (_box(5, 116, 350, 29, PAPER, 6)
              + _line('M120 122V139M240 122V139', GRID, 1.5)
              + ''.join(_text(60+120*i, 135, value, 13) for i, value in enumerate(labels)))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 150" '
            f'width="100%" role="img" aria-label="{escape(description)}">'
            + _box(0, 0, 360, 150, BG, 12) + body + footer + '</svg>')
