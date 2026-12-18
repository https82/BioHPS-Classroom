"""Cover the published activity catalogue and the full two-role workflow offline."""
import csv
import io
import json
import pytest
import demo_store
from inquiry import records as db
from inquiry import junior_models, senior_models, body_models, nature_models, ecology_models
from inquiry.catalog import ARCHIVE, CRITIQUES, lessons, search
from inquiry.models import SPECS
from inquiry.mentor import suggest
from inquiry.present import report_html

@pytest.fixture
def isolated(monkeypatch,tmp_path):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'fixture.sqlite'))
    demo_store.initialize()
    db.initialize()

def test_complete_directory_and_independent_extensions():
    labs=lessons()
    assert set(labs)=={f'J{i:02}' for i in range(1,65)}|{f'H{i:02}' for i in range(1,47)}
    assert len(SPECS)==82 and set(SPECS).isdisjoint(ARCHIVE)
    assert set(SPECS)|set(CRITIQUES)==set(labs)
    assert sum(x.page!=0 for x in labs.values())==94
    assert len({x.question for x in labs.values()})==len({x.transfer for x in labs.values()})==110
    assert len({s for l in labs.values() for _,s in l.exhibits})==330
    for lab in labs.values():
        assert lab.id in {x.id for x in search(lab.stage,lab.id.lower())}
        if lab.page:
            assert lab.pdf_page==lab.page+3 and lab.source.startswith('https://')
        if lab.id in ARCHIVE:
            claim,a,b,why=CRITIQUES[lab.id]
            assert claim and a!=b and why
    assert 'H16' in {x.id for x in search('高中','孟德尔')}
    assert 'J01' in {x.id for x in search('初中','显微镜')}

@pytest.mark.parametrize('code',list(lessons()))
def test_each_lesson_can_be_assigned_submitted_reviewed_and_retested(isolated,code):
    lab=lessons()[code]
    assert db.assign(code,['s1','s1'],'任务')==1
    assert db.assign(code,['s1'],'重复任务')==0
    assert not db.reports('s2')
    with pytest.raises(ValueError):
        db.predict('s1',code,None,'')
    ref=db.predict('s1',code,1,'初判')
    if lab.archive:
        db.critique('s1',ref,0)
        assert db.reports('s1')[0]['data']['audit']['supported']
        with pytest.raises(ValueError):db.critique('s1',ref,1)
        with pytest.raises(ValueError):db.observe('s1',ref,'无效')
        selected=[0,1]
    else:
        vs=[d.default for d in SPECS[code][1]]
        assert db.record_model('s1',ref,vs)
        assert not db.record_model('s1',ref,vs)
        selected=[0,3]
    with pytest.raises(ValueError):db.conclude('s2',ref,selected,0,'其他人','局限')
    with pytest.raises(ValueError):db.conclude('s1',ref,[0,0],0,'解释','局限')
    db.conclude('s1',ref,selected,0,'理由含有<script>alert()</script>','尚需复核')
    assert demo_store.report()['inquiry_pending']==1
    if lab.archive:
        with pytest.raises(ValueError):suggest(db.reports('s1')[0],lambda *_:pytest.fail('external call'))
    db.publish(ref,lab.transfer,'还需追问')
    with pytest.raises(ValueError):db.publish(ref,'重复','还需追问')
    with pytest.raises(ValueError):db.respond('s2',ref,'不属于我的任务')
    db.respond('s1',ref,'=这条只作为文本')
    db.assess(ref,[True,False,True],'教师评语')
    db.initialize()
    r=db.reports('s1')[0]
    assert r['step']==5 and r['data']['post']==0 and r['data']['pre']==1
    assert r['data']['feedback']=='教师评语' and r['data']['prompt']==lab.transfer
    assert b'<script>' not in report_html(r)
    rows=list(csv.reader(io.StringIO(db.csv_bytes([r]).decode('utf-8-sig'))))
    assert len(rows[0])==len(rows[1]) and "'=这条只作为文本" in rows[1]
    assert not db.reports('s2')
    assert demo_store.report()['inquiry_pending']==0
    demo_store.reset_demo(confirmed=True)
    assert not db.reports()

def test_comparison_and_teacher_check(isolated):
    ref=db.predict('s1','H16',0,'')
    for params in [('Aa × aa',16,55),('Aa × aa',64,55),('Aa × Aa',256,43)]:
        db.record_model('s1',ref,params)
    trials=db.reports('s1')[0]['data']['snapshots']
    assert '只有一项' in db.compare_snapshots(*trials[:2])
    assert '多项设置' in db.compare_snapshots(*trials[-2:])
    db.conclude('s1',ref,[3,5],0,'扩样后这组数据偏离更大','该组不能代表所有样本')
    r=db.reports('s1')[0]
    assert '观察 4 与 6' in report_html(r).decode() and r['data']['evidence_numbers']==[4,6]
    def answer(q):
        def mock(messages,**kwargs):
            user=json.loads(messages[-1]['content'])
            assert 'student' not in user and 'id' not in user
            assert [x['number'] for x in user['evidence']]==[4,6]
            return {'ok':True,'text':json.dumps({'判读':'还需追问','原句':q,'证据号':4,
                '证据原文':'显性 7、隐性 9。','理由':'只解读了本轮','追问':'多轮呢？'})}
        return mock
    with pytest.raises(ValueError): suggest(r,answer('这句并不存在'))
    with pytest.raises(ValueError):suggest(r,answer('这组数据偏离更大'))
    suggestion=suggest(r,answer('扩样后这组数据偏离更大'))
    with pytest.raises(ValueError): db.publish(ref,'新的问题','还需追问',dict(suggestion,id=ref+1))
    db.publish(ref,'新的问题','还需追问',suggestion)
    assert db.reports('s1')[0]['data']['suggestion']['原句']=='扩样后这组数据偏离更大'

def test_stale_course_keeps_old_work_but_can_be_reassigned(isolated):
    ref=db.predict('s1','J01',1,'原有理由')
    with demo_store.database() as con:
        con.execute("UPDATE inquiry_reports SET version='previous' WHERE id=?",(ref,))
    db.initialize()
    assert db.reports('s1')[0]['step']==6
    assert db.assign('J01',['s1'],'新版')==1
    assert db.reports('s1')[1]['data']['reason']=='原有理由'

def test_very_short_input_does_not_call_ai(isolated):
    ref=db.predict('s1','J01',1,'')
    db.conclude('s1',ref,[0,1],0,'背的','不确定')
    with pytest.raises(ValueError,match='很短'):
        suggest(db.reports('s1')[0],lambda *_:pytest.fail('no external call'))
