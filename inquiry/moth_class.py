"""Anonymous, paired classroom results for the paper-moth search."""
from collections import Counter

from .catalog import lessons
from .moth import LESSONS


def _pair(observation):
    """Use the saved counts. Replaying a newer scene generator could move targets."""
    if not isinstance(observation, dict) or observation.get('version') != 1:
        return None
    rounds = observation.get('rounds')
    if not isinstance(rounds, list) or len(rounds) != 2:
        return None
    for r in rounds:
        if not isinstance(r, dict) or any(type(r.get(k)) is not int for k in ('light', 'dark', 'delta')):
            return None
        if not (0 <= r['light'] <= 5 and 0 <= r['dark'] <= 5 and r['light'] - r['dark'] == r['delta']):
            return None
    return rounds[0]['delta'], rounds[1]['delta']


def _direction(a, b):
    if a * b < 0:
        return '方向反转'
    if a == b == 0:
        return '两轮均为零'
    if not a or not b:
        return '一轮为零'
    return '两轮均为正' if a > 0 else '两轮均为负'


def summarize(chosen, labid):
    """Group equal ordered pairs without returning names, report IDs or raw rows."""
    latest = {}
    if labid in LESSONS:
        version = lessons()[labid].version
        for row in chosen:
            if (row.get('lesson') != labid or row.get('version') != version
                    or row.get('step') not in (2, 3, 4, 5)):
                continue
            d = row['data']
            if d.get('rehearsal') or not d.get('submitted'):
                continue
            pair = _pair(d.get('moth'))
            if pair is None:
                continue
            # Teacher feedback changes 'updated'. Only one investigation can be
            # open per learner/lesson, so ID orders eligible submissions.
            sid = row['student']
            if sid not in latest or row['id'] > latest[sid][0]:
                latest[sid] = (row['id'], pair)
    pairs = Counter(pair for _, pair in latest.values())
    directions = Counter()
    first, second = Counter(), Counter()
    for (a, b), count in pairs.items():
        first[a] += count
        second[b] += count
        directions[_direction(a, b)] += count
    return dict(n=len(latest), pairs=pairs, directions=directions, rounds=(first, second))


def question(summary, labid):
    directions = summary['directions']
    if labid == 'H18':
        return '即使不同背景下先点到的深蛾数量不同，还要观察哪些遗传和繁殖信息，才能判断下一代的等位基因频率怎样变化？'
    if directions['方向反转']:
        return '选一组方向反转的记录。第二轮交换了颜色，位置却没变。怎样检验观察者是否记住了第一次点过的位置？'
    if directions['一轮为零'] or directions['两轮均为零']:
        return '一轮差值为零，能说明背景颜色没有影响吗？怎样换一批观察者再检查一次？'
    if directions['两轮均为正'] and directions['两轮均为负']:
        return '同一个人在两轮里的方向相同，不同人的方向却可能相反。只看全班平均数会漏掉什么？'
    return '如果换一批从没看过这些图的同学，怎样安排先看哪种背景，才能减少练习顺序的影响？'


def _signed(v):
    return f'{v:+d}' if v else '0'


def _chart(summary):
    # The same scale applies to both rows. Counts and signs remain legible without colour.
    peak = max(max(freq.values()) for freq in summary['rounds'])
    scale = range(-5, 6)
    rows = ['<tr><th scope="col">差值</th>' +
            ''.join(f'<th scope="col">{_signed(x)}</th>' for x in scale) + '</tr>']
    for name, freq in zip(('第一轮', '第二轮'), summary['rounds']):
        cells = []
        for x in scale:
            n = freq[x]
            bg = '224,156,65' if x < 0 else ('19,137,109' if x > 0 else '121,139,138')
            cells.append(f'<td style="background:rgba({bg},{0.32*n/peak:.3f})">{n}</td>')
        rows.append(f'<tr><th scope="row">{name}</th>{"".join(cells)}</tr>')
    groups = []
    for label in ('方向反转', '一轮为零', '两轮均为零', '两轮均为正', '两轮均为负'):
        count = summary['directions'][label]
        if count:
            items = ''.join(f'<span>{_signed(a)} → {_signed(b)}　{n} 人</span>'
                            for (a, b), n in sorted(summary['pairs'].items()) if _direction(a, b) == label)
            groups.append(f'<div><strong>{label}　{count} 人</strong>{items}</div>')
    return """<style>
    .moth-cohort{color:#19483c;background:#fffef9;border:1px solid #dce7de;border-radius:14px;
      padding:14px;font-size:14px;font-variant-numeric:tabular-nums}
    .moth-cohort section{overflow-x:auto}
    .moth-cohort table{width:100%;border-collapse:separate;border-spacing:2px;font-size:14px}
    .moth-cohort :is(th,td){text-align:center;white-space:nowrap;padding:6px 4px;border:0;border-radius:5px}
    .moth-cohort th{background:#edf3ed}
    .moth-cohort div{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-top:7px}
    .moth-cohort strong{min-width:130px}
    .moth-cohort span{background:#edf5ee;padding:3px 9px;border-radius:6px;white-space:nowrap}
    .moth-cohort h5{font-size:14px;margin:0 0 7px;padding:0;color:#19483c}
    .moth-cohort section+h5{margin-top:16px}
    </style><div class="moth-cohort"><h5>各差值对应的人数</h5>
    <section><table aria-label="各轮差值分布，单位为人">""" + ''.join(rows) + (
        '</table></section><h5>同一人的第一轮 → 第二轮</h5>' + ''.join(groups) + '</div>')


def render(chosen, labid):
    stats = summarize(chosen, labid)
    if not stats['n']:
        return
    import streamlit as st
    with st.expander(f'林间寻蛾　·　全班 {stats["n"]} 人的两轮观察'):
        st.caption('按本课全部状态汇总。每人只计最近一份含完整寻蛾记录的本版已交报告，排除演练。同一人的两轮只算一人。')
        st.write('每张图只看先点到的 5 只。用浅底的深蛾数减去深底的深蛾数，正值表示浅底更多，负值表示深底更多，零表示一样多。')
        st.html(_chart(stats))
        st.markdown('**课堂追问**　' + question(stats, labid))
        st.caption('这里记录的是屏幕点选顺序。位置记忆和练习可能影响第二轮，不能据此推断野外存活率或基因频率。')
