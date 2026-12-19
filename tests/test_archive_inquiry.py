"""Verify both source-derived and invented investigations, plus classroom isolation."""
import csv
import io
import json
import pytest
from demo_store import reset_demo,initialize
from inquiry import archive as a, archive_coach as coach
from inquiry.archive_tracks import TRACKS,INDEX,next_case


@pytest.fixture
def store(monkeypatch,tmp_path):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'scratch.sqlite'))
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS',raising=False)
    initialize()


def read(sid='s1'):
    return a.personal(sid)[0]


def move(sid='s1',**kw):
    r=read(sid)
    a.advance(sid,r['id'],r['revision'],r['phase'],**kw)


def finish(code='H16'):
    c=a.cases()[code]
    a.begin('s1',code,3,'先核对不同的计算。')
    for i,step in enumerate(c['steps']):
        move(formula='A+1900')
        move(formula=step['formula'])
        if not i:move(choice=3,reason='第一批材料说明一个比例。')
    move(choice=c['best'],weight=2,reason='证据的计算对象发生了变化。',boundary='尚不能推广。')
    move(response='仅限虚构推理。<script>alert(2)</script>')
    return read()


def test_inventory():
    assert len(a.cases())==len(INDEX)==60
    assert sum(len(c.split()) for _,_,c in TRACKS)==60
    assert set(a.cases())==set(INDEX)
    assert sum(not c.get('fiction') for c in a.cases().values())==9
    assert len({c['transfer'] for c in a.cases().values()})==60
    assert len({c['title'] for c in a.cases().values()})==60


@pytest.mark.parametrize('code',a.cases())
def test_complete_case(store,code):
    c=a.cases()[code]
    assert code in a.lessons() and len(c['steps'])==2
    assert len(set(c['positions']))==3 and 0<=c['best']<=2
    for m in c['steps']:
        assert 2<=len(m['data'])<=9
        assert m['url'].startswith('https://')==bool(not c.get('fiction'))
        assert m['cite'] and m['ask'] and m['hint'] and m['why']
        assert a.calculation(m,m['formula'])['issue']=='已复核'
    row=finish(code)
    assert row['phase']=='submitted' and row['revision']==8
    assert a.flags(row)==['重新列式','新证据后改判']
    assert a.classroom(['s2'])==[] and not a.personal('s2')
    assert '<script>' not in a.report(row).decode() and c['anchor'] not in a.report(row).decode()
    export=list(csv.reader(io.StringIO(a.summary_csv([row]).decode('utf-8-sig'))))
    assert len(export[0])==len(export[1]) and 'alert' not in str(export)
    for v in coach.questions(row).values():assert 0<len(v)<=400
    with pytest.raises(ValueError):a.feedback(['s2'],row['id'],8,'submitted',prompt='换人。')
    a.feedback(['s1'],row['id'],8,'submitted',prompt='分母是哪一组？')
    move(reply='它由本轮材料确定。')
    a.feedback(['s1'],row['id'],10,'replied',tag=1,comment='请再核对单位。')
    assert read()['phase']=='done'
    new=a.begin('s1',code,0,'开始下一轮')
    assert new!=row['id'] and len(a.personal('s1'))==2


def test_drafts_and_races(store):
    ref=a.begin('s1','H16',2,'私有草稿')
    assert '私有草稿' not in str(a.classroom(['s1']))
    with pytest.raises(ValueError):a.advance('s2',ref,1,'first',formula='A+B')
    move(formula='A')
    with pytest.raises(ValueError):a.advance('s1',ref,1,'first',formula='A+B')
    move(formula='A')
    assert read()['phase']=='interim' and len(read()['data']['work'][0])==2
    assert '私有草稿' not in str(a.classroom(['s1']))
    reset_demo(confirmed=True)
    assert not a.personal('s1')


@pytest.mark.parametrize('text',['A/0','A/(B-B)','__import__("os")','A**2','2**A','A+1e2','Z+1','A//B','AB','100','A+'*50+'A','-','A(1)','2A'])
def test_bad_expression(text):
    with pytest.raises(ValueError):a.calculation(a.cases()['H16']['steps'][0],text)


def test_math():
    m=dict(data=[['A',2],['B',2]],formula='A+B')
    assert a.calculation(m,'A × B')['issue']=='同数异式'
    assert a.calculation(m,'（b＋a）')['issue']=='已复核'
    assert a.calculation(m,'A*2')['issue']=='取数不同'
    assert a.calculation(m,'A-B')['issue']=='算法不同'
    assert a.calculation(a.cases()['H43']['steps'][0],'100*C/(A-B)')['answer']=='50'


def test_assign_many(store):
    group=INDEX['J01'][3]
    assert a.assign('J01',['s1'],'先读材料')==1
    assert a.assign_many(group,['s1','s1','s2'],'读五次')==9
    assert len(a.classroom(['s1','s2']))==10
    assert next_case('J01',a.personal('s1')) is None
    with pytest.raises(ValueError):a.assign_many(group,['s3','bad'],'事务回滚')
    assert not a.personal('s3')
    assert a.assign_many(group,['s1'],'重发')==0


def test_coach(store,monkeypatch):
    r=finish()
    def model(messages,**opts):
        packet=json.loads(messages[1]['content'])
        assert 's1' not in str(packet) and 'alert' not in str(packet)
        return dict(ok=True,text='{"前句":1,"后句":1,"问题":4}')
    pick=coach.choose(r,model)
    assert coach.verify(r,pick)[2]=='证据边界'
    for bad in [{'前句':True},{'后句':5},{'问题':0},{'ref':-1},{'digest':'old'},{'额外':'消息'}]:
        with pytest.raises(ValueError):coach.verify(r,{**pick,**bad})
    monkeypatch.setenv('BIOHPS_LOCAL_CLASS','1')
    with pytest.raises(ValueError):coach.choose(r,lambda *x:pytest.fail())
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS')
    a.feedback(['s1'],r['id'],8,'submitted',source='证据边界',prompt='你认为呢？',ai=pick)
    assert 'ai' not in read()['data']
    move(reply='不能确定。')
    assert a.classroom(['s1'])[0]['data']['ai']==pick
