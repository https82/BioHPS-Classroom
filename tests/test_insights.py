"""Synthetic rows only. All fixtures are private and never use an installed class."""

import csv
import io
from copy import deepcopy

import pytest

from inquiry import insights as view
from inquiry.catalog import lessons


def report(ref, student='s1', code='J01', step=2, pre=1, post=0):
    data = {'reason': '=PRIVATE()', 'explanation': '<script>private</script>'}
    if step >= 2:
        data.update(pre=pre, post=post, submitted='2026-10-15T00:00:00+00:00')
    if step >= 3:
        data.update(decision='理由有冲突', prompt='+私人追问')
    if step >= 4:
        data.update(reply='@私人回答')
    if step == 5:
        data.update(rubric=[True, False, True])
    return dict(id=ref, student=student, lesson=code, version=lessons()[code].version,
                step=step, data=data)


def test_latest_submission_excludes_drafts_archives_and_other_lessons():
    rows = [
        report(7, step=1), report(2, step=5), report(4, step=2, pre=2, post=1),
        report(1, 's2', step=5), report(8, 's2', 'H16'), report(9, step=6),
        report(10, 's3', step=0), report(12, 's4', step=1),
    ]
    rows[1]['updated'] = '2099-12-31'
    rows[3]['version'] = 'archived'
    rows[-1]['data']['submitted'] = 'untrusted'
    saved = deepcopy(rows)
    summary = view.summarize(rows, 'J01')
    assert rows == saved
    assert summary == view.summarize(reversed(rows), 'J01')
    assert summary.archived == 2 and summary.repeated == 1
    assert summary.flow == (1, 0, 0, 0)
    assert summary.criteria == [(0, 0, 1)] * 3
    assert summary.entries[0].ref == 4 and summary.matrix[2][1] == 1
    assert view.summarize(rows, 'H16').entries[0].ref == 8
    assert view.summarize(rows, 'H24').flow == (0, 0, 0, 0)


def test_choices_are_three_distinct_states_within_attempt():
    rows = [report(n + 1, 's' + str(n + 1), pre=n // 3, post=n % 3) for n in range(9)]
    rows.append(report(10, 's10', pre=1, post=2))
    result = view.summarize(rows, 'J01')
    assert result.matrix == [[1, 1, 1], [1, 1, 2], [1, 1, 1]]
    assert result.flow == (10, 0, 0, 0)
    assert '0 / 0' not in view._charts(result)
    assert 'PRIVATE' not in view._charts(result)


def test_flow_distinguishes_waiting_for_review_from_a_negative_rating():
    rows = [report(n, f's{n}', step=n) for n in range(2, 6)]
    closed = report(6, 's6', step=5, post=1)
    closed['data']['rubric'] = [False] * 3
    result = view.summarize(rows + [closed], 'J01')
    assert result.flow == (5, 4, 3, 2)
    assert result.criteria == [(1, 1, 3), (0, 2, 3), (1, 1, 3)]
    assert [r.ref for r in result.entries if r.conflict] == [5, 4, 3]
    assert result.entries[1].needs == ['推理']
    assert result.entries[0].needs == ['证据', '推理', '边界']
    assert not result.entries[2].needs


@pytest.mark.parametrize(('field', 'bad'), [
    ('pre', False), ('post', 3), ('post', '0'), ('reply', ''), ('prompt', None),
    ('rubric', [True, 0, True]), ('rubric', [False, True]),
])
def test_incomplete_last_report_never_revives_old_work(field, bad):
    row = report(2, step=5)
    row['data'][field] = bad
    result = view.summarize([row, report(1)], 'J01')
    assert result.incomplete == 1 and result.repeated == 1 and not result.entries


@pytest.mark.parametrize('demo', [True, False])
def test_export_has_only_metadata_and_counts(demo):
    row = report(7300021, 's987', step=5)
    row['data']['title'] = '-FORMULA'
    summary = view.summarize([row], 'J01')
    text = view.aggregate_csv(summary, demo=demo).decode('utf-8-sig')
    assert all(x not in text for x in ('s987', '7300021', 'PRIVATE', '私人', 'script', 'FORMULA'))
    headers, values = list(csv.reader(io.StringIO(text)))
    assert len(set(headers)) == len(headers) == len(values)
    assert not any(v.lstrip().startswith(('=', '+', '-', '@')) for v in values)
    fields = dict(zip(headers, values))
    assert fields['数据来源'] == ('虚构演示' if demo else '单班试用')
    assert fields['课题版本'] == 'v' + row['version']
    assert fields['初判另一项→修订同参考'] == fields['推理待完善'] == '1'
    assert fields['证据未评'] == '0'


def _ui(rows):
    from streamlit.testing.v1 import AppTest
    source = """
import streamlit as st
from inquiry.insights import render
rows = st.session_state['synthetic']
view = st.radio('工作区', ['学习变化', '报告复核'], key='ix_teacher')
if view == '学习变化':
    render(rows)
else:
    code = st.selectbox('查看实验', ['J01','H16'], key='ix_focus')
    status = st.selectbox('筛选状态', ['其他','全部'], key='ix_filter'+code)
    available = [r['id'] for r in rows if r['lesson']==code]
    ref = st.selectbox('选择主报告', available, key='ix_focus_'+code+status)
"""
    app = AppTest.from_string(source, default_timeout=20)
    app.session_state['synthetic'] = rows
    app.run()
    assert not app.exception
    return app


def test_empty_or_archived_has_no_synthetic_results():
    for rows in ([], [report(1, step=1)], [report(2, step=6)]):
        app = _ui(rows)
        assert app.info and not app.get('download_button')
        assert all('PRIVATE' not in c.value for c in app.markdown)


def test_teacher_can_filter_and_open_a_specific_report():
    app = _ui([report(1), report(2, 's1', 'H16'), report(3, 's2', 'H16', 5)])
    assert '虚构演示' in app.get('download_button')[0].label
    app.selectbox(key='ix_changes_lesson').select('H16').run()
    assert not app.exception
    app.selectbox(key='ix_changes_queue').select('全部已交').run()
    assert app.selectbox(key='ix_changes_ref').options[0].startswith('#3')
    app.selectbox(key='ix_changes_ref').select(3).run()
    app.button(key='ix_changes_open').click().run()
    assert not app.exception
    assert app.radio(key='ix_teacher').value == '报告复核'
    assert app.selectbox(key='ix_focus').value == 'H16'
    assert app.selectbox(key='ix_filterH16').value == '全部'
    assert app.selectbox(key='ix_focus_H16全部').value == 3
