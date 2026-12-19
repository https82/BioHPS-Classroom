"""Paper-moth search. Derive all counts from ordered, validated target IDs."""
from random import Random

LESSONS = ('J46', 'H18')
LIMIT = ('每图浅、深纸蛾各 8 只，只记录先点到的 5 只。四图来自同一观察者。'
         '屏幕上的发现顺序不能直接说明野外捕食、繁殖成功或基因频率的变化。')


def board(seed, index):
    if type(seed) is not int or not 0 <= seed < 2**31 or type(index) is not int or not 0 <= index < 4:
        raise ValueError('请重新打开观察图。')
    light = (index in (0, 3)) == (seed % 2 == 0)
    rng = Random(2 * seed + int(light))
    # Use random() alone for reproducible layouts across Python releases.
    # Reject close neighbours, including the part of the touch target outside the wings.
    points = []
    for _ in range(500):
        x, y = 64 + int(773*rng.random()), 61 + int(479*rng.random())
        if all((x-a)**2 + (y-b)**2 >= 125**2 for a, b in points):
            points.append((x, y))
        if len(points) == 16:
            break
    if len(points) != 16:
        points = [(126+215*i, 81+146*j) for i in range(4) for j in range(4)]
    near = sorted(range(16), key=lambda i: (points[i][0]-450)**2 + (points[i][1]-300)**2)
    pale = set()
    for group in (near[:8], near[8:]):
        pale.update(sorted(group, key=lambda _: rng.random())[:4])
    spots = [dict(x=x, y=y, angle=int(360*rng.random()), pale=(i in pale) != (index >= 2))
             for i, (x, y) in enumerate(points)]
    return dict(light=light, spots=spots)


def result(seed, picks):
    if type(picks) is not list or len(picks) != 4:
        raise ValueError('需要两轮共四张图的完整记录。')
    boards, rounds = [], []
    for i, ids in enumerate(picks):
        if (type(ids) is not list or len(ids) != 5 or
                any(type(v) is not int or not 0 <= v < 16 for v in ids) or len(set(ids)) != 5):
            raise ValueError('每张图只能提交 5 个不同的纸蛾编号。')
        b = board(seed, i)
        boards.append(b)
        if i % 2 == 0:
            rounds.append({})
        r = rounds[-1]
        r['light' if b['light'] else 'dark'] = sum(not b['spots'][j]['pale'] for j in ids)
        if i % 2:
            r['delta'] = r['light'] - r['dark']
    return dict(version=1, seed=seed, picks=[p[:] for p in picks], boards=boards, rounds=rounds)


def finding(data):
    a, b = (r['delta'] for r in data['rounds'])
    if a * b < 0:
        return '两轮方向相反', '先别把两轮合并。回看交换颜色后，哪些位置又被你点到了？'
    if a == b == 0:
        return '两轮都没有差值', '比较两张图的前五只，没有看到深蛾数量的差异。换一位观察者，结果还会一样吗？'
    if not a or not b:
        return '只有一轮出现差值', '哪一轮差值为零？如果只报告另一轮，你会漏掉什么？'
    if a > 0:
        return '两轮都是浅底先点到的深蛾更多', '结果与反差大的纸蛾更易被发现的想法一致。还可能受位置记忆、屏幕亮度影响吗？'
    return '两轮都是深底先点到的深蛾更多', '结果值得保留。回看有没有刻意寻找同色目标，再想想怎样让下一位观察者独立判断。'


def evidence(data):
    for kind, title in [('light', '浅底'), ('dark', '深底')]:
        a, b = [r[kind] for r in data['rounds']]
        yield (f'模拟汇总 · 林间寻蛾 · {title}（每图深浅各8只）'
               f'先点到的5只中，第一轮{a}深{5-a}浅，第二轮{b}深{5-b}浅。')


def lines(data):
    yield '林间寻蛾 · 屏幕模拟', LIMIT
    yield '观察设计', '第二轮反转底色呈现顺序，保留位置并交换每只纸蛾的颜色。图组 ' + str(data['seed'])
    for i, (b, ids) in enumerate(zip(data['boards'], data['picks']), 1):
        title = '浅底' if b['light'] else '深底'
        order = ' → '.join(('浅' if b['spots'][v]['pale'] else '深') + f'#{v+1}' for v in ids)
        yield f'图 {i} · {title} · 点选顺序', order
    yield '比较两轮', '浅底比深底先点到的深蛾多几只（负值表示少）　' + '、'.join(
        f'第{i}轮 {r["delta"]:+d}' for i, r in enumerate(data['rounds'], 1))


def record(sid, ref, seed, picks):
    from . import records as db
    data = result(seed, picks)
    with db.database() as con:
        con.execute('BEGIN IMMEDIATE')
        row = db._select(con, ref, db._student(sid))
        lab = db._check(row, 1)
        if lab.id not in LESSONS:
            raise ValueError('请在保护色或自然选择课中记录。')
        d = row['data']
        if 'moth' in d:
            raise ValueError('已保留第一次观察，请返回报告查看。')
        if len(d['trials']) > 18:
            raise ValueError('记录栏不足两条，无法写入完整对照。可先下载观察表。')
        data['numbers'] = [4+len(d['trials']), 5+len(d['trials'])]
        db._save(con, row, 1, moth=data, trials=d['trials'] + list(evidence(data)))


def genotype_cases(deep):
    """Hypothetical DD, Dd and dd labels, never inferred from observed colour."""
    if type(deep) is not int or not 0 <= deep <= 5:
        raise ValueError('深蛾数应在 0 到 5 之间。')
    return [dict(dd_removed=5-deep, DD_removed=x, Dd_removed=deep-x,
                 DD=4-x, Dd=4-deep+x, dd=3+deep, D=12-deep-x)
            for x in range(max(0, deep-4), min(4, deep)+1)]


def teacher_prompts(data, lesson):
    a, b = (r['delta'] for r in data['rounds'])
    prefix = f'你的两轮记录里，浅底和深底先点到的深蛾数之差分别为 {a:+d}、{b:+d}。'
    out = {'回看两轮寻蛾': prefix+finding(data)[1]}
    hits = [len(set(data['picks'][i]) & set(data['picks'][3-i])) for i in (0, 1)]
    out['核对位置记忆'] = (f'第二轮互换颜色后，两种底色上分别有 {hits[0]}、{hits[1]} 个位置被再次点到。'
                            '同一位置被点两次能说明你记住了它吗？怎样单独检验这个解释？')
    if lesson == 'H18':
        deep = data['rounds'][0]['light']
        out['从颜色到基因'] = (f'你第一轮在浅底点到 {deep} 只深蛾。假设原来有 4 只 DD、4 只 Dd、8 只 dd，'
                           'DD 和 Dd 都是深色。移走先点到的 5 只，剩下的 D 频率可能是多少？请说明依据。')
    return out


def position_test(data):
    """Replay the first five locations exactly after the colours are exchanged."""
    a, b = data['rounds']
    overlap = sum(len(set(data['picks'][i]) & set(data['picks'][3-i])) for i in (0, 1))
    return dict(light=5-a['light'], dark=5-a['dark'], delta=-a['delta'],
                same_counts=b['delta']==-a['delta'] and b['light']==5-a['light'],
                same_delta=b['delta']==-a['delta'], overlap=overlap)
