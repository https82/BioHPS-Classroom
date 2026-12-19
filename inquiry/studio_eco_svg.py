"""Static setup sketches for the six virtual ecology investigations.

Only condition levels are illustrated. No outcome, claim or stored response is
read here. Geometry is shared by the live comparison and the offline workbook.
"""
from html import escape

from .studio_eco import CASES

PAPER = '#f1f7f5'
TEAL = '#15554e'
GOLD = '#dc8734'
BLUE = '#477ca7'
WHITE = '#ffffff'
INK = '#173d3b'


def _box(x, y, w, h, fill, r=0, stroke='none', sw=1):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def _dot(x, y, r, color):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>'


def _path(d, fill='none', stroke='none', sw=1):
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
            'stroke-linejoin="round" stroke-linecap="round"/>')


def _label(x, y, value, size=14, color=TEAL):
    return (f'<text x="{x}" y="{y}" text-anchor="middle" fill="{color}" '
            f'font-size="{size}" font-weight="600" font-family="Microsoft YaHei,PingFang SC,sans-serif">'
            f'{escape(str(value))}</text>')


def _at(x, y, shapes, transform=''):
    return f'<g transform="translate({x} {y}) {transform}">{shapes}</g>'


def _sun():
    return _dot(0, 0, 9, '#f0a646') + ''.join(
        _at(0, 0, _path('M0 -13V-16', stroke=GOLD, sw=2), f'rotate({a})')
        for a in range(0, 360, 45))


def _pillbug():
    legs = ''.join(f'M{x} -12l-4 -7 -6 -2 M{x} 12l-4 7 -6 2' for x in range(-15, 16, 5))
    body = _path(legs, stroke='#5c4b35', sw=1.8)
    body += _path('M-28 -4l-7 -2m7 10-7 2M23 -4Q31 -15 38 -13L44 -19M23 4Q31 15 38 13L44 19',
                  stroke='#453d33', sw=1.6)
    body += _path('M-30 0C-25 -23 21 -21 29 -6Q32 0 29 6C21 21 -25 23 -30 0Z',
                  '#575e59', '#39463e', 1.5)
    body += _path('M-25 -4Q0 -20 23 -8Q2 -13 -25 0Z', '#a4ac9c')
    for x, h in ((-23,8),(-17,12),(-11,14),(-5,15),(1,15),(7,15),(13,14),(19,11)):
        body += _path(f'M{x} -{h}Q{x+5} 0 {x} {h}', stroke='#c7c9b9', sw=1.7)
    return body + _dot(24,-5,1.8,'#142623') + _dot(24,5,1.8,'#142623')


def _woodlouse(wet, dim, rough):
    floor = ('#e7dfc9', '#c9b899')[rough] if not dim else ('#a7b3b4', '#929e9f')[rough]
    s = _box(115, 10, 130, 130, floor, 10, TEAL, 1.7)
    if rough:
        s += _path(''.join(f'M{x} {y}l2 -2 3 2' for j,y in enumerate(range(20,133,11))
                           for x in range(121+4*(j%2),235,13)),
                   stroke='#71664f' if not dim else '#566970', sw=1.1)
    else:
        s += _path('M134 22l-9 9m21 -9-21 21m110 49-18 18m18 -6-6 6', stroke=WHITE, sw=2)
    s += _at(177, 68, _pillbug(), 'rotate(-24) scale(1.22)')
    s += _box(138,112,84,22,WHITE,8) + _label(180,128, ('平滑','粗糙')[rough]+'地面',13)
    drop = _path('M0 -19C-4 -11 -13 -3 -13 5a13 13 0 0 0 26 0C13 -3 4 -11 0 -19Z',
                 BLUE if wet else WHITE, BLUE, 2)
    drop += _path('M-8 5Q-7 11 -3 12' if wet else 'M-16 16L16 -13',
                  stroke=WHITE if wet else BLUE, sw=2.5)
    s += _at(57,56,drop)
    s += _label(57,100,'空气'+('偏干','潮湿')[wet])
    light = (_dot(0,0,13,'#a5b7c4') + _path('M-17 16L16 -16',stroke='#405c73',sw=3)) if dim else _sun()
    s += _at(302,56,light,'scale(1.25)')
    return s + _label(302,100,'光线'+('明亮','昏暗')[dim])


def _campus(canopy, paved, night):
    sky = ('#d3edf1', '#294860')[night]
    s = _box(9,10,176,130,sky,10)
    if night:
        s += _path('M151 22a14 14 0 1 0 16 17Q148 42 151 22Z','#fff6c8')
        s += ''.join(_dot(x,y,1.3,'#ffffe8') for x,y in ((24,24),(82,33),(103,20),(134,45),(169,66)))
    else:
        s += _at(153,33,_sun()) + _path('M21 37Q24 30 32 32Q40 17 50 32Q60 32 61 37Z',WHITE)
    s += _path('M9 93L45 72 109 97 160 73 185 87V117H9Z', '#85bba7' if not night else '#406a68')
    s += _box(9,108,176,32,'#9bc48b' if not night else '#59887c',8)
    for x, y, scale in ([(52,108,1)] if not canopy else [(83,103,1.1),(117,108,.78),(38,109,1),(60,114,.7)]):
        crown = _path('M0 1V-31M0 -16L8 -22M0 -20L-8 -28',stroke='#80634b',sw=4)
        crown += _dot(0,-41,20,TEAL) + _dot(-9,-33,17,'#228468') + _dot(8,-34,15,'#429e74')
        crown += _path('M0 -17V-48M0 -30L11 -39M0 -23L-11 -32',stroke='#b4d7a4',sw=1.5)
        s += _at(x,y,crown,f'scale({scale})')
    start = (146,60)[paved]
    s += _box(start,116,180-start,19,'#9aa9ae',3,'#647780')
    s += _path(''.join(f'M{x} 117l-6 17' for x in range(start+15,179,19)),stroke='#dfe9e4',sw=1.5)
    s += _box(199,12,148,24,TEAL,7) + _label(273,29,('午后','夜间')[night]+' · 同高测温',14,WHITE)
    for y, tag, high, color in ((59,'树冠覆盖',canopy,TEAL),(109,'硬地覆盖',paved,BLUE)):
        count = 7 if high else 2
        s += _label(273,y, f'{tag}  {count*10}%')
        s += ''.join(_box(200+i*15,y+8,12,13,color if i<count else '#d5e3e0',2) for i in range(10))
    return s


def _moths(vertical, dark, bark):
    base,grain,light = (('#d8d6c2','#bcbba6','#e8e6da'),('#405554','#314442','#61716b'))[bark]
    s = _box(9,9,234,132,base,10)
    for j in range(17):
        x = 15+13*j
        y = 15+(j*7)%17
        s += _path(f'M{x} {y}l4 9 -3 18 5 11 -3 15 3 11 -4 17 5 12',
                   stroke=grain if j%2 else light, sw=2+j%3)
        s += _path(f'M{x+7} {y+8}l-1 9 4 6M{x+4} 106l-2 9 3 13',stroke=grain,sw=1.6)
    wing, edge = ('#364a4b','#73817e') if dark else ('#ede6ce','#a89f8a')
    insect = _path('M0 -4Q-9 -9 -13 -6L-11 2 -7 2Q-7 8 -1 5H1Q7 8 7 2L11 2 13 -6Q9 -9 0 -4Z',
                   wing,edge,.85)
    insect += _path('M-10 -6l2 3 -2 2M10 -6l-2 3 2 2M-5 1l2 2M5 1l-2 2M0 -4l-3 -4 M0 -4l3 -4',
                    stroke=edge,sw=1.1)
    insect += _path('M0 -4V6',stroke=edge,sw=2.3)
    angle = 90*vertical
    # Twenty pieces in the same illustrative frame across all conditions.
    for i,(x,y) in enumerate(((27,30),(76,25),(126,28),(167,26),(220,33),
                              (41,61),(84,62),(120,60),(179,59),(215,65),
                              (31,94),(71,88),(113,92),(155,88),(201,94),
                              (47,122),(88,121),(134,124),(175,121),(218,125))):
        s += _at(x,y,insect,f'rotate({angle})')
    s += _label(301,30,('浅树皮','深树皮')[bark])
    s += _dot(301,72,30,WHITE) + _at(301,72,insect,f'rotate({angle}) scale(1.8)')
    s += _label(301,120,('浅色','深色')[dark]+' · '+('横向','纵向')[vertical])
    return s + _label(301,138,'每局 20 片',12,INK)


def _island(selected, migration, high):
    s = _box(9,11,108,128,WHITE,10)
    s += _label(63,34,'幼鸟 A 频率',14)
    s += _label(63,65, ('30%', '60%')[high],23)
    for i in range(10):
        s += _dot(29+(i%5)*17,84+17*(i//5),6,GOLD if i<(6 if high else 3) else BLUE)
    s += _dot(32,123,5,GOLD) + _label(48,128,'A') + _dot(75,123,5,BLUE) + _label(89,128,'a')
    s += _label(178,32,'存活机会')
    for i,gt in enumerate(('aa','Aa','AA')):
        h = (17+17*i) if selected else 34
        x = 145+32*i
        s += _box(x-11,96-h,22,h,TEAL,3)
        s += _label(x,113,gt,13)
    s += _path('M131 96H224',stroke=TEAL,sw=1.5)
    s += _label(178,135,'A 多者较高' if selected else '各型相同',13)
    s += _box(239,11,112,128,'#dcebef',10)
    s += _label(295,33,'迁入 50 只 aa' if migration else '无迁入',14)
    s += _path('M247 105Q262 91 275 96Q307 72 337 103L341 110H247Z','#70aa81')
    s += _path('M248 111H341M267 116H307',stroke=BLUE,sw=2)
    s += _label(295,132,'本地存活 100 只',12)
    if migration:
        for x,y in ((260,56),(284,64),(311,50)):
            s += _at(x,y,_path('M-8 -3Q-2 -4 0 2Q3 -5 9 -4',stroke=TEAL,sw=2))
        s += _path('M326 48Q343 60 323 84M322 76L323 84 332 81',stroke=GOLD,sw=2.6)
    else:
        s += _dot(295,63,16,WHITE)
        s += _path('M285 63H305',stroke=BLUE,sw=3)
    return s


# Cell coordinates in a 16 by 8 field. The first four columns border the path.
_EDGE = [(0,0),(3,3),(1,4),(2,7),(2,0),(1,2),(3,1),(0,6),(3,5),(0,3),(1,7),(2,4)]
_INNER = [(6,1),(10,5),(14,2),(4,6),(12,7),(9,0),(7,4),(15,6),(12,3)]


def _plots(stratify, many):
    count = 12 if many else 4
    if not stratify:
        return _EDGE[:count]
    return _EDGE[:count//4] + _INNER[:3*count//4]


def _grassland(stratify, many, inside):
    selected = _plots(stratify,many)
    s = _box(8,18,14,112,'#d4c5ac',3)
    s += _path('M15 22v104',stroke=WHITE,sw=1.5)
    s += _box(24,18,224,112,'#dbecd3')
    s += _box(80 if inside else 24,18,168 if inside else 56,112,'#a4d3a7')
    # Short blades denote vegetation texture, never individual plant counts.
    blades = ''
    for i in range(16):
        for j in range(8):
            if (i>=4) != inside and (i+2*j)%3:
                continue
            x,y = 29+i*14+(i+j*3)%5,26+j*14+(i*7+j)%4
            blades += f'M{x-2} {y-2}l2 3 2 -5'
    s += _path(blades,stroke='#669965',sw=1.15)
    s += _path('M80 18V130',stroke=TEAL,sw=1.6)
    for x,y in selected:
        s += _box(25+x*14,19+y*14,12,12,'#ffefc9',1,'#b95e19',1.9)
    s += _label(52,13,'路旁 ¼',12) + _label(164,13,'内部 ¾',12)
    s += _label(303,38,'内部较密' if inside else '路旁较密')
    s += _box(265,52,76,33,WHITE,6)
    s += _box(274,62,12,12,'#ffefc9',1,'#b95e19',1.9)
    s += _label(310,74,f'{len(selected)} 个',15)
    s += _label(303,106,'分区抽样' if stratify else '只抽路旁')
    return s + _label(135,145,'橙框表示选取的样方',12)


def _icons(biased, missed, large):
    s = _box(8,10,119,129,WHITE,10)
    s += _label(67,31,'原池 200 个')
    for i in range(50):
        x, y = 20+i%10*10.5,45+i//10*11
        if (i//10 + i%10)%5 == 0:
            s += _path(f'M{x} {y-5}l5 5 -5 5 -5 -5Z',GOLD)
        else:
            s += _dot(x,y,3.5,BLUE)
    s += _label(67,112,'橙色带标 40 个',12)
    s += _label(67,130,'每符号代表 4 个',12,INK)
    s += _label(182,30,'偏向带标' if biased else '机会相同')
    for y, color, width in ((54,GOLD,8 if biased else 5),(77,BLUE,3 if biased else 5)):
        s += _path(f'M145 {y}H211',stroke=color,sw=width)
        s += _path(f'M209 {y-7}l12 7 -12 7Z',color)
    s += _box(235,10,117,85,'#dcebef',10)
    s += _label(293,31,'二次抽取')
    s += _label(293,57,'80 个' if large else '40 个',20)
    for i in range(2 if large else 1):
        s += _box(256,67+i*11,74,7,BLUE,2)
    s += _box(137,104,215,35,TEAL,8)
    s += _dot(156,121,9,WHITE)
    if missed:
        s += _path('M156 112a9 9 0 0 1 0 18Z',GOLD)
    else:
        s += _dot(156,121,7,GOLD)
    return s + _label(254,126,'识别器 · '+('漏认一半' if missed else '全部认出'),14,WHITE)


_DRAW = {'J12':_woodlouse, 'J13':_campus, 'J46':_moths,
         'H18':_island, 'H24':_grassland, 'H42':_icons}


def diagram(code, n):
    if not isinstance(code,str) or code not in _DRAW or type(n) is not int or n not in range(8):
        raise ValueError('请选择有效的生态课题和条件。')
    levels = (n>>2, (n>>1)&1, n&1)
    label = '、'.join(f[0]+' '+f[bit+1] for f,bit in zip(CASES[code]['factors'],levels))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 150" width="100%" '
            f'role="img" aria-label="{escape(label)}">'+ _box(0,0,360,150,PAPER,12)
            + _DRAW[code](*levels) + '</svg>')
