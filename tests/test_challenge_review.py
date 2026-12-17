"""Guardrails at the boundary between simulation, AI suggestions and classroom work."""
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
import pytest

from inquiry import records as db, field_lab as field, mendel_lab as pea
from inquiry.sources import SOURCES
from inquiry.showcase import EXAMPLES, seed
from inquiry.review import observations, validate, prompts
from inquiry.mentor import suggest
from inquiry.audit_demo import simulated_suggestion
from inquiry.present import report_html


@pytest.mark.parametrize('code', list(EXAMPLES))
def test_sources_and_commit(code):
    with db.rehearsal({}):
        ref=db.predict('s1',code,2,'')
        with pytest.raises(ValueError):db.consult('s2',ref,0)
        with pytest.raises(ValueError):db.consult('s1',ref,None)
        db.consult('s1',ref,1)
        with pytest.raises(ValueError):db.consult('s1',ref,0)
        db.conclude('s1',ref,[3,1],0,'记录提供的依据','不能直接外推')
        row=db.reports()[0]
        assert row['data']['evidence'][0]==SOURCES[code].evidence()
        assert row['data']['source_check']['number']==4
        assert any('史料' in msg for msg in observations(row))
        assert SOURCES[code].cite in report_html(row).decode()
        db.publish(ref,'请补写一条理由。','还需追问',origin='同伴复核')
        data=db.reports()[0]['data']
        assert data['prompt_trace']==dict(origin='同伴复核',draft=SOURCES[code].debate,changed=True)
        lines=list(csv.reader(io.StringIO(db.csv_bytes(db.reports()).decode('utf-8-sig'))))
        assert len(lines[0])==len(lines[1]) and SOURCES[code].url in lines[1]


@pytest.mark.parametrize('code', list(EXAMPLES))
@pytest.mark.parametrize('case',range(5))
def test_audit_checks_excerpts_not_semantics(code,case):
    with db.rehearsal({}):
        seed(code)
        row=db.reports('s1')[0]
        example=simulated_suggestion(row,case)
        def fake(messages,**kw):
            packet=json.loads(messages[1]['content'])
            assert packet['evidence'][0]['number']==row['data']['evidence_numbers'][0]
            assert 'student' not in packet and 'title' not in packet and 'trials' not in packet
            return {'ok':True,'text':json.dumps({k:v for k,v in example.items() if k not in ('model','id','version')})}
        def publish():
            db.publish(row['id'],example['追问'],'还需追问',example,origin='DeepSeek 建议')
        if case in (1,2,3):
            with pytest.raises(ValueError):suggest(row,fake)
            with pytest.raises(ValueError):publish()
            assert db.reports('s1')[0]['step']==2
        else:
            validate(row,suggest(row,fake))
            assert db.reports('s1')[0]['step']==2
            publish()
            assert db.reports('s1')[0]['data']['prompt_trace']['changed'] is False


def test_rehearsal_nested_and_multiple_threads():
    def run(code):
        data={}
        with db.rehearsal(data):
            seed(code)
            assert len(db.reports())==2
            with db.rehearsal({}):
                assert not db.reports()
            assert [i['lesson'] for i in db.reports()]==[code,code]
        with db.rehearsal(data):
            assert [i['lesson'] for i in db.reports()]==[code,code]
        assert not db.in_rehearsal()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,list(EXAMPLES)*4))
    assert not db.in_rehearsal()
    with pytest.raises(RuntimeError):seed('H16')


def test_multiple_controls_and_review_origins():
    with db.rehearsal({}):
        ref=db.predict('s1','H16',1,'')
        with pytest.raises(ValueError):db.publish(ref,'问题','还需追问')
        for dial in [('Aa × aa',16,55),('Aa × aa',64,55),('Aa × Aa',256,43)]:
            db.record_model('s1',ref,dial)
        db.conclude('s1',ref,[3,4,5],0,'根据以上三个数','有限样本')
        row=db.reports()[0]
        assert len(observations(row))==2
        assert '4 和第 5' in prompts(row)['追问所引证据']
        with pytest.raises(ValueError):db.publish(ref,'问题','还需追问',origin='DeepSeek 建议')
        obj=simulated_suggestion(row,0)
        with pytest.raises(ValueError):validate(row,dict(obj,证据号=True))
        with pytest.raises(ValueError):validate(row,dict(obj,证据号=3,证据原文='测交抽样'))
        assert db.reports()[0]['step']==2


@pytest.mark.parametrize('n', [8,16,24,64])
def test_compare_count_probability(n):
    for p in (.5,.75):
        probs=pea.distribution(n,p)
        assert sum(probs)==pytest.approx(1) and min(probs)>0
        assert sum(i*v for i,v in enumerate(probs))==pytest.approx(n*p)
    assert pea.compare(n,n//2)[-1]=='测交'
    assert pea.compare(n,3*n//4)[-1]=='自交'
    assert '<svg' in pea.figure(n,0) and '0.00%' not in pea.chance(pea.compare(n,0)[1])
    with pytest.raises(ValueError):pea.compare(n,n+1)
    with pytest.raises(ValueError):pea.compare(n,True)


@pytest.mark.parametrize('n', field.SIZES)
@pytest.mark.parametrize('site', list(field.FIELDS))
def test_field_distribution(site,n):
    dist=field.distribution(site,n)
    pop=field.FIELDS[site]
    assert sum(pop)==384 and sum(dist.wins)==field.ROUNDS
    assert sum(dist.bins(dist.full))==sum(dist.bins(dist.near))==field.ROUNDS
    for i in range(field.ROUNDS):
        for flag,items in ((True,dist.near),(False,dist.full)):
            sample=field.draw(n,i+1,flag)
            assert len(set(sample))==n
            assert set(sample)<=set(field.NEAR if flag else field.ALL)
            assert items[i]/dist.scale==pytest.approx(field.total(pop,sample)/n-6)
        assert field.draw(3,i+1)==field.draw(12,i+1)[:3]
    plan=field.Plan(site,n,11,'全域随机',field.draw(n,11))
    trial=field.record(plan,4,'偏高')
    assert trial.startswith('模拟汇总 · ') and len(trial)<650
    with db.rehearsal({}):
        ref=db.predict('s1','H24',0,'')
        assert db.observe('s1',ref,trial)
        assert not db.observe('s1',ref,trial)


def test_field_counterexample():
    d=field.distribution('甲',5)
    assert d.wins==(296,3,1)
    assert d.full[10]/d.scale==5 and d.near[10]/d.scale==3.6
    with pytest.raises(ValueError):field.Plan('甲',3,1,'按编号选方',(1,1,2))
    with pytest.raises(ValueError):field.Plan('乙',3,1,'全域随机',(1,2,3))
    with pytest.raises(ValueError):field.draw(5,0)

@pytest.mark.parametrize('flip',[False,True])
@pytest.mark.parametrize('online',[False,True])
def test_question_comparison(flip,online):
    from inquiry.question_pair import pair, result, BASE, MODEL
    from inquiry.present import transcript
    with db.rehearsal({}):
        seed('J01')
        row=db.reports('s1')[0]
        diag=simulated_suggestion(row,0) if online else None
        a,b=pair(row,diag,flip)
        assert [a,b]==list(reversed(pair(row,diag,not flip)))
        assert (MODEL in (a[0],b[0]))==online
        assert (a[0]==BASE)==(not flip)
        ballot=dict(swap=flip,vote='更倾向甲',reason='需要用新证据推理')
        assert result(row,diag,ballot)['preference']==a[0]
        with pytest.raises(ValueError):db.publish(row['id'],'提问','还需追问',diag,'教师自拟',dict(ballot,swap=1))
        assert db.reports('s1')[0]['step']==2
        db.publish(row['id'],'教师独立选择的问题','还需追问',diag,'教师自拟',ballot)
        saved=db.reports('s1')[0]
        assert saved['data']['draft_comparison']['preference']==a[0]
        assert saved['data']['prompt']=='教师独立选择的问题'
        assert '教师试评' in str(list(transcript(saved,True)))
        assert '教师试评' not in str(list(transcript(saved)))
