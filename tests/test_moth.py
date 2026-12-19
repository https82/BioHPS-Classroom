"""Check the observation design and its hand-off to a classroom report in memory."""
from copy import deepcopy

import pytest

from inquiry import moth, records as db
from inquiry.present import report_html


def selections(seed, counts=((4, 1), (2, 3))):
    """Choose a specified number of dark moths on light and dark bark per round."""
    choices = []
    for i in range(4):
        page = moth.board(seed, i)
        n = counts[i // 2][0 if page['light'] else 1]
        dark = [j for j, s in enumerate(page['spots']) if not s['pale']]
        pale = [j for j, s in enumerate(page['spots']) if s['pale']]
        choices.append((dark[:n] + pale[:5 - n])[::-1])
    return choices


def test_reproducible_balanced_panels_and_counterbalanced_order():
    starts = set()
    for seed in [*range(16), 2**31 - 1]:
        pages = [moth.board(seed, i) for i in range(4)]
        a = pages[0]['light']
        starts.add(a)
        assert [p['light'] for p in pages] == [a, not a, not a, a]
        for i, p in enumerate(pages):
            assert p == moth.board(seed, i)
            assert type(p['light']) is bool
            spots = p['spots']
            assert len(spots) == len({(s['x'], s['y']) for s in spots}) == 16
            assert all(0 <= s['x'] <= 900 and 0 <= s['y'] <= 600 for s in spots)
            assert all(type(s['pale']) is bool for s in spots)
            assert sum(s['pale'] for s in spots) == 8
            central = sorted(spots, key=lambda s: (s['x']-450)**2 + (s['y']-300)**2)[:8]
            assert sum(s['pale'] for s in central) == 4
            assert all((s['x'] - t['x'])**2 + (s['y'] - t['y'])**2 >= 125**2
                       for j, s in enumerate(spots) for t in spots[:j])
            swapped = {(s['x'], s['y'], s['angle']): not s['pale'] for s in spots}
            assert swapped == {(s['x'], s['y'], s['angle']): s['pale']
                               for s in pages[3 - i]['spots']}
    assert starts == {True, False}


def test_invalid_panels():
    for seed in (True, -1, 2**31, 1.0, '1', None):
        with pytest.raises(ValueError):
            moth.board(seed, 0)
    for index in (False, -1, 4, 2.0, '1', None):
        with pytest.raises(ValueError):
            moth.board(0, index)


@pytest.mark.parametrize('counts', [
    ((5, 0), (0, 5)), ((3, 3), (2, 2)), ((4, 2), (3, 0)), ((2, 4), (0, 1))
])
def test_results_keep_both_rounds_including_ties_and_reversals(counts):
    for seed in (0, 1):
        picks = selections(seed, counts)
        before = deepcopy(picks)
        data = moth.result(seed, picks)
        assert picks == before == data['picks']
        assert data['seed'] == seed
        assert [(r['light'], r['dark'], r['delta']) for r in data['rounds']] == [
            (a, b, a - b) for a, b in counts]
        assert data['boards'] == [moth.board(seed, i) for i in range(4)]
        light, dark = moth.evidence(data)
        for i, (a, b) in enumerate(counts):
            label = ('第一轮', '第二轮')[i]
            assert '浅底' in light and f'{label}{a}深{5-a}浅' in light
            assert '深底' in dark and f'{label}{b}深{5-b}浅' in dark


def test_guidance_and_replay_reflect_actual_rounds_not_an_expected_direction():
    for counts, expected in [
        (((5, 0), (0, 5)), '方向相反'),
        (((3, 3), (2, 2)), '都没有差值'),
        (((2, 2), (4, 1)), '只有一轮'),
        (((4, 1), (3, 0)), '都是浅底'),
        (((2, 4), (0, 1)), '都是深底'),
    ]:
        data = moth.result(3, selections(3, counts))
        title, prompt = moth.finding(data)
        assert expected in title and prompt
        lines = dict(moth.lines(data))
        assert moth.LIMIT in lines.values()
        for i, (page, ids) in enumerate(zip(data['boards'], data['picks']), 1):
            order = next(v for k, v in lines.items() if k.startswith(f'图 {i} ·'))
            assert order.split(' → ') == [
                ('浅' if page['spots'][j]['pale'] else '深') + f'#{j+1}' for j in ids]


def test_all_panels_must_supply_five_distinct_in_range_integer_indices():
    valid = selections(8)
    for invalid in [None, [], valid[:3], valid + valid[:1]]:
        with pytest.raises(ValueError):
            moth.result(8, invalid)
    for panel in [None, [], list(range(4)), list(range(6)), [0, 1, 2, 3, 3],
                  *[[0, 1, 2, 3, bad] for bad in (-1, 16, True, 4.0, '4', [4])]]:
        with pytest.raises(ValueError):
            moth.result(8, valid[:3] + [panel])


@pytest.mark.parametrize('code', ['J46', 'H18'])
def test_report_preserves_order_references_visibility_and_original_prediction(code):
    cache = {}
    picks = selections(10)
    with db.rehearsal(cache):
        ref = db.predict('s1', code, 2, '先比较两种背景')
        db.observe('s1', ref, '自填观察（未经核实） · 先前的记录')
        start = len(db.pool(db.reports('s1')[0]))
        moth.record('s1', ref, 10, picks)
        row, = db.reports('s1')
        assert row['step'] == 1 and row['data']['pre'] == 2
        assert row['data']['moth']['picks'] == picks
        assert row['data']['moth']['numbers'] == [start + 1, start + 2]
        assert len(row['data']['trials']) == 3
        pair = db.pool(row)[start:]
        assert len(set(pair)) == len(pair) == 2
        assert all(t.startswith('模拟汇总 · ') for t in pair)
        private = db.teacher_copy([row], ['s1'])[0]['data']
        assert not {'moth', 'trials', 'prediction'} & private.keys()
        with pytest.raises(ValueError):
            moth.record('s1', ref, 11, selections(11))
        assert db.reports('s1') == [row]
        db.conclude('s1', ref, [start, start + 1], 2, '两轮方向相反', '一位观察者')
    with db.rehearsal(cache):
        visible, = db.teacher_copy(db.reports(), ['s1'])
        assert not db.teacher_copy(db.reports(), ['s2'])
        assert visible['data']['moth'] == row['data']['moth']
        assert visible['data']['evidence'] == pair
        assert visible['data']['evidence_numbers'] == [start + 1, start + 2]
        html = report_html(visible).decode()
        assert all(t in html for t in pair)


def test_wrong_learner_lesson_phase_or_version_and_invalid_input_do_not_write():
    with db.rehearsal({}):
        db.assign('J46', ['s1'], '等待初判')
        assigned = db.reports('s1')[0]['id']
        other = db.predict('s1', 'J01', 0, '')
        current = db.predict('s1', 'H18', 0, '')
        submitted = db.predict('s2', 'J46', 1, '')
        db.conclude('s2', submitted, [0, 1], 2, '需要进一步研究', '尚无重复')
        outdated = db.predict('s3', 'H18', 2, '')
        with db.database() as con:
            con.execute("UPDATE inquiry_reports SET version='old' WHERE id=?", (outdated,))
        before = db.reports()
        picks = selections(7)
        for sid, ref in [('s1', assigned), ('s1', other), ('s2', current),
                         ('s2', submitted), ('s3', outdated)]:
            with pytest.raises(ValueError):
                moth.record(sid, ref, 7, picks)
        with pytest.raises(ValueError):
            moth.record('s1', current, -1, picks)
        with pytest.raises(ValueError):
            moth.record('s1', current, 7, picks[:-1] + [[0] * 5])
        assert db.reports() == before


@pytest.mark.parametrize('existing', [18, 19, 20])
def test_pair_reserves_two_slots_atomically(existing):
    with db.rehearsal({}):
        ref = db.predict('s1', 'J46', 2, '')
        for n in range(existing):
            db.observe('s1', ref, f'自填观察（未经核实） · 第 {n + 1} 次')
        before, = db.reports()
        if existing == 18:
            moth.record('s1', ref, 5, selections(5))
            trials = db.reports()[0]['data']['trials']
            assert trials[:18] == before['data']['trials']
            assert len(trials) == 20
        else:
            with pytest.raises(ValueError):
                moth.record('s1', ref, 5, selections(5))
            assert db.reports() == [before]
