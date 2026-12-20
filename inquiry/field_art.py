"""Field and inheritance plates drawn from the model's own sample, never resampled."""
from html import escape
from itertools import accumulate


_PINE = '#123f34'
_CREAM = '#fffcf1'
_MINT = '#a5deba'
_GOLD = '#ffd68a'
_SELECTED = '#9edccc'


def _label(x, y, word, size=19, color=_CREAM, anchor='start', weight=500):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
            f'font-size="{size}" font-weight="{weight}">{escape(str(word))}</text>')


def _plate(title, description, drawing, symbols=''):
    # The SVG is also used as a standalone image. No CSS, URLs or fonts from the host page.
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 245" width="100%" '
        'style="display:block;height:auto" role="img" '
        'font-family="Arial, PingFang SC, Microsoft YaHei, sans-serif">'
        f'<title>{escape(title)}</title><desc>{escape(description)}</desc>{symbols}'
        '<path fill="#f5f2e6" d="M16 0H544Q560 0 560 16V229Q560 245 544 245H16'
        'Q0 245 0 229V16Q0 0 16 0"/>'
        f'<g><rect x="249" y="12" width="299" height="221" rx="15" fill="{_PINE}"/>'
        '<path d="M266 94H531" stroke="#658373" stroke-width="1"/></g>'
        + drawing + '</svg>'
    )


# One tiny rosette per plant, around the numeral in the centre of each square.
_ROSETTES = ((8, 7), (25, 34), (34, 20), (6, 21), (34, 7),
             (7, 34), (21, 7), (34, 34), (16, 34))
_PLANT = (
    '<defs><g id="ix-field-rosette">'
    '<path d="M0 0Q-5-3 0-5Q4-3 0 0Q4-4 5 0Q3 3 0 0Q4 5-1 5Q-4 3 0 0Q-4 4-5-1Q-3-4 0 0" '
    'fill="#44754b"/><circle r="1.2" fill="#f9cd6d"/></g></defs>'
)


def quadrat_plate(counts, selected):
    """Map the 25 plots and chart only the observed prefix on a fixed scale."""
    sample = [counts[i] for i in selected]
    totals = list(accumulate(sample))
    size = len(sample)
    estimate = totals[-1] / size
    tiles = []
    for i, count in enumerate(counts):
        x, y = 12 + i % 5 * 45, 12 + i // 5 * 45
        active = i in selected
        tint, edge = (_SELECTED, '#165547') if active else ('#e4ebd8', '#b7c5ab')
        tiles.append(
            f'<rect x="{x}" y="{y}" width="41" height="41" rx="5" fill="{tint}" '
            f'stroke="{edge}" stroke-width="{2.5 if active else 1}"/>'
        )
        if active:
            tiles.append(f'<path d="M{x+3} {y+12}v-9h9m17 35h9v-9" fill="none" '
                         'stroke="#fff9da" stroke-width="2"/>')
        # Rotation changes the layout without changing the count or the selection.
        plants = []
        for p in range(count):
            dx, dy = _ROSETTES[(p + 5*i) % len(_ROSETTES)]
            plants.append(f'<use href="#ix-field-rosette" transform="translate({x+dx} {y+dy}) '
                          f'rotate({(p*37+i*11)%90}) scale(.81)"/>')
        tiles.append('<g opacity="' + ('1' if active else '.63') + '">' + ''.join(plants) + '</g>')
        tiles.append(_label(x+20.5, y+28, count, 22, _PINE if active else '#374939', 'middle', 700))

    # Fixed horizontal scale keeps earlier points in place when the sample grows.
    points = [(299 + (i-1)*9.5, 198 - total/i*7) for i, total in enumerate(totals, 1)]
    path = ' '.join(f'{x:g},{y:.3f}' for x, y in points)
    x_end, y_end = points[-1]
    panel = [
        '<g><rect x="266" y="27" width="17" height="17" rx="3" '
        f'fill="{_SELECTED}" stroke="#fffae6"/></g>',
        _label(291, 43, f'已选 {size} 格'),
        _label(531, 43, '每格 1 ㎡', 19, _CREAM, 'end'),
        _label(265, 81, f'{estimate:.2f}', 35, _GOLD, weight=700),
        _label(345, 79, '株/㎡', 21, _GOLD),
        _label(531, 79, f'共 {totals[-1]} 株', 20, _CREAM, 'end'),
        _label(266, 120, '累计均值（株/㎡）', 19),
        '<path d="M299 135H527M299 166.5H527" fill="none" stroke="#719788" stroke-dasharray="3 5"/>',
        '<path d="M299 135V198H527" fill="none" stroke="#a7c9b5" stroke-width="1.4"/>',
        _label(280, 143, '9', 18, _CREAM, 'middle'),
        _label(280, 203, '0', 18, _CREAM, 'middle'),
        _label(299, 222, '1 格', 17, _CREAM, 'middle'),
        _label(532, 222, '25 格', 17, _CREAM, 'end'),
    ]
    if size > 1:
        panel.append(f'<polyline points="{path}" fill="none" stroke="{_GOLD}" '
                     'stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"/>')
        panel.extend(f'<circle cx="{x:g}" cy="{y:.3f}" r="2.4" fill="{_GOLD}"/>' for x, y in points[:-1])
    panel.append(f'<circle cx="{x_end:g}" cy="{y_end:.3f}" r="5" fill="{_GOLD}" '
                 'stroke="#fffbe7" stroke-width="1.8"/>')
    description = (f'每格面积 1 平方米。深边框为已选样方，依次为 {"、".join(map(str, sample))} 株。'
                   f'累计选取 {size} 格，共 {totals[-1]} 株，估计密度 {estimate:.2f} 株每平方米。')
    return _plate('样方计数与累计均值', description, ''.join(tiles+panel), _PLANT)


def _shoot(x, y, tall):
    """A pea shoot with a tendril and paired leaflets on a common ground line."""
    blade, stem = ('#498454', '#246546') if tall else ('#bd7723', '#925321')
    stem_height = 46 if tall else 24
    leaf = (f'<path d="M0 0Q-15 1-14-12Q-2-13 0 0" fill="{blade}"/>'
            '<path d="M0 0L-10-9" stroke="#f1e7b2" fill="none" stroke-width="1.1"/>')
    return (
        f'<g transform="translate({x} {y})">'
        '<ellipse rx="15" ry="2.5" fill="#bdb58a" opacity=".52"/>'
        f'<path d="M0 0Q-2-10 0-{stem_height}q1-12 9-9q6 6-1 7q-4-2-1-4" '
        f'fill="none" stroke="{stem}" stroke-width="1.8" stroke-linecap="round"/>'
        f'<g transform="translate(0 -9)">{leaf}</g>'
        f'<g transform="translate(0 -15) scale(-1 1)">{leaf}</g>'
        + (f'<g transform="translate(0 -30) scale(.85)">{leaf}</g>'
           f'<g transform="translate(0 -36) scale(-.8 .8)">{leaf}</g>' if tall else '')
        + '</g>'
    )


def _proportions(y, fraction):
    # The same 265-unit track covers 0–100% in both rows, even for all-tall offspring.
    boundary = 266 + 265*fraction
    return (f'<g><path d="M266 {y}H531" stroke="{_GOLD}" stroke-width="13"/>'
            f'<path d="M266 {y}H{boundary:.4f}" stroke="{_MINT}" stroke-width="13"/></g>')


def cross_plate(a, b, n, obs, p):
    """Show all four equally likely gamete pairings beside the sampled phenotypes."""
    square = [_label(123, 35, '等可能的配子组合', 21, _PINE, 'middle', 700)]
    for index in range(2):
        square.append(_label(89 + 94*index, 63, b[index], 22, _PINE, 'middle', 700))
        square.append(_label(26, 117 + 79*index, a[index], 22, _PINE, 'middle', 700))
    children = []
    for i, ga in enumerate(a):
        for j, gb in enumerate(b):
            child = ''.join(sorted(ga+gb))
            children.append(child)
            tall = child != 'aa'
            fill = '#d9ead1' if tall else '#f8e4bc'
            x, y = 45 + 94*j, 72 + 79*i
            square.append(f'<rect x="{x}" y="{y}" width="88" height="73" rx="10" fill="{fill}"/>')
            square.append(_shoot(x + 22, y + 64, tall))
            square.append(_label(x + 60, y + 46, child, 26, _PINE if tall else '#72400f', 'middle', 700))
    panel = [
        _label(266, 44, f'后代 {n} 株', 21, weight=700),
        _label(531, 44, f'{a} × {b}', 22, _CREAM, 'end', 700),
        f'<circle cx="273" cy="72" r="7" fill="{_MINT}"/>',
        _label(289, 79, f'高茎 {obs}', 20, _MINT, weight=700),
        f'<circle cx="416" cy="72" r="7" fill="{_GOLD}"/>',
        _label(432, 79, f'矮茎 {n-obs}', 20, _GOLD, weight=700),
        _label(266, 124, '模拟高茎比例'),
        _label(531, 124, f'{obs/n:.2%}', 22, _MINT, 'end', 700),
        _proportions(143, obs/n),
        _label(266, 183, '理论高茎比例'),
        _label(531, 183, f'{p:.0%}', 22, _MINT, 'end', 700),
        _proportions(202, p),
    ]
    description = (f'{a} × {b}。四格按行排列为 {"、".join(children)}。'
                   f'模拟 {n} 株中高茎 {obs} 株，矮茎 {n-obs} 株。'
                   f'高茎比例为 {obs/n:.2%}，理论值为 {p:.0%}。')
    return _plate('配子组合与模拟后代', description, ''.join(square+panel))
