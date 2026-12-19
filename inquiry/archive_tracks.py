"""Five connected cases per strand. Order doubles as the print page order."""
TRACKS=[
    ('从标尺到空间','一段长度怎样换算成面积或体积？指出换算依赖的几何假设。','J20 J04 J01 H04 H39'),
    ('快照与过程','一个时刻的比例能否代表变化速度？找出追踪过程所需的记录。','J03 J05 J18 H07 H14'),
    ('读图与校正','同样的图形可能来自不同尺度或切面。先说清图中量的含义。','J06 J29 H05 H09 H20'),
    ('追踪运动','距离、时间与波动要分开。用同一时间基准重算，再比较两组。','J30 J58 J37 J62 H03'),
    ('从开花到成活','逐步追踪分母。哪些对象进入下一轮，哪些记录中途消失？','J19 J61 J63 J51 J21'),
    ('总量与单位量','比较前先确定要按一份、每克、总体积还是单位时间换算。','J17 J23 J27 J33 J59'),
    ('拆开模型看机制','找到方向相反的量或相互抵消的误差，再说明模型省略了什么。','J31 J38 H02 H06 H46'),
    ('代表性与偏差','先标出没有机会进入样本的对象，再决定多取几次是否有用。','J08 J14 J46 H24 H42'),
    ('对照与归因','先检查替代解释。重新分组后，原来的差异还有多少？','J15 J16 J50 H43 H10'),
    ('从个体到系统','把重叠、来源、去向和时间窗画出来，检查是否重复计算。','J09 J49 J60 H27 H29'),
    ('遗传中的概率','小样本的频率能回答什么？先明确一次独立观察的单位。','J43 J45 H15 H16 H41'),
    ('平均值背后的差异','寻找总量相同而组成不同的两组例子，解释分组后能看见什么。','J22 H13 H44 H45 H18'),
]
INDEX={code:(i,title,focus,codes.split()) for i,(title,focus,codes) in enumerate(TRACKS,1) for code in codes.split()}


def next_case(code,rows):
    group=INDEX[code][3]
    started={r['code'] for r in rows}
    i=group.index(code)
    return next((v for v in group[i+1:]+group[:i] if v not in started),None)
