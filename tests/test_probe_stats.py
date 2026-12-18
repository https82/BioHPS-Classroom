"""Entirely fictional invitation lists. Never access a classroom database."""
import csv
import io
from copy import deepcopy
from itertools import product

import pytest

from inquiry import probe_stats as stats


def seat(n, first='A', pre=(False, True, False), post=(True, False, False)):
    return {
        'student': f's{n}', 'first': first,
        'pre': {'at': '2026-12-15T03:00:00+00:00', 'marks': pre, 'text': '=PRIVATE()'},
        'post': {'at': '2026-12-16T03:00:00Z', 'marks': post, 'text': '<script>私人原话</script>'},
        'tickets': {'pre': '87931', 'post': '98711'}, 'report': 7654321,
    }


def test_every_mark_pattern_and_order_counts_once_per_dimension():
    rows = [seat(i + 1, 'AB'[i % 2], list(marks[:3]), list(marks[3:]))
            for i, marks in enumerate(product((True, False), repeat=6))]
    before = deepcopy(rows)
    summary = stats.summarize(iter(rows))
    assert rows == before and summary == stats.summarize(reversed(rows))
    total = summary.total
    assert total.invited == total.pre == total.post == total.paired == 64
    assert not total.excluded
    for i, counter in enumerate(total.counts):
        assert counter == {pair: 16 for pair in stats.TRANSITIONS}
        assert counter == summary.by_first['A'].counts[i] + summary.by_first['B'].counts[i]
    for group in summary.by_first.values():
        assert group.paired == 32
        assert all(sum(counter.values()) == group.paired for counter in group.counts)


def test_absence_and_pending_are_distinct_from_explicit_negative_judgements():
    rows = [seat(1), seat(2, 'B'), seat(3), seat(4, pre=None), seat(5, post=None),
            seat(6, pre=None, post=None), seat(7, 'B', [False]*3, [False]*3)]
    rows[0].update(pre=None, post=None)
    rows[1]['pre'] = None
    rows[2]['post'] = None
    summary = stats.summarize(rows)
    total = summary.total
    assert (total.invited, total.pre, total.post, total.paired) == (7, 5, 5, 1)
    assert total.excluded == {'两次均未答': 1, '只答第一次': 1, '只答第二次': 1,
                              '第一次待评': 1, '第二次待评': 1, '两次均待评': 1}
    assert total.counts == ({(False, False): 1},) * 3
    assert summary.by_first['A'].paired == 0
    assert summary.by_first['B'].paired == 1
    for group in [total, *summary.by_first.values()]:
        assert group.invited == group.paired + sum(group.excluded.values())


@pytest.mark.parametrize(('at', 'reason'), [
    ('2026-12-16T11:00:00+08:00', None),
    ('2026-12-16T10:59:59.999999+08:00', '间隔不足24小时'),
    ('2026-12-15T03:00:00Z', '间隔不足24小时'),
    ('2026-12-15T02:59:59Z', '记录缺项或异常'),
    ('2026-12-17T00:00:00', '记录缺项或异常'),
    ('2026-12-41T00:00:00Z', '记录缺项或异常'),
    (None, '记录缺项或异常'), (12345, '记录缺项或异常'),
])
def test_interval_uses_elapsed_time_not_calendar_date(at, reason):
    row = seat(1)
    row['post']['at'] = at
    total = stats.summarize([row]).total
    assert total.paired == int(reason is None)
    assert total.excluded == ({reason: 1} if reason else {})


@pytest.mark.parametrize('bad', [[True, 0, False], [True, True], [None]*3, '111', 0, {}])
def test_incomplete_or_coerced_rubric_is_never_scored(bad):
    total = stats.summarize([seat(1, pre=bad), seat(2, post=bad)]).total
    assert total.excluded == {'记录缺项或异常': 2}
    assert total.paired == 0


def test_duplicate_seat_is_counted_as_one_invitation_and_never_paired():
    rows = [seat(1), seat(1, 'B'), seat(1), seat(2), seat(3), seat(4), seat(5, first=None),
            seat(6), seat(0), {}, 'text', None]
    del rows[4]['pre']
    del rows[5]['post']['marks']
    rows[7]['pre'] = 'missing'
    summary = stats.summarize(rows)
    assert summary == stats.summarize(reversed(rows))
    assert summary.invalid_rows == 4
    assert summary.total.invited == 6 and summary.total.paired == 1
    assert summary.total.excluded == {'座号重复': 1, '记录缺项或异常': 4}
    assert summary.by_first['A'].paired == 1 and summary.by_first['B'].invited == 0


@pytest.mark.parametrize('demo', [True, False])
def test_export_contains_only_fixed_labels_and_aggregate_counts(demo):
    summary = stats.summarize([seat(999), seat(1, 'B', post=None), seat(2, 'B', [True]*3, [True]*3)])
    text = stats.aggregate_csv(summary, 'J01', demo=demo).decode('utf-8-sig')
    for forbidden in ('s999', '2026-12', 'PRIVATE', 'script', '私人', '87931', '98711', '7654321'):
        assert forbidden not in text and forbidden not in repr(summary)
    headers, *records = list(csv.reader(io.StringIO(text)))
    assert len(records) == 3
    assert all(len(set(headers)) == len(headers) == len(record) for record in records)
    assert not any(v.lstrip().startswith(('=', '+', '-', '@')) for record in records for v in record)
    total, a, b = (dict(zip(headers, row)) for row in records)
    assert total['数据来源'] == ('虚构演示' if demo else '单班试用')
    assert total['实验编号'] == 'J01' and total['配对'] == '2'
    assert a['范围'] == '先 A 后 B' and b['范围'] == '先 B 后 A'
    assert a['证据仅第二次达到'] == a['推理仅第一次达到'] == a['边界两次待完善'] == '1'
    assert b['第二次待评'] == b['证据两次达到'] == '1'
    assert '等值' in total['解读限制'] and '因果' in total['解读限制']
    assert '24小时' in total['配对口径'] and '登记' in total['时间依据']


@pytest.mark.parametrize(('mode', 'label'), [('screen', '机上'), ('paper', '纸笔')])
def test_round_metadata_and_lesson_end_are_checked_without_exporting_identifiers(mode, label):
    rows = [seat(987), seat(1, 'B'), seat(2, 'B')]
    rows[0]['post']['at'] = rows[2]['post']['at'] = '2026-12-16T03:40:00Z'
    run = dict(mode=mode, phase='closed', stopped=True, finished='2026-12-15T03:40:00Z',
               repeated=['s987', 's987', 's1', 's90'], rows=rows)
    summary = stats.summarize(rows, run=run)
    assert summary.total.paired == 2
    assert summary.total.excluded == {'间隔不足24小时': 1}
    assert summary.total.repeated == 2 and summary.total.paired_repeated == 1
    assert summary.by_first['A'].paired_repeated == 1
    assert summary.by_first['B'].paired_repeated == 0
    text = stats.aggregate_csv(summary, 'H24', demo=False).decode('utf-8-sig')
    assert 's987' not in text and '2026-12' not in text
    total = next(csv.DictReader(io.StringIO(text)))
    assert total['本轮状态'] == '提前结束' and total['作答方式'] == label
    assert '未开展' in total['解读限制']
    assert total['受邀中曾受邀同课'] == '2' and total['配对中曾受邀同课'] == '1'
    assert '课堂结束' in total['时间依据']
    assert ('教师登记' in total['时间依据']) == (mode == 'paper')


@pytest.mark.parametrize('bad', [None, 'bad', '2026-12-14T03:40:00Z', '2026-12-17T03:40:00Z'])
def test_missing_or_inconsistent_lesson_end_cannot_authorize_a_pair(bad):
    summary = stats.summarize([seat(1)], run=dict(phase='closed', finished=bad))
    assert summary.total.paired == 0 and summary.total.excluded == {'记录缺项或异常': 1}


def _ui(rows, run=None):
    from streamlit.testing.v1 import AppTest
    source = """
import streamlit as st
from inquiry.probe_stats import render
render(st.session_state['synthetic'], 'H24', demo=False, run=st.session_state['round'])
"""
    app = AppTest.from_string(source, default_timeout=20)
    app.session_state['synthetic'] = rows
    app.session_state['round'] = run
    app.run()
    assert not app.exception
    return app


def test_empty_or_incomplete_never_displays_zero_transition_matrix():
    empty = _ui([])
    assert empty.info and not empty.get('download_button')
    incomplete = _ui([seat(1, pre=None), seat(2), seat(2)])
    assert incomplete.info and incomplete.warning
    assert all('ix-probe-matrix' not in m.value for m in incomplete.markdown)
    assert '单班试用' in incomplete.get('download_button')[0].label


def test_teacher_view_shows_two_orders_without_free_text_or_identifiers():
    run = dict(mode='paper', phase='closed', finished='2026-12-15T03:00:00Z', repeated=['s999'])
    app = _ui([seat(999), seat(2, 'B')], run=run)
    content = '\n'.join(m.value for m in app.markdown)
    assert any('纸笔' in c.value and '正常结束' in c.value and '1 人曾受邀' in c.value for c in app.caption)
    assert content.count('<table ') == 3
    assert '先 A 后 B' in content and '先 B 后 A' in content
    assert all(token not in content for token in ('PRIVATE', 'script', '私人', 's999', '87931'))
    assert len(app.get('download_button')) == 1
