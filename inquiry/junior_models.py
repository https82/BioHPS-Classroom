"""Self-contained junior models. All dimensions and counts describe teaching diagrams."""
from math import pi
from .models import register, scale, dial, Frame, svg, txt, circle, rect, line

INK = '#204f51'
JADE = '#08796b'
GOLD = '#cb701b'
BLUE = '#2d68a0'


def _shape(d, fill, edge='none', width=2):
    return f'<path d="{d}" fill="{fill}" stroke="{edge}" stroke-width="{width}"/>'


def _oval(x, y, rx, ry, fill, edge='none'):
    return (f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" '
            f'fill="{fill}" stroke="{edge}" stroke-width="2"/>')


# One cell is shaded if the projected canopy contains its centre.
# Measure the union, not the sum, of overlapping projections.
_PLOTS = {
    '甲 · 密植': ((4, 2), (2, 9), (8, 5), (11, 2), (11, 9), (13, 3)),
    '乙 · 分散': ((2, 1), (8, 1), (2, 9), (8, 9)),
    '丙 · 沿墙': ((1, 0), (1, 4), (0, 8)),
}


@register('J16', '校园树荫投影', dial('布局', *_PLOTS),
          scale('树荫半径（格）', 2, 4, 1, 3), scale('投影水平偏移（格）', -2, 2, 1, 0))
def campus(layout, radius, shift):
    trees = _PLOTS[layout]
    conflict = any(x == 11 for x, _ in trees)
    count = 0
    s = ''
    for x in range(14):
        for y in range(11):
            rest = 1 <= x <= 9 and 1 <= y <= 9
            shade = any((x-a-shift)**2+(y-b)**2 <= radius**2 for a, b in trees)
            count += int(rest and shade)
            color = ('#62b398' if shade else '#fae8b4') if rest else '#e0e7e4'
            if x == 11:
                color = '#c8e0f3'
            px, py = 24+20*x, 13+20*y
            s += rect(px, py, 19, 19, color, r=2)
            if (x, y) in trees:
                s += circle(px+9.5, py+9.5, 6, '#bb4736' if x == 11 else INK, 'white')
    s += txt(427, 42, f'{count/81:.0%}', JADE, 29)
    s += txt(427, 69, f'休息区遮阴 {count} / 81 格')
    for i, (color, label) in enumerate([('#62b398', '遮阴'), ('#fae8b4', '无遮阴'),
                                         ('#c8e0f3', '通道'), (INK, '树位')]):
        cx, cy = 337+105*(i%2), 105+31*(i//2)
        s += circle(cx, cy, 7, color)+txt(cx+43, cy+5, label, size=14)
    verdict = '树位占用通道' if conflict else '通道畅通'
    s += txt(427, 191, verdict, '#a14025' if conflict else JADE, 18)
    s += txt(427, 220, '向右偏移记为正值', size=13)
    return Frame(f'{len(trees)} 个树位，{verdict}。休息区内 {count}/81 格有阴影，约 {count/81:.0%}。',
                 '按每格中心是否落在任一圆形树荫内计数。重叠部分只算一次。先排除占用通道的方案，再比较有效遮阴。'
                 '仅模拟一个时刻，不代表全年日照。', svg(s))


@register('J17', '菜豆与玉米剖面', dial('追踪结构', '主要储藏部位', '胚的范围', '外部保护层'))
def seed(focus):
    food = focus == '主要储藏部位'
    embryo = focus == '胚的范围'
    edge = '#a34c17' if not food and not embryo else '#a8875e'
    coat = '#e8aa63' if not food and not embryo else '#f4dbaf'
    cot = '#efba4f' if food else '#8dcfb1' if embryo else '#f8e8b7'
    s = txt(141, 28, '菜豆 · 两片子叶', size=17)+txt(417, 28, '玉米 · 一片子叶', size=17)
    s += line(280, 34, 280, 222, '#c5deda')
    s += _shape('M91 52 C36 55 27 160 81 189 Q121 211 146 186 Q177 209 212 178 '
                'C264 141 224 45 178 49 Q142 39 91 52 Z', coat, edge, 4)
    s += _shape('M125 55 C49 43 39 154 89 182 Q122 202 139 158 L139 70 Q138 55 125 55Z', cot, '#ae935b')
    s += _shape('M162 55 C229 45 243 139 207 171 Q165 207 150 158 L150 70 Q151 55 162 55Z', cot, '#ae935b')
    s += _shape('M141 106 Q119 92 123 77 Q138 81 144 93 Q149 76 162 79 Q161 98 148 108 '
                'L149 163 Q146 185 136 187 L141 154Z', '#347e62' if embryo else '#76a66c')
    s += txt(99, 135, '子叶', size=14)+txt(188, 135, '子叶', size=14)
    s += _shape('M344 64 Q402 29 483 62 Q501 73 479 138 L450 188 Q417 211 386 185 '
                'L354 141 Q332 84 344 64Z', coat, edge, 4)
    s += _shape('M351 69 Q411 38 480 68 Q488 83 469 139 L445 181 Q426 196 406 184 '
                'Q442 149 408 108 L361 113Z', '#efba4f' if food else '#f8e8b7', '#ae935b')
    s += _shape('M365 111 Q414 76 425 151 Q427 179 404 185 Q377 174 365 111Z',
                '#8dcfb1' if embryo else '#d3dec2', '#699174')
    s += _shape('M386 120 Q400 114 403 141 L402 178 Q389 173 389 145Z', '#347e62' if embryo else '#76a66c')
    s += txt(423, 88, '胚乳', size=14)
    s += line(413, 135, 461, 156, INK, 1.5)+txt(492, 161, '子叶', size=14)
    labels = {
        '主要储藏部位': ('菜豆主要由子叶储藏养分', '玉米主要由胚乳储藏养分'),
        '胚的范围': ('两片子叶都属于胚', '侧方的胚含一片子叶'),
        '外部保护层': ('外层是种皮', '果皮和种皮紧密结合'),
    }
    left, right = labels[focus]
    s += txt(141, 226, left, JADE)+txt(417, 226, right, JADE)
    return Frame(f'{left}，{right}。', '子叶属于胚，胚乳是另一种组织。示意图区分位置与归属，颜色和面积不能代替营养成分检测。', svg(s))


@register('J19', '花的纵剖与结构', dial('聚焦部位', '子房与胚珠', '花药与花粉', '柱头与花柱'))
def blossom(part):
    ovary, anther, stigma = (part.startswith(x) for x in ('子房', '花药', '柱头'))
    s = line(162, 188, 162, 229, '#629d67', 14)
    for mirrored in (False, True):
        if mirrored:
            s += '<g transform="translate(324 0) scale(-1 1)">'
        s += _shape('M155 185 Q46 169 30 87 C12 25 81 15 112 101 Q125 152 155 185Z', '#f7d5d6', '#e0a2aa')
        s += _shape('M160 190 Q83 193 58 157 Q102 162 160 190Z', '#8eb780', '#629d67')
        for x, y in [(104, 68), (79, 98)]:
            s += _shape(f'M143 174 Q{x+8} 146 {x} {y}', 'none', '#ac8351', 4)
            s += _oval(x, y, 9, 17, '#e9a523' if anther else '#f0cd81', GOLD)
            if anther:
                s += circle(x-10, y-19, 2.8, GOLD)+circle(x-17, y-11, 3.3, GOLD)
        if mirrored:
            s += '</g>'
    s += rect(155, 40, 14, 107, '#60bd9c' if stigma else '#b3d3ae', '#5d9d82', 5)
    s += _oval(162, 39, 20, 8, '#24916f' if stigma else '#a5cd9e', '#5d9d82')
    s += _oval(162, 156, 35, 35, '#52b18a' if ovary else '#b0d6a7', '#327c61')
    s += _oval(162, 156, 24, 25, '#fff9e2')
    s += line(141, 149, 148, 150, '#628356')+line(181, 164, 173, 164, '#628356')
    for x, y in [(153, 150), (169, 164)]:
        s += _oval(x, y, 7, 9, '#e6a33c' if ovary else '#ecd8a7', '#b38c48')
    focus, detail, first, second = {
        '子房与胚珠': ((187, 178), (170, 164), '子房通常发育成果实', '其中胚珠通常发育为种子'),
        '花药与花粉': ((220, 68), (232, 49), '花药位于花丝顶端', '花粉在花药内形成'),
        '柱头与花柱': ((163, 38), (163, 93), '柱头接受花粉', '花柱连接柱头和子房'),
    }[part]
    for x, y in (focus, detail):
        s += circle(x, y, 5, JADE, 'white')
    s += line(focus[0]+5, focus[1], 324, 110, JADE, 1.5)
    s += txt(425, 69, part, JADE, 21)+txt(425, 117, first)+txt(425, 150, second)
    return Frame(f'{first}，{second}。', '对照雄蕊和雌蕊的位置。图示为典型花的简化纵剖，花部数目、胚珠数目和比例会因物种而异。', svg(s))


@register('J20', '叶片横切层次', dial('切面位置', '经过叶脉', '未经过叶脉'),
          dial('对照区域', '叶脉', '表皮', '叶肉'))
def leaf(section, focus):
    vein = section == '经过叶脉'
    edge = '#398572' if focus == '表皮' else '#86bdae'
    mesophyll = '#88c56d' if focus == '叶肉' else '#bedda2'
    s = rect(27, 47, 321, 144, '#ecf1d6', r=3)
    for col in range(10):
        x = 28+32*col
        s += rect(x, 29, 31, 22, '#d8eee2', edge)
        if col != 1:
            s += rect(x, 188, 31, 22, '#d8eee2', edge)
        if not (vein and col in (4, 5, 6)):
            s += rect(x+4, 54, 24, 66, mesophyll, '#73a46f', 11)
            s += ''.join(circle(x+10+10*(i%2), 66+14*i, 3, '#397c49') for i in range(4))
            y = 140 + 26*(col%2)
            s += _oval(x+15, y, 15, 12, mesophyll, '#73a46f')
            s += circle(x+19, y-2, 3, '#397c49')
    s += _oval(66, 199, 6, 11, '#70ad7d')+_oval(85, 199, 6, 11, '#70ad7d')
    if vein:
        s += _oval(204, 119, 49, 56, '#e0edd6', JADE if focus == '叶脉' else '#90b2a1')
        for x in (181,204,227):
            s += circle(x, 104, 10, '#9dcde8', BLUE)
            s += circle(x, 133, 7, '#efbd7a', GOLD)
    s += txt(185, 21, '上表皮', size=13)+txt(185, 231, '下表皮', size=13)
    first, second = {
        '表皮': ('上下边界排列紧密', '下方示意一处气孔'),
        '叶肉': ('上部细胞较紧密', '下部可见较大间隙'),
        '叶脉': ('蓝色示意木质部', '橙色示意韧皮部') if vein else ('这一切面未见叶脉', '不代表整片叶没有'),
    }[focus]
    s += txt(450, 74, focus, JADE, 21)+txt(450, 118, first)+txt(450, 150, second)
    return Frame(f'{section}，{first}，{second}。', '以典型陆生双子叶植物叶片为例。叶脉的木质部输送水和无机盐。切面位置会影响所见结构，静止图不显示运输速度。', svg(s))

def _arrow(x, y, x2, y2, color=JADE, width=3):
    dx, dy = x2-x, y2-y
    length = (dx*dx+dy*dy)**.5
    ux, uy = dx/length, dy/length
    back_x, back_y = x2-11*ux, y2-11*uy
    tip = (f'M{x2} {y2} L{back_x-5*uy} {back_y+5*ux} '
           f'L{back_x+5*uy} {back_y-5*ux}Z')
    return line(x, y, back_x, back_y, color, width)+_shape(tip, color)


@register('J47', '固定屏调焦', dial('物距（模型单位）', 240, 180, 120),
          dial('焦距（模型单位）', 80, 72, 60))
def eye(distance, focal):
    # Thin-lens ray construction: v^-1 = f^-1 - u^-1. All selectable u > f.
    v = distance*focal/(distance-focal)
    lens, axis, screen_distance, h = 272, 120, 120, 36
    obj, screen, image = lens-distance, lens+screen_distance, lens+v
    image_y = axis+h*v/distance
    status = '屏上' if v == screen_distance else '屏后' if v > screen_distance else '屏前'
    s = line(12, axis, 548, axis, '#98bdc1', 1.5)
    s += _oval(lens, axis, round(1200/focal), 69, '#c2e7f5', '#6dacc2')
    s += line(screen, 46, screen, 199, '#607f84', 4)
    s += txt(lens, 32, '透镜')+txt(screen, 32, '固定屏')+txt(max(37,obj), 65, '物体')
    s += _arrow(obj, axis, obj, axis-h, JADE, 4)
    s += circle(lens+focal, axis, 4, GOLD)+txt(lens+focal, axis-12, 'F', GOLD, 13)
    # Use solid lines to the screen. Dashed extensions depict where blocked rays would converge.
    for y0, slope, color in [(axis-h, h/focal, GOLD), (axis, h/distance, BLUE)]:
        s += line(obj, axis-h, lens, y0, color)
        end_y = y0 + screen_distance*slope
        s += line(lens, y0, screen, end_y, color)
        s += circle(screen, end_y, 3.5, color)
        if v > screen_distance:
            s += f'<g stroke-dasharray="4 4">{line(screen, end_y, image, image_y, color)}</g>'
    s += _arrow(image, axis, image, image_y, JADE, 3)
    s += txt(min(image, 487), 219, '倒像 · '+status, JADE)
    s += txt(148, 219, f'像距 {v:g}　屏距 {screen_distance}')
    return Frame(f'计算像距 {v:g}，屏距 120，像的位置在{status}。',
                 '薄透镜模型中，像距＝物距×焦距÷（物距－焦距）。物体移近时，缩短焦距可增强会聚能力。'
                 '虚线为屏后延长线，F 为焦点。模型单位不代表眼球实际尺寸。', svg(s))


@register('J57', '叶面积与失水', scale('叶面积（cm²）', 0, 120, 20, 40),
          scale('单位叶面积失水强度（%）', 25, 100, 25, 100))
def transpiration(area, strength):
    leaf_loss = round(area*.02*strength/100, 2)
    blank = .1
    total = round(blank+leaf_loss, 2)
    s = rect(98, 167, 108, 53, '#d3dfde', '#789c92', 10)
    s += rect(104, 180, 96, 33, '#9cd5e6', r=5)
    s += rect(93, 161, 118, 10, '#649891')
    if area:
        rows = (area//20+1)//2
        s += line(152, 193, 152, 168-rows*38, '#428057', 5)
    for i in range(area//20):
        left = i%2 == 0
        y = 143-38*(i//2)
        s += '<g>' if left else '<g transform="translate(304 0) scale(-1 1)">'
        s += _shape(f'M152 {y} q-41 15 -84 -21 q55 -14 84 21Z', '#84be70', '#578d59')
        s += line(152, y, 72, y-21, '#55895f', 1.5)
        s += _arrow(61, y-10, 61, y-22-strength*.2, BLUE, 2)
        s += '</g>'
    s += txt(152, 239, '每片图示叶代表 20 cm²', size=13)
    s += txt(402, 37, '一小时质量减少量（g）', size=16)
    for i, (label, value, color) in enumerate([('总量', total, JADE), ('容器', blank, BLUE), ('叶片', leaf_loss, '#6aa95d')]):
        y = 71+48*i
        s += txt(298, y+7, label, size=14)+rect(329, y-8, 155, 17, '#dbe8e5')
        if value:
            s += rect(329, y-8, 155*value/2.5, 17, color)
        s += txt(511, y+7, f'{value:.2f}', size=14)
    s += txt(404, 217, f'叶片失水量 {leaf_loss:.2f} g', JADE, 18)
    return Frame(f'一小时总质量减少 {total:.2f} g，扣除容器的 0.10 g 后，叶片失水 {leaf_loss:.2f} g。',
                 '模型设强度 100% 时每平方厘米叶片每小时失水 0.02 g。先固定强度比较叶面积，再改变强度。'
                 '只模拟叶片和容器失水，未计算茎等部位蒸发。', svg(s))


def _animal(kind, cx, cy):
    s = f'<g transform="translate({cx} {cy})">'+circle(0, 0, 33, 'white', '#bddece')
    if kind == '草':
        s += _shape('M-3 20 Q-8 -8 -21 -15 Q-5 -10 1 5 Q0 -15 7 -23 Q12 -8 7 5 Q14 -7 24 -9 Q12 1 8 20Z', '#6ea34c')
    elif kind == '狐':
        s += _shape('M-23 -21 L-10 -12 Q0 -14 10 -12 L23 -21 L20 5 L0 24 L-20 5Z', '#ce6e38')
        s += _shape('M-19 3 L0 13 L19 3 L0 23Z', '#fff0d3')
        s += circle(0, 17, 3, INK)+circle(-10, 0, 2, INK)+circle(10, 0, 2, INK)
    else:
        bunny = kind == '兔'
        fur = '#e2b27e' if bunny else '#9497ab'
        for sign in (-1, 1):
            s += _oval(sign*9, -11, 6 if bunny else 10, 16 if bunny else 10, fur, '#816f64')
            s += _oval(sign*9, -11, 3 if bunny else 6, 12 if bunny else 6, '#f9cbbe')
        s += _oval(0, 7, 18, 14, fur)
        s += circle(-8, 4, 2, INK)+circle(8, 4, 2, INK)+circle(0, 13, 2.7, '#754634')
    return s+txt(0, 52, kind)+'</g>'


@register('J60', '食物网中的路径', dial('食物关系', '仅兔支路', '加入鼠支路', '移去兔支路'))
def food_web(scenario):
    middle = {'仅兔支路': [('兔', 105)], '加入鼠支路': [('兔', 48), ('鼠', 176)],
              '移去兔支路': [('鼠', 105)]}[scenario]
    s = _animal('草', 68, 105)+_animal('狐', 492, 105)
    for animal, y in middle:
        dy = (y-105)*.2
        s += _arrow(110, 105+dy, 239, y-dy)+_arrow(321, y-dy, 450, 105+dy)
        s += _animal(animal, 280, y)
    s += txt(81, 193, '生产者', JADE, 14)+txt(482, 193, '次级消费者', JADE, 14)
    routes = '、'.join(f'草→{name}→狐' for name, _ in middle)
    return Frame(f'图中可追踪 {len(middle)} 条食物链，{routes}。',
                 '每一条箭头都从食物指向取食者。只展示已列入的取食关系，未给出摄食量和种群数量，不能推断狐的数量必然怎样变化。', svg(s))


@register('J64', '气孔开度与密度', dial('水分状态', '水分充足', '轻度缺水', '明显缺水'),
          scale('每平方毫米气孔数', 40, 240, 20, 120))
def pore(water, density):
    width = {'水分充足': 8, '轻度缺水': 5, '明显缺水': 2}[water]
    # Ellipse with major axis 20 µm. A square millimetre equals 10^6 square micrometres.
    percent = pi * 10 * (width/2) * density / 1000000 * 100
    half = 3*width
    s = rect(28, 22, 248, 200, '#dcece0', '#a1c6ae', 22)
    for sign in (1, -1):
        s += '<g>' if sign > 0 else '<g transform="translate(304 0) scale(-1 1)">'
        s += _shape(f'M152 62 C220 23 272 188 152 182 A{half} 60 0 0 0 152 62Z',
                    '#92ca8e', '#4c965f')
        for x,y in [(178,74),(192,84),(209,148),(197,164),(184,170)]:
            s += _oval(x, y, 5, 3, '#358455')
        s += circle(198, 114, 8, '#658390')
        s += '</g>'
    s += _oval(152, 122, half, 60, '#fffdfa', '#4c965f')
    s += line(152-half, 122, 152+half, 122, GOLD, 3)
    s += txt(152, 211, f'开度 {width} μm', INK)
    s += txt(415, 64, '气孔总开口面积占比', size=16)
    s += txt(415, 110, f'{percent:.2f}%', JADE, 29)
    s += txt(415, 156, '气孔长度固定为 20 μm', size=14)
    s += txt(415, 184, f'每 mm² 有 {density} 个气孔', size=14)
    return Frame(f'气孔平均宽度 {width} μm，开口面积合计约占叶表面积的 {percent:.2f}%。',
                 '将每个开口简化为长 20 μm 的椭圆，以单个开口面积乘单位面积气孔数估算。'
                 '缺水时开度可减小。开口占比不等于实际蒸腾速率。', svg(s))
