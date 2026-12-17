"""Check home routing, report ownership, targeted follow-ups, transactional conflicts."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
import demo_store
from inquiry import records as db
from inquiry import tasks, groups
from inquiry.present import report_html


@pytest.fixture
def state(tmp_path,monkeypatch):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'queue.sqlite'))
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS',raising=False)
    demo_store.initialize()
    db.initialize()


def submit(sid,code='H24'):
    ref=db.predict(sid,code,1,'密度与数量')
    db.conclude(sid,ref,[0,1,2],0,'总数除以面积','不一定处处相同')
    return ref


def test_queue_read_and_attempts(state):
    ref=submit('s1')
    assert not tasks.queue(db.reports('s1'))
    db.publish(ref,'问题','还需追问')
    new=db.predict('s1','H24',0,'新一轮')
    db.assign('J01',['s1'],'初中任务')
    pending=tasks.queue(db.reports('s1'))
    assert [r['step'] for r in pending]==[3,1,0]
    assert [r['id'] for r in pending[:2]]==[ref,new]
    db.respond('s1',ref,'回答')
    db.assess(ref,[True,False,True],'很好')
    assert [r['step'] for r in tasks.queue(db.reports())]==[1,0,5]
    with pytest.raises(ValueError):db.mark_read('s2',ref)
    with pytest.raises(ValueError):db.mark_read('s1',new)
    db.mark_read('s1',ref)
    assert [r['step'] for r in tasks.queue(db.reports())]==[1,0]
    assert len(tasks.learner_events(db.reports()))==4
    assert tasks.next_lesson('高中',db.reports())=='H16'


def test_batch_eligibility_and_all_or_nothing(state):
    a,b,c=[submit('s'+str(i)) for i in range(1,4)]
    d=submit('s4','J01')
    own={'s1','s2','s4'}
    q='请给出两组可能的计数。'
    for invalid in ([a,b,d],[a,c],[a,False],[a,a],[a,1000],[]):
        with pytest.raises(ValueError):groups.publish('H24',invalid,own,q,'教师自拟')
        assert all(r['step']==2 for r in db.reports())
    fresh=submit('s2')
    with pytest.raises(ValueError):groups.publish('H24',[a,b],own,q,'教师自拟')
    assert {r['id'] for r in groups.candidates(db.reports())}=={a,c,d,fresh}
    assert groups.publish('H24',[a,fresh],own,q,'检验平均数的含义')==2
    assert '分组追问' in report_html(db.reports('s1')[0]).decode()
    assert not any(r['step']==3 for r in db.reports('s3'))
    assert not groups.candidates(db.reports('s2'))
    with pytest.raises(ValueError):groups.publish('H24',[a],own,q,'教师自拟')


def test_concurrent_review_collision(state):
    ids=[submit('s1'),submit('s2')]
    def attempt(i):
        try:
            return groups.publish('H24',ids,['s1','s2'],'问题'+str(i),'教师自拟')
        except ValueError:
            return 0
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt,[1,2]))==[0,2]
    assert len(set(r['data']['prompt'] for r in db.reports()))==1


def start():
    from streamlit.testing.v1 import AppTest
    return run(AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=25))


def run(a):
    a.run()
    assert not a.exception,[(e.message,e.stack_trace[:4]) for e in a.exception]
    return a


def click(a,label):
    next(v for v in a.button if v.label==label).click()
    run(a)


def test_assigned_high_task_visible_from_middle_home_and_older_follow_up(state):
    ref=submit('s1')
    db.publish(ref,'只发给原报告的追问','还需追问')
    new=db.predict('s1','H24',2,'第二次初判')
    a=start()
    assert a.session_state['student_grade']=='初中'
    assert not any('目前没有待完成' in x.value for x in a.markdown)
    a.button(key='todo_home_'+str(ref)).click()
    run(a)
    assert a.session_state['student_grade']=='高中'
    assert any('只发给原报告的追问' in x.value for x in a.markdown)
    assert not any('第二次初判' in x.value for x in a.markdown)
    a.text_area[0].input('我用新的例子说明。')
    click(a,'提交迁移回答')
    assert db.reports('s1')[1]['step']==4
    assert db.reports('s1')[0]['id']==new and db.reports('s1')[0]['step']==1
    db.assess(ref,[True,True,False],'反馈留存')
    run(a)
    click(a,'已读反馈，移出待办')
    click(a,'‹　返回实验中心')
    a.button(key='todo_lab_'+str(new)).click()
    run(a)
    assert any('第二次初判' in x.value for x in a.markdown)


def test_teacher_group_ui_and_students(state):
    ids=[submit('s'+str(i)) for i in (1,2,3)]
    a=start()
    a.selectbox(key='db_toolbar_actor').set_value('教师')
    run(a)
    a.button(key='db_left_route_teacher_1').click()
    run(a)
    a.radio(key='ix_teacher').set_value('分组追问')
    run(a)
    a.multiselect[0].set_value(ids[:2])
    run(a)
    assert any('共同问题' in v.label for v in a.text_area)
    click(a,'向 2 人分别发出追问')
    assert all(r['step']==2 for r in db.reports())
    next(v for v in a.checkbox if '已逐份' in v.label).check()
    next(v for v in a.text_area if v.label=='共同问题').input('请分别说明。')
    click(a,'向 2 人分别发出追问')
    assert any('已向 2 人' in v.value for v in a.success)
    assert [r['step'] for r in db.reports()]==[2,3,3]
    assert db.reports('s1')[0]['data']['prompt']=='请分别说明。'
    assert db.reports('s3')[0]['data'].get('prompt') is None


def test_draft_survives_new_session_is_not_in_teacher_views_or_final_report(state):
    ref=db.predict('s1','J01',1,'未提交的初判')
    a=start()
    a.button(key='todo_home_'+str(ref)).click()
    run(a)
    a.multiselect[0].set_value([0])
    next(v for v in a.radio if '现在你怎样判断' in v.label).set_value(1)
    next(v for v in a.text_area if '引用上面' in v.label).input('未提交的个人草稿')
    click(a,'保存草稿，下次继续')
    assert db.reports('s1')[0]['step']==1
    with pytest.raises(ValueError):db.save_draft('s2',ref,[0],0,'冒用','')
    rows=db.teacher_copy(db.reports(),{'s1'})
    assert '未提交' not in str(rows) and '未提交' not in db.csv_bytes(rows).decode('utf-8-sig')
    assert not groups.candidates(rows)
    b=start()
    b.button(key='todo_home_'+str(ref)).click()
    run(b)
    assert b.multiselect[0].value==[0]
    assert next(v for v in b.radio if '现在你怎样判断' in v.label).value==1
    assert next(v for v in b.text_area if '引用上面' in v.label).value=='未提交的个人草稿'
    db.conclude('s1',ref,[1,2],0,'最终解释','实际物体未变化')
    assert '未提交的个人草稿' not in str(db.reports('s1'))
    with pytest.raises(ValueError):db.save_draft('s1',ref,[0],0,'重复','')


def test_mixed_40_seats_no_participation_inflation(state):
    """Scripted class records only. This does not test devices or teaching success."""
    from inquiry.insights import summarize
    roster={f's{i}':f'{i:02d}号' for i in range(1,41)}
    people=list(roster)
    assert db.assign('H24',people,'只作软件测试')==40
    assert db.assign('H24',people,'重复布置')==0
    for sid in people[:36]:
        submit(sid)
    for sid in people[36:38]:
        db.predict(sid,'H24',2,'草稿不能进入教师汇总')
    submit('s1')
    rows=db.teacher_copy(db.reports(),roster)
    assert len(rows)==41 and '草稿不能进入教师汇总' not in str(rows)
    targets=groups.candidates(rows)
    assert len(targets)==36
    for start in (0,10,20):
        ids=[r['id'] for r in targets[start:start+10]]
        assert groups.publish('H24',ids,roster,f'虚构小组 {start//10+1}','教师自拟')==10
    for i,row in enumerate(targets):
        ref=row['id']
        record=next(r for r in db.reports(row['student']) if r['id']==ref)
        assert record['data'].get('prompt')==(f'虚构小组 {i//10+1}' if i<30 else None)
        if i<24:
            db.respond(row['student'],ref,'虚构回答')
        if i<18:
            db.assess(ref,[True,False,i%2==0],'仅作测试')
    summary=summarize(db.teacher_copy(db.reports(),roster),'H24')
    assert summary.flow==(36,30,24,18)
    assert summary.repeated==1
    assert summary.criteria==[(18,0,18),(0,18,18),(9,9,18)]
    assert len(db.reports('s1'))==2
