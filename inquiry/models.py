"""Small deterministic teaching models, independent of Streamlit. No real observations."""
from dataclasses import dataclass
from collections import Counter
from functools import lru_cache
from html import escape
import random
from statistics import mean
from hps_models import simulate_cross, MEIOSIS_STAGES, expected_phenotypes

@dataclass(frozen=True)
class Dial:
    label:str
    options:tuple
    default:object

def dial(name,*options):
    return Dial(name,options,options[0])

def scale(name,start,end,step,default):
    return Dial(name,tuple(range(start,end+1,step)),default)

@dataclass(frozen=True)
class Frame:
    observation:str
    principle:str
    diagram:str=''
    metrics:tuple=()

SPECS={}
def register(ids,title,*controls):
    def save(func):
        for code in ids.split():
            if code in SPECS: raise ValueError('重复实验 '+code)
            SPECS[code]=(title,controls,func)
        return func
    return save

def compute(key,values):
    if not isinstance(key, str) or key not in SPECS or not isinstance(values, (tuple, list)):
        raise ValueError('请选择已登记的模型和可用的变量。')
    title,dials,run=SPECS[key]
    if len(dials)!=len(values) or any(x not in d.options or type(x)!=type(d.default) for x,d in zip(values,dials)):
        raise ValueError('请检查模型范围。')
    frame=run(*values)
    params='，'.join(d.label+' '+str(v) for d,v in zip(dials,values))
    return frame,f'模拟 · {title} ｜ {params} → {frame.observation}'

def svg(body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 245" width="100%" '
            'style="display:block;max-height:275px;background:#f0f7f6;border-radius:16px">'
            +body+'</svg>')

def txt(x,y,s,color='#245352',size=15):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" text-anchor="middle" '
            f'font-family="Microsoft YaHei,sans-serif">{escape(str(s))}</text>')

def rect(x,y,w,h,fill,edge='none',r=6):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{edge}" stroke-width="2"/>'

def circle(x,y,r,fill,stroke='none'):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'

def line(x1,y1,x2,y2,color='#476c73',width=2):
    return f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>'

@register('J01 J03 J06 H04', '显微视野', dial('目镜倍数', 10, 15), dial('物镜倍数', 10, 4, 40),
          dial('示意标本', '表皮细胞', '上皮细胞', '番茄果肉细胞'), scale('焦面偏移', -3, 3, 1, 0))
def scope(eye, obj, spec, focus):
    # Use a fixed field number; a repeated vector tile keeps the DOM small even at 4×.
    diameter = 18 / obj
    mag = eye * obj
    pitch_um = {'表皮细胞': 90, '上皮细胞': 60, '番茄果肉细胞': 170}[spec]
    gap = 204 * pitch_um / (1000 * diameter)
    repeat = f'ix{pitch_um}o{obj}f{focus + 3}'
    radius = max(.55, .105*gap)
    border = min(1.4, .085*gap)
    pattern = ''
    for i in range(2):
        for j in range(2+i):
            x, y = gap*(j+.5-i*.5), gap*(i+.5)
            if spec == '表皮细胞':
                pattern += rect(x-gap*.49, y-gap*.49, gap*.98, gap*.98, '#d5ebbc', '#75a48a', gap*.1)
            elif spec == '上皮细胞':
                pattern += circle(x, y, gap*.46, '#dfebf2', '#8bafc9')
            else:
                pattern += circle(x, y, gap*.48, '#ffe1c1', '#d39b63')
                for dx,dy in ((-.25,.2), (.26,.19), (0,-.3)):
                    pattern += circle(x+dx*gap, y+dy*gap, .055*gap, '#c85e36')
            pattern += circle(x-gap*.15, y+gap*.1, radius, '#56538c')
    pattern = pattern.replace('stroke-width="2"', f'stroke-width="{border:.2f}"')
    tile = f'<pattern id="{repeat}" patternUnits="userSpaceOnUse" width="{gap*2}" height="{gap*2}">{pattern}</pattern>'
    blur = abs(focus)*1.25
    shape = (f'<defs>{tile}<filter id="{repeat}blur"><feGaussianBlur stdDeviation="{blur}"/></filter></defs>'
             + circle(159,121,108,'#174c52') + circle(159,121,102,'#f9faf6')
             + f'<circle cx="159" cy="121" r="102" fill="url(#{repeat})" filter="url(#{repeat}blur)"/>')
    shape += txt(407,61, f'{mag} ×','#087d76',32) + txt(407,89,'总放大倍数')
    shape += txt(407,127,f'视野直径约 {diameter:g} mm') + txt(407,153,'视场数设为 18 mm')
    bar_mm = 1 if obj == 4 else .5 if obj == 10 else .1
    half = 102 * bar_mm / diameter
    shape += line(407-half,183,407+half,183,'#166a67',4) + txt(407,207,f'{bar_mm:g} mm')
    return Frame(f'{spec}模型放大 {mag} 倍，估计视野直径 {diameter:g} mm，焦面偏移 {focus} 格。',
                 '总放大倍数等于目镜与物镜倍数的乘积。固定视场数时，视野直径约为视场数除以物镜倍数。请比较同一种标本，图中规则排列为示意。', svg(shape))


@register('H05', '真核细胞模型切面', scale('切面距核中心（模型格）', -6, 6, 1, 0))
def section(offset):
    # Concentric spheres in model coordinates. The right view is the selected section.
    from math import pi, sqrt
    outer = sqrt(7**2-offset**2)
    nucleus = sqrt(max(0, 3**2-offset**2))
    area = pi*nucleus**2
    scene = txt(141, 23, '球形细胞与切面位置') + txt(417, 23, '该位置的截面')
    for center, cell_r, nucleus_r in ((141, 7, 3), (417, outer, nucleus)):
        scene += circle(center, 119, cell_r*12, '#d5eddf', '#528276')
        if nucleus_r:
            scene += circle(center, 119, nucleus_r*12, '#a693bd', '#6c508b')
    x = 141 + 12*offset
    scene += line(x, 31, x, 207, '#bb562c', 3)
    scene += txt(141, 228, '紫色区域为细胞核') + txt(417, 228, f'核截面积约 {area:.1f} 平方格')
    return Frame(f'偏移 {offset} 格，细胞核的截面积约为 {area:.1f} 平方格。'
                 + ('切面穿过了细胞核。' if nucleus else '该切面未显示有面积的核截面。'),
                 '球形细胞和球形核在这里同心，半径分别为 7 和 3 格。切面离核中心越远，核截面越小。'
                 '切面没有穿过核的内部时，截面上就没有可见的核区域。', svg(scene))


@register('J04','细胞结构对照',dial('细胞示例','成熟叶肉细胞','动物上皮细胞','成熟根毛细胞'),dial('显示','整体','突出细胞核','突出液泡','突出叶绿体'))
def cell(spec,layer):
    plant='动物' not in spec
    green=spec=='成熟叶肉细胞'
    s=(rect(50,20,278,203,'#ebedcb','#47826b',18)+rect(55,25,268,193,'#d9f0c8','#75ae89',16)
       if plant else '<ellipse cx="188" cy="120" rx="135" ry="96" fill="#dae5f3" stroke="#8e9bba" stroke-width="3"/>')
    if plant:
        s+=rect(109,57,174,130,'#75d1e6' if layer=='突出液泡' else '#c5e9ed','#89babf',27)
    if green:
        for x in range(78,318,43):
            for y in (41,202):
                s+=circle(x,y,9,'#168040' if layer=='突出叶绿体' else '#82ba54')
    s+=circle(84 if plant else 189,120,20 if plant else 31,'#573887' if layer=='突出细胞核' else '#9e8cca')
    labels=['细胞壁','细胞膜','细胞核','中央大液泡','叶绿体']
    show=[plant,True,True,plant,green]
    target={'整体':None, '突出细胞核':2, '突出液泡':3, '突出叶绿体':4}[layer]
    if target is not None:
        s+=rect(349,30+target*35,170,31,'#d7eee6' if show[target] else '#f9e2cd')
    s+=''.join(txt(434,52+i*35,v+'  '+('有' if show[i] else '未画出'), '#18625c' if show[i] else '#536a71') for i,v in enumerate(labels))
    message = '' if target is None else labels[target]+('已突出。' if show[target] else '在本模型中未画出。')
    return Frame(spec+'示例可标出'+'、'.join(t for t,v in zip(labels,show) if v)+'。'+message,'图中省略了多种结构，二维示意不代表显微镜下所有部件都能分辨。',svg(s))

@register('J05 H12 H40','视野计数',scale('随机视野数',1,20,1,4),scale('视野编号',1,100,1,12))
def cycle(n,seed):
    rng=random.Random(seed)
    counts=Counter(rng.choices(range(5),weights=[88,5,3,2,2],k=100*n))
    prop=100-counts[0]/n
    return Frame(f'{100*n} 个示意细胞中，分裂期 {100*n-counts[0]} 个，占 {prop:.1f}%。',
                 '按固定分布抽取示意细胞。只有在细胞群体异步、增殖稳定等条件下，时期比例才可用于粗略推断时长。',
                 metrics=tuple((label,counts[i]) for i,label in enumerate(('间期','前期','中期','后期','末期'))))

@register('J34','一轮呼吸中的气流',scale('时间刻度（0 为呼气末）',-6,6,1,0))
def lungs(t):
    from math import cos, pi

    # One schematic cycle from end-inspiration to the next end-inspiration.
    # Airflow follows the slope of V(t), never the diaphragm's absolute height.
    def volume(time):
        return 12 - 2*cos(pi*time/6)

    v = volume(t)
    moving = 0 < abs(t) < 6
    out, inward, still = '#98522a', '#0a7168', '#365675'
    if not moving:
        stage = '吸气末' if t else '呼气末'
        color, flow, motion = still, '气流为零', '膈暂时静止'
        change = '肺内气压与外界相等'
    elif t > 0:
        stage, color, flow, motion = '吸气中', inward, '空气进入', '膈下降'
        change = '胸腔和肺容积增大，肺内气压低于外界'
    else:
        stage, color, flow, motion = '呼气中', out, '空气排出', '膈上升'
        change = '胸腔和肺容积减小，肺内气压高于外界'

    dome = round(138+11*(v-10), 1)
    body = rect(9,42,210,165,'#ffffff','#bfdbd9',41)
    body += line(114,13,114,76,'#bddcdf',17) + txt(52,27,flow,color,16)
    if moving:
        tail, tip, base = (14,60,50) if t>0 else (60,14,24)
        body += line(114,tail,114,tip,color,4)
        body += line(106,base,114,tip,color,4) + line(122,base,114,tip,color,4)
    else:
        body += line(107,30,121,30,color,4)
    for side in (-1,1):
        # Both halves have the same geometry when the volume matches.
        body += (f'<g transform="translate(114 0) scale({side} 1)">'
                 f'<path d="M15 61 C23 35 78 66 87 118 Q98 186 81 {dome-3+(194-dome)*.65:.1f} '
                 f'Q48 {dome-10:.1f} 19 {dome-11:.1f} Q4 {dome-13:.1f} 15 61Z" '
                 'fill="#facfbe" stroke="#b47260" stroke-width="2"/>'
                 + line(0,76,38,99,'#7eafb5',10) + line(38,99,61,94,'#7eafb5',5)
                 + line(38,99,49,118,'#7eafb5',5) + '</g>')
    body += (f'<path d="M20 194 Q114 {2*dome-194:.1f} 208 194" stroke="#347a68" '
             'stroke-width="7" fill="none" stroke-linecap="round"/>')
    body += txt(114,232,stage+' · '+motion,color,16)

    # Use the same V(t) for the curve, the current marker and the paired marker.
    def point(time):
        return 401+21*time, round(166-24*(volume(time)-10),2)

    body += txt(350,27,'肺容积（相对值）',size=17) + txt(503,29,f'{v:.2f}',color,21)
    for level in (10,12,14):
        y = 166-24*(level-10)
        body += txt(251,y+5,level,size=14) + line(275,y,527,y,'#c9dcda',1)
    for start,ink,label in ((-6,out,'呼气'),(0,inward,'吸气')):
        points = ' '.join(f'{x:g},{y:g}' for x,y in (point(start+i/4) for i in range(25)))
        body += f'<polyline points="{points}" fill="none" stroke="{ink}" stroke-width="4"/>'
        body += txt(point(start+3)[0],58,label,ink,15)
    for mark in (-6,-3,0,3,6):
        body += txt(point(mark)[0],194,mark,size=15)
    x,y = point(t)
    if moving:
        opposite = point(-t)[0]
        body += f'<path d="M{x} {y} H{opposite}" stroke="#668988" stroke-dasharray="4 4" fill="none"/>'
        body += circle(opposite,y,6,'white',out if t>0 else inward)
    body += line(x,y,x,178,color,2) + circle(x,y,7,color,'white')
    body += txt(401,229,'空心点与当前肺容积相同' if moving else '从一次吸气末到下一次吸气末',size=15)
    return Frame(f'{stage}，{motion}，{change}，{flow}。模型肺容积 {v:.2f}（相对值）。',
                 '气道畅通，按时间从左往右看。比较刻度 −3 和 3，再比较 0 和 6。'
                 '肺容积相同时，气流方向一定相同吗？曲线仅示意容积变化，不表示实际呼吸时长。',svg(body))

@register('J44 H16','遗传性状抽样',dial('亲本组合','Aa × aa','Aa × Aa','AA × aa'),dial('后代数',16,64,256,1024),scale('随机编号',1,1000,1,55))
def cross(parents,n,seed):
    a,b=parents.split(' × ')
    d=simulate_cross(a,b,n,seed)
    obs=d['phenotypes']['高茎']
    p=expected_phenotypes(a,b)['高茎']
    s=txt(320,31,'等可能的配子组合',size=17)
    for j,gb in enumerate(b):
        s+=txt(244+148*j,63,gb)
        for i,ga in enumerate(a):
            child=''.join(sorted(ga+gb))
            x=174+148*j;y=74+i*73
            s+=rect(x,y,138,66,'#e8daef' if child=='aa' else '#bce9d0')
            s+=txt(x+69,y+40,child,size=23)
    for i,ga in enumerate(a):s+=txt(127,113+i*73,ga)
    return Frame(f'显性 {obs}、隐性 {n-obs}。显性观察比例 {obs/n:.2%}，理论值 {p:.0%}，相差 {abs(obs/n-p)*100:.2f} 个百分点。',
        '单基因完全显性、配子随机结合。固定编号扩样时复用同一随机序列前段。模拟展示模型推论，不能独立证明模型为真。',svg(s),
        (('显性',obs),('隐性',n-obs)))

@lru_cache(maxsize=1)
def sample_check():
    deviations=[]
    for i in range(1,1001):
        deviations.append([abs(simulate_cross('Aa','aa',n,i)['phenotypes']['高茎']/n-.5) for n in (16,64,256,1024)])
    return [round(mean(v)*100,3) for v in zip(*deviations)],sum(r[1]>r[0] for r in deviations)

@register('J43','简化的性染色体模型',dial('模拟次数',16,64,256,1024),scale('随机编号',1,100,1,15))
def xx_xy(n,seed):
    r=random.Random(seed)
    k=sum(r.choice([0,1]) for i in range(n))
    return Frame(f'XX 组合 {k} 个，XY 组合 {n-k} 个。','只考虑通常的 XX 与 XY 组合，设两类精子等概率。模拟与个体预测或完整的性发育机制无关。',metrics=(('XX',k),('XY',n-k)))

def _chromosome(x, y, color, arm, replicated):
    # One light center per chromosome, including after sister separation.
    if replicated:
        strands = (line(x-6, y-arm, x+6, y+arm, color, 5)
                   + line(x+6, y-arm, x-6, y+arm, color, 5))
    else:
        strands = line(x, y-arm, x, y+arm, color, 5)
    return strands + circle(x, y, 2.6, '#fffcf0', color)


@register('H14 H15', '减数分裂时序', dial('切换阶段', *[s['title'] for s in MEIOSIS_STAGES]))
def meiosis(title):
    stage = next(s for s in MEIOSIS_STAGES if s['title'] == title)
    ident, cells = stage['id'], stage['cells']
    n, d, c = stage['count']
    red, blue = '#b94936', '#375da8'
    # Following the same two homologous pairs. No crossing-over in this example.
    group_a = ((red, 20), (blue, 12))
    group_b = ((blue, 20), (red, 12))
    contents = ''
    if cells == 1:
        contents = rect(24, 52, 316, 131, '#fdfffc', '#69a99b', 57)
        if ident == 'MI':
            # Homologs separate to opposite poles; sisters remain attached.
            xs = (68, 102, 263, 297)
            parts = group_a + group_b
        elif ident == 'PAIR':
            xs = (94, 118, 243, 267)
            parts = (group_a[0], group_b[0], group_b[1], group_a[1])
        else:
            xs = (78, 149, 214, 285)
            parts = (group_a[0], group_b[0], group_b[1], group_a[1])
        for x, (color, arm) in zip(xs, parts):
            contents += _chromosome(x, 118, color, arm, bool(c))
    else:
        for y, pair in ((74, group_a), (165, group_b)):
            if cells == 2:
                contents += rect(24, y-36, 316, 72, '#fdfffc', '#69a99b', 35)
                centers = (182,) if ident == 'END1' else (83, 281)
            else:
                centers = (99, 265)
                for x in centers:
                    contents += rect(x-70, y-36, 140, 72, '#fdfffc', '#69a99b', 34)
            for center in centers:
                for delta, (color, arm) in zip((-18, 18), pair):
                    contents += _chromosome(center+delta, y, color, arm, bool(c))
    s = txt(182, 24, '颜色区分亲本来源，长短区分组别', size=14)
    s += contents + txt(182, 228, '一个浅色中心对应一条染色体', size=14)
    s += txt(447, 52, f'图中共 {cells} 个细胞', size=16)
    s += txt(447, 91, '每个细胞', '#14786a', 18)
    for j, (unit, amount) in enumerate((('染色体', n), ('核 DNA', d), ('染色单体', c))):
        s += txt(447, 125+j*31, f'{unit}  {amount}')
    return Frame(f'{title}，图中共 {cells} 个细胞。单个细胞染色体 {n} 条、核 DNA {d} 个、染色单体 {c} 条。',
                 stage['explain'].replace('；', '。') + '图为计数模型，未画交换。染色单体按相连的姐妹计数。',
                 svg(s), (('染色体',n), ('核 DNA',d), ('染色单体',c)))


@register('H07', '细胞失水与复原', Dial('外液相对浓度', ('与细胞液相当', '较高', '较低', '先高后低'), '先高后低'),
          Dial('观察时刻', ('开始', '随后', '稍后'), '随后'))
def osmotic(out, t):
    step = ['开始', '随后', '稍后'].index(t)
    # Fixed wall. When turgid the membrane stays against the wall; volume is bounded.
    gap = {'与细胞液相当': (0,0,0), '较高': (0,22,40),
           '较低': (0,0,0), '先高后低': (0,22,0)}[out][step]
    water_gain = out == '较低' and step > 0
    pad = 4 + gap
    vac = pad + (16 - 3*step if water_gain else 16)
    s = rect(50, 32, 312, 181, '#fbfaf2', '#447b58', 11)
    s += rect(50+pad, 32+pad, 312-2*pad, 181-2*pad, '#bde3dd', '#108175', 17)
    s += rect(50+vac, 32+vac, 312-2*vac, 181-2*vac, '#b8daed', '#769ec2', 15)
    status = '质壁分离' if gap else '质壁分离复原' if out == '先高后低' and step == 2 else (
             '液泡扩大' if water_gain else '原生质层贴壁')
    s += txt(464, 70, status, '#106c61', 18)
    s += txt(464, 109, '外框为细胞壁') + txt(464, 140, '绿色为原生质层') + txt(464, 171, '蓝色为液泡')
    return Frame(f'细胞壁轮廓不变，{status}。示意间隙宽度为 {gap} 格。',
                 '假定活细胞起始贴壁，外界溶质不能自由通过膜。比较“先高后低”的三个时刻，注意液泡和间隙。'
                 '水势还受压力等因素影响，图中间隙与时刻均为示意。', svg(s))


@register('J21','萌发条件',dial('水分','适量','干燥','完全浸没'),dial('氧气','充足','不足'),scale('温度（℃）',5,45,5,25))
def sprout(w,o,t):
    from virtual_lab import visual_indicator
    v=visual_indicator('种子萌发',dict(moisture=w,oxygen=o,temperature=t))
    return Frame(f'萌发表现指数 {v}。该值不是发芽率。','控制两个条件，仅改变另一个。浸没还会影响供氧，不能据此单独归因水分。',
                 metrics=(('相对表现',v),('标尺上限',100)))

@register('J24 H10','光合作用的限制因素',scale('相对光强',0,100,5,40),dial('二氧化碳','充足','适中','不足'),scale('温度（℃）',5,45,5,25))
def photo(light,co2,t):
    from virtual_lab import visual_indicator
    v=visual_indicator('光合作用',dict(light=light,co2=co2,water='充足',temperature=t))
    return Frame(f'光合表现指数 {v}，水分充足。','分档教学模型，只比较定性趋势，不是净光合速率。若同时改变两个条件，不能分离各自贡献。',
                 metrics=(('相对表现',v),('标尺上限',100)))

@register('H24','样方法抽样',scale('抽取样方数',1,25,1,5),scale('抽样编号',1,99,1,8),dial('选择方式','随机不重复','只看最密集区'))
def quadrat(n,seed,method):
    counts=[3,2,0,2,1,3,4,1,2,0,9,8,4,1,2,8,7,6,3,1,7,5,3,4,1]
    # Increasing n at a fixed seed extends the same sample instead of changing its earlier cells.
    order=random.Random(seed).sample(range(25),25) if method.startswith('随机') else sorted(range(25),key=lambda i:-counts[i])
    selected=order[:n]
    estimate=mean(counts[i] for i in selected)
    s=''
    for i,k in enumerate(counts):
        x=32+i%5*44;y=14+i//5*44
        s+=rect(x,y,40,40,'#9edccc' if i in selected else '#e0e8e8')+txt(x+20,y+25,k)
    s+=txt(390,72,'每格面积 1 ㎡')+txt(390,117,f'{estimate:.2f} 株/㎡',size=24)+txt(390,162,'绿色为所选样方')
    return Frame(f'估计 {estimate:.2f} 株/㎡，整块教学样地 {mean(counts):.2f} 株/㎡。','固定编号增加随机样方会保留先前样方。只看密集区与抽样编号无关。真实调查通常不知道总体均值。',svg(s))

@register('H42','重见标记比例',scale('初标数',20,80,5,40),scale('再观察数',20,80,5,50),scale('标记重见数',0,20,1,10))
def mark(m,c,r):
    return Frame('无重见个体，当前公式不能估计。' if not r else f'估计约 {m*c/r:.1f} 个个体。',
                 '总体近似封闭、标记保留、观察机会相当时，用初标数乘再观察数再除以重见数。重见数极少时估计不稳定。')

@register('H39','相对表面积',scale('立方体边长',1,10,1,2))
def cube(n):
    t=n*14
    x=144-t/2;y=139-t/2
    s=rect(x,y,t,t,'#b1e7d3','#196453',0)
    s+=f'<path d="M{x} {y} l{t*.3} {-t*.3} h{t} l{-t*.3} {t*.3}Z" fill="#d0edc6" stroke="#196453"/>'
    s+=f'<path d="M{x+t} {y} l{t*.3} {-t*.3} v{t} l{-t*.3} {t*.3}Z" fill="#6fbbb0" stroke="#196453"/>'
    s+=txt(400,93,f'表面积  {6*n*n}')+txt(400,128,f'体积  {n**3}')+txt(400,171,f'比值  {6/n:.2f}',size=22)
    return Frame(f'表面积 {6*n*n}，体积 {n**3}，相对表面积 {6/n:.3f}。','立方体模型中表面积与体积的比值为 6 除以边长，不能单独预测交换速率。',svg(s))

@register('J46 H18','自然选择与频率',scale('初始类型甲占比（%）',5,95,5,50),scale('甲相对繁殖贡献（%）',50,150,10,80),scale('代数',1,12,1,5))
def selection(f,w,g):
    p=f/100
    series=[('亲代',f)]
    for i in range(g):
        p=p*w/(p*w+(1-p)*100)
        series.append((str(i+1)+' 代',round(p*100,2)))
    return Frame(f'第 {g} 代类型甲的理论频率为 {p:.2%}。',
                 '只考虑两个稳定遗传的类型，乙的相对贡献为 100。保护色模型中可把甲乙视为两种体色。频率按贡献加权后归一化，未考虑漂变。',metrics=tuple(series))

@register('H44','按拷贝计数',scale('AA 个体数',0,100,1,36),scale('Aa 个体数',0,100,1,48),scale('aa 个体数',0,100,1,16))
def allele(aa,het,rr):
    count=aa+het+rr
    return Frame(f'A 频率 {(2*aa+het)/(2*count):.2%}，AA 比例 {aa/count:.2%}。' if count else '没有个体，不能计算频率。',
                 '常染色体二倍体简化模型，每个 AA 提供两个 A，Aa 提供一个。',metrics=(('A 拷贝',2*aa+het),('a 拷贝',2*rr+het)))

@register('H41','独立事件的乘法',dial('第一个性状','隐性','显性'),dial('第二个性状','隐性','显性'),dial('抽样总数',16,64,256,1024),scale('编号',1,100,1,5))
def two_genes(a,b,n,seed):
    r=random.Random(seed)
    p,q=(.25 if x=='隐性' else .75 for x in (a,b))
    k=sum(r.random()<p*q for _ in range(n))
    return Frame(f'理论比例 {p*q:.2%}，模拟观察 {k}/{n}，占 {k/n:.2%}。','完全显性，两个位点独立分配，双杂合子自交。若位点连锁则不能直接沿用模型。',metrics=(('目标类',k),('其余类',n-k)))

@register('H45 H26','物种数与相对多度',scale('类群 A',0,40,1,10),scale('类群 B',0,40,1,10),scale('类群 C',0,40,1,10))
def diversity(a,b,c):
    total=a+b+c
    return Frame(f'观察到 {sum(x>0 for x in (a,b,c))} 个类群，其中数量最多的一类占 {max(a,b,c)/total:.1%}。' if total else '本次样本未观察到任何类群。','总个体数和丰富度是不同指标。相同的丰富度仍可能有不同的均匀程度。',metrics=(('A',a),('B',b),('C',c)))

@register('H27','营养级能量收支',scale('生产者同化量',100,10000,100,10000),scale('第一段传递比例（%）',5,30,1,15),scale('第二段传递比例（%）',5,30,1,12))
def energy(e,r,s):
    a=e*r/100;b=a*s/100
    return Frame(f'三个营养级同化量依次为 {e}、{a:g}、{b:g} 个相对单位。','只模拟一条食物链，数值按给定比例计算。未传入下一级的能量还可流向分解者或以其他形式存在。',metrics=(('生产者',e),('初级消费者',a),('次级消费者',b)))

@register('H46','净碳交换',scale('总固定量',0,12,1,5),scale('呼吸释放量',0,12,1,2))
def net(a,b):
    return Frame(f'净固定量为 {a-b} 个相对单位。'+('外界净交换为零。' if a==b else '负号代表净释放。' if b>a else '表现为净吸收。'),
                 '同一时间、同一单位下，用总固定量减去呼吸释放量。用两组不同输入寻找相同净值。',metrics=(('固定',a),('释放',b)))
