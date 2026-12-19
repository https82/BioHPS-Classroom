import copy
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pytest
import demo_store
from inquiry import archive as a, bridge as b, bridge_trial as trial, bridge_print, records


EXPECTED = [96,34.54,36,62.5,7,4,25,-16,80,2.5,3,-.06,84,45,65,12,20,1.33,
            25,6,6,75,480,46,1,5,15,40,-10,96,30,43.75,51.2,1,1.4,6]
ALL = [(t,i) for t in range(1,13) for i in range(3)]
ROSTER = trial.ROSTER


@pytest.fixture
def seeded(tmp_path,monkeypatch):
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS',raising=False)
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'demo.sqlite'))
    demo_store.initialize()
    trial.seed()
    return b.groups(a.classroom(ROSTER))


def send(group,slot=0):
    return b.issue(ROSTER,'s1',5,[r['id'] for r in group],b.signature(group),slot,'教师私有理由')


@pytest.mark.parametrize('t,i',ALL)
def test_card(t,i):
    m=b.materials(t)[i]
    assert set(m)==set('title context data ask formula unit explain anchor'.split())
    assert 2<=len(m['data'])<=6 and all(m.values())
    checked=a.calculation(m,m['formula'])
    assert checked['issue']=='已复核' and len(checked['letters'])>=2
    assert float(checked['value'])==EXPECTED[(t-1)*3+i]
    assert m['title'] not in {c['title'] for c in a.cases().values()}


def test_print_sets():
    student=bridge_print.papers(ALL).decode()
    teacher=bridge_print.papers(ALL,True).decode()
    titles={b.materials(t)[i]['title'] for t,i in ALL}
    assert len(titles)==36 and student.count('<section>')==teacher.count('<section>')==36
    for t,i in ALL:
        m=b.materials(t)[i]
        assert m['title'] in student and m['anchor'] not in student and m['anchor'] in teacher
    assert '核对式' not in student and '关联研读' not in student
    m=b.materials(9)[2]
    assert a.calculation(m,'100*((16+B)-(16+C))/A')['issue']=='已复核'


def test_recurring_and_unknown(seeded):
    corrected,open_cases,first=[seeded[sid,5] for sid in ROSTER]
    assert b.profile(corrected)['revised']==[2,0]
    assert b.profile(open_cases)['recurring']==[0]
    assert b.profile(open_cases)['open']==[1,1]
    assert b.profile(first)['recurring']==[]
    for r in first:
        r['data']['judge']['choice']=3
    assert b.profile(first)['recurring']==[]
    for r in first:
        r['data']['tag']=a.TAGS[3]
    assert b.profile(first)['recurring']==[2]
    for r in open_cases:
        r['data']['work'][0][0]['issue']='取数不同'
    assert b.profile(open_cases)['hits']==[2,0,0]


def test_order_latest_without_draft_or_superseded_material(seeded):
    x,y=seeded['s1',5]
    x['data']['submitted']='2026-01-03'
    y['data']['submitted']='2026-01-01'
    y['updated']='2027-02-02'
    other=copy.deepcopy(y)
    other.update(id=99,revision=0,phase='start',data={})
    assert b.groups([x,y,other])['s1',5]==[y,x]
    redo=copy.deepcopy(x)
    redo['id']=50
    assert b.groups([redo,x,y,other])['s1',5]==[y,redo]
    redo['data']['case']['title']='旧版内容'
    assert b.groups([x,y,other,redo])['s1',5]==[y]
    assert b.groups([other])=={}


def test_wrong_record_and_changed_record(seeded):
    g=seeded['s1',5]
    for ids in ([g[0]['id']]*2,[g[0]['id'],seeded['s2',5][1]['id']],[False,2]):
        with pytest.raises(ValueError):
            b.issue(ROSTER,'s1',5,ids,b.signature(g),0,'不应发送')
    a.feedback(ROSTER,g[0]['id'],g[0]['revision'],'submitted',prompt='核对分母')
    with pytest.raises(ValueError):
        send(g)
    assert not b.classroom(ROSTER)


def test_student_visibility_snapshot_and_repeat(seeded):
    g=seeded['s1',5]
    ref=send(g)
    saved=b.classroom(ROSTER)[0]['data']['evidence']
    a.feedback(ROSTER,g[0]['id'],g[0]['revision'],'submitted',prompt='新追问')
    assert saved==b.classroom(ROSTER)[0]['data']['evidence']
    assert not b.classroom(['s2']) and not b.personal('s2')
    for sid,formula in [('s2','A+B'),('s1','A/0'),('s1','C**2'),('s1','open(A)')]:
        with pytest.raises(ValueError):
            b.respond(sid,ref,formula,'说明','限度')
    d=b.personal('s1')[0]['data']
    assert not {'decision','digest','evidence','ai'}&set(d)
    assert not {'anchor','formula'}&set(d['card'])
    with pytest.raises(ValueError):
        b.review(ROSTER,ref,0,'太早')
    b.respond('s1',ref,'100*(B-C)/B','<script>虚构文本</script>','同一根枝条')
    assert b.personal('s1')[0]['data']['work']=={'formula':'100*(B-C)/B'}
    with pytest.raises(ValueError):
        b.respond('s1',ref,'A+B','二次提交','限定')
    with pytest.raises(ValueError):
        b.review(['s2'],ref,0,'无权')
    with pytest.raises(ValueError):
        bridge_print.sheet(b.classroom(ROSTER)[0])
    b.review(ROSTER,ref,0,'反馈原文已确认')
    with pytest.raises(ValueError):
        b.review(ROSTER,ref,0,'重复')
    assert b.personal('s1')[0]['data']['card']['anchor']
    with pytest.raises(ValueError):
        bridge_print.sheet(b.personal('s1')[0])
    report=bridge_print.sheet(b.classroom(ROSTER)[0],True).decode()
    assert '虚构试讲' in report and '&lt;script&gt;' in report and '<script>' not in report
    assert not any(x in b.summary_csv(b.classroom(ROSTER)).decode('utf8')
                   for x in ('虚构文本','教师私有理由','反馈原文已确认'))
    current=b.groups(a.classroom(ROSTER))['s1',5]
    with pytest.raises(ValueError):
        send(current)
    assert send(current,1)>ref
    assert not b.available(b.classroom(ROSTER),'s1',5)


def test_paper_exposure_guard_and_reset(seeded):
    group=seeded['s1',5]
    with pytest.raises(ValueError):
        b.mark(ROSTER,['s1','s5'],5,1,True)
    assert not b.seen(ROSTER)
    b.mark(ROSTER,['s1','s2'],5,0,True)
    assert b.seen(['s1'])=={('s1',5,0)}
    assert set(b.available([],'s1',5,b.seen(ROSTER)))=={1,2}
    with pytest.raises(ValueError):
        send(group)
    b.mark(ROSTER,['s1'],5,0,False)
    assert send(group)
    demo_store.reset_demo(confirmed=True)
    assert not b.seen(ROSTER) and not b.classroom(ROSTER) and not a.classroom(ROSTER)


def test_concurrent_teacher_assignment(seeded):
    barrier=Barrier(2)
    def assign(i):
        barrier.wait(timeout=10)
        try:return send(seeded['s1',5],i)
        except ValueError:return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(bool(x) for x in pool.map(assign,[0,1]))==1
    assert len(b.classroom(ROSTER))==1


def test_isolated_trial(tmp_path,monkeypatch):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'empty.sqlite'))
    cache={}
    with trial.trial(cache):
        assert records.in_rehearsal()
        send(b.groups(a.classroom(ROSTER))['s1',5])
    with trial.trial({}):
        assert not b.classroom(ROSTER)
    with trial.trial(cache):
        assert len(b.classroom(ROSTER))==1
    assert not records.in_rehearsal() and not (tmp_path/'empty.sqlite').exists()
