"""Teacher-only, one closed probe round. Only aggregate counts leave the join."""
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from io import StringIO

from . import probe_stats as stats
from .catalog import lessons


STAGES = ('合格配对', '课内交报告', '追问已答复', '课内获评')
WINDOW = '从第一次收卷到课堂结束，纸笔以登记的收卷时间为准。只认本轮绑定的同人、同课、同版本报告。'
LIMIT = '各组逐层包含，不能相加。缺少平台记录不能判为未学习。两卷难度未经等值验证，不能据此归因于教学或 AI。'


@dataclass
class PathSummary:
    code: str
    mode: str
    status: str
    groups: tuple
    gaps: Counter

    @property
    def counts(self):
        return (self.groups[0].invited,) + tuple(g.paired for g in self.groups)


def _ref(x):
    return type(x) is int and x > 0


def _complete(d):
    marks = d.get('rubric')
    return (d.get('rubric_confirmed') is True and isinstance(marks, (tuple, list))
            and len(marks) == 3 and all(type(m) is bool for m in marks))


def _depth(run, row, links, by_id, start, end):
    """Count the longest ordered prefix completed before the classroom cut-off."""
    ref = row.get('report')
    if ref is None:
        return 0, '未绑定课内报告'
    if not _ref(ref) or links[ref] != 1 or len(by_id[ref]) != 1:
        return 0, '报告关联缺失或重复'
    report = by_id[ref][0]
    step, data = report.get('step'), report.get('data')
    if (report.get('student') != row['student'] or report.get('lesson') != run['code']
            or report.get('version') != run.get('version')
            or run.get('version') != lessons()[run['code']].version
            or not isinstance(data, dict) or data.get('rehearsal')
            or type(step) is not int or step not in range(6)):
        return 0, '身份或版本不符、演练或异常记录'
    if start is None or end is None or not stats._time(row['pre']['at']) <= start <= end:
        return 0, '收卷或课堂时间异常'
    submitted = stats._time(data.get('submitted'))
    if step < 2 or submitted is None or not start <= submitted <= end:
        return 0, '课内未见有效提交'
    published, replied = (stats._time(data.get(k)) for k in ('published', 'replied'))
    if (step < 4 or not data.get('prompt') or not data.get('reply') or not published
            or not replied or not submitted <= published <= replied <= end):
        return 1, '课内未见完整追问与答复'
    closed = stats._time(data.get('closed'))
    if step != 5 or not _complete(data) or not closed or not replied <= closed <= end:
        return 2, '课内未见完整教师评价'
    return 3, None


def summarize(run, reports):
    """Use the same independent-answer eligibility as the paired results table."""
    if run.get('phase') != 'closed':
        raise ValueError('结束评阅后才能核对课堂参与。')
    code = lessons()[run['code']].id
    rows = run['rows']
    base = stats.summarize(rows, run=run)
    groups = (base.total, stats.Group(), stats.Group(), stats.Group())
    gaps = Counter()
    by_id = defaultdict(list)
    for report in reports:
        if isinstance(report, dict) and _ref(report.get('id')):
            by_id[report['id']].append(report)
    entries = [r for r in rows if isinstance(r, dict) and isinstance(r.get('student'), str)]
    seats = Counter(r['student'] for r in entries)
    links = Counter(r['report'] for r in entries if _ref(r.get('report')))
    start_field = {'screen':'pre_sealed', 'paper':'pre_paper'}.get(run.get('mode'))
    start, end = stats._time(run.get(start_field)), stats._time(run.get('finished'))
    for row in entries:
        sid = row['student']
        if seats[sid] != 1 or not stats.summarize([row], run=run).total.paired:
            continue
        depth, reason = _depth(run, row, links, by_id, start, end)
        if reason:
            gaps[reason] += 1
        for group in groups[1:depth+1]:
            group.add(row, None, sid in run.get('repeated', ()))
    return PathSummary(code, base.mode, base.status, groups, gaps)


def aggregate_csv(summary):
    """Constant labels, catalogue code and counts only. No seats, tickets or dates."""
    buf = StringIO(newline='')
    writer = csv.writer(buf)
    writer.writerow(['数据来源', '课题', '方式', '状态', '受邀人数', '范围', '人数', '其中同课曾受邀人数',
                     *(d+t for d in stats.DIMENSIONS for t in stats.TRANSITIONS.values()),
                     '计数规则', '解读限制'])
    for title, group in zip(STAGES, summary.groups):
        writer.writerow(['单班试用', summary.code, summary.mode, summary.status, summary.counts[0],
                         title, group.paired, group.paired_repeated,
                         *(c[t] for c in group.counts for t in stats.TRANSITIONS), stats.RULE + WINDOW, LIMIT])
    return buf.getvalue().encode('utf-8-sig')


def _chart(summary):
    total = max(summary.counts[0], 1)
    cards = ''.join(
        f'<div><span>{label}</span><strong>{n}<small> 人</small></strong>'
        f'<i><b style="width:{n/total:.2%}"></b></i></div>'
        for label, n in zip(('本轮受邀',) + STAGES, summary.counts))
    return """<style>
    .pb-path{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:1px;
    background:#376053;border:1px solid #173e35;border-radius:15px;overflow:hidden}
    .pb-path>div{padding:16px 10% 18px;background:#113d33;color:#f8f5e8}
    .pb-path span{color:#d0e1d8;font-size:14px;font-weight:550}
    .pb-path strong{display:block;font:500 35px/1.55 Georgia,serif;font-variant-numeric:tabular-nums}
    .pb-path small{color:#d0e1d8;font:13px system-ui}
    .pb-path i,.pb-path b{display:block;border-radius:3px;height:4px;background:#456a5e}
    .pb-path b{background:#f2cf85}
    </style><div class="pb-path" role="group" aria-label="本轮分阶段人数">""" + cards + '</div>'


def render(run, reports):
    """Render only for a teacher after mixed grading has ended."""
    if run.get('phase') != 'closed':
        return
    import streamlit as st
    summary = summarize(run, reports)
    key = f'pb_path_{run["ref"]}'
    with st.expander('课堂参与核对　·　两次作答之间发生了什么？'):
        st.html(_chart(summary))
        st.caption('从左向右，每一组只保留前一组中有相应记录的人。' + WINDOW)
        if summary.gaps:
            st.write('各人首次缺少的记录　' + '　·　'.join(
                f'{reason} {summary.gaps[reason]} 人' for reason in sorted(summary.gaps)))
        if summary.counts[1]:
            i = st.radio('查看这组人的两次独立作答', range(len(STAGES)), horizontal=True,
                         format_func=STAGES.__getitem__, key=key+'_scope')
            group = summary.groups[i]
            if group.paired:
                st.caption(f'每行共 {group.paired} 人，其中 {group.paired_repeated} 人曾受邀参加同课测查。'
                           '这里比较两次独立答卷的教师判断。课内报告的评价只用于筛选。')
                st.markdown(stats._table(group), unsafe_allow_html=True)
            else:
                st.info('这一范围没有可核对的配对记录。未绑定的线下活动无法通过报告追溯。')
        else:
            st.info('暂无合格配对，无法核对两个场次之间的参与记录。')
        st.caption(LIMIT)
        if summary.counts[1]:
            st.download_button('下载课堂参与汇总 CSV', aggregate_csv(summary),
                               f'BioHPS-{summary.code}-课堂参与.csv', 'text/csv', key=key+'_csv')
            st.caption('仅含分组计数。小组人数较少时仍可能识别个人，请限授权教师查阅。')
