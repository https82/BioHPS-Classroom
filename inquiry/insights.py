"""Teacher-only, within-lesson summaries. No model calls or individual-level exports."""

import csv
from dataclasses import dataclass
from io import StringIO

from .catalog import lessons
from .records import STATUS

CHOICES = ('同参考', '另一项', '暂不判断')
CRITERIA = ('证据', '推理', '边界')


@dataclass(frozen=True)
class Entry:
    ref: int
    pre: int
    post: int
    step: int
    conflict: bool
    marks: tuple

    @property
    def needs(self):
        return [name for name, mark in zip(CRITERIA, self.marks) if not mark]


@dataclass(frozen=True)
class Summary:
    code: str
    entries: tuple
    archived: int
    repeated: int
    incomplete: int

    @property
    def matrix(self):
        return [[sum(r.pre == i and r.post == j for r in self.entries)
                 for j in range(3)] for i in range(3)]

    @property
    def criteria(self):
        marked = [r.marks for r in self.entries if r.marks]
        return [(sum(m[i] for m in marked), sum(not m[i] for m in marked),
                 len(self.entries) - len(marked)) for i in range(3)]

    @property
    def flow(self):
        return tuple(sum(r.step >= i for r in self.entries) for i in (2, 3, 4, 5))


def _submitted(row):
    return (row.get('step') in (2, 3, 4, 5, 6)
            and bool(row.get('data', {}).get('submitted')))


def _entry(row):
    d, step = row['data'], row['step']
    if any(type(d.get(k)) is not int or d[k] not in range(3) for k in ('pre', 'post')):
        return None
    if (step >= 3 and not d.get('prompt')) or (step >= 4 and not d.get('reply')):
        return None
    marks = ()
    if step == 5:
        raw = d.get('rubric')
        if not isinstance(raw, (tuple, list)) or len(raw) != 3 or any(type(x) is not bool for x in raw):
            return None
        marks = tuple(raw)
    conflict = step >= 3 and d['post'] == 0 and d.get('decision') == '理由有冲突'
    return Entry(row['id'], d['pre'], d['post'], step, conflict, marks)


def summarize(rows, code):
    """Select one submission per student in the current lesson version.

    Only one open investigation per student/lesson is allowed. The increasing
    report ID orders submitted attempts even when later reviews change updated.
    Deduplicate before validation so a damaged last report cannot revive an old one.
    """
    version = lessons()[code].version
    latest = {}
    archived = repeated = incomplete = 0
    for row in rows:
        if row.get('lesson') != code or not _submitted(row):
            continue
        if row['step'] == 6 or row.get('version') != version:
            archived += 1
            continue
        sid, ref = row.get('student'), row.get('id')
        if not isinstance(sid, str) or not sid or type(ref) is not int or ref < 1:
            incomplete += 1
            continue
        if sid in latest:
            repeated += 1
            if latest[sid]['id'] >= ref:
                continue
        latest[sid] = row
    entries = []
    for row in sorted(latest.values(), key=lambda r: -r['id']):
        item = _entry(row)
        if item is not None:
            entries.append(item)
        else:
            incomplete += 1
    return Summary(code, tuple(entries), archived, repeated, incomplete)


def aggregate_csv(summary, *, demo=True):
    """Only trusted catalogue identifiers, constant labels and counts leave this view."""
    lab = lessons()[summary.code]
    buf = StringIO(newline='')
    writer = csv.writer(buf)
    fields = ['数据来源', '实验编号', '课题版本', '口径', '已交', '已追问', '已复测', '已评价',
              '未纳入旧版', '未纳入早轮', '未纳入缺项', '修订同参考且教师判理由有冲突']
    fields += [f'初判{a}→修订{b}' for a in CHOICES for b in CHOICES]
    fields += [dim + status for dim in CRITERIA for status in ('达到', '待完善', '未评')]
    writer.writerow(fields)
    values = ['虚构演示' if demo else '单班试用', lab.id, 'v' + lab.version,
              '同课每人最近一次已交，仅描述作答与跟进，不能用于因果推断',
              *summary.flow, summary.archived, summary.repeated, summary.incomplete,
              sum(r.conflict for r in summary.entries)]
    values.extend(x for row in summary.matrix + summary.criteria for x in row)
    writer.writerow(values)
    return buf.getvalue().encode('utf-8-sig')


_STYLE = """
<style>
.ix-change{font-size:14px;line-height:1.6;color:#173d43;font-variant-numeric:tabular-nums}
.ix-change .ix-flow,.ix-change .ix-charts{display:grid;gap:12px;grid-template-columns:repeat(2,minmax(0,1fr))}
.ix-change .ix-flow{grid-template-columns:repeat(4,minmax(0,1fr));margin:0 0 12px}
.ix-change .ix-flow>div{border-radius:12px;padding:10px 14px;background:#e8f5f0}
.ix-change .ix-flow b{font-size:21px;color:#075e57;display:block}
.ix-change .ix-charts>div{padding:15px;border:1px solid #d9e8e5;border-radius:16px;background:white}
.ix-change strong{font-size:16px;color:#103e42}
.ix-change small{display:block;margin:5px 0;color:#475f68;font-size:13px}
.ix-change table{table-layout:fixed;width:100%;margin:11px 0 0;border-collapse:separate;border-spacing:3px}
.ix-change table th,.ix-change table td{text-align:center;padding:7px 1px;border:0;border-radius:6px}
.ix-change table th{color:#374f57;background:#f6f9fa;font-size:13px;font-weight:500}
.ix-change table td{font-weight:700;font-size:16px}
.ix-change .ix-scale{height:10px;display:flex;overflow:hidden;border-radius:5px;margin:5px 0 12px}
.ix-change .ix-mark{display:flex;justify-content:space-between;flex-wrap:wrap;gap:3px;margin-top:12px}
.ix-change .ix-mark span{font-size:13px;color:#3c5963}
@media(max-width:820px){
.ix-change .ix-charts{grid-template-columns:1fr}
.ix-change .ix-flow{grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
.ix-change .ix-charts>div{padding:10px}
.ix-change table th{font-size:12px}
}
</style>
"""


def _charts(summary):
    # No personal fields or free text are interpolated into HTML.
    total, sent, replies, graded = summary.flow
    counts = (('已交报告', f'{total} 人'), ('已追问 / 已交', f'{sent} / {total}'),
              ('已复测 / 已追问', f'{replies} / {sent}' if sent else '—'),
              ('已评价 / 已复测', f'{graded} / {replies}' if replies else '—'))
    flow = ''.join(f'<div>{label}<b>{value}</b></div>' for label, value in counts)
    grid = '<thead><tr><th scope="col">初判 ↓</th>'
    grid += ''.join(f'<th scope="col">{c}</th>' for c in CHOICES) + '</tr></thead><tbody>'
    matrix = summary.matrix
    high = max(1, max(map(max, matrix)))
    for name, row in zip(CHOICES, matrix):
        grid += f'<tr><th scope="row">{name}</th>'
        for count in row:
            fill = f'rgba(23,139,119,{.10 + .32 * count / high:.3f})' if count else '#f3f7f6'
            grid += f'<td style="background:{fill}">{count}</td>'
        grid += '</tr>'
    grid += '</tbody>'
    scales = ''
    for name, marks in zip(CRITERIA, summary.criteria):
        yes, no, missing = marks
        scales += (f'<div class="ix-mark"><b>{name}</b><span>达到 {yes}　待完善 {no}　未评 {missing}</span></div>'
                   '<div class="ix-scale" aria-hidden="true">')
        for value, color in zip(marks, ('#157b6b', '#d3933b', '#e0e8e8')):
            scales += f'<i style="background:{color};width:{value * 100 / max(1,total):.4f}%"></i>'
        scales += '</div>'
    return (_STYLE + '<div class="ix-change"><div class="ix-flow">' + flow +
            '</div><div class="ix-charts"><div><strong>初判 → 修订判断</strong>'
            '<small>沿行读初判，沿列读修订。每格为人数，底色越深人数越多。</small>'
            '<table aria-label="初判为行，修订判断为列，单位为人">' + grid + '</table>'
            f'<small>与参考选项一致的人数由 {sum(matrix[0])} 人变为 {sum(r[0] for r in matrix)} 人。</small>'
            '</div><div><strong>迁移回答 · 教师量规</strong>'
            '<small>每条对应全部已交学生。灰色为未评，单独计算。</small>' +
            scales + '</div></div></div>')


def _open_review(code, ref):
    """Route through the regular teacher view, which checks roster and status again."""
    import streamlit as st
    st.session_state.update({
        'ix_teacher': '报告复核', 'ix_focus': code,
        'ix_filter' + code: '全部', 'ix_focus_' + code + '全部': ref,
    })


def _follow_up(entries):
    import streamlit as st
    st.markdown('#### 哪些解释值得回看？')
    conflict = [r for r in entries if r.conflict]
    if conflict:
        st.info(f'{len(conflict)} 人修订时选了参考项，但教师复核时指出理由有冲突。可回看他们的原话与后续回答。')
    queues = {
        '当时同参考但理由有冲突': conflict,
        '待教师复核或评价': [r for r in entries if r.step in (2, 4)],
        '量规有待完善项': [r for r in entries if r.needs],
        '等待学生复测': [r for r in entries if r.step == 3],
        '全部已交': entries,
    }
    queues = {k: {r.ref: r for r in group} for k, group in queues.items() if group}
    category = st.selectbox('关注范围', list(queues),
                            format_func=lambda k: f'{k}（{len(queues[k])}）', key='ix_changes_queue')
    subset = queues[category]

    def label(ref):
        r = subset[ref]
        extra = '　待完善 ' + '、'.join(r.needs) if r.needs else ''
        return f'#{ref}　{CHOICES[r.pre]} → {CHOICES[r.post]}　{STATUS[r.step]}' + extra

    return st.selectbox('报告编号与判断变化', list(subset), format_func=label, key='ix_changes_ref')


def render(rows, *, demo=True):
    """Call inside teacher(), after restricting rows to the authorized roster."""
    import streamlit as st
    data = list(rows)
    labs = lessons()
    source = '虚构演示' if demo else '单班试用'
    st.markdown('#### 学习变化　·　' + source)
    st.caption('初判与修订均在教师追问前完成。同参考仅表示选项一致。这里记录作答和跟进情况，'
               '不计入成绩，无法据此推断教学或 AI 的因果效果。')
    codes = {r['lesson'] for r in data if r.get('lesson') in labs and _submitted(r)}
    if not codes:
        st.info('还没有可汇总的已交报告。学生提交探究报告后，这里会显示初判与修订的对照。')
        return
    code = st.selectbox('查看哪一课的变化', [c for c in labs if c in codes],
                        format_func=lambda c: c + '　' + labs[c].title, key='ix_changes_lesson')
    summary = summarize(data, code)
    st.caption('本课每人只取当前版本最近一次已交报告。待开始与草稿不入表。'
               f'另排除旧版 {summary.archived} 份、早轮 {summary.repeated} 份、缺项 {summary.incomplete} 份。'
               '历次报告仍可在“报告复核”查看。')
    if not summary.entries:
        st.info('本课没有可比较的当前版本记录。')
        return
    st.markdown(_charts(summary), unsafe_allow_html=True)
    ref = _follow_up(summary.entries)
    st.button('打开报告复核', on_click=_open_review, args=(code, ref), key='ix_changes_open', type='primary')
    st.download_button('下载本课汇总 CSV · ' + source, aggregate_csv(summary, demo=demo),
                       f'BioHPS-{source}-{code}-学习变化.csv', 'text/csv', key='ix_changes_csv')
    st.caption('汇总只含课题、统计口径与计数，省略个人代号、报告编号及原话。小班汇总仍可能间接识别个人，请仅在授权范围内使用。')
