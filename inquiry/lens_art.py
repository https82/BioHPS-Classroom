"""A calibrated eyepiece and readout for the classroom microscope model."""

# One repeat spans the original model pitch, in micrometres. These are
# stylised teaching tiles, not estimates of actual specimen dimensions.
_TILES = {
    '表皮细胞': (90, '#f5f7dc',
        '<path d="M0 8Q0 1 9 1L90 0Q99 0 99 10V91Q99 99 89 99H9Q1 99 1 90Z" '
        'fill="#c9e49e" stroke="#437863" stroke-width="3"/>'
        '<path d="M8 18Q10 7 25 8L83 7Q94 9 92 24L91 79Q87 93 68 91L41 92'
        'Q27 91 33 76Q40 54 17 50Q7 49 8 18Z" fill="#eff6ca"/>'
        '<path d="M9 35V20Q9 9 23 9H76" fill="none" stroke="#ffffe8" stroke-width="4"/>'
        '<ellipse cx="19" cy="67" rx="11" ry="13" fill="#426c6a"/>'
        '<circle cx="22" cy="63" r="4" fill="#26484e"/>'),
    '上皮细胞': (60, '#e8f2ef',
        '<path d="M8 36Q7 11 30 7L71 3Q87 4 93 29L97 68Q94 91 71 95'
        'L29 92Q7 92 3 70Z" fill="#b7d8df" stroke="#547d94" stroke-width="3"/>'
        '<path d="M11 39Q13 14 31 12L67 9Q89 10 84 46Q85 79 55 85Q6 87 11 39Z" fill="#d2e7ed"/>'
        '<ellipse cx="42" cy="55" rx="16" ry="14" fill="#988ebf"/>'
        '<ellipse cx="41" cy="54" rx="13" ry="11" fill="#574e8a"/>'
        '<circle cx="37" cy="52" r="4" fill="#bfb2d5"/>'),
    '番茄果肉细胞': (170, '#fff5d9',
        '<path d="M4 42C4 13 37 -4 67 6S101 53 91 73S50 105 27 91Q2 78 4 42Z" '
        'fill="#ffbe74" stroke="#b16438" stroke-width="3"/>'
        '<path d="M20 37C26 1 85 18 80 48S58 80 44 78S13 64 20 37Z" fill="#ffe5b2"/>'
        '<path d="M22 25l5 -3M30 84l4 1M53 87l4 -1M74 77l3 -3M87 49v-4M68 16l4 2M14 47v4'
        'M48 12h2M42 82l2 1M77 30l3 4" stroke="#cb4322" stroke-width="5" stroke-linecap="round"/>'
        '<ellipse cx="22" cy="66" rx="9" ry="10" fill="#8c534a"/>'
        '<circle cx="19" cy="63" r="3" fill="#eab189"/>'),
}


def eyepiece(eye, obj, specimen, focus, diameter):
    """Project the same centred specimen through the selected objective."""
    pitch, paper, cell = _TILES[specimen]
    tag = f'sc{pitch}o{obj}e{eye}f{focus + 3}'
    # Both the specimen pitch and reference bar use the clear aperture.
    px_per_mm = 204 / diameter
    gap = pitch * px_per_mm / 1000
    bar_mm = {4: 1, 10: .5, 40: .1}[obj]
    bar = bar_mm * px_per_mm
    status = f'焦面 {focus:+d} 格' if focus else '已合焦'
    light = '#ffcf89' if focus else '#baebc4'
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 245" width="100%" '
        'style="display:block;max-height:300px" role="img" '
        f'aria-label="{specimen}示意，目镜 {eye} 倍，物镜 {obj} 倍，总放大 {eye * obj} 倍，'
        f'{status}，视场数 18 mm，视野直径约 {diameter:g} mm，标尺 {bar_mm:g} mm">'
        '<defs>'
        f'<linearGradient id="{tag}bg" y2="1"><stop stop-color="#205247"/>'
        '<stop offset="1" stop-color="#0d302b"/></linearGradient>'
        f'<radialGradient id="{tag}glass"><stop offset=".52" stop-color="#fffed8" stop-opacity=".03"/>'
        '<stop offset=".92" stop-color="#26493c" stop-opacity=".18"/>'
        '<stop offset="1" stop-color="#122c25" stop-opacity=".51"/></radialGradient>'
        f'<pattern id="{tag}sample" width="{gap:g}" height="{gap:g}" viewBox="0 0 100 100" '
        f'patternTransform="rotate(-14) translate({-gap/2:g} {-gap/2:g})" patternUnits="userSpaceOnUse">'
        f'{cell}</pattern>'
        f'<filter id="{tag}blur"><feGaussianBlur stdDeviation="{abs(focus)*1.25}"/></filter>'
        f'<clipPath id="{tag}lens"><circle r="102"/></clipPath></defs>'
        f'<rect width="560" height="245" rx="18" fill="url(#{tag}bg)"/>'
        '<g transform="translate(129 122.5)">'
        '<circle r="117" fill="#0c2b25" stroke="#73917b"/>'
        '<circle r="112" fill="none" stroke="#789585" stroke-width="3" pathLength="720" stroke-dasharray="1 5"/>'
        '<circle r="110" fill="none" stroke="#f4d498" stroke-width="7" pathLength="720" stroke-dasharray="2 28"/>'
        f'<circle r="103" fill="{paper}" stroke="#b8985f" stroke-width="2"/>'
        f'<g clip-path="url(#{tag}lens)">'
        f'<rect x="-120" y="-120" width="240" height="240" fill="url(#{tag}sample)" filter="url(#{tag}blur)"/>'
        f'<circle r="102" fill="url(#{tag}glass)"/></g>'
        '<path d="M-83 -49A96 96 0 0 1 -35 -90" fill="none" stroke="white" stroke-width="5" '
        'opacity=".48" stroke-linecap="round"/></g>'
        '<g fill="#fff9e6" font-family="Microsoft YaHei,system-ui,sans-serif" font-size="21">'
        f'<text x="270" y="42" font-size="23" font-weight="bold">{specimen}</text>'
        f'<rect x="422" y="15" width="116" height="35" rx="17.5" fill="{light}" fill-opacity=".13"/>'
        f'<text x="480" y="39" text-anchor="middle" font-size="19" fill="{light}">{status}</text>'
        f'<text x="267" y="104" font-size="54" font-weight="bold" fill="#ffda97">{eye * obj}×</text>'
        '<g text-anchor="end">'
        f'<text x="532" y="76">目镜　{eye}×</text>'
        f'<text x="532" y="104">物镜　{obj}×</text>'
        f'<text x="532" y="153">{diameter:g} mm</text>'
        '<text x="532" y="185">18 mm</text>'
        f'<text x="532" y="223" fill="#ffda97">{bar_mm:g} mm</text></g>'
        '<path d="M269 120H534" stroke="#638275"/>'
        '<text x="270" y="153" fill="#c4ddcd">视野直径</text>'
        '<text x="270" y="185" fill="#c4ddcd">视场数</text>'
        '<text x="270" y="223" fill="#ffda97">标尺</text>'
        f'<path d="M333 209v14m0 -7h{bar:g}m0 -7v14" fill="none" stroke="#ffda97" stroke-width="3"/>'
        '</g></svg>')
