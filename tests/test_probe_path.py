"""Fictional, single-class records. No real classroom is opened."""
import csv
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from io import StringIO

import pytest

from inquiry import probe, probe_path as path, probe_stats, records
from inquiry.catalog import lessons


START = datetime(2026, 1, 16, 5, tzinfo=timezone.utc)
CODE = 'J46'


def stamp(minutes):
    return (START + timedelta(minutes=minutes)).isoformat()


def lesson(n=1):
    version = lessons()[CODE].version
    run = dict(code=CODE, phase='closed', ref=13, version=version, mode='screen',
               pre_sealed=stamp(0), finished=stamp(45), rows=[], repeated=['s1'])
    reports = []
    for i in range(1, n+1):
        sid, ref = f's{i}', 987650+i
        run['rows'].append(dict(student=sid, first='AB'[i%2], report=ref,
                                pre=dict(at=stamp(-1), text='private', marks=[True, False, True]),
                                post=dict(at=stamp(1485), marks=[True, True, False])))
        data = dict(submitted=stamp(8), published=stamp(12), replied=stamp(18), closed=stamp(24),
                    prompt='私人问题', reply='私人答复', rubric=[False]*3, rubric_confirmed=True)
        reports.append(dict(student=sid, id=ref, lesson=CODE, version=version, step=5, data=data))
    return run, reports


def test_every_group_counts_only_independent_judgements_and_preserves_inputs():
    run, reports = lesson(6)
    run['rows'][1]['post']['marks'] = None
    run['rows'][2].pop('report')
    reports[3]['data']['submitted'] = stamp(46)
    reports[4]['data']['replied'] = stamp(50)
    reports[5]['data']['closed'] = stamp(51)
    before = deepcopy((run, reports))
    result = path.summarize(run, reversed(reports))
    assert result.counts == (6, 5, 3, 2, 1)
    assert result.groups[0] == probe_stats.summarize(run['rows'], run=run).total
    assert sum(result.gaps.values()) == 4
    for group in result.groups:
        n = group.paired
        assert group.counts == ({(True, True): n}, {(False, True): n}, {(True, False): n})
        assert group.paired_repeated == 1
    assert (run, reports) == before
    out = path.aggregate_csv(result).decode('utf-8-sig')
    for token in ('s1', '私人', 'private', '2026', '98765'):
        assert token not in out + path._chart(result) + repr(result)
    rows = list(csv.DictReader(StringIO(out)))
    assert [r['人数'] for r in rows] == ['5','3','2','1']
    assert rows[-1]['边界仅第一次达到'] == '1'
    assert all('不能' in r['解读限制'] and '课堂结束' in r['计数规则'] for r in rows)


@pytest.mark.parametrize('change', [
    dict(student='s2'), dict(id=987652), dict(id=True), dict(step=6),
    dict(version='old'), dict(lesson='H18'), dict(step=1), dict(data={}),
])
def test_only_the_assigned_report_can_qualify(change):
    run, reports = lesson()
    reports[0].update(change)
    assert path.summarize(run, reports).counts == (1,1,0,0,0)


@pytest.mark.parametrize('change,depth', [
    (dict(rehearsal=True), 0), (dict(submitted=stamp(-1)), 0),
    (dict(submitted=stamp(46)), 0), (dict(submitted='bad'), 0),
    (dict(published=stamp(5)), 1), (dict(replied=stamp(11)), 1),
    (dict(prompt=''), 1), (dict(reply=''), 1),
    (dict(closed=stamp(17)), 2), (dict(closed=stamp(46)), 2),
    (dict(rubric_confirmed=False), 2), (dict(rubric=[True,False,0]), 2),
    (dict(closed=stamp(45), submitted=stamp(0)), 3),
])
def test_events_must_be_in_order_within_the_lesson(change, depth):
    run, reports = lesson()
    reports[0]['data'].update(change)
    assert path.summarize(run, reports).counts == (1,1) + (1,)*depth + (0,)*(3-depth)


def test_repeated_and_ambiguous_links_excluded_even_if_one_copy_is_good():
    run, reports = lesson(4)
    run['rows'].append(deepcopy(run['rows'][1]))
    run['rows'][2]['report'] = run['rows'][3]['report']
    reports.append(deepcopy(reports[0]))
    assert path.summarize(run, reports).counts == (4,3,0,0,0)
    assert path.summarize(run, reports).groups[0].excluded['座号重复'] == 1
    run, reports = lesson()
    reports.append(dict(reports[0], id=987652))
    reports[0]['data'] = {}
    assert path.summarize(run, reports).counts == (1,1,0,0,0)


def test_paper_uses_registered_collection_time_and_valid_paired_eligibility():
    run, reports = lesson()
    run.update(mode='paper', pre_paper=stamp(-1), pre_sealed=stamp(36))
    reports[0]['data']['submitted'] = '2026-01-16T13:00:00+08:00'
    assert path.summarize(run, reports).counts == (1,1,1,1,1)
    run['pre_paper'] = stamp(-2)
    assert path.summarize(run, reports).counts == (1,1,0,0,0)
    run['rows'][0]['post']['at'] = stamp(1484)
    assert path.summarize(run, reports).counts == (1,0,0,0,0)
    run['phase'] = 'review'
    with pytest.raises(ValueError):
        path.summarize(run, reports)
    assert path.render(run, reports) is None


def test_real_binding_in_isolated_class_and_late_actions_cannot_rewrite_the_path(tmp_path, monkeypatch):
    monkeypatch.setenv('BIOHPS_DEMO_DB', str(tmp_path/'isolated.sqlite'))
    records.initialize()
    clock = [START]
    monkeypatch.setattr(probe, 'now', lambda: clock[0])
    monkeypatch.setattr(records, '_now', lambda: clock[0].isoformat())
    roster = {'s1':'示例'}

    def current():
        return probe.teacher_runs(roster)[0]

    def lease():
        return ref, current()['revision'], roster

    ref = probe.create(CODE, roster, ['s1'], 'screen')
    probe.submit('s1', ref, 'pre', '独立作答')
    probe.collect(*lease(), 'pre', assign=True)
    report = records.predict('s1', CODE, 1, '理由')
    records.conclude('s1', report, [0,1], 0, '解释', '界限')
    records.publish(report, '进一步说明', '还需追问')
    records.respond('s1', report, '学生回复')
    clock[0] += timedelta(minutes=35)
    probe.finish_lesson(*lease())
    clock[0] += timedelta(hours=25)
    probe.submit('s1', ref, 'post', '隔日作答')
    probe.collect(*lease(), 'post')
    for ticket in probe.stack(current()):
        probe.grade(*lease(), ticket, [False, True, False])
    probe.close(*lease())
    reports = records.teacher_copy(records.reports(), roster)
    assert path.summarize(current(), reports).counts == (1,1,1,1,0)
    records.assess(report, [True]*3, '课后才评')
    assert path.summarize(current(), records.teacher_copy(records.reports(), roster)).counts == (1,1,1,1,0)
