"""Human biology and development. Icons and quantities refer only to teaching cases."""
from math import cos, sin, radians
from statistics import mean

from .models import register, dial, scale, Frame, svg, txt, circle, rect, line


INK = '#204c54'
TEAL = '#087c70'
RUST = '#a84c28'
BLUE = '#365b98'
GOLD = '#f6bd55'
SOFT = '#c6ddd9'


def _path(d, fill, edge='none', width=2):
    return f'<path d="{d}" fill="{fill}" stroke="{edge}" stroke-width="{width}" stroke-linejoin="round"/>'


def _oval(x, y, rx, ry, fill, stroke='none', width=2):
    return (f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}"/>')


def _bullet(x, y, label, color=TEAL):
    return circle(x, y, 5, color) + txt(x+60, y+5, label, INK, 14)


_STARCH = ('完整食物模型', '仅破碎模型', '有酶作用的模型')


@register('J26', '食物颗粒与分子', dial('资料组', *_STARCH),
          dial('比较尺度', '颗粒外形', '分子示意'))
def starch(group, layer):
    i = _STARCH.index(group)
    remaining = (100, 99, 36)[i]
    body = txt(159, 34, layer+' · 非等比例', INK, 16)
    if layer == '颗粒外形':
        if i == 0:
            body += rect(51, 58, 216, 139, '#f2cf88', '#b17a37', 26)
        else:
            for k in range(12):
                body += rect(38+63*(k%4), 55+54*(k//4), 53, 46, '#f2cf88', '#b17a37', 10)
        caption = '一个较大颗粒' if i == 0 else '多个小颗粒'
        fact = '仅凭外形不能判断淀粉分子有无变化。'
    else:
        split = i == 2
        for j in range(4):
            y = 65+j*39
            short = split and j != 0
            for k in range(10):
                x = 43+k*26 + (7 if short and k%2 == 0 else 0)
                color = RUST if short else TEAL
                if k < 9 and (not short or k%2 == 0):
                    body += line(x,y,x+(19 if short else 26),y,color,3)
                body += circle(x, y, 7, GOLD if short else '#99d8bf', color)
        caption = '有较小糖类分子出现' if split else '仍以长链示意淀粉'
        fact = '图中链长只用于区分分子尺度和颗粒尺度。'
    body += txt(159, 231, caption)+line(308,32,308,219,SOFT)
    body += txt(431,54,'剩余淀粉 · 相对值')
    for j,(label,value) in enumerate((('初始',100),('末次',remaining))):
        y=95+j*60
        body += txt(350,y,label,INK,15)+txt(506,y,str(value),TEAL if j else BLUE,20)
        body += rect(334,y+11,190,11,'#dce8e8')+rect(334,y+11,1.9*value,11,TEAL if j else BLUE)
    body += txt(431,211,'初始读数均为 100',INK,14)
    return Frame(f'{caption}。淀粉读数由 100 到 {remaining}，'+
                 ('下降明显。' if i == 2 else '几乎不变。'),
                 fact+'比较颗粒大小类似的两组。淀粉的减少量不能直接当作葡萄糖生成量。', svg(body))


_LABELS = (('花生', 20, 480), ('薯条', 50, 650), ('苹果', 200, 440))


@register('J27', '食物能量换算', dial('比较口径','各自一份','同为 50 克','同为 100 克'),
          dial('换算示例','花生','薯条','苹果'))
def label_energy(basis, example):
    mass = {'各自一份':None,'同为 50 克':50,'同为 100 克':100}[basis]
    data = [(name, mass or g, kj*(mass or g)/g) for name,g,kj in _LABELS]
    maximum = max(v for _,_,v in data)
    body = txt(280,29,basis+' · 能量（千焦）',INK,17)
    for i,(name,g,v) in enumerate(data):
        y=62+i*45
        color=TEAL if example==name else BLUE
        body += txt(77,y+5,f'{name}  {g} 克',color)
        body += rect(155,y-10,304,20,'#e0e9e9')+rect(155,y-10,304*v/maximum,20,color)
        body += txt(502,y+5,f'{v:g}',color,17)
    name,g,kj=next(row for row in _LABELS if row[0]==example)
    target=mass or g
    formula=f'{name}　{kj} ÷ {g} × {target} = {kj*target/g:g} 千焦'
    body += rect(37,189,486,42,'#d9eee8')+txt(280,216,formula,TEAL,17)
    return Frame('、'.join(f'{t} {v:g}' for t,_,v in data)+' 千焦。'+formula+'。',
                 '以示例标签的每份千焦数除以该份克数，再乘比较用的克数。换算基准会影响排序。'
                 '不同图的条长按本图最大值缩放，跨图请比较数字。',svg(body))


_MENUS = {
    '套餐甲': (('白米饭','谷类'),('馒头','谷类'),('面条','谷类')),
    '套餐乙': (('米饭','谷类'),('豆腐','豆类'),('蔬菜','蔬菜类'),('鱼','水产类')),
}


@register('J28', '菜单归类', dial('午餐','套餐甲','套餐乙'),
          dial('其他餐的示例记录','未知','面包、面条','牛奶、苹果'))
def menu(lunch, extra):
    extras = {'未知':(), '面包、面条':(('面包','谷类'),('面条','谷类')),
              '牛奶、苹果':(('牛奶','奶类'),('苹果','水果类'))}
    records = _MENUS[lunch]+extras[extra]
    groups = list(dict.fromkeys(k for _,k in records))
    names = list(dict.fromkeys(k for k,_ in records))
    body = txt(94,24,'出现的食物',INK)+txt(372,24,'本图采用的类别',INK)
    for i,(item,group) in enumerate(records):
        j = groups.index(group)
        y = 47+i*28
        body += line(160,y,310,47+j*28,'#7da9b2')
        body += rect(33,y-11,127,22,'#d7ebe4' if i<len(_MENUS[lunch]) else '#dde6fa')
        body += txt(96,y+5,item,INK,14)
    for j,group in enumerate(groups):
        y = 47+j*28
        body += rect(310,y-11,124,22,TEAL)+txt(372,y+5,group,'#ffffff',14)
    body += txt(495,85,len(names),BLUE,22)+txt(495,105,'种食物',size=13)
    body += txt(495,141,len(groups),TEAL,22)+txt(495,161,'个类别',size=13)
    body += txt(280,231,'浅绿为午餐，浅蓝为其他餐记录。重复食物只计一次。',size=14)
    return Frame(f'已展示 {len(names)} 种食物，按本图分为 {len(groups)} 类。'+
                 ('其他餐资料缺失。' if not extras[extra] else '其他餐资料为额外示例。'),
                 '食物名称、类别和份量是不同信息。这里只比较模拟菜单的分类，不能判断某个人的营养需要是否满足。',svg(body))


_HEART = ('右心房壁','右心室壁','左心室壁')


@register('J31', '心壁剖面对比', dial('标记位置', *_HEART),
          dial('图层','同一标尺','叠加来去方向'))
def heart(target, layer):
    focus=_HEART.index(target)
    body=txt(280,26,'仅提取三段心壁，用相同标尺作对比',INK,16)
    for i,(part,thick,link) in enumerate(zip(_HEART,(1,3,8),('体静脉 → 右心房','右心室 → 肺动脉','左心室 → 主动脉'))):
        x=99+181*i
        selected=i==focus
        color=RUST if selected else '#c38576'
        body+=rect(x-83,40,166,185,'#ffffff',color if selected else SOFT,13)
        body+=txt(x,66,part,INK,16)
        body+=rect(x-61,78,122,71,'#d7e6f2',r=1)
        body+=rect(x-61,149-7*thick,122,7*thick,color,r=1)
        body+=txt(x,175,f'相对厚度 {thick}',color if selected else INK,16)
        body+=txt(x,205,link if layer=='叠加来去方向' else '暖色为心壁',INK,14)
    notes = ('承接体静脉回流。','向肺动脉输出血液。','向主动脉输出血液。')
    return Frame(f'{target}相对厚度为 {(1,3,8)[focus]}。'+notes[focus],
                 '图中只比较壁厚，不画真实腔室容积。左心室通常需要产生较高压力，壁厚不能直接换算成每次泵出的血量。',svg(body))


@register('J33', '气体比例与总量', dial('资料来源','室外空气','室内空气','混合呼出气体'),
          scale('样本体积（相对份数）',100,500,100,100))
def gas(source, volume):
    fraction={'室外空气':.04,'室内空气':.08,'混合呼出气体':4}[source]
    total=volume*fraction/100
    body=txt(280,31,'每格表示 100 份同一来源的气体',INK,17)
    for j in range(volume//100):
        x=32+101*j
        body+=rect(x,58,92,63,'#d7eeea',TEAL,9)
        body+=txt(x+46,84,f'{fraction:g}',TEAL,20)+txt(x+46,108,'份 CO₂',INK,14)
    body+=txt(282,149,'格内数字为二氧化碳体积，颜色不代表比例。',INK,14)
    body+=rect(34,167,492,54,'#ffffff')+txt(280,201,f'{volume} × {fraction:g}% = {total:g} 份 CO₂',TEAL,21)
    return Frame(f'体积分数 {fraction:g}%，{volume} 份气体中二氧化碳为 {total:g} 份。',
                 '同一来源的示例数值固定。仅改变样本体积不会改变体积分数，却会改变总量。课堂数据不用于医学判断。',svg(body))


_KIDNEY = ('外层皮质','内层髓质','中央肾盂')


@register('J35', '肾脏剖面定位', dial('追踪区域', *_KIDNEY))
def kidney(region):
    focus=_KIDNEY.index(region)
    cortex='#e6977a' if focus==0 else '#f1d0bd'
    medulla='#b75d49' if focus==1 else '#df9f87'
    pelvis='#edb337' if focus==2 else '#fff1c4'
    body=_path('M219 27 C109 -7 24 50 42 142 C54 214 146 255 214 210 '
               'Q248 186 216 153 Q190 120 225 91 Q262 59 219 27 Z',cortex,'#aa634e',3)
    for path in ('M114 52 Q160 26 206 58 L175 106 Z',
                 'M70 121 Q62 96 87 68 L150 111 Z',
                 'M73 143 Q81 175 111 189 L151 137 Z',
                 'M137 198 Q182 214 203 183 L176 142 Z'):
        body+=_path(path,medulla,'#b76b52',1)
    body+=_path('M155 110 L178 90 Q176 117 205 113 Q259 109 265 167 L265 222 '
                'L251 222 L251 170 Q248 132 202 133 Q172 132 172 156 L151 132 Q167 123 155 110 Z',
                pelvis,'#ad782e')
    for x,y in ((105,44),(58,98),(67,153),(181,40),(146,214),(117,201)):
        body+=circle(x,y,4.4,'#b95943' if focus==0 else '#e5b5a3')
    x,y=((103,44),(106,95),(195,123))[focus]
    body+=circle(x,y,6,'#ffffff',TEAL)+line(x+6,y,301,78,TEAL)
    body+=txt(421,51,region,TEAL,21)
    body+=txt(421,88,('含有许多肾小体','可见管道走向','接续输尿管')[focus],INK,17)
    body+=line(327,114,516,114,SOFT)
    body+=txt(421,147,('观察微小结构需放大','示意图突出锥体分布','汇集和输送尿液')[focus],INK,15)
    body+=txt(421,207,'区域示意 · 非等比例',size=14)
    return Frame(region+' · '+('肾小体位于皮质，参与最初的过滤。','管道穿行，部分结构通向尿液汇集区域。','肾盂汇集尿液并和输尿管相连。')[focus],
                 '剖面图能帮助定位区域。要解释过滤过程，还需要肾小体的微观结构及功能证据。',svg(body))


_FIELDS=('皮质视野甲','皮质视野乙','髓质视野')


@register('J36', '肾组织切面辨认', dial('示意视野', *_FIELDS),
          dial('观察层次','仅看轮廓','显示内部','标注肾小体'))
def renal_field(field, layer):
    count=(6,4,0)[_FIELDS.index(field)]
    visible=layer!='仅看轮廓'
    marked=layer=='标注肾小体'
    body=rect(24,18,269,209,'#fff8f2','#eccfbf',15)
    targets=(1,7,8,5,3,10)[:count]
    for k in range(12):
        x=58+(k%4)*67
        y=54+(k//4)*68
        glom=k in targets
        body+=circle(x,y,24,'#f7e7dd',TEAL if marked and glom else '#c48876')
        if not visible:
            continue
        if glom:
            for a,b in ((-8,-7),(6,-8),(9,3),(0,9),(-8,6),(-2,0)):
                body+=circle(x+a,y+b,7,'#dfa69e','#b2585c')
        else:
            body+=circle(x,y,11,'#ffffff','#ca8d76')
            for a in range(0,360,45):
                body+=circle(x+17*cos(radians(a)),y+17*sin(radians(a)),2.5,'#916580')
    body+=txt(422,50,field,INK,18)
    if marked:
        body+=txt(422,108,str(count),TEAL,38)+txt(422,137,'可辨认的肾小体（个）')
        body+=txt(422,180,'青色边框为囊状轮廓' if count else '本视野未见典型血管团')
        result=f'按内外特征可辨认 {count} 个肾小体。'
    elif visible:
        body+=txt(422,95,'比较内部和周边特征',TEAL,17)
        body+=txt(422,136,'血管团与外囊是否同时出现？')
        body+=txt(422,176,'中央管腔能否与之区分？')
        result='本图有管腔，'+('也有血管团及囊状边界。' if count else '未见典型血管团。')
    else:
        body+=txt(422,108,'12 个近圆形轮廓',TEAL,20)
        body+=txt(422,154,'只凭形状能辨认几种结构？')
        result='可见 12 个近圆形轮廓，内部结构被遮盖。'
    return Frame(result,'肾小管的横切面也可能近圆。图中统一外圈大小，强调形状不足以判断结构身份，并不代表真实切片中的相对大小。',svg(body))


_BLINKS=('突发刺激片段','按指令表演','日常交流')


@register('J37', '眨眼前后线索', dial('资料片段', *_BLINKS),
          dial('画面范围','只看眨眼','查看前文'))
def blink(clip, layer):
    i=_BLINKS.index(clip)
    hidden=layer=='只看眨眼'
    cue='背景未显示' if hidden else ('意外刺激出现','事先约定节拍','谈话中，诱因不明')[i]
    body=txt(280,30,'同一可见动作，追溯之前的线索',INK,17)
    body+=rect(20,62,162,105,'#ffffff',SOFT,12)+txt(101,122,cue,INK,15)
    for x in (260,485):
        body+=_oval(x,114,47,22,'#ffffff',INK)+circle(x,114,17,'#77bdac')+circle(x,114,9,INK)
    body+=_path('M326 110 Q373 143 420 110','none',INK,4)
    for x1,x2 in ((186,207),(311,322),(425,433)):
        body+=line(x1,115,x2,115,TEAL)+line(x2-4,111,x2,115,TEAL)+line(x2-4,119,x2,115,TEAL)
    for x,label in ((101,'前文'),(260,'睁眼'),(373,'闭眼'),(485,'睁眼')):
        body+=txt(x,194,label,INK)
    body+=txt(280,226,'按事件先后排列，间距不表示实际时间。',size=13)
    finding='动作相似，触发机制仍不明。' if hidden else ('更支持反射性眨眼的解释。','事先有意安排动作。','缺少触发证据，保留未知。')[i]
    return Frame(f'{cue}，{finding}','动作先后和自主意图是不同线索。示意画面无法显示完整的神经调节通路。',svg(body))


_JOINT=('弯曲模型','放松模型','反向牵引')


@register('J38', '关节与牵引方向',dial('牵引状态', *_JOINT))
def joint(phase):
    i=_JOINT.index(phase)
    angle=(55,55,125)[i]
    theta=radians(angle)
    cx,cy=186,174
    def end(distance):
        return cx-distance*cos(theta),cy-distance*sin(theta)
    body=''
    for point in ((32,cy),end(145)):
        body+=line(cx,cy,*point,INK,21)+line(cx,cy,*point,'#fff5d8',16)
    body+=line(60,164,60,121,INK,4)+line(60,121,*end(96),RUST if i==0 else SOFT,6)
    # A guide behind the pivot keeps the second strap on the opposite side.
    guide=(cx+72,cy+32)
    body+=line(60,184,60,206,INK,4)+line(60,206,*guide,TEAL if i==2 else SOFT,6)
    body+=line(*guide,*end(60),TEAL if i==2 else SOFT,6)
    body+=circle(*guide,7,'#fff9e9',INK)+circle(cx,cy,15,'#b9ded9',INK)
    body+=circle(cx,cy,4,INK)
    body+=txt(418,55,phase,INK,18)+txt(418,112,f'{angle}°',TEAL,38)
    body+=txt(418,138,'两段骨之间的夹角',size=14)
    body+=txt(418,180,('棕色带收紧','两条带均松弛','青色带反向牵拉')[i],INK,16)
    body+=txt(418,207,'浅色表示未主动牵拉',size=13)
    return Frame(f'关节夹角为 {angle}°。'+('牵引带缩短，使夹角减小。','仅放松，模型仍停在原角度。','反向牵引后，夹角增大。')[i],
                 '示意带和导向点只说明牵拉方向。模型忽略重力、弹性和神经调节，角度不直接代表真实肌力。',svg(body))


_EGG_STAGES=('鸡卵剖面','受精卵早期','后期发育示意')


@register('J42', '鸡卵的连续剖面', dial('资料阶段', *_EGG_STAGES),
          dial('标记位置','胚盘与胚胎','卵黄','卵壳'))
def egg(stage, focus):
    i=_EGG_STAGES.index(stage)
    shell=focus=='卵壳'
    yolk=focus=='卵黄'
    body=_path('M36 123 C36 18 191 -18 322 89 Q368 123 322 159 C198 255 36 233 36 123 Z',
               '#fffdf5',RUST if shell else '#b4a390',6 if shell else 3)
    radius=(66,66,50)[i]
    top=202-2*radius
    body+=circle(169,202-radius,radius,GOLD,RUST if yolk else '#e69927')
    if not i:
        body+=_oval(169,top,15,5,'#fff9dc',TEAL)
    elif i==1:
        for a in (-12,0,12):
            for b in (-3,3):
                body+=_oval(169+a,top+b,6,4,'#fff6d5',TEAL,1)
    else:
        body+=_path('M188 102 Q109 84 158 61 Q187 49 189 73 Q161 60 167 75 Q166 88 202 87 Z',
                    '#de9878',RUST)
        body+=circle(190,70,17,'#efb190',RUST)+circle(196,66,4,INK)
    point=(125,202-radius) if yolk else (36,123) if shell else ((169,top) if i<2 else (161,80))
    caption='卵壳' if shell else '卵黄' if yolk else ('胚盘','胚盘区','鸡胚')[i]
    body+=line(*point,367,107,INK)+circle(*point,5,'#ffffff',INK)
    body+=txt(453,71,stage,INK,16)+txt(453,114,caption,TEAL,23)
    body+=txt(453,154,'外层保护' if shell else '主要供应营养' if yolk else ('浅色区域','局部分裂示意','胚胎轮廓')[i],INK)
    body+=txt(280,232,'省略部分结构，图中面积不代表实测体积。',size=14)
    return Frame(f'标记 {caption}。'+('卵黄表面有小块浅色区域。','分裂集中在胚盘区域。','胚胎轮廓较明显，仍能看到卵黄。')[i],
                 '受精后的胚胎从胚盘区域发育，卵黄主要提供营养。仅凭浅色区域的存在不能断定已经受精。',svg(body))


_SAMPLE=('三次全部','只保留最快一次','去掉最快一次')


@register('J62', '反应记录与测量偏差',dial('展示哪些记录', *_SAMPLE),
          scale('模拟设备附加延迟（毫秒）',0,60,10,0))
def response_time(sample, delay):
    records=[t+delay for t in (240,180,270)]
    ids=((0,1,2),(1,),(0,2))[_SAMPLE.index(sample)]
    selected=[records[i] for i in ids]
    average=mean(selected)
    spread=max(selected)-min(selected)
    body=txt(272,25,'记录时间（毫秒） · 浅灰记录未计入汇总',INK,16)
    for j in range(4):
        x=96+j*114
        body+=line(x,43,x,169,SOFT,1)+txt(x,186,100*j,size=13)
    for i,t in enumerate(records):
        y=63+43*i
        color=TEAL if i in ids else '#aab9bd'
        body+=txt(53,y+4,f'第 {i+1} 次',INK,14)+rect(96,y-8,t*1.14,16,color)
        body+=txt(122+t*1.14,y+5,t,INK,15)
    body+=rect(39,200,482,36,'#ffffff')
    summary=f'{len(ids)} 次均值 {average:g} 毫秒' if len(ids)>1 else f'单次 {average:g} 毫秒'
    span=f'极差 {spread:g} 毫秒' if len(ids)>1 else '无法比较波动'
    body+=txt(280,224,summary+'　·　'+span,BLUE,17)
    return Frame(summary+'，'+span+'。','极差为最大值减最小值。相同设备延迟会平移所有读数。'
                 '只留最快的一次会丢失波动信息。示意记录不用于健康评价。',svg(body))
