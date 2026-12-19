"""The teacher panel reports people and paired observations, never individual IDs."""
from copy import deepcopy

import pytest

from inquiry import moth, moth_class as cohort, records as db
from inquiry.catalog import lessons


def _report(ref, sid, a=2, b=-2, code='J46', step=2):
    rounds = [dict(light=max(x, 0), dark=max(-x, 0), delta=x) for x in (a, b)]
    return dict(id=ref, student=sid, lesson=code, version=lessons()[code].version, step=step,
                data=dict(submitted='2026-12-10', moth=dict(version=1, rounds=rounds)))


def test_each_pair_remains_visible_in_both_margins_and_transition_counts():
    pairs = [(5, -5), (5, -5), (-2, 1), (0, 0), (0, 3), (-2, 0), (-1, -4), (2, 5)]
    rows = [_report(i, 's'+str(i), a, b, step=2+i%4) for i, (a, b) in enumerate(pairs, 1)]
    before = deepcopy(rows)
    stats = cohort.summarize(rows, 'J46')
    assert rows == before
    assert stats['n'] == 8 and stats['pairs'][5, -5] == 2
    assert stats['rounds'][0] == {5: 2, -2: 2, 0: 2, -1: 1, 2: 1}
    assert stats['rounds'][1] == {-5: 2, 1: 1, 0: 2, 3: 1, -4: 1, 5: 1}
    assert stats['directions'] == {'方向反转': 3, '两轮均为零': 1, '一轮为零': 2, '两轮均为负': 1, '两轮均为正': 1}
    chart = cohort._chart(stats)
    assert '+5 → -5　2 人' in chart and '0 → 0　1 人' in chart
    assert '方向反转' in cohort.question(stats, 'J46')


@pytest.mark.parametrize('code', ['J46', 'H18'])
def test_latest_eligible_report_ignores_rehearsal_drafts_old_versions_and_other_lessons(code):
    old = _report(1, 's901', 1, 2, code, 5)
    old['updated'] = '2030-01-01'
    latest = _report(2, 's901', 0, -1, code)
    other = 'J46' if code == 'H18' else 'H18'
    rows = [old, latest, _report(3, 's901', code=other), _report(4, 's902', code=code, step=1),
            _report(5, 's902', code=code, step=6), dict(_report(6, 's902', code=code), version='old')]
    trial = _report(7, 's901', code=code)
    trial['data']['rehearsal'] = True
    no_game = _report(8, 's901', code=code)
    no_game['data'].pop('moth')
    not_sent = _report(9, 's902', code=code)
    not_sent['data'].pop('submitted')
    rows += [trial, no_game, not_sent]
    stats = cohort.summarize(rows, code)
    assert stats == cohort.summarize(reversed(rows), code)
    assert stats['n'] == 1 and stats['pairs'] == {(0, -1): 1}
    assert 's901' not in repr(stats) + cohort._chart(stats)
    assert 's902' not in repr(stats) + cohort._chart(stats)
    assert not cohort.summarize([_report(1, 's1', code='J01')], 'J01')['n']
    assert ('遗传' if code == 'H18' else '零') in cohort.question(stats, code)


def test_damaged_or_incomplete_rounds_do_not_count_as_zero_or_displace_a_valid_pair():
    rows = [_report(1, 's1', 5, 5)]
    for idx, invalid in enumerate([None, {}, {'version': 1, 'rounds': []}, {'version': 2, 'rounds': []},
                                   *[dict(version=1, rounds=[r, r]) for r in (
                                       {}, None, dict(light=6, dark=5, delta=1),
                                       dict(light=4, dark=0, delta=-4), dict(light=1, dark=0, delta=True))]], 2):
        damaged = _report(idx, 's1')
        damaged['data']['moth'] = invalid
        rows.append(damaged)
    assert not cohort.summarize(rows[1:], 'J46')['n']
    assert cohort.summarize(rows, 'J46')['pairs'] == {(5, 5): 1}
    assert cohort.render(rows[1:], 'J46') is None


def test_screen_counts_from_the_observation_model_feed_the_teacher_panel():
    observation = moth.result(45, [[0, 1, 2, 3, 4] for _ in range(4)])
    row = _report(10, 's1')
    row['data']['moth'] = observation
    expected = tuple(r['delta'] for r in observation['rounds'])
    chosen = db.teacher_copy([row, _report(11, 's2')], ['s1'])
    assert cohort.summarize(chosen, 'J46')['pairs'] == {expected: 1}
