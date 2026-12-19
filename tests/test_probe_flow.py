"""All examples use synthetic seats, an isolated database and a simulated clock."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import json

import pytest

from inquiry import probe as p, probe_stats as stats, records
from inquiry.workbook import workbook, LESSONS
from inquiry.practice import FOCUS


ROSTER = {f's{i}': f'{i:02d}号' for i in range(1, 61)}
START = datetime(2026, 12, 15, 9, 30, 20, tzinfo=p.LOCAL)
MARKS = [True, False, True]


def test_download_follows_workbook_template_changes(monkeypatch):
    from pathlib import Path
    from inquiry.field_room import portable
    initial = workbook()
    bundle = portable()
    read = Path.read_text

    def updated(path, *args, **kwargs):
        text = read(path, *args, **kwargs)
        return text + '<!-- revision -->' if path.name == 'workbook.html' else text

    monkeypatch.setattr(Path, 'read_text', updated)
    assert workbook() == initial + b'<!-- revision -->'
    assert portable() != bundle


@pytest.fixture
def clock(monkeypatch, tmp_path):
    monkeypatch.setenv('BIOHPS_DEMO_DB', str(tmp_path/'pilot.sqlite'))
    records.initialize()
    t = [START]
    monkeypatch.setattr(p, 'now', lambda: t[0])
    return t


def run():
    return p.teacher_runs(ROSTER)[0]


def lease():
    r = run()
    return r['ref'], r['revision'], ROSTER


@pytest.mark.parametrize('code', p.PROBES)
def test_counterbalance_and_frozen_content(clock, code, monkeypatch):
    p.create(code, ROSTER, list(ROSTER)[:-1], 'screen')
    data = run()
    assert sum(r['first']=='A' for r in data['rows']) == 30
    assert len({t for r in data['rows'] for t in r['tickets'].values()}) == 118
    assert not p.tasks('s60')
    a, b = data['cases']['A'], data['cases']['B']
    before = p.tasks('s1')[0]
    assert (a['context'] in before.values()) != (b['context'] in before.values())
    assert set(before) == {'context','question','phase','code','ref'}
    monkeypatch.setitem(p.PROBES[code]['A'], 'context', 'changed')
    monkeypatch.setitem(p.PROBES[code]['B'], 'context', 'changed')
    assert p.tasks('s1')[0] == before
    with pytest.raises(ValueError):
        p.create(code, ROSTER, ['s1'], 'paper')
    p.close(*lease(), abort=True)
    assert not p.tasks('s1')
    p.create(code, ROSTER, ['s1','s60'], 'paper')
    assert run()['repeated'] == ['s1']


@pytest.mark.parametrize('bad', (['s1','s1'], [], ['teacher'], ['s61'], [None], 's1'))
def test_invitation_checks(clock, bad):
    with pytest.raises(ValueError):
        p.create('J01', ROSTER, bad, 'paper')
    assert not p.teacher_runs(ROSTER)


def test_student_scope_and_same_seat_concurrency(clock):
    ref = p.create('J01', ROSTER, ['s1', 's2'], 'screen')
    stale = lease()
    with pytest.raises(ValueError):
        p.teacher_runs({'s1'})
    for sid, part, text in [('s3','pre','other'), ('s1','post','early'), ('s1','pre','   '),
                            ('s2','pre','x'*801), ('s1','lesson','bad part')]:
        with pytest.raises(ValueError):
            p.submit(sid, ref, part, text)
    def attempt(i):
        try:
            p.submit('s1', ref, 'pre', f'first {i}')
            return 1
        except ValueError:
            return 0
    with ThreadPoolExecutor(max_workers=4) as workers:
        assert sum(workers.map(attempt, range(5))) == 1
    assert 'first ' not in str(p.tasks('s2'))
    with pytest.raises(ValueError):
        p.collect(*stale, 'pre', assign=True)
    assert not records.reports()
    records.assign('J01',['s1'],'已存在任务')
    p.collect(*lease(), 'pre', assign=True)
    assert len(records.reports()) == 2 and run()['rows'][0]['existing']
    assert records.reports('s1')[0]['data']['instruction'] == '已存在任务'
    with pytest.raises(ValueError):
        p.submit('s2', ref, 'pre', 'late')
    with pytest.raises(ValueError):
        p.finish_lesson(*lease(), START)
    clock[0] += timedelta(minutes=40)
    p.finish_lesson(*lease())
    clock[0] += p.DELAY - timedelta(seconds=1)
    assert all('context' not in t for t in p.tasks('s1'))
    with pytest.raises(ValueError):
        p.submit('s1', ref, 'post', 'too early')
    clock[0] += timedelta(seconds=1)
    assert p.tasks('s1')[0]['phase'] == 'post'
    p.submit('s1', ref, 'post', 'independent')
    p.submit('s2', ref, 'post', 'second only')
    assert not p.stack(run())
    p.collect(*lease(), 'post')
    queue = p.stack(run())
    assert len(queue) == 3
    assert all(set(x)=={'text','marks','form'} for x in queue.values())
    ticket = next(k for k,v in queue.items() if v['text']=='independent')
    for bad in [None, [], [False,False], [True,True,0], ['是']*3, [False,None,True]]:
        with pytest.raises(ValueError):
            p.grade(*lease(), ticket, bad)
    unused = run()['rows'][1]['tickets']['pre']
    with pytest.raises(ValueError):
        p.grade(*lease(), unused, MARKS)
    v = lease()
    p.grade(*v, ticket, MARKS)
    with pytest.raises(ValueError):
        p.grade(*v, ticket, [True]*3)
    p.grade(*lease(), ticket, [True]*3)
    assert run()['rows'][0]['post']['history'][0]['marks']==MARKS
    assert 'results' not in p.tasks('s1')[0]
    for label in p.stack(run()):
        p.grade(*lease(), label, MARKS)
    p.close(*lease())
    with pytest.raises(ValueError):
        p.grade(*lease(), ticket, MARKS)
    assert 'independent' in str(p.tasks('s1')) and 'independent' not in str(p.tasks('s2'))
    assert all(k not in str(p.tasks('s1')) for k in ['second only', 'checks', 'tickets', 'history'])
    total=stats.summarize(run()['rows'], run=run()).total
    assert (total.invited,total.pre,total.post,total.paired) == (2,1,2,1)


def test_class_paper_missing_and_late(clock):
    ref = p.create('H24', ROSTER, list(ROSTER), 'paper')
    assert not p.tasks('s1')
    with pytest.raises(ValueError):
        p.submit('s1', ref, 'pre', 'false receipt')
    for bad in [None, START.replace(tzinfo=None), START-timedelta(minutes=1), START+timedelta(seconds=1)]:
        with pytest.raises(ValueError):
            p.collect(*lease(), 'pre', ['s1'], bad)
    p.collect(*lease(), 'pre', list(ROSTER)[:-2], START)
    clock[0] += timedelta(hours=1)
    with pytest.raises(ValueError):
        p.finish_lesson(*lease(), START-timedelta(minutes=1))
    end = clock[0]
    p.finish_lesson(*lease(), end)
    clock[0] += timedelta(hours=25)
    with pytest.raises(ValueError):
        p.collect(*lease(), 'post', ['s1'], clock[0])
    with pytest.raises(ValueError):
        p.open_paper(*lease(), end + p.DELAY - timedelta(seconds=1))
    opened = clock[0]
    p.open_paper(*lease(), opened)
    clock[0] += timedelta(minutes=10)
    with pytest.raises(ValueError):
        p.open_paper(*lease(), clock[0])
    with pytest.raises(ValueError):
        p.collect(*lease(), 'post', ['s1'], clock[0])
    p.collect(*lease(), 'post', list(ROSTER)[1:-1], opened)
    assert len(p.stack(run())) == 116
    for ticket in list(p.stack(run())):
        p.grade(*lease(), ticket, MARKS)
    p.close(*lease())
    summary=stats.summarize(run()['rows'],run=run())
    assert (summary.total.invited, summary.total.pre, summary.total.post, summary.total.paired) == (60,58,58,57)
    assert sorted(summary.total.excluded.values()) == [1,1,1]
    assert 'text' not in run()['rows'][1]['post']
    assert summary.total.counts[1][False,False] == 57


@pytest.mark.parametrize('code', LESSONS)
@pytest.mark.parametrize('focus', FOCUS)
def test_practice_link_has_no_independent_answers(code, focus):
    sheet=workbook(code,focus).decode()
    assert 'let code='+json.dumps(code)+',idx='+str(list(FOCUS).index(focus))+';' in sheet
    assert all(case['context'] not in sheet and all(c not in sheet for c in case['checks'])
               for pair in p.PROBES.values() for case in pair.values())
