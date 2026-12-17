"""Interactive evidence for classification, field surveys and plant structure.
All figures are schematic. Counts come from the accompanying classroom cases.
"""
from math import sin, cos, pi
import random
from statistics import mean

from .catalog import lessons
from .models import register, scale, dial, Frame, svg, txt, circle, rect, line

GREEN = '#0b7965'
JADE = '#bee5cd'
GOLD = '#b56029'
BLUE = '#355f98'
INK = '#173f47'
SOFT = '#d7e6e2'


def _oval(x, y, rx, ry, fill, stroke='none'):
    return (f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="2"/>')


def _matrix(labels, headings, cells, focus, title):
    """A trait matrix with one highlighted specimen and one highlighted attribute."""
    s = txt(280, 24, title, INK, 16)
    horizontal, vertical = focus
    for j, heading in enumerate(headings):
        x = 219 + j * 130
        s += txt(x, 57, heading, GOLD if j == horizontal else INK, 14)
    for i, (label, row) in enumerate(zip(labels, cells)):
        y = 84 + i*40
        s += rect(16, y-19, 127, 36, GREEN if i == vertical else SOFT)
        s += txt(79, y+5, label, 'white' if i == vertical else INK)
        for j, value in enumerate(row):
            fill = ('#e2f2f0', JADE, '#fdebd2', '#fed28d')[(i == vertical) + 2*(j == horizontal)]
            x = 219 + j * 130
            s += rect(x-62, y-19, 124, 36, fill) + txt(x, y+5, value, INK, 14)
    return svg(s)


_PLANTS = ('树蕨', '幼松', '苔藓', '开花桃树')
_PLANT_ROWS = (('高', '孢子囊群', '有'), ('矮', '裸露种子', '有'),
               ('矮', '孢蒴', '无典型维管束'), ('高', '种子包在果实内', '有'))
_PLANT_HINT = ('高大的树蕨叶背能见到孢子囊群，植株高不代表它产生种子。',
               '幼松虽矮，却由种子萌发。不能把生活史的幼年阶段当作类群特征。',
               '苔藓与幼松都很矮，二者的繁殖结构和输导结构却有区别。',
               '桃树与树蕨在图中都较高。桃树的种子被果实包裹，与松树也不同。')


@register('J08', '植物特征检索表', dial('比较对象', *_PLANTS),
          dial('分类线索', '高度', '繁殖结构', '维管组织'))
def plants(name, feature):
    features = ('高度', '繁殖结构', '维管组织')
    i, j = _PLANTS.index(name), features.index(feature)
    v = _PLANT_ROWS[i][j]
    same = [other for other, row in zip(_PLANTS, _PLANT_ROWS) if row[j] == v]
    s = _matrix(_PLANTS, ('图中高矮', '典型繁殖结构', '维管组织'), _PLANT_ROWS,
                (j, i), '对照典型资料，筛出同一特征')
    return Frame(f'{name}对应“{v}”。表中该项相同的有{"、".join(same)}。',
                 _PLANT_HINT[i]+' 繁殖结构来自生活史资料，未必同时出现在当前标本。', s)


_ANIMALS = ('家鸽', '蝗虫', '鸵鸟', '蝙蝠')
_TRAITS = ('能飞行', '有羽毛', '有脊柱')
_ANIMAL_ROWS = (('是', '是', '是'), ('是', '否', '否'), ('否', '是', '是'), ('是', '否', '是'))


@register('J09', '飞行和形态对照', dial('首要特征', *_TRAITS),
          dial('重点复核', *_ANIMALS))
def birds(feature, name):
    i, j = _ANIMALS.index(name), _TRAITS.index(feature)
    matches = [animal for animal, row in zip(_ANIMALS, _ANIMAL_ROWS) if row[j] == '是']
    body = _matrix(_ANIMALS, _TRAITS, _ANIMAL_ROWS, (j, i), '四种动物的特征对照 · 飞行指主动飞行')
    return Frame(f'按“{feature}”筛出{"、".join(matches)}。{name}是否符合该条件？{_ANIMAL_ROWS[i][j]}。',
                 '蝗虫的翅与鸟翼结构不同。蝙蝠属哺乳动物，鸵鸟不能主动飞行但有羽毛。'
                 '这四个代表的比较说明功能相似不一定同类。', body)


_DARK = ('两侧同亮', '左侧较暗', '右侧较暗')


@register('J12', '明暗与位置互换', dial('分布图', *_DARK), dial('记录哪一侧', '左侧', '右侧'))
def distribution(scene, side):
    idx = _DARK.index(scene)
    left = lessons()['J12'].values[idx]
    counts = (left, 20-left)
    selected = int(side == '右侧')
    s = txt(280, 25, '观察区共 20 只，圆点只表示数量')
    for j, n in enumerate(counts):
        dark = idx == j + 1
        x = 23+260*j
        s += rect(x, 43, 252, 146, '#39565f' if dark else '#fff5d8',
                  GOLD if j == selected else SOFT, 12)
        for k in range(n):
            s += circle(x + 36 + 45*(k % 5), 67+31*(k//5), 8, '#93ead3' if dark else GREEN)
        s += txt(x+126, 218, ('左侧', '右侧')[j]+(' · 暗' if dark else ' · 亮')+f'　{n} 只',
                 GOLD if j == selected else INK, 17)
    return Frame(f'{scene}，左侧 {left} 只，右侧 {20-left} 只，{side}占 {counts[selected]/20:.0%}。',
                 '对照同亮和明暗交换的三张记录。图中只有分布数量，不记录个体轨迹，也不能判断每一只的偏好。',
                 svg(s))


_PAIRS = ('草坪与林下', '林下与阴棚', '草坪与阴棚')


@register('J13', '校园微气候对照', dial('比较地点', *_PAIRS))
def humidity(pair):
    names = ('开阔草坪', '树冠下', '无植物的阴棚')
    temperatures = (28, 24, 24)
    rh = lessons()['J13'].values
    i, j = ((0, 1), (1, 2), (0, 2))[_PAIRS.index(pair)]
    s = ''
    for pos, index in enumerate((i, j)):
        x = 149+262*pos
        s += rect(x-119, 18, 238, 180, 'white')
        s += txt(x, 50, names[index], INK, 18) + txt(x, 86, f'气温 {temperatures[index]} ℃')
        s += txt(x, 129, f'{rh[index]}%', BLUE, 30)
        s += rect(x-90, 146, 180, 12, SOFT) + rect(x-90, 146, rh[index]*1.8, 12, BLUE)
        s += txt(x, 183, '相对湿度', INK, 13)
    diff = abs(rh[i]-rh[j])
    same = temperatures[i] == temperatures[j]
    flag = '气温相同，地表条件仍可能不同' if same else '气温同时改变，注意其他解释'
    s += txt(280, 225, flag, GOLD, 16)
    return Frame(f'{pair}的相对湿度分别为 {rh[i]}%、{rh[j]}%，相差 {diff} 个百分点。{flag}。',
                 '空气中水汽含量和温度都能影响相对湿度。此处只给出同一时段的例子，不能从湿度直接算出蒸腾强度。', svg(s))


_BIRD_STAGES = ('果树结果前', '果实成熟期', '果实减少后')


@register('J14', '共现与行为证据', dial('观察时段', *_BIRD_STAGES), dial('证据层次', '只看共现次数', '展开行为记录'))
def together(period, detail):
    i = _BIRD_STAGES.index(period)
    n = lessons()['J14'].values[i]
    record = ('共现较少，行为信息有限。', '两种鸟都取食果实，偶有驱赶。', '未记录到互相提供食物。')[i]
    show = detail == '展开行为记录'
    line2 = record if show else '只有共现次数，不能区分相互作用类型。'
    s = txt(280, 35, period+' · 十次等时观察', INK, 18)
    for k in range(10):
        x = 57 + k*49.5
        s += rect(x-19, 62, 38, 60, JADE if k<n else SOFT)
        if k < n:
            s += circle(x, 81, 7, GREEN) + circle(x, 103, 7, BLUE)
        else:
            s += line(x-7, 92, x+7, 92, '#698681', 2)
    s += txt(280, 150, f'按是否共现分组　·　共同出现 {n} 次，其余 {10-n} 次')
    s += txt(280, 202, line2, GOLD if show else INK, 16)
    return Frame(f'{period}共现 {n}/10 次。{line2}',
                 '图格按类别排布，不表示事件先后。共同利用一种资源可以导致共现，是否互利还要检查双方是否都获益。', svg(s))


@register('J15', '湿地调查口径', dial('修复后资料', '初报 · 多路线', '复核 · 原路线'))
def wetland(after):
    idx = 1 if after.startswith('初报') else 2
    old, new = (lessons()['J15'].values[j] for j in (0,idx))
    desc = '多路线 6 小时' if idx == 1 else '原路线 1 小时'
    s = txt(280, 27, '每个圆点代表该份清单中一种鸟', INK, 16)
    for i, num in enumerate((old, new)):
        x = 37 + 267*i
        s += txt(x+107, 60, ('修复前', '修复后')[i]+f' · {num} 种', INK, 17)
        for j in range(30):
            s += circle(x+15+37*(j%6), 83+24*(j//6), 8, (BLUE if i else GREEN) if j<num else SOFT)
        s += txt(x+107, 222, desc if i else '原路线 1 小时', GOLD if i and idx == 1 else INK, 15)
    reason = '调查时间和范围均改变，不能直接归因。' if idx == 1 else '调查投入更接近，仍需考虑气候和季节。'
    return Frame(f'从 {old} 到 {new} 种，清单多 {new-old} 种。{reason}',
                 '圆点不标识物种身份，不能认定哪些鸟种进入或消失。新增发现可能来自重复观察，种数不能按小时简单等比折算。', svg(s))

_ZONES = ('分生区附近', '伸长区附近', '成熟区附近')


@register('J18', '根尖区段的伸长', dial('追踪区段', *_ZONES))
def root_change(zone):
    idx = _ZONES.index(zone)
    gains = lessons()['J18'].values
    s = txt(132, 25, '根尖纵向示意') + txt(378, 25, '等长区段新增长度')
    s += rect(97, 37, 70, 159, '#f5eddb', '#9b8465', 4)
    s += '<path d="M97 190 Q132 259 167 190 Z" fill="#d0b17c"/>'
    for i, (start, end, step) in enumerate(((155,190,7),(98,155,27),(38,98,20))):
        s += rect(97,start,70,end-start, '#fee0b5' if i == idx else JADE,r=0)
        for y in range(start,end,step):
            s += line(97,y,167,y,GREEN,1)
        for x in range(111,167,14):
            s += line(x,start,x,end,GREEN,1)
    for y in range(43,95,11):
        s += line(96,y,73,y-5,GREEN,1)+line(168,y,191,y-5,GREEN,1)
    s += txt(58,217,'根冠',GOLD,13) + line(83,213,117,207,GOLD,1)
    for i,n in enumerate(gains):
        y = 177-55*i
        color = GOLD if idx == i else GREEN
        s += txt(263,y-5,_ZONES[i],color,14)
        s += line(328,y-10,328+n*69,y-10,color,10)+txt(503,y-4,f'{n:g} mm',INK,14)
    s += txt(381,223,'横线仅表示长度增量',size=13)
    return Frame(f'{zone}的标记间距增加 {gains[idx]:g} 毫米，三个区段增量的最大值为 {max(gains):g} 毫米。',
                 '左图只表示组织分区。伸长区附近的长度增量最大，分生区细胞分裂也参与根的生长。短期长度变化不能直接度量细胞分裂频率。', svg(s))


_STAGES = ('幼苗', '开花', '结果')


@register('J22', '株高和发育阶段', dial('查看时期', *_STAGES))
def lifecycle(phase):
    idx = _STAGES.index(phase)
    heights = lessons()['J22'].values
    s = line(30,190,530,190,'#729e81',2)
    for i,h in enumerate(heights):
        x=101+i*180
        y=190-2*h
        if i==idx:
            s += rect(x-77,11,154,220,'#e1f2e7',GREEN,10)
        s += line(x-50,190,x+50,190,'#957b5a',3)+line(x,190,x,y,GREEN,4)
        s += txt(x,36,f'{h} cm', INK,18)
        s += txt(x,216,_STAGES[i], GREEN if i == idx else INK,16)
        for p in range(2 if i==0 else 6):
            a = y+8+p*(4 if not i else 16)
            side = 1 if p%2==0 else -1
            s += _oval(x+17*side,a,17,6,'#7aba77',GREEN)
        if i==1:
            for k in range(6):
                rad=k*pi/3
                s+=circle(x+11*cos(rad),y+11*sin(rad),8,'#f7cf72')
            s += circle(x,y,7,GOLD)
        if i==2:
            s += _oval(x,y+2,13,16,'#e7945f','#b05c2d')
            s += circle(x-4,y-1,3,'#feebbd')+circle(x+4,y+7,3,'#feebbd')
    fact=('可见幼叶，尚无开放花朵。','可辨认开放花朵。','株高只比开花记录多 1 厘米，但已经结果。')[idx]
    return Frame(f'{phase}期株高记录为 {heights[idx]} 厘米。{fact}',
                 '图中茎段按记录高度缩放，器官方便观察而放大。三份记录间隔不等，不宜直接以高度差比较生长速度。',svg(s))


_LEAVES = ('常规土培', '无土栽培', '只有清水的资料')


@register('J23','无土材料的反例检验', dial('与常规土培比较', *_LEAVES[1:]))
def leaves(other):
    data=lessons()['J23'].values
    idx=_LEAVES.index(other)
    s=txt(280,27,'不同来源资料中的平均新叶数',INK,17)
    for i,j in enumerate((0,idx)):
        v=data[j]
        y=84+i*83
        s+=txt(82,y+6,_LEAVES[j],INK,14)
        for n in range(5):
            x=173+n*65
            s+=rect(x,y-11,59,22,SOFT,r=3)
            if v>n:
                s+=rect(x,y-11,59*min(1,v-n),22, GREEN if not i else BLUE,r=3)
        s+=txt(517,y+6,f'{v:g}',INK,16)
    s+=txt(280,222,'每格为 1 片的新叶均值刻度，尾格按比例填充',size=14)
    return Frame(f'常规土培和{other}平均分别长出 {data[0]:g} 片、{data[idx]:g} 片新叶，相差 {abs(data[0]-data[idx]):.1f} 片。',
                 '比较无土情境能否长出新叶。资料没有给出每株的离散程度，微小均值差异不代表长期效果有显著差别。',svg(s))


_FRUITS=('甲品种 · 地块一','乙品种 · 地块二','甲品种 · 地块二')


@register('J45','平均值与抽样偏差',dial('果实档案',*_FRUITS),
          dial('统计方式','全体 30 枚','随机 10 枚','只挑最长 10 枚'),scale('抽样编号',1,20,1,7))
def fruit_size(group,method,seed):
    center=lessons()['J45'].values[_FRUITS.index(group)]
    # Balanced deviations reconstruct the case mean, not an empirical distribution.
    deviations=(0,1,1,2,2,2,3,3,4,4,5,5,6,7,8)
    lengths=[center+sign*d for sign in (1,-1) for d in deviations]
    rng=random.Random(seed)
    rng.shuffle(lengths)
    selected = list(range(30))
    if method.startswith('随机'):
        selected = rng.sample(selected,10)
    elif method.startswith('只挑'):
        selected = sorted(selected,key=lambda k:-lengths[k])[:10]
    observed=mean(lengths[k] for k in selected)
    s=txt(280,25,'列高表示长度　·　绿色为入选果实',INK,16)
    for i,v in enumerate(lengths):
        s+=rect(42+i*16,177-v*3,11,v*3,GREEN if i in selected else '#cddfda',r=2)
    s+=line(35,177,527,177,INK,1)+line(35,177-3*center,527,177-3*center,GOLD,2)
    s+=txt(280,213,f'入选均值 {observed:.1f} mm　／　橙线为全部样本均值 {center:g} mm')
    return Frame(f'{group}中，入选 {len(selected)} 枚的均值为 {observed:.1f} 毫米，全部 30 枚均值为 {center:g} 毫米。',
                 '单枚数值按资料均值人工构造。比较取样方法时先固定档案与编号。同品种在不同地块也有差异，不能只归因于品种。',svg(s))


_SILK=('卵','幼虫','蛹','成虫')


@register('J52','蚕的一生与茧的剖面',dial('生命阶段',*_SILK))
def silkworm(phase):
    idx=_SILK.index(phase)
    s=''
    for i,label in enumerate(_SILK):
        x=61+144*i
        if i>0:
            s+=line(x-90,33,x-55,33,GREEN)+line(x-62,27,x-55,33,GREEN)+line(x-62,39,x-55,33,GREEN)
        s+=rect(x-46,14,92,38,GREEN if i==idx else SOFT)
        s+=txt(x,38,label,'white' if i==idx else INK,16)
    if idx==0:
        for i in range(3):
            for j in range(4):
                s+=_oval(226+j*36,90+i*37,13,16,'#e0c693','#906f45')
    elif idx==1:
        for i in range(10):
            s+=circle(177+i*22,137+13*cos(.6*i),18,'#c0dc9d',GREEN)
            if i in (1,2,5,6,7,9):s+=line(177+i*22,154+13*cos(.6*i),173+i*22,162+13*cos(.6*i),GREEN,4)
        s+=circle(168,147,4,INK)
    elif idx==2:
        s+=_oval(235,130,113,60,'#f4e3c0','#b08654')+_oval(235,130,95,48,'#fff9e6')
        s+=_oval(235,130,69,31,'#a96d39','#725132')
        for x in (242,256,270,284):
            s+=line(x,110,x,150,'#774522',2)
        s+=line(309,91,397,91,'#b08654')+txt(459,96,'外部丝层')
        s+=line(293,137,402,153,'#725132')+txt(460,159,'内部虫体')
    else:
        for sign in (-1,1):
            s+=_oval(280+sign*57,115,55,35,'#fff6d9','#ac8753')
            s+=_oval(280+sign*42,155,41,26,'#edddb8','#ac8753')
            s+=line(280,105,280+sign*29,72,INK)
            s+=circle(280+sign*29,72,3,INK)
        s+=_oval(280,138,15,44,'#b48454')+circle(280,104,14,'#9c734c')
    finding=('下一代从卵开始','幼虫有分节的身体，后期可结茧','丝层围住蛹，二者轮廓不同','蚕蛾有翅，与幼虫形态明显不同')[idx]
    s+=txt(280,221,finding,INK,16)
    return Frame(f'{phase}期示意图中，{finding}。','四幅概念图不按同一比例绘制。箭头表顺序，不代表各阶段持续时间。',svg(s))

_SECTIONS=('横截面','维管束放大','纵截面')


@register('J58','茎的输水组织追踪',dial('观察角度',*_SECTIONS),dial('图层','显示水分标记','只看组织'))
def stem(section,layer):
    show=layer=='显示水分标记'
    wood=BLUE if show else '#b9874c'
    s=txt(280,24,'教学示意 · '+section,INK,17)
    if section=='横截面':
        s+=circle(155,132,91,'#e2eed3','#649772')+circle(155,132,45,'#fcf5da')
        for i in range(10):
            angle=i*pi/5
            dx,dy=cos(angle),sin(angle)
            s+=circle(155+76*dx,132+76*dy,9,'#75b480')
            s+=circle(155+57*dx,132+57*dy,10,wood)
        s+=line(232,127,326,74,GREEN)+txt(424,79,'外侧 · 韧皮部',GREEN,16)
        s+=line(212,141,326,167,wood)+txt(424,172,'内侧 · 木质部',INK,16)
    elif section=='维管束放大':
        s+=rect(55,58,178,134,'#cce5c8')+rect(233,58,267,134,'#f1e7ce')
        for i in range(5):
            for j in range(4):
                s+=circle(77+33*i,78+31*j,12,'#f1fff1','#79a788')
        for i in range(4):
            for j in range(2):
                s+=circle(271+64*i,92+65*j,25,wood,'#9c7548')
        s+=txt(140,219,'外侧 · 筛管区域',GREEN)+txt(370,219,'内侧 · 导管区域')
    else:
        for i in range(5):
            x=95+87*i
            s+=rect(x,45,23,152,wood,r=3)
            s+=rect(x+27,45,23,152,'#a4cc9a',r=3)
            for j in range(1,5):
                s+=line(x+27,45+j*30,x+50,45+j*30,GREEN,1)
            if show:
                s+=line(x+11,165,x+11,77,'white',3)
                s+=line(x+4,88,x+11,77,'white',3)+line(x+18,88,x+11,77,'white',3)
        s+=txt(280,224,'沿茎长轴的连续路径，箭头为示意方向',size=14)
    finding={'横截面':'标记位于维管束内侧','维管束放大':'标记与导管所在区域重合','纵截面':'标记沿茎长轴连续分布'}
    return Frame(f'{section}中，'+(finding[section] if show else '隐藏了标记层，只能比较组织结构')+'。',
                 '蓝色代表随水移动的标记，绿色代表韧皮部区域。这是一个典型茎的简化结构，不能直接读出水流速度或动力。',svg(s))


_PEACH=('花的子房','幼果','成熟桃')


@register('J61','桃花到果实的结构对应',dial('时期',*_PEACH),dial('追踪标记','甲 · 子房壁','乙 · 胚珠'))
def peach(period,track):
    idx=_PEACH.index(period)
    a=track.startswith('甲')
    # Follow one developing ovule. The schematic omits other floral organs.
    rx=(33,61,93)[idx]
    ry=(38,58,79)[idx]
    seed=(8,12,14)[idx]
    hull='#afd397' if idx!=2 else '#edaa73'
    s=line(162,124-ry,162,25,GREEN,6)
    s+=_oval(162,124,rx,ry,hull if a else SOFT,GREEN)
    if idx:
        s+=_oval(162,124,rx-7,ry-7,'#fde5a7' if a else '#e9edec')
        s+=_oval(162,124,seed+10,seed+23,'#a87047' if a else '#b6c5c0')
    else:
        s+=_oval(162,124,21,28,'#fffdf7')
    s+=_oval(162,124,seed,seed+5,'#e9d3bf' if a else BLUE,INK)
    s+=line(162+rx-4,115,319,69,GREEN,2)
    s+=line(162+seed-3,125,319,160,BLUE,2)
    s+=txt(411,75,('甲　子房壁','甲　增厚的果皮','甲　外、中、内果皮')[idx],INK,16)
    s+=txt(411,166,('乙　胚珠','乙　发育中的种子','乙　种子')[idx],BLUE,16)
    s+=txt(280,231,'追踪同一位置的前后变化 · 示意图不按比例',size=13)
    feature=(('子房壁包围内部的胚珠','果皮逐渐增厚','外皮、果肉和坚硬核壁都归入果皮') if a else
             ('胚珠位于子房里','种子在幼果中发育','硬核壁里面的部分才是种子'))[idx]
    return Frame(f'{period}的{track[0]}标记显示，{feature}。',
                 '只追踪普通桃花中一个继续发育的胚珠。其他花器官已省略，不宜把桃的果肉来源直接推广到所有果实。',svg(s))
