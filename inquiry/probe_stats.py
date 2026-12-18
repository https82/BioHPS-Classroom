"""One teacher-selected cohort, one round. Only aggregate counts leave this module."""
import csv
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from io import StringIO

from .catalog import lessons

DIMENSIONS = ('证据', '推理', '边界')
# Column order is shared by the screen and the CSV. Each pair enters exactly one
# column per dimension, even if all six teacher judgements are False.
TRANSITIONS = {
    (True, True): '两次达到',
    (False, True): '仅第二次达到',
    (True, False): '仅第一次达到',
    (False, False): '两次待完善',
}
REASONS = (
    '两次均未答', '只答第一次', '只答第二次', '两次均待评', '第一次待评', '第二次待评',
    '间隔不足24小时', '座号重复', '记录缺项或异常',
)
RULE = '同轮受邀者，两次均作答、三项均经教师评价、间隔至少24小时才配对。'
CLOCKS = {
    '机上': '机上按两次提交时间计算。',
    '纸笔': '纸笔按教师登记的首次收卷和第二次开考时间计算。',
    '未提供': '机上按两次提交时间计算，纸笔按教师登记的首次收卷和第二次开考时间计算。',
}
LIMIT = '两卷难度未经等值验证。只描述配对者在两题中的表现，不能据此推断教学或 AI 的因果效果。'
STOPPED = '本轮提前结束。若某场未开展，请勿把未答解释为学生缺席。'


@dataclass
class Group:
    invited: int = 0
    pre: int = 0
    post: int = 0
    paired: int = 0
    repeated: int = 0
    paired_repeated: int = 0
    excluded: Counter = field(default_factory=Counter)
    counts: tuple = field(default_factory=lambda: tuple(Counter() for _ in DIMENSIONS))

    def add(self, row, reason, repeated):
        self.invited += 1
        self.repeated += repeated
        self.pre += isinstance(row.get('pre'), dict)
        self.post += isinstance(row.get('post'), dict)
        if reason:
            self.excluded[reason] += 1
            return
        self.paired += 1
        self.paired_repeated += repeated
        for i, counter in enumerate(self.counts):
            counter[row['pre']['marks'][i], row['post']['marks'][i]] += 1


@dataclass
class Summary:
    total: Group = field(default_factory=Group)
    by_first: dict = field(default_factory=lambda: {'A': Group(), 'B': Group()})
    invalid_rows: int = 0
    mode: str = '未提供'
    status: str = '未提供'
    check_end: bool = False

    @property
    def timing(self):
        return CLOCKS[self.mode] + ('另核对第二场距课堂结束至少24小时。' if self.check_end else '')


def _time(at):
    if not isinstance(at, str):
        return None
    try:
        stamp = datetime.fromisoformat(at.replace('Z', '+00:00'))
    except ValueError:
        return None
    return stamp if stamp.tzinfo else None


def _reason(row, lesson_end):
    """Return one mutually exclusive reason so totals reconcile with invitations."""
    invalid = '记录缺项或异常'
    if row.get('first') not in ('A', 'B') or 'pre' not in row or 'post' not in row:
        return invalid
    pre, post = row['pre'], row['post']
    for item in (pre, post):
        if item is None:
            continue
        if not isinstance(item, dict) or _time(item.get('at')) is None or 'marks' not in item:
            return invalid
        marks = item['marks']
        if marks is not None and (not isinstance(marks, (list, tuple)) or len(marks) != 3
                                  or any(type(m) is not bool for m in marks)):
            return invalid
    if pre is None:
        return '两次均未答' if post is None else '只答第二次'
    if post is None:
        return '只答第一次'
    start, stop = _time(pre['at']), _time(post['at'])
    if stop < start or (lesson_end and not start <= lesson_end <= stop):
        return invalid
    if stop - (lesson_end or start) < timedelta(hours=24):
        return '间隔不足24小时'
    if pre['marks'] is None:
        return '两次均待评' if post['marks'] is None else '第一次待评'
    if post['marks'] is None:
        return '第二次待评'
    return None


def summarize(rows, *, run=None):
    """Count unique invitees. Never pick a favoured attempt among duplicates."""
    result = Summary()
    lesson_end = None
    earlier = set()
    if run is not None:
        result.mode = {'paper': '纸笔', 'screen': '机上'}.get(run.get('mode'), '未提供')
        result.status = '提前结束' if run.get('stopped') else '正常结束' if run.get('phase') == 'closed' else '进行中'
        earlier = {sid for sid in run.get('repeated', ()) if isinstance(sid, str)}
        lesson_end = _time(run.get('finished'))
        result.check_end = lesson_end is not None
    seats = defaultdict(list)
    for row in rows:
        sid = row.get('student') if isinstance(row, dict) else None
        if isinstance(sid, str) and re.fullmatch(r's[1-9][0-9]{0,2}', sid):
            seats[sid].append(row)
        else:
            result.invalid_rows += 1
    for sid, entries in seats.items():
        if len(entries) != 1:
            result.total.add({}, '座号重复', sid in earlier)
            continue
        row = entries[0]
        reason = _reason(row, lesson_end)
        if run is not None and not lesson_end and row.get('post') is not None:
            reason = '记录缺项或异常'
        result.total.add(row, reason, sid in earlier)
        first = row.get('first')
        if first in ('A', 'B'):
            result.by_first[first].add(row, reason, sid in earlier)
    return result


def _groups(summary):
    yield '全体', summary.total
    yield '先 A 后 B', summary.by_first['A']
    yield '先 B 后 A', summary.by_first['B']


def aggregate_csv(summary, code, *, demo=True):
    """Only trusted catalogue IDs, fixed text and counters. No timestamps or answers."""
    code = lessons()[code].id
    output = StringIO(newline='')
    writer = csv.writer(output)
    writer.writerow(['数据来源', '实验编号', '作答方式', '本轮状态', '范围', '受邀', '第一次作答',
                     '第二次作答', '配对', '受邀中曾受邀同课', '配对中曾受邀同课',
                     *REASONS, '座号无效行数', *(d + t for d in DIMENSIONS for t in TRANSITIONS.values()),
                     '配对口径', '时间依据', '解读限制'])
    for label, group in _groups(summary):
        writer.writerow([
            '虚构演示' if demo else '单班试用', code, summary.mode, summary.status, label,
            group.invited, group.pre, group.post, group.paired, group.repeated, group.paired_repeated,
            *(group.excluded[key] for key in REASONS), summary.invalid_rows if label == '全体' else '',
            *(counts[pair] for counts in group.counts for pair in TRANSITIONS),
            RULE + '重复座号仅计入全体受邀。顺序不明者不分组。两种顺序为全体子集。',
            summary.timing, LIMIT + '曾受邀者可能见过题目。' + (STOPPED if summary.status == '提前结束' else ''),
        ])
    return output.getvalue().encode('utf-8-sig')


def _table(group):
    # Only constant labels and integer counts are interpolated in the markup.
    header = ''.join(f'<th scope="col">{t}</th>' for t in TRANSITIONS.values())
    body = ''
    for label, counts in zip(DIMENSIONS, group.counts):
        body += f'<tr><th scope="row">{label}</th>'
        for pair, color in zip(TRANSITIONS, ('#e7f4f1', '#c2e8df', '#fae8ca', '#f5dacf')):
            fill = color if counts[pair] else '#f5f7f7'
            body += f'<td style="background:{fill}">{counts[pair]}</td>'
        body += '</tr>'
    return f"""
<style>
table.ix-probe-matrix{{table-layout:fixed;width:100%;border-collapse:separate;border-spacing:3px;
font-size:14px;line-height:1.4;font-variant-numeric:tabular-nums;color:#183f44}}
table.ix-probe-matrix th,table.ix-probe-matrix td{{text-align:center;padding:8px 2px;border:0;
border-radius:6px;background:#edf3f4;vertical-align:middle}}
table.ix-probe-matrix td{{font-weight:700;font-size:17px}}
@media(max-width:600px){{table.ix-probe-matrix th{{font-size:12px}}}}
</style>
<table class="ix-probe-matrix" aria-label="两次教师评价对照，单位为人">
<thead><tr><th scope="col">维度</th>{header}</tr></thead><tbody>{body}</tbody></table>
"""


def _missing(group):
    counts = group.excluded
    return '　·　'.join(f'{key} {counts[key]} 人' for key in REASONS if counts[key])


def render(rows, code, demo=True, *, run=None):
    """Teacher-only view. The caller selects a single authorized round."""
    import streamlit as st
    from .present import strip

    code = lessons()[code].id
    stats = summarize(rows, run=run)
    total = stats.total
    source = '虚构演示' if demo else '单班试用'
    st.markdown(f'#### 两次独立作答对照　·　{code}　·　{source}')
    st.markdown(strip([('受邀人数', total.invited), ('第一次作答', total.pre),
                       ('第二次作答', total.post), ('已配对', total.paired)]), unsafe_allow_html=True)
    if run is not None:
        st.caption(f'{stats.mode}　·　{stats.status}　·　本轮有 {total.repeated} 人曾受邀参加同课测查，'
                   f'其中 {total.paired_repeated} 人进入本次配对。曾受邀者可能见过题目。')
    if stats.status == '提前结束':
        st.warning(STOPPED)
    st.caption(RULE + stats.timing)
    if stats.invalid_rows:
        st.warning(f'另有 {stats.invalid_rows} 行无法核对座号，未计入受邀人数。')
    if total.excluded:
        st.write(f'未配对 {total.invited - total.paired} 人　·　' + _missing(total))
        if total.excluded['座号重复'] or total.excluded['记录缺项或异常']:
            st.warning('请检查原始记录。重复座号只计入全体受邀人数，顺序不明者不分组。')
    if total.paired:
        st.caption(f'每行合计 {total.paired} 人。每位学生在三个维度各计一次，不能把三行人数相加。')
        st.markdown(_table(total), unsafe_allow_html=True)
        with st.expander('分开看两种发卷顺序'):
            st.caption('两组均来自上表。若两组表现不同，请复核题目难度、评价标准和两次的到场情况。')
            for label, group in list(_groups(stats))[1:]:
                st.markdown(f'**{label}**　受邀 {group.invited} 人　·　已配对 {group.paired} 人')
                if group.excluded:
                    st.caption(_missing(group))
                if group.paired:
                    st.markdown(_table(group), unsafe_allow_html=True)
    else:
        st.info('目前没有可配对的两次作答。缺席或尚未评价的作答不会计为待完善。')
    st.caption(LIMIT)
    if total.invited:
        st.download_button('下载配对汇总 CSV · ' + source, aggregate_csv(stats, code, demo=demo),
                           f'BioHPS-{source}-{code}-配对汇总.csv', 'text/csv', key='ix_probe_stats_' + code)
        st.caption('仅导出全体及两种顺序的汇总，省略个人代号和原话。小组人数少时仍可能识别个人，限授权教师使用。')
