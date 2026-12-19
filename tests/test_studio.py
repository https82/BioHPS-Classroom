"""Cross-check all design combinations, source links and frozen study records."""
import csv
import io
import json
from copy import deepcopy
from itertools import combinations
from xml.etree import ElementTree as ET

import pytest
from inquiry import studio as s,studio_review as helper,records as db,review
from inquiry.studio_book import book, diagram
from inquiry.catalog import lessons
from inquiry.present import report_html, transcript
from inquiry.mentor import packet_for


@pytest.fixture
def isolated(tmp_path,monkeypatch):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'synthetic.db'))
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS',raising=False)
    db.initialize()


def started(code='H10'):
    ref=db.predict('s1',code,1,'虚构课堂作答。')
    s.begin('s1',ref,0,'我要对比两种解释。')
    return ref


def completed(code='H10'):
    ref=started(code)
    for i,(a,b) in enumerate([(1,7),(1,5),(1,3),(3,7)],1):
        s.test_plan('s1',ref,i,a,b,2,'做两组比较。')
    s.argue('s1',ref,5,1,2,0,'我引用的两对比较，不能支持排除结论。','只能说明当前条件。')
    s.finish('s1',ref,6,'换一个背景再比较。')
    db.conclude('s1',ref,[3,4],0,'我根据两个对照判断。','仅限模拟条件。')
    return db.reports('s1',code)[0]


def test_complete_book():
    text=book().decode()
    assert len(s.cases())==18
    assert '__LABS__' not in text and 'connect-src' in text and 'localStorage' not in text
    assert len({v['title'] for v in s.cases().values()})==18
    assert len({diagram(k,n) for k in s.cases() for n in range(8)})==144


@pytest.mark.parametrize('code',s.cases())
def test_all_settings_and_graphics(code):
    c=s.cases()[code]
    assert not lessons()[code].archive
    s.validate_case(c)
    assert c['source'] in book().decode()
    for n in range(8):
        svg=ET.fromstring(diagram(code,n))
        assert svg.attrib['viewBox']=='0 0 360 150' and svg.attrib['aria-label']
        for node in svg.iter():
            assert node.tag.split('}')[-1] not in {'script','foreignObject','image','use','animate','a'}
            assert not any(k.lower().startswith('on') or 'href' in k or k=='id' for k in node.attrib)
    contrasts=[]
    for a,b in combinations(range(8),2):
        x=s.compare(c,a,b)
        y=s.compare(c,b,a)
        assert x['against']==y['against'] and x['means']==y['means'][::-1]
        assert len(x['changed'])==(a^b).bit_count()
        if a^b in (2,4):
            contrasts.append(x)
            assert x['against']==((1 if a^b==2 else 2) if x['means'][0]!=x['means'][1] else 0)
            assert review.quotable(review.evidence_body(lessons()[code],4,s.observation(c,x)))
        else:
            assert x['against']==0
            with pytest.raises(ValueError):
                s.observation(c,x)
    assert len(contrasts)==8
    assert any(x['against'] for x in contrasts)
    for i,x in enumerate(contrasts):
        for j,y in enumerate(contrasts):
            if x['axis']==y['axis']:
                continue
            w=dict(case=c,tests=[x,y],chosen=[0,1],expected=x['against']|y['against'])
            choices=helper.choices(w)
            assert len({item['title'] for item in choices})==3
            assert len({item['factor'] for item in choices})==2
            for item in choices:
                a,b=item['ids']
                assert s.compare(c,a,b) not in [x,y] and a^b in (2,4)
                assert len(item['prompt'])<400
            assert s.counterexample(w)


@pytest.mark.parametrize('code',s.cases())
def test_studio_joins_only_real_selected_observations(isolated,code):
    row=completed(code)
    d=row['data']
    w=d['studio']
    assert w['stage']=='finished' and w['chosen']==[1,2]
    assert d['evidence_numbers']==w['numbers']==[4,5]
    assert d['evidence']==[s.observation(w['case'],w['tests'][i]) for i in w['chosen']]
    assert len(packet_for(row)['evidence'])==2
    visible=report_html(row).decode('utf-8')
    assert w['case']['title'] in visible and w['case']['anchor'] not in visible
    assert dict(transcript(row,teacher=True))['迁移核对要点']==w['case']['anchor']
    exported=list(csv.DictReader(io.StringIO(db.csv_bytes([row]).decode('utf-8-sig'))))[0]
    assert exported['首对改变因素数']=='2' and exported['单独改变争议因素对数']=='3'
    assert exported['选用设计序号']=='2 / 3' and exported['研究迁移回答']==w['reply']
    assert exported['判断与所选记录一致']==('是' if w['verdict']==w['expected'] else '否')
    assert '根据研究设计追问' in review.prompts(row)
    with pytest.raises(ValueError):
        s.finish('s1',row['id'],6,'重复提交。')


def test_distinguish_scope_and_omission(isolated):
    row=completed()
    w=row['data']['studio']
    assert w['expected']==0
    assert '未引用' in s.counterexample(w) and '13' in s.counterexample(w)
    assert '已做未引用' in helper.choices(w)[0]['title']
    assert w['tests'][0]['against']==0 and w['tests'][3]['against']==2


def test_teacher_cannot_read_unsubmitted_study(isolated):
    ref=started()
    raw=db.reports()[0]
    assert 'studio_draft' not in db.teacher_copy([raw],['s1'])[0]['data']
    for who,rev,a,b in [('s2',1,0,4),('s1',0,0,4),('s1',1,0,0),('s1',1,1,8),('s1',1,False,1)]:
        with pytest.raises(ValueError):
            s.test_plan(who,ref,rev,a,b,1,'一个想法。')
    s.test_plan('s1',ref,1,0,4,1,'测试记录。')
    with pytest.raises(ValueError):
        s.test_plan('s1',ref,2,4,0,0,'颠倒方向。')
    with pytest.raises(ValueError):
        s.argue('s1',ref,2,0,0,1,'提前结束','不完整')
    db.conclude('s1',ref,[0,1],1,'根据两条材料。','模型局限。')
    assert 'studio_draft' not in db.teacher_copy(db.reports(),['s1'])[0]['data']


def test_preserve_spare_slots_and_full_book(isolated):
    ref=started()
    for i in range(19):
        db.observe('s1',ref,'自填观察（未经核实） · '+str(i))
    trials=[(a,b) for a,b in combinations(range(8),2) if a^b not in (2,4)]
    for i,(a,b) in enumerate(trials[:10],1):
        s.test_plan('s1',ref,i,a,b,0,'改变两组')
    with pytest.raises(ValueError):
        s.test_plan('s1',ref,11,*trials[10],1,'再次混杂')
    for i in (11,12):
        w=db.reports()[0]['data']['studio_draft']
        a,b,_=s.suggestion(w)
        s.test_plan('s1',ref,i,a,b,1,'单独检验')
    s.argue('s1',ref,13,10,11,0,'两组证据','还有局限')
    s.finish('s1',ref,14,'迁移作答')
    d=db.reports()[0]['data']
    assert d['studio']['numbers']==[] and len(d['trials'])==19


def test_mentor_selection_verifies_source_and_does_not_publish_alone(isolated,monkeypatch):
    row=completed()
    def model(messages,**opts):
        packet=json.loads(messages[-1]['content'])
        assert len(packet['候选'])==3 and 's1' not in str(packet)
        assert '换一个背景再比较。' not in str(packet)
        return {'ok':True,'text':'{"原话编号":1,"问题编号":1}'}
    pick=helper.choose(row,model)
    sentence,item=helper.check(row,pick)
    assert sentence==row['data']['studio']['explanation'] and db.reports()[0]['step']==2
    changed=deepcopy(row)
    changed['data']['studio']['explanation']='新内容。'
    with pytest.raises(ValueError):
        helper.check(changed,pick)
    for bad in [{'ref':0},{'原话编号':True},{'问题编号':4},{'digest':'x'},{'追问':'虚构题目'}]:
        with pytest.raises(ValueError):
            db.publish(row['id'],item['prompt'],'还需追问',origin=item['title'],study_pick={**pick,**bad})
    for result in ['not json','{"原话编号":1,"问题编号":0}','{"原话编号":1,"问题编号":1,"追问":"新题"}']:
        with pytest.raises(ValueError):
            helper.choose(row,lambda *a,**kw:dict(ok=True,text=result))
    monkeypatch.setenv('BIOHPS_LOCAL_CLASS','1')
    with pytest.raises(ValueError):
        helper.choose(row,lambda *a,**kw:pytest.fail('model should be disabled'))
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS')
    db.publish(row['id'],item['prompt'],'还需追问',origin=item['title'],study_pick=pick)
    updated=db.reports()[0]
    assert updated['data']['prompt_trace']['research_choice']['matched']
    assert 'DeepSeek 选题记录' not in report_html(updated).decode('utf-8')
    assert 'DeepSeek 选题记录' in dict(transcript(updated,teacher=True))
