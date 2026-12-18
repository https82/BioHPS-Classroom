"""Use fictional records to verify recommendation scope, privacy, retries and model binding."""
import csv
import io
import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from inquiry import records as db, practice as work, practice_mentor as ai, tasks
from inquiry.catalog import lessons
from inquiry.insights import summarize
from inquiry.present import report_html
from inquiry.transfer_cases import CASES

ROSTER={'s1':'甲','s2':'乙'}
FIRST='我认为每格都一样。因为平均是六株。'
SECOND='我会选二、四、八、十，平均也是六株。不能从平均数推出每格的数量。'


@pytest.fixture(autouse=True)
def offline(monkeypatch,tmp_path):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'sample.sqlite'))
    db.initialize()
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS',raising=False)


def submitted(sid='s1',code='H24'):
    ref=db.predict(sid,code,1,'虚构预测')
    db.conclude(sid,ref,[0,1],0,'原来的解释','结论局限')
    db.publish(ref,'另一种情境呢？','还需追问')
    db.respond(sid,ref,'我的原迁移回答。')
    return ref


def assessed(sid='s1',code='H24',marks=(True,True,False),focus='auto'):
    ref=submitted(sid,code)
    db.assess(ref,marks,'上次反馈',focus)
    return ref


def finished():
    ref=assessed()
    db.mark_read('s1',ref)
    work.start('s1',ref)
    work.answer('s1',ref,1,FIRST)
    work.complete('s1',ref,SECOND)
    return ref


def row(sid='s1'):
    return db.reports(sid)[0]


@pytest.mark.parametrize('code',list(lessons()))
def test_all_lessons_locked_and_teachable(code):
    ref=assessed(code=code)
    p=row()['data']['practice']
    assert p['focus']=='boundary'
    assert 'practice' not in db.teacher_copy([row()],ROSTER)[0]['data']
    with pytest.raises(ValueError):work.start('s2',ref)
    work.start('s1',ref)
    with pytest.raises(ValueError):work.start('s1',ref)
    if code in CASES:
        case=p['case']
        assert case['why'] not in report_html(row()).decode()
        with pytest.raises(ValueError):work.complete('s1',ref,'跳步')
        with pytest.raises(ValueError):work.answer('s1',ref,None,FIRST)
        with pytest.raises(ValueError):work.answer('s2',ref,0,FIRST)
        work.answer('s1',ref,1,FIRST)
        with pytest.raises(ValueError):work.answer('s1',ref,0,FIRST)
        assert FIRST not in str(db.teacher_copy([row()],ROSTER))
        assert FIRST not in db.csv_bytes([row()]).decode('utf8')
        assert case['why'] not in report_html(row()).decode()
    else:
        assert p['mode']=='rewrite'
        assert all(t in p['case']['context'] for t in row()['data']['evidence'])
        with pytest.raises(ValueError):work.answer('s1',ref,0,FIRST)
    with pytest.raises(ValueError):work.complete('s2',ref,'他人尝试')
    work.complete('s1',ref,SECOND)
    with pytest.raises(ValueError):work.complete('s1',ref,'重复')
    assert len(work.teacher_view(db.reports(),ROSTER))==1
    with pytest.raises(ValueError):work.review(ref,{'s2':'乙'},work.VERDICTS[0],'代评')
    work.review(ref,ROSTER,work.VERDICTS[1],'=新评语')
    with pytest.raises(ValueError):work.review(ref,ROSTER,work.VERDICTS[0],'重评')
    end=row()
    assert end['data']['rubric']==[True,True,False] and end['data']['feedback']=='上次反馈'
    assert summarize([end],code).flow==(1,1,1,1)
    assert SECOND in report_html(end).decode()
    if code in CASES:
        assert end['data']['practice']['first']['text']==FIRST
        assert case['coach'] not in report_html(end).decode()
    table=list(csv.reader(io.StringIO(db.csv_bytes([end]).decode('utf-8-sig'))))
    assert len(table[0])==len(table[1]) and SECOND in table[1] and "'=新评语" in table[1]


def test_recommendation_same_student_lesson_prior_and_repeat():
    ref=finished()
    assessed('s2',marks=(False,True,True))
    assessed(code='J01',marks=(False,True,True))
    assessed(marks=(False,True,False))
    p=row()['data']['practice']
    assert p['focus']=='boundary' and p['repeat'] and '#'+str(ref) in p['reason']
    assessed(marks=(False,False,True))
    assert row()['data']['practice']['focus']=='evidence'
    assessed(marks=(True,False,True))
    assert row()['data']['practice']['focus']=='reasoning'
    assessed(marks=(True,True,True))
    assert row()['data']['practice']['focus']=='extend'
    assessed(marks=(True,True,True),focus='boundary')
    assert row()['data']['practice']['manual'] and row()['data']['practice']['focus']=='boundary'


def test_form_cannot_silently_grade_a_missing_mark():
    ref=submitted()
    with pytest.raises(ValueError):db.assess(ref,[True,None,False],'未完成')
    with pytest.raises(ValueError):db.assess(ref,[True,False,False],'未完成','unknown')
    assert row()['step']==4


def test_returning_legacy_report_without_explicit_marks():
    ref=assessed()
    with db.database() as con:
        data=row()['data']
        del data['practice'],data['rubric_confirmed']
        con.execute('UPDATE inquiry_reports SET data=? WHERE id=?',(json.dumps(data),ref))
    with pytest.raises(ValueError):work.start('s1',ref)
    work.start('s1',ref,'reasoning')
    assert '自行选择' in row()['data']['practice']['reason']
    assessed(marks=(False,True,False))
    assert row()['data']['practice']['focus']=='evidence'


def test_exercise_queue_and_isolation():
    ref=finished()
    assert tasks.queue(db.reports())==[]
    assert len(tasks.learner_events(db.reports()))==4
    work.review(ref,ROSTER,work.VERDICTS[0],'可信')
    assert work.followup(tasks.queue(db.reports())[0])=='查看练习点评'
    with pytest.raises(ValueError):work.read('s2',ref)
    work.read('s1',ref)
    assert not tasks.queue(db.reports())


def mock(**updates):
    def call(messages,**kw):
        packet=json.loads(messages[-1]['content'])
        assert set(packet)=={'重点','情境','首次问题','首次选择','初答','提示','新问题','新答','核对要点'}
        assert '我的原迁移回答' not in str(packet)
        result={'初答句':1,'新答句':2,'新答判断':'有依据','理由':'用反例说明不能从平均推断每个方格。','核对问题':'换一种排列呢？'}
        return dict(ok=True,text=json.dumps(dict(result,**updates)))
    return call


def test_binding_and_local_guard(monkeypatch):
    ref=finished()
    valid=ai.compare(row(),mock())
    assert ai.check(row(),valid)==['我认为每格都一样。','不能从平均数推出每格的数量。']
    for args in ({'新答句':0},{'初答句':True},{'新答句':10},{'新答判断':'保证掌握'},{'无关':1}):
        with pytest.raises(ValueError):ai.compare(row(),mock(**args))
    with pytest.raises(ValueError):ai.compare(row(),lambda *a,**k:{'ok':False})
    with pytest.raises(ValueError):work.review(ref,ROSTER,work.VERDICTS[1],'另一份判断',dict(valid,ref=ref+1))
    monkeypatch.setenv('BIOHPS_LOCAL_CLASS','1')
    with pytest.raises(ValueError):ai.compare(row(),lambda *a,**k:pytest.fail('external call'))
    with pytest.raises(ValueError):work.review(ref,ROSTER,work.VERDICTS[1],'另一份判断',valid)
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS')
    work.review(ref,ROSTER,work.VERDICTS[1],'另一份判断',valid)
    assert '有依据'==row()['data']['practice']['teacher_suggestion']['新答判断']
    assert valid['理由'] not in report_html(row()).decode()
    assert row()['data']['practice']['review']['decision']==work.VERDICTS[1]


def test_concurrent_initial_answer_once(tmp_path,monkeypatch):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'task.sqlite'))
    db.initialize()
    ref=assessed()
    work.start('s1',ref)
    def answer(num):
        try:
            work.answer('s1',ref,num,str(num))
            return 1
        except ValueError:
            return 0
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(answer,[0,1]))==[0,1]
    p=row()['data']['practice']
    assert p['first']['matched']==(p['first']['text']=='0')


def test_teacher_workflow_with_synthetic_api(monkeypatch):
    import service
    import collaboration_store
    from streamlit.testing.v1 import AppTest
    from pathlib import Path
    ref=finished()
    monkeypatch.setattr(service,'config_status',lambda:{'ready':True})
    monkeypatch.setattr(collaboration_store,'reserve_request',lambda *args: True)
    calls=[]
    def controlled(*a,**kw):
        calls.append(True)
        return mock()(*a,**kw)
    monkeypatch.setattr(service,'call_ai',controlled)
    app=AppTest.from_string("from inquiry.ui import teacher\nteacher({'s1':'甲','s2':'乙'})",default_timeout=30)
    def run():
        app.run()
        assert not app.exception, [e.message for e in app.exception]
    run()
    app.radio(key='ix_teacher').set_value('练习点评')
    run()
    assert not calls
    assert next(b for b in app.button if '分析解释' in b.label).disabled
    next(c for c in app.checkbox if '允许发送' in c.label).check()
    run()
    next(b for b in app.button if '分析解释' in b.label).click()
    run()
    assert len(calls)==1 and not row()['data']['practice'].get('review')
    assert any('不能从平均数' in item.value for item in app.text)
    next(v for v in app.radio if v.label=='对新解释的判断').set_value('还需要补充')
    next(v for v in app.text_area if v.label=='给学生的练习点评').input('请再解释空间分布。')
    next(b for b in app.button if b.label=='发送练习点评').click()
    run()
    assert len(calls)==1
    assert row()['data']['practice']['review']['decision']=='还需要补充'
    assert row()['data']['practice']['teacher_suggestion']['新答判断']=='有依据'


def test_workbook_has_no_teacher_fields():
    from inquiry.workbook import workbook
    sheet=workbook().decode()
    assert '__COURSES__' not in sheet
    for code in CASES:
        for case in CASES[code].values():
            assert case['reflect'] in sheet and case['coach'] not in sheet
    assert 'connect-src' in sheet and 'localStorage' not in sheet
