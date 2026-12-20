"""A named opening for each inquiry. Artwork is decorative, never lesson evidence."""
from base64 import b64encode
from functools import lru_cache
from html import escape
from math import cos, pi, sin

from .exhibition import photo


# One selection per topic, independent of responses, data values and random seeds.
# Where a specific specimen would give away a distinction, show the reading lens.
_TOPICS = {
    'scope': 'J01 J02 J03 J04 J05 J06 J07 J10 J11 J18 J20 J29 J30 J36 H03 H04 H05 H07 H12 H14 H40 J64',
    'fern': 'J08 J13 J16 H26 H28',
    'bird': 'J14 J15',
    'pond': 'J49 H29 H45',
    'moth': 'J46',
    'plant': 'J22 J23 J50 J51 J58 H22 H36 H43',
    'flower': 'J19 J61 J63',
    'seed': 'J17 J21 J59',
    'leaves': 'J24 J57 H01 H09 H10 H24 H27 H31 H46 J60',
    'pea': 'J44 H16 H41',
    'lung': 'J33 J34 J48',
    'helix': 'J43 H13 H15 H17 H18 H37 H38 H44',
    'lens': 'J09 J12 J25 J26 J27 J28 J31 J32 J35 J37 J38 J39 J40 J41 J42 J45 J47 J52 J53 J54 J55 J56 J62 '
            'H02 H06 H08 H11 H19 H20 H21 H23 H25 H30 H32 H33 H34 H35 H39 H42',
}
_SCENE = {code: scene for scene, codes in _TOPICS.items() for code in codes.split()}
_PHOTO = {
    # Sheet, tile x/y %, position of the subject's centre in the tile.
    'scope': ('specimens', 100, 50, 58),
    'bird': ('specimens', 0, 50, 37),
    'pond': ('specimens', 100, 100, 40),
    'fern': ('specimens', 0, 0, 43),
    'plant': ('collection', 100, 50, 44),
    'flower': ('collection', 50, 50, 44),
    'moth': ('woodland', 90, 50, 43),
}


def _helix():
    """Decorative double ribbon. Near and far strands trade places each half turn."""
    rungs, near, far = [], [], []
    for i in range(35):
        t = i*pi/10
        x, h = 10+i*9, 42*sin(t)
        if abs(h) > 1:
            rungs.append(f'<path d="M{x} {90-h:.2f}v{2*h:.2f}" stroke="#fae8ac" stroke-width="2"/>')
        if i == 34:
            break
        for sign, ink in ((1,'#bbe69b'),(-1,'#efb568')):
            end = 90+sign*42*sin(t+pi/10)
            strand = near if sign*cos(t+pi/20)>0 else far
            strand.append(f'<path d="M{x} {90+sign*h:.2f}L{x+9} {end:.2f}" stroke="{ink}"/>')
    return ('<g transform="rotate(-13 160 90) translate(9.6 5.4) scale(.94)" stroke-width="9" stroke-linecap="round">'
            f'<g opacity=".42">{"".join(far)}</g>{"".join(rungs)}{"".join(near)}</g>')


_BLADE = '''<defs><g id="blade">
<path d="M0 0 Q-3-22-17-37 C-38-66-16-99 0-110 C28-91 29-61 17-37Q4-20 0 0"
 fill="url(#green)" stroke="#cfe38c" stroke-width=".9"/>
<path d="M0 0V-107Q-24-71 0-21Q23-76 0-107M-7-33Q-32-74-4-104M8-33Q34-72 4-104"
 stroke="#e7eb9a" stroke-width="1.2" opacity=".8"/>
<path d="M0-110C31-87 29-61 17-37Q4-20 0 0Z" fill="#064232" opacity=".2"/>
</g></defs>'''


def _leaves():
    # A rosette drawn independently of any of the quadrat counts.
    return (_BLADE + '<g transform="translate(164 148)">' +
            ''.join(f'<use href="#blade" transform="rotate({a}) scale({s})"/>'
                    for a,s in ((-78,1.22), (73,1.26), (-30,1.1), (21,1.26), (-53,1), (49,.91), (-5,.87))) +
            '<path d="M0 0Q-6-74-18-99M0 0Q31-58 58-85" stroke="#c9d883" stroke-width="2"/>'
            '<path d="M-18-99L-25-128M58-85L78-111" stroke="url(#bronze)" stroke-width="6"/></g>')


def _peas():
    return ('''<path d="M22 129C86 30 187 73 268 27Q246 175 22 129" fill="url(#green)" stroke="#d2da77"/>
<path d="M23 129C114 40 187 103 268 27Q209 145 23 129" fill="#163e25" stroke="#ffffbb" stroke-width="2"/>
<path d="M22 129Q119 144 222 97M31 122Q113 51 173 73M45 115Q110 52 186 70" stroke="#e9efab" opacity=".62"/>
<path d="M252 34Q287 27 306 58T285 72Q288 58 310 81" stroke="#cae484" stroke-width="2"/>
<path d="M267 25Q245 16 230 28Q252 24 253 47Q264 41 264 67Q275 47 267 25" fill="url(#green)"/>''' +
            ''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#pea)" stroke="#51743a"/>'
                    for x,y,r in ((79,107,14),(114,99,19),(155,95,21),(197,89,20),(232,72,15))) +
            '''<path d="M22 129C119 106 221 137 268 27Q221 166 22 129" fill="url(#green)" stroke="#f7f0a1"/>
<path d="M33 129C134 120 200 132 244 82" stroke="#deda88"/>''')


def _seed():
    return ('''<path d="M154 139Q192 108 156 88T156 48" stroke="#cfe0a1" stroke-width="6"/>
<path d="M155 64C141 14 98 31 59 16Q67 78 155 64M156 55Q176 5 247 21Q220 84 156 55" fill="url(#green)" stroke="#d4e996"/>
<path d="M65 20L156 64M156 55L238 24M207 36L219 22M188 43L197 27M216 32L223 42M193 41L210 54M104 39L97 26M120 48L116 31M94 34L85 44M121 47L104 58" stroke="#eef6ba"/>
<path d="M167 128Q108 130 116 91Q121 73 149 90Q168 105 167 128" fill="url(#bronze)" stroke="#f9df9b"/>
<path d="M161 130Q147 157 169 173M154 140L133 155M156 156L181 166M137 151L136 165" stroke="#f7dca9" stroke-width="2"/>
<path d="M38 131H284M91 137H138M189 137H238M56 141H85" stroke="#e5d38e" opacity=".8"/>''')


def _lung():
    bronchi = '''<path d="M0 64Q31 85 49 117M38 99Q48 77 74 71M32 94L28 126M44 112L70 132M47 87L45 65M54 80L80 91M49 117L49 139M64 86L73 103M57 121L79 119M28 126L40 142M29 119L19 136M47 75L57 60M62 75L68 64M70 132L75 140" stroke="#ffe8bc" stroke-width="2.4"/>'''
    return (''.join(f'<g transform="translate(160 0) scale({side} 1)">'
                    '<path d="M16 65C17 28 38 18 60 44Q97 89 91 137Q88 156 66 153L23 144Q14 141 14 118Z" fill="url(#coral)" stroke="#f8ce9d" stroke-width="1.6"/>'
                    + bronchi + '<path d="M0 63L36 95" stroke="#f4e3b9" stroke-width="8"/></g>'
                    for side in (1,-1)) +
            '<path d="M160 13V64" stroke="#f4e3b9" stroke-width="13"/>' +
            ''.join(f'<path d="M154 {y}q6 2 12 0" stroke="#a57b54" stroke-width="1.3"/>' for y in range(19,62,7)))


def _lens():
    return ('''<g transform="rotate(-9 140 90)">
<rect x="48" y="18" width="156" height="142" rx="5" fill="#9d7348"/>
<rect x="50" y="11" width="156" height="142" rx="5" fill="#f0e6c8"/>
<path d="M72 40H147" stroke="#92663c" stroke-width="4"/>
<path d="M70 56H143M70 65H130M70 74H139M70 98H120M70 107H135M70 116H134M70 125H123" stroke="#ab996f" stroke-width="2"/>
<path d="M174 126L183 135L194 119" stroke-width="3" stroke="#376c58"/></g>
<g transform="translate(194 73) rotate(38)">
<rect x="59" y="-9" width="76" height="18" rx="8" fill="#2a231d" stroke="#c99c54"/>
<rect x="55" y="-10" width="27" height="20" rx="2" fill="url(#bronze)"/>
<path d="M86-4H123" stroke="#986d40" stroke-width="2"/>
<circle r="60" fill="url(#bronze)" stroke="#ffe6a1"/>
<circle r="51" fill="#123f38" stroke="#594126" stroke-width="3"/>
<path d="M-44-6Q-40-36-15-40M32 26L25 32" stroke="#d4f6f6" stroke-width="4" opacity=".55"/>
<path d="M0-26V26M-26 0H26" stroke="#f9e6b1" stroke-width="1.3"/>
<circle r="14" stroke="#f9e6b1" stroke-width="1.3"/></g>''')


_PLATES = {'lens': _lens, 'lung': _lung, 'helix': _helix, 'pea': _peas, 'seed': _seed, 'leaves': _leaves}


@lru_cache(maxsize=len(_PLATES))
def _drawing(name):
    # Independent SVG documents keep paint and clipping IDs local.
    ink = ''.join(
        f'<linearGradient id="{key}" x1="0" y1="1" x2=".3" y2="0">'
        f'<stop stop-color="{start}"/><stop offset=".64" stop-color="{mid}"/>'
        f'<stop offset="1" stop-color="{end}"/></linearGradient>'
        for key,start,mid,end in [('green','#1e543d','#6ea54a','#d0d669'),
                                  ('bronze','#a16a33','#ffe4a3','#c18746'),
                                  ('coral','#8e4235','#cf7257','#f1b582')])
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 180"><defs>'+ink+
           '<radialGradient id="pea" cx=".32" cy=".27" r=".69"><stop stop-color="#f8fab2"/>'
           '<stop offset=".62" stop-color="#9dc044"/><stop offset="1" stop-color="#476928"/></radialGradient>'
           '</defs><g fill="none" stroke-linecap="round" stroke-linejoin="round">' +
           '<g opacity=".34" stroke="#f0dea7" stroke-width=".8"><circle cx="160" cy="90" r="85"/>'
           '<circle cx="160" cy="90" r="80" stroke-dasharray="1 4"/></g>' +
           _PLATES[name]() + '</g></svg>')
    return 'data:image/svg+xml;base64,'+b64encode(svg.encode()).decode('ascii')


def _picture(scene):
    if scene in _PHOTO:
        sheet,x,y,center = _PHOTO[scene]
        scale = {'collection': '304% auto', 'specimens': '304% 304%', 'woodland': 'cover'}[sheet]
        ratio = {'collection': '1', 'specimens': '1.5', 'woodland': '1.65'}[sheet]
        return (f'<div aria-hidden="true" class="lc-image" style=\'background-image:{photo(sheet)};'
                f'background-size:{scale};background-position:{x}% {y}%;'
                f'aspect-ratio:{ratio};transform:translateY(-{center}%)\'></div>')
    return f'<img aria-hidden="true" class="lc-drawing" alt="" src="{_drawing(scene)}">'


_STYLE = """
<style>
.ix-front.lc{display:flex;align-items:center;justify-content:flex-start;position:relative;overflow:hidden;
 isolation:isolate;box-sizing:border-box;padding:23px 3.3%;min-height:186px;border-radius:20px;color:#fffdf4;
 background:radial-gradient(ellipse at 81% 76%,#235a42,transparent 65%),linear-gradient(120deg,#103f35,#092f28)}
.ix-front.lc::before{display:none}
.ix-front.lc .lc-copy{max-width:62%;min-width:0}
.ix-front.lc .ix-stamp{display:flex;align-items:center;flex-wrap:wrap;gap:10px;color:#f7d999;
 padding:0;margin:0 0 10px;font:600 13px/1.45 system-ui,sans-serif;letter-spacing:.05em}
.ix-front.lc .ix-stamp b{font:bold 18px/1.1 Arial, sans-serif}
.ix-front.lc .ix-stamp i{display:block;width:27px;height:1px;background:#d9b574}
.ix-front.lc .lc-phase{color:#d6ead9;letter-spacing:.03em;border-left:1px solid #ffffff50;padding-left:11px}
.ix-front.lc .ix-head{color:#fffdf4;min-height:0;margin:0 0 9px;padding:0;letter-spacing:.015em;
 font:700 clamp(25px,2.4vw,36px)/1.35 var(--book-face,"Songti SC","SimSun",serif);text-wrap:balance}
.ix-front.lc .ix-head.lc-long{font-size:clamp(21px,1.8vw,27px)}
.ix-front.lc .ix-question{color:#e6f3e9;font-size:16px;line-height:1.7;text-wrap:pretty}
.ix-front.lc .lc-image{position:absolute;right:0;top:50%;z-index:-2;width:43%;background-repeat:no-repeat;
 mask-image:linear-gradient(to right,transparent 15%,#000 55%),linear-gradient(transparent,#000 12%,#000 91%,transparent);
 mask-composite:intersect}
.ix-front.lc img.lc-drawing{position:absolute;top:3%;right:1%;width:36%;height:94%;object-fit:contain;z-index:-2}
@media(max-width:990px){
 .ix-front.lc{padding:22px 4%;min-height:168px}
 .ix-front.lc .lc-copy{max-width:64%}
 .ix-front.lc .lc-image{width:46%;mask-image:linear-gradient(to right,transparent 23%,#000 58%),linear-gradient(transparent,#000 12%,#000 91%,transparent)}
 .ix-front.lc .ix-question{font-size:15px}
 .ix-front.lc .ix-stamp{font-size:12px;gap:7px;letter-spacing:0}
 .ix-front.lc .ix-stamp i{width:13px}
 .ix-front.lc .lc-phase{padding-left:7px}
}
@media(max-width:680px){
 .ix-front.lc{padding:19px 17px;min-height:156px;border-radius:16px}
 .ix-front.lc .lc-copy{max-width:100%}
 .ix-front.lc .ix-head,.ix-front.lc .ix-head.lc-long{font-size:21px;max-width:70%;line-height:1.46}
 .ix-front.lc .ix-head.lc-long{font-size:18px}
 .ix-front.lc .ix-stamp{font-size:12px;gap:6px;text-shadow:0 1px 4px #0a332c}
 .ix-front.lc .ix-stamp b{font-size:15px}
 .ix-front.lc .lc-image{top:64px;width:44%;mask-image:linear-gradient(to right,transparent 11%,#000 75%),linear-gradient(transparent,#000 23%,#000 68%,transparent)}
 .ix-front.lc img.lc-drawing{top:30px;right:.75%;width:30%;height:59px}
 .ix-front.lc::after{content:"";position:absolute;inset:0;z-index:-1;
  background:linear-gradient(to bottom,#0c392f82 0,#0c392f12 56px,#133e32d9 104px,#153f34 142px)}
 .ix-front.lc .ix-question{text-shadow:0 1px 4px #0a332c}
}
</style>"""


def cover(lab, medium, phase):
    """Phase reflects a saved initial prediction or submission, never a score."""
    status = {1: '独立初判', 2: '观察与解释', 3: '已交报告'}[phase]
    heading = 'ix-head lc-long' if len(lab.title) > 18 else 'ix-head'
    return (_STYLE + f'<div class="ix-front ix-{escape(lab.kind)} lc">'
            + _picture(_SCENE.get(lab.id, 'lens')) +
            '<div class="lc-copy"><div class="ix-stamp">'
            f'<b>{escape(lab.id)}</b><i aria-hidden="true"></i>{escape(lab.kind)} · {escape(medium)}'
            f'<span class="lc-phase">{status}</span></div>'
            f'<div class="{heading}" role="heading" aria-level="1">{escape(lab.title)}</div>'
            f'<div class="ix-question">{escape(lab.question)}</div></div></div>')
