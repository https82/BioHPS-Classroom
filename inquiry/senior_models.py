"""Senior-school inquiry diagrams. All scales are illustrative or dimensionless."""
from math import cos, sin

from .models import Frame, circle, dial, line, rect, register, scale, svg, txt

INK = '#164e50'
TEAL = '#007c73'
ORANGE = '#b74c25'
GRAY = '#516974'


def _label(y, caption, value, x=432):
    return txt(x, y, caption, GRAY, 14) + txt(x, y+27, value, TEAL, 21)


@register('H03', '移动参照物', dial('画面', '沿壁流动', '仅画面平移', '流动与平移'),
          scale('相邻画面序号', 1, 3, 1, 2))
def cytoplasm(mode, index):
    # The screen and the cell wall are distinct reference frames.
    step = index - 1
    drift = 0 if mode == '沿壁流动' else 3*step
    motion = 0 if mode == '仅画面平移' else 5*step
    x = 33 + drift*5
    dot = x + (4 + motion)*5
    scene = rect(x, 57, 244, 144, '#e6f0cf', '#50836c', 10)
    scene += rect(x+19, 91, 205, 83, '#d1e9f1', '#84b7bf', 23)
    scene += txt(x+122, 141, '液泡', '#396b73')
    for k in range(4):
        scene += circle(dot+40*k, 74, 8, '#72ae44' if k else '#046844', '#396836')
        scene += circle(x+218-42*k-5*motion, 188, 7, '#78aa55', '#427440')
    scene += circle(x, 74, 4, ORANGE)
    scene += line(x, 45, dot, 45, ORANGE) + line(x, 40, x, 51, ORANGE)
    scene += line(dot, 40, dot, 51, ORANGE)
    scene += txt(161, 26, '红点为壁上参照，深绿为甲', INK, 14)
    scene += line(42, 218, 92, 218, INK, 3) + txt(149, 223, '10 微米')
    scene += _label(56, '甲距壁上参照', f'{4+motion} 微米')
    scene += _label(124, '相对第一帧的屏幕位移', f'{motion+drift} 微米')
    scene += txt(432, 206, f'画面整体右移 {drift} 微米', GRAY, 14)
    return Frame(f'甲距壁上参照 {4+motion} 微米。相对第一帧，甲在屏幕上右移 {motion+drift} 微米，'
                 f'相对细胞壁右移 {motion} 微米。',
                 '比较不同帧。整体平移会改变屏幕坐标，只有扣除参照点位移，才能判断叶绿体相对细胞壁的运动。图中省略细胞边缘的转向。',
                 svg(scene), (('距壁参照', 4+motion), ('相对壁位移', motion), ('屏幕位移', motion+drift)))


@register('H06', '两室扩散模型', dial('粒子', '小粒子', '大粒子'),
          dial('隔层', '仅小粒子可通过', '无隔层', '均不可通过'),
          scale('演化步数', 0, 20, 1, 8))
def diffusion(size, barrier, steps):
    allowed = barrier == '无隔层' or (barrier == '仅小粒子可通过' and size == '小粒子')
    # Two equal, well-mixed compartments. Each admissible particle has a 10%
    # chance to change sides per step. The expected imbalance decays by 0.8.
    expectation = 50*(1-0.8**steps) if allowed else 0
    right = round(expectation)
    scene = rect(20, 40, 340, 172, '#ffffff', '#84aaa8', 11)
    if barrier == '无隔层':
        scene += '<path d="M190 44V208" stroke="#8cb8b4" stroke-width="2" stroke-dasharray="3 4"/>'
    elif barrier == '均不可通过':
        scene += line(190, 44, 190, 208, GRAY, 5)
    else:
        for y in range(44, 206, 28):
            scene += line(190, y, 190, y+14, GRAY, 5)
    for offset, amount in ((35, 100-right), (205, right)):
        # A regular distribution of icons eases counting. Positions are not trajectories.
        for i in range(amount):
            cell = 37*i % 100
            scene += circle(offset+15*(cell%10), 56+15*(cell//10), 4 if size == '小粒子' else 6, TEAL)
    scene += txt(103, 27, f'左室约 {100-right} 个') + txt(274, 27, f'右室约 {right} 个')
    scene += _label(69, '右室期望数量', f'{expectation:.2f} 个', 458)
    scene += txt(458, 150, '允许双向交换' if allowed else '该粒子无法通过', INK, 15)
    scene += txt(458, 179, '总数恒为 100', GRAY, 14)
    scene += txt(188, 233, '圆点表示取整后的期望数', GRAY, 13)
    return Frame(f'右室期望约 {expectation:.2f} 个，左室期望约 {100-expectation:.2f} 个，合计 100 个。',
                 '两室等容且各自混合均匀。若可通过，每步每个粒子向另一室转移的概率均为 10%。趋于平衡时仍有双向运动。虚线只表示分区。',
                 svg(scene), (('左室期望数', round(100-expectation, 2)), ('右室期望数', round(expectation, 2))))


@register('H08', '酶作用的证据比较', dial('阅读哪组资料', '甲和乙', '甲和丙', '乙和丙'))
def enzyme(comparison):
    # Reuse only the qualitative comparison labels from H08, no laboratory settings.
    values = {'甲': ('底物甲', '环境一', 86), '乙': ('底物乙', '环境一', 1), '丙': ('底物甲', '环境二', 29)}
    first, last = comparison[0], comparison[-1]
    changed = {'甲和乙': '只变底物', '甲和丙': '只变环境', '乙和丙': '两项都变'}[comparison]
    scene = txt(278, 25, '扣除背景后的相对初速', INK, 17)
    for j, name in enumerate((first, last)):
        sub, env, val = values[name]
        y = 58 + j*72
        scene += txt(89, y+18, f'{name}  {sub} · {env}', INK, 14)
        scene += rect(171, y, 305, 23, '#d3e6e4', r=5)
        scene += rect(171, y, 3.05*val, 23, TEAL if not j else '#595fa3', r=2)
        scene += txt(503, y+19, val, INK, 19)
    reason = '无法归给单一因素' if changed == '两项都变' else '可以比较这一因素'
    scene += txt(281, 206, f'{changed}  ·  {reason}', ORANGE if changed == '两项都变' else TEAL, 17)
    a, b = values[first][2], values[last][2]
    return Frame(f'资料{first}和资料{last}的相对初速为 {a}、{b}，相差 {abs(a-b)}。{changed}，{reason}。',
                 '在其余条件一致的假设下，甲乙用于考察底物选择性，甲丙用于考察环境影响。两组观察值不能定位最适值。',
                 svg(scene), (('资料'+first, a), ('资料'+last, b)))


@register('H09', '叶片色带判读', dial('图谱', '绿色叶片', '转黄叶片', '空白图谱'),
          dial('参照带位置', '最上方', '从上数第二', '从上数第三', '最下方'))
def pigments(sheet, position):
    palette = (('胡萝卜素', '橙黄色', '#ee942c'), ('叶黄素', '黄色', '#eacb3e'),
               ('叶绿素 a', '蓝绿色', '#158578'), ('叶绿素 b', '黄绿色', '#83ae42'))
    k = ('最上方', '从上数第二', '从上数第三', '最下方').index(position)
    strength = {'绿色叶片': (1, 1, 1, 1), '转黄叶片': (1, 1, 0.22, 0.7), '空白图谱': (0, 0, 0, 0)}[sheet]
    s = txt(95, 25, '参照示意') + txt(245, 25, sheet)
    for x in (45, 195):
        s += rect(x, 38, 100, 184, '#fffdf6', '#bdceca', 5)
    for i, (_, _, color) in enumerate(palette):
        y = 59 + 42*i
        s += rect(52, y, 86, 12, color, r=3)
        if strength[i]:
            s += f'<g opacity="{strength[i]}">' + rect(202, y, 86, 12, color, r=3) + '</g>'
        if i == k:
            s += rect(187, y-6, 116, 24, 'none', INK, 3) + line(306, y+6, 324, y+6, INK)
    molecule, tone, _ = palette[k]
    outcome = '无对应色带' if not strength[k] else '可见淡色带' if strength[k] < 0.5 else '可见色带'
    s += _label(65, f'参照 · {tone}', molecule, 431)
    s += txt(431, 147, outcome, INK, 18) + txt(431, 184, '色带深浅只作示意', GRAY, 14)
    return Frame(f'{sheet}在{tone}参照带对应位置{outcome}。参照标签为{molecule}。',
                 '这是按一种典型图谱绘制的色带示意。对照颜色和位置可辅助判读，颜色接近的成分可能重叠，不能据此定量。',
                 svg(s))


@register('H13', '双链结构核查', dial('结构草图', '甲 · 互补', '乙 · 两处错配', '丙 · 四处错配'),
          dial('链的走向', '相反', '相同'), scale('观看角度（度）', 0, 90, 15, 15))
def helix(draft, direction, angle):
    # Pure geometry, without encoding any DNA sequence or experimental setting.
    from math import radians

    wrong = {'甲 · 互补': (), '乙 · 两处错配': (2, 7), '丙 · 四处错配': (1, 3, 6, 8)}[draft]
    pairs = []
    for i in range(10):
        theta = radians(angle + 36*i)
        offset = round(102*cos(theta), 2)
        pairs.append((167-offset, 167+offset, 30+20*i))
    s = ''
    for i, (a, b, y) in enumerate(pairs):
        if i:
            u, v, prev = pairs[i-1]
            s += line(u, prev, a, y, TEAL, 5) + line(v, prev, b, y, '#735291', 5)
        s += line(a, y, b, y, ORANGE if i in wrong else '#81aba8', 4 if i in wrong else 2)
        s += circle(a, y, 4, TEAL) + circle(b, y, 4, '#735291')
        if i in wrong:
            s += txt(293, y+5, '×', ORANGE, 19)
    s += txt(165, 235, '两色曲线为骨架，× 为错配', INK, 14)
    s += txt(426, 35, '互补层数', GRAY, 14) + txt(426, 66, f'{10-len(wrong)} / 10', INK, 25)
    s += txt(426, 106, '青色链  ↓', TEAL, 17)
    s += txt(426, 132, '紫色链  ' + ('↑' if direction == '相反' else '↓'), '#735291', 17)
    valid = not wrong and direction == '相反'
    s += txt(426, 178, '这两项均符合' if valid else '仍需检查结构', TEAL if valid else ORANGE, 17)
    s += txt(426, 208, '箭头表示链方向', GRAY, 13)
    return Frame(f'十层中的 {10-len(wrong)} 层互补，两链走向{direction}。'
                 + ('通过两项检查。' if valid else '未同时满足两项条件。'),
                 '标准双螺旋的两条链反向平行，碱基互补配对。转动视角只改变投影，重叠的点仍各自存在。示意图未按原子尺寸绘制。',
                 svg(s), (('互补层', 10-len(wrong)), ('错配层', len(wrong))))


@register('H21', '缓冲作用对比', dial('模拟扰动', '使 pH 降低', '无扰动', '使 pH 升高'),
          dial('观察量', '差值大小', '变化方向'))
def buffer(direction, display):
    # The same illustrative magnitude for each direction is a modelling
    # assumption, not a titration calculation or a clinical reference.
    sign = {'使 pH 降低': -1, '无扰动': 0, '使 pH 升高': 1}[direction]
    names = ('清水模型', '缓冲液模型', '体液模型')
    deltas = [sign*v if sign else 0 for v in (1.6, 0.12, 0.18)]
    axis = 303 if display == '变化方向' else 165
    s = txt(280, 23, 'pH 相对初始读数的变化' if axis == 303 else 'pH 变化绝对值', INK, 17)
    s += line(axis, 49, axis, 204, GRAY, 1)
    for j, (name, delta) in enumerate(zip(names, deltas)):
        y = 70+j*57
        shift = 90*delta if axis == 303 else 180*abs(delta)
        s += txt(73, y+4, name, INK, 15)
        s += line(150, y, 455, y, '#c7dbd9', 1)
        s += line(axis, y, axis+shift, y, TEAL if j else ORANGE, 6)
        s += circle(axis+shift, y, 6, TEAL if j else ORANGE)
        label = f'{delta:+.2f}' if axis == 303 and delta else f'{abs(delta):.2f}'
        s += txt(508, y+5, label, INK, 17)
    s += txt(axis, 226, '0', GRAY, 14)
    values = '、'.join(f'{d:+.2f}' if d else '0' for d in deltas)
    return Frame(f'清水、缓冲液和体液模型的 pH 变化依次为 {values}。',
                 '差值用末值减初值，比较变化幅度时取绝对值。这里假设两种方向的扰动效果对称，只作缓冲概念演示。'
                 '真实体系具有缓冲限度，体液模型也没有模拟器官调节。',
                 svg(s), tuple((name, abs(value)) for name, value in zip(names, deltas)))


@register('H43', '向光弯曲', dial('光源方向', '左侧', '两侧对称', '右侧'),
          scale('生长进程（%）', 0, 100, 25, 100))
def phototropism(light, progress):
    # Circular-arc geometry for a growing shoot. Angle = (L_left - L_right) / width.
    l, r = {'左侧': (2, 5), '两侧对称': (3, 3), '右侧': (5, 2)}[light]
    left, right = l*progress/100, r*progress/100
    angle = (left-right)/4
    length = 16 + (left+right)/2
    def point(f):
        if angle == 0:
            return 171, 214-9*length*f
        radius = 9*length/angle
        return round(171+radius*(1-cos(angle*f)), 2), round(214-radius*sin(angle*f), 2)

    s = ''
    for x, side in ((39, '左侧'), (302, '右侧')):
        if light in (side, '两侧对称'):
            s += circle(x, 48, 14, '#f0b541')
            for j in range(8):
                a = j*0.785398163
                s += line(x+19*cos(a), 48+19*sin(a), x+25*cos(a), 48+25*sin(a), '#d89d31', 3)
    points = [point(i/20) for i in range(21)]
    cord = ' '.join(f'{x},{y}' for x,y in points)
    for color, width in (('#398763', 36), ('#96d1a3', 30)):
        s += f'<polyline points="{cord}" stroke="{color}" stroke-linejoin="round" stroke-width="{width}" fill="none"/>'
    for j in range(1, 6):
        f = j/6
        x,y = point(f)
        dx, dy = 16*cos(angle*f), 16*sin(angle*f)
        s += line(x-dx, y-dy, x+dx, y+dy, '#5aa179', 2)
    x,y = points[-1]
    s += circle(x, y, 17.5, '#4c986a')
    s += rect(69, 214, 210, 12, '#af8556', r=4)
    direction = '向左弯曲' if right > left else '向右弯曲' if left > right else '保持直立'
    s += _label(46, '左侧伸长量', f'{left:g} mm', 441)
    s += _label(113, '右侧伸长量', f'{right:g} mm', 441)
    s += txt(441, 195, direction, INK, 19)
    return Frame(f'左侧伸长 {left:g} mm，右侧伸长 {right:g} mm，幼茎{direction}。',
                 '简化为等宽幼茎，两侧在相同进程内按预设比例伸长，较长一边位于弯曲的外侧。'
                 '模型只演示伸长差与弯曲的关系，不能测出植物激素含量。',
                 svg(s), (('左侧伸长', left), ('右侧伸长', right)))
