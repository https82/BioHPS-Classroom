"""Compare fixed classroom evidence, never husbandry or wet-lab instructions."""
from .models import register, dial, Frame, svg, txt, circle, rect, line

TEAL = '#007466'
PURPLE = '#5e569e'
GRAY = '#475f69'
WARM = '#a84621'
PALE = '#dceae9'


def _caption(x, y, title, value, color=TEAL):
    return txt(x, y, title, GRAY, 14) + txt(x, y+27, value, color, 21)


def _ellipse(x, y, rx, ry, paint):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{paint}"/>'


def _dots(x, y, total, positive, width, dx, color=TEAL):
    return ''.join(circle(x+i%width*dx, y+i//width*dx, dx*.34,
                          color if i < positive else PALE) for i in range(total))


@register('J49', '看水色还是看趋势', dial('查看到哪份记录', '中期', '早期', '后期'),
          dial('阅读范围', '同时看氧含量', '只看外观'))
def bottle(through, show):
    stops = ('早期', '中期', '后期')
    index = stops.index(through)
    oxygen = (10, 7, 4)
    details = show == '同时看氧含量'
    s = txt(280, 23, '相近时刻的三份记录', GRAY, 15)
    for i, x in enumerate((108, 280, 452)):
        s += txt(x, 220, stops[i], TEAL if i == index else GRAY)
        if i > index:
            s += rect(x-55, 65, 110, 115, PALE) + txt(x, 128, '待查看')
            continue
        s += rect(x-54, 61, 108, 121, '#fff', '#76aba9', 16)
        s += rect(x-49, 86, 98, 90, '#cdeef5', r=10) + rect(x-51, 50, 102, 14, TEAL)
        s += txt(x, 111, '水体清澈', GRAY, 14)
        if details:
            s += txt(x, 140, f'氧指数 {oxygen[i]}', TEAL, 17)
            s += rect(x-40, 152, 80, 8, '#fff') + rect(x-40, 152, 8*oxygen[i], 8, TEAL)
    observation = f'截至{through}，已查看的水体都清澈。'
    observation += ('溶解氧相对读数为 ' + '、'.join(map(str, oxygen[:index+1])) + '。'
                    if details else '只看外观尚不知道氧含量的变化。')
    return Frame(observation, '水体透明与溶解氧充足是不同的观察指标。相同外观可对应不同氧含量，三个读数也不能代表长期稳定性。',
                 svg(s))


@register('J50', '找出缺少的一组', dial('对照记录', '参考与缺光', '参考与缺矿质', '缺光与缺矿质'))
def contrast(pair):
    a, b = {'参考与缺光':(0,1), '参考与缺矿质':(0,2), '缺光与缺矿质':(1,2)}[pair]
    values = (2.6, 0.9, 1.4)
    s = txt(176, 24, '光照适宜', GRAY, 14) + txt(306, 24, '光照较少', GRAY, 14)
    s += txt(55, 82, '矿质适宜', GRAY, 14) + txt(55, 166, '矿质不足', GRAY, 14)
    for i,(x,y) in enumerate(((115,41),(245,41),(115,125),(245,125))):
        col = TEAL if i == a else PURPLE if i == b else GRAY
        s += rect(x,y,120,74,'#fff', col if i in (a,b) else PALE)
        s += txt(x+60, y+44, f'{values[i]:g} 克' if i<3 else '缺记录', col, 17)
    factor = {'参考与缺光':'光照', '参考与缺矿质':'矿质供应', '缺光与缺矿质':'两个因素'}[pair]
    gap = round(abs(values[a]-values[b]),1)
    s += _caption(462, 73, '干质量增量相差', f'{gap:g} 克')
    s += txt(462, 147, '变化项', GRAY, 14) + txt(462, 171, factor, PURPLE, 17)
    s += txt(236, 226, '各格表示平均干质量增量', GRAY, 14)
    return Frame(f'两份记录的平均干质量增量为 {values[a]} 和 {values[b]} 克，相差 {gap:g} 克。'
                 + ('光照与矿质供应同时变化。' if a else f'所列差异主要是{factor}。'),
                 '空格表示没有记录，不能将它当成零。仅凭这三份资料无法判断两个因素同时受限时的效应。',
                 svg(s))


@register('J51', '从成活率比较回到分组', dial('两份记录', '甲和乙', '乙和丙', '甲和丙'))
def cohort(pair):
    data = {'甲':('幼嫩', '一', 40), '乙':('成熟', '一', 30), '丙':('成熟', '二', 20)}
    s = txt(280, 23, '每个圆点代表一份样本，深色表示达到成活判据', GRAY, 15)
    a, b = pair[0], pair[-1]
    for i, key in enumerate((a,b)):
        condition, group, n = data[key]
        x, col = 52+274*i, TEAL if i == 0 else PURPLE
        s += txt(x+88, 54, f'{key} · {condition} · 环境{group}', col, 16)
        s += _dots(x, 79, 50, n, 10, 19, col)
        s += txt(x+88, 187, f'{n} / 50  ·  {n*2}%', col, 20)
    gap = abs(data[a][2] - data[b][2])*2
    difference = {'甲和乙':'枝条状态', '乙和丙':'环境', '甲和丙':'枝条状态和环境'}[pair]
    s += txt(280, 224, f'相差 {gap} 个百分点', WARM, 16)
    return Frame(f'每组 50 份，{a}组成活 {data[a][2]} 份，{b}组成活 {data[b][2]} 份。'
                 f'成活率相差 {gap} 个百分点，需核对{difference}的差异。',
                 '先比较成活判据和分母，再辨认两个组之间有几个因素不同。甲丙的差值最大，却不能把差值归给单一因素。',
                 svg(s), ((a+'组成活率（%）',2*data[a][2]),(b+'组成活率（%）',2*data[b][2])))


@register('J53', '等容水体的氧记录', dial('资料配对', '甲和乙', '乙和丙', '甲和丙'))
def aquarium(pair):
    data = {'甲':('较小', '一', 9), '乙':('较大', '一', 5), '丙':('较大', '二', 8)}
    a, b = pair[0], pair[-1]
    s = txt(280, 22, '两幅图的水体容积、鱼的数量相同', GRAY, 15)
    for i,key in enumerate((a,b)):
        size, group, oxygen = data[key]
        x = 35+i*260
        s += rect(x, 42, 230, 108, '#fff', '#5e8d94')
        s += rect(x+4, 54, 222, 92, '#ceebf2')
        r = 11 if size == '较小' else 22
        for u,v in ((69,86),(166,116)):
            cx = x+u
            s += f'<path d="M{cx+r-4} {v} l{r*.52} {-r*.45} v{r*.9}Z" fill="#c5782d"/>'
            s += _ellipse(cx, v, r, r*.52, '#dd9246') + circle(cx-.48*r, v-1, 2, GRAY)
        s += txt(x+115, 176, f'{key} · 体型{size} · 交换条件{group}', GRAY, 14)
        s += txt(x+115, 208, f'氧相对读数 {oxygen}', TEAL, 19)
    factors = {'甲和乙':'体型不同', '乙和丙':'交换条件不同', '甲和丙':'体型与交换条件都不同'}
    return Frame(f'记录{a}、{b}的氧相对读数分别为 {data[a][2]}、{data[b][2]}，{factors[pair]}。',
                 '体型和气体交换均可能影响氧收支。这是资料比较，不能据此确定实际饲养数量或动物健康状态。', svg(s))


@register('J59', '区分温度与温升', dial('读取方式', '温升', '末温', '与环境温升之差'))
def temperature(mode):
    names = ('环境参照','休眠种子','萌发种子')
    increases = (.1,.3,2)
    correction = {'温升':0, '末温':20, '与环境温升之差':-.1}[mode]
    values = tuple(round(t+correction,1) for t in increases)
    s = txt(280, 24, '三份记录的起点同为 20.0 ℃', GRAY, 15)
    for i, x in enumerate((97,280,463)):
        height = 50*(values[i]-20 if mode=='末温' else values[i])
        s += rect(x-8, 50, 16, 114, '#fff', '#688b8e', 8)
        s += rect(x-4, 160-height, 8, height+2, WARM, r=2) + circle(x, 164, 10, WARM)
        s += txt(x+51, 114, f'{values[i]:.1f} ℃', WARM, 16)
        s += txt(x, 200, names[i])
    s += txt(280, 229, '刻度从 20 ℃ 起' if mode == '末温' else '基线为 0 ℃ 温差', GRAY, 13)
    return Frame(mode+'，'+ '、'.join(f'{name} {v:.1f} ℃' for name,v in zip(names,values))+'。',
                 '取末温减去初温得到温升。再减去参照组温升是一个比较方式，未排除热容量与散热差异，不能直接推算呼吸速率。',
                 svg(s))


@register('J63', '花粉到达与结果', dial('花的记录', '花粉亲和', '花粉不亲和', '未见花粉'))
def fruit_set(sample):
    found = sample != '未见花粉'
    count = 16 if sample == '花粉亲和' else 0
    scene = txt(152, 30, '20 朵花的结果记录', TEAL, 17)
    for i in range(20):
        x,y = 51+51*(i%5), 60+45*(i//5)
        if i < count:
            scene += circle(x, y, 13, '#e7ab49') + line(x, y-13, x+5, y-18, TEAL, 3)
        else:
            scene += circle(x, y, 12, '#fff', '#9caeaf') + line(x-5,y,x+5,y,GRAY)
    scene += _caption(425, 53, '柱头见花粉', '有' if found else '未见')
    scene += _caption(425, 118, '形成果实', f'{count} / 20')
    scene += txt(425, 193, f'结果比例 {5*count}%', GRAY, 15)
    scene += txt(151, 230, '金色为结果，空心为未结果',GRAY,13)
    return Frame(f'{sample}记录中有 {count} 朵结果，另有 {20-count} 朵没有结果。结果比例 {5*count}%。',
                 '模型中花粉到达和最终结果是两个不同事件。只知道某朵花没有结果，还无法定位问题出在哪个环节。', svg(scene))


@register('H01', '营养信息矩阵', dial('核对一栏', '还原糖', '淀粉', '蛋白质', '脂肪'))
def nutrients(column):
    labels = ('还原糖','淀粉','蛋白质','脂肪')
    evidence = (('未检出','有信号','有信号','未记录'),
                ('有信号','未记录','未记录','未检出'),
                ('有信号','未检出','有信号','有信号'))
    j = labels.index(column)
    scene = ''
    for k,label in enumerate(labels):
        x = 138+113*k
        if k == j:
            scene += rect(x-53,14,106,183,'#d9ede3',TEAL)
        scene += txt(x,39,label,TEAL,16)
    for i, name in enumerate(('甲 种子','乙 果肉','丙 种仁')):
        y = 75+48*i
        scene += txt(44,y,name,GRAY,14)
        for k, signal in enumerate(evidence[i]):
            color = {'未检出': WARM, '有信号': TEAL, '未记录':GRAY}[signal]
            scene += txt(138+113*k,y,signal,color,16)
    scene += txt(280,225,'丙的还原糖信息来自题干。未记录不等于未检出。',GRAY,14)
    return Frame(column+'一栏，'+'、'.join(name+record[j] for name,record in zip('甲乙丙', evidence))+'。',
                 '矩阵按题干及三份摘要整理。还原糖与淀粉不是同一检测对象。甲的还原糖未检出，同时有淀粉信号。',svg(scene))


@register('H02', '磷脂朝向拼图', dial('排列方式', '同向排列', '头部相对', '尾部相对'))
def bilayer(arrangement):
    # Sign describes the vertical direction from a head to its two tails.
    directions = {'同向排列':(1,1), '头部相对':(-1,1), '尾部相对':(1,-1)}[arrangement]
    outward = int(directions[0] == -1) + int(directions[1] == 1)
    scene = rect(22,18,314,208,'#cce9f2') + rect(22,63,314,118,'#fffaee',r=1)
    for y in (45,211):
        scene += txt(179,y,'水相','#2c667b',16)
    for row, sign in enumerate(directions):
        y = 92+60*row-18*sign
        for x in range(45,321,30):
            for dx in (-5,5):
                scene += line(x+dx,y+7*sign,x+dx,y+43*sign,'#bc763a',4)
            scene += circle(x,y,9,TEAL)
    scene += _caption(448,61,'朝水相的尾部占比',f'{50*outward}%')
    scene += txt(448,142,'圆形为亲水头部',TEAL)
    scene += txt(448,177,'双线为疏水尾部',WARM)
    return Frame(f'{arrangement}中有 {outward} 层的尾部朝向水相，占全部尾部的 {50*outward}%。',
                 '两层含相同数量的磷脂。让亲水头面向两侧的水相、疏水尾彼此相对，与磷脂双层结构相符。这里的错误模型只用于比较。',svg(scene))


@register('H22', '生根比例与根长', dial('排序依据', '生根枝条比例', '平均最长根长'))
def rooting(metric):
    data = [('参照组', 10, 3.0), ('资料甲',16,2.4), ('资料乙',12,3.5)]
    column = 1 if metric == '生根枝条比例' else 2
    ranked = sorted(data,key=lambda row:row[column],reverse=True)
    s = txt(194,26,'每组 20 枝，实色为已生根',GRAY,14) + txt(430,26,'平均最长根长',GRAY,14)
    for i, (name,n,length) in enumerate(ranked):
        y = 63+i*65
        s += txt(52,y+6,name,TEAL if not i else GRAY)
        s += _dots(107,y-7,20,n,10,14)
        s += txt(284,y+6,f'{n*5}%',TEAL,16)
        s += line(336,y,336+34*length,y,PURPLE,7) + txt(500,y+6,f'{length:.1f} cm', PURPLE)
    def describe(row):
        name,n,length = row
        return f'{name} {n*5}%' if column == 1 else f'{name} {length:.1f} cm'
    return Frame(f'按{metric}从高到低排列，依次为'+'、'.join(map(describe,ranked))+'。',
                 '生根比例以全部枝条为分母，根长的均值只包括已生根枝条。两种排名不同，不应把一个指标替换成另一个。',svg(s))


@register('H23', '转色与硬度', dial('比较对象', '甲与乙', '参照与甲', '参照与乙'))
def ripening(pair):
    records = {'参照':(25,8), '甲':(80,8), '乙':(80,4)}
    a, b = pair.split('与')
    s = txt(280, 24, '图标表示百分比，每个圆代表 5 个百分点', GRAY, 14)
    for i,key in enumerate((a,b)):
        x = 55+265*i
        ratio, hard = records[key]
        s += txt(x+90,57,f'{key}  ·  转色 {ratio}%',WARM,17)
        for j in range(20):
            s += circle(x+20*(j%10),86+23*(j//10),8,'#e99e2b' if j < ratio/5 else '#77a971')
        s += txt(x+90,149,f'硬度相对值 {hard}',PURPLE)
        s += rect(x,164,180,14,PALE)+rect(x,164,18*hard,14,PURPLE)
    color_gap = abs(records[a][0]-records[b][0])
    hardness_gap = abs(records[a][1]-records[b][1])
    s += txt(280,218,f'转色差 {color_gap} 个百分点　·　硬度差 {hardness_gap}',GRAY,15)
    return Frame(f'{pair}转色比例各为 {records[a][0]}%、{records[b][0]}%，相差 {color_gap} 个百分点。'
                 f'硬度相对值各为 {records[a][1]}、{records[b][1]}，相差 {hardness_gap}。',
                 '图标编码比例，并不代表样本数。相同转色比例可能对应不同的硬度，反过来也一样。仅凭这两项不能推断全部成熟特征。',svg(s))


@register('H29', '干扰与生态系统稳定性', dial('可见记录', '全部三次', '只看末日', '起点与末日'))
def disturbance(window):
    samples = {'全部三次':(0,1,2),'只看末日':(2,), '起点与末日':(0,2)}[window]
    s = txt(280,23,'状态指数　·　每组左柱为甲，右柱为乙',GRAY,15)
    for i,label in enumerate(('起点','干扰后','观察末日')):
        x = 106+173*i
        s += txt(x,221,label)
        if i not in samples:
            s += rect(x-54,61,108,125,PALE) + txt(x,120,'未展示',GRAY)
            continue
        for delta, value, color in ((-28,(100,92,100)[i],TEAL),(28,(100,60,100)[i],PURPLE)):
            h = value*1.30
            s += rect(x+delta-22,190-h,44,h,color,r=4)
            s += txt(x+delta,182-h,value,color,15)
    if 1 in samples:
        observed = '干扰后，甲从 100 降至 92，乙从 100 降至 60，相差 32。两者最后均为 100。'
    elif 0 in samples:
        observed = '起点和末日两组都为 100，无法确定中间各自的偏离幅度。'
    else:
        observed = '末日两个读数都是 100，缺少起点及干扰后的记录。'
    return Frame(observed,'仅凭末日读数无法比较干扰后的偏离程度。三次记录也没有给出达到恢复标准的最早时刻。',svg(s))


@register('H30', '岸线调查分母', dial('统计口径', '每百米件数', '发现总件数'))
def coast(unit):
    counts, lengths = (60,30,45), (300,100,300)
    per = tuple(c*100//length for c,length in zip(counts,lengths))
    numbers = counts if unit == '发现总件数' else per
    s = txt(281,27,unit+'  ·  记录对比', TEAL,16)
    for i,name in enumerate(('活动前','第一次','第二次')):
        y = 55 + i*57
        s += txt(76,y+15,f'{name} · {lengths[i]} 米',GRAY,14)
        s += rect(159,y,300,19,PALE) + rect(159,y,5*numbers[i],19,TEAL if i !=1 else PURPLE)
        s += txt(500,y+15,numbers[i],GRAY,17)
    s += txt(280,225,'三次覆盖的岸段不完全相同',WARM,15)
    change = '下降' if numbers[1] < numbers[0] else '上升'
    return Frame(f'{unit}依次为 {numbers[0]}、{numbers[1]}、{numbers[2]}。首次活动后记录比活动前{change}。',
                 '每百米件数用总件数除以调查米数再乘 100。只有恢复原调查范围后，岸段选择造成的差异才更便于排查。',
                 svg(s),tuple(zip(('活动前','第一次','第二次'), numbers)))


def _arrow(x1, y1, x2, y2, paint):
    # Orthogonal segments only.
    dx = 0 if x1 == x2 else (1 if x2>x1 else -1)
    dy = 0 if y1 == y2 else (1 if y2>y1 else -1)
    return (line(x1,y1,x2,y2,paint,3)
            + line(x2-10*dx-6*dy,y2-10*dy-6*dx,x2,y2,paint,3)
            + line(x2-10*dx+6*dy,y2-10*dy+6*dx,x2,y2,paint,3))


@register('H31', '追踪人工生态园的边界', dial('查看路径', '物质去向', '能量去向'))
def farm(path):
    material = path == '物质去向'
    color = TEAL if material else WARM
    s = rect(142,14,278,212,'#fff','#89a9a1',12)
    s += txt(280,40,'生态园边界',GRAY)
    s += txt(72,89,'物质输入' if material else '太阳辐射',color)
    s += txt(487,89,'产品带出' if material else '产品化学能',color)
    s += rect(207,59,146,46,PALE) + txt(280,88,'作物',color,18)
    s += _arrow(116,82,202,82,color) + _arrow(357,82,435,82,color)
    if material:
        s += _arrow(331,109,331,154,color)
        s += rect(184,160,191,46,PALE) + txt(279,188,'秸秆还田 · 物质归土',color,14)
        s += _arrow(225,155,225,109,color)
        observation = '部分物质在生态园内再次利用，另有部分随产品输出。'
    else:
        s += _arrow(280,109,280,146,color)
        s += txt(280,172,'生物活动',color,16)
        s += _arrow(328,167,440,167,color) + txt(482,173,'热散失',color)
        observation = '能量从园外输入，部分能量随产品输出，部分以热散失。'
    return Frame(observation, '同一园区可以有物质的重复利用和持续的能量输入。箭头只表示方向，长度不能充当流量，也不代表完整收支。',svg(s))
