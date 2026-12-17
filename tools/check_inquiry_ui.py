import os,sys,tempfile,traceback
from pathlib import Path
project=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(project))
os.chdir(project)
tmp=tempfile.TemporaryDirectory()
os.environ['BIOHPS_DEMO_DB']=tmp.name+'/check.sqlite'
from streamlit.testing.v1 import AppTest
from inquiry.catalog import lessons
import inquiry.records as db
from inquiry import ui
from streamlit.runtime.scriptrunner import get_script_run_ctx
a=AppTest.from_file(str(Path.cwd()/'app.py'), default_timeout=25)
def run():
    a.run()
    assert not a.exception,[(e.message,e.stack_trace[:3]) for e in a.exception]
def click(key):
    a.button(key=key).click()
    run()
def pick(label):
    next(t for t in a.button if t.label==label).click()
    run()
run()
click('db_left_route_student_2')
print('home',len(a.button),[b.label for b in a.button if '探究' in b.label])
stats=0
for i,(code,lab) in enumerate(lessons().items()):
    try:
        student='s1';stage=lab.stage
        route='ix_active_s1_'+stage
        a.session_state['student_page']='实验中心'
        a.session_state['student_grade']=stage
        a.session_state['db_toolbar_grade']=stage
        a.session_state[route]=code
        run()
        assert any(b.label=='保留初判，打开证据' for b in a.button)
        a.radio(key=route+'_'+code+'newfirstpre').set_value(i%3)
        a.text_area(key=route+'_'+code+'newfirstreason').input('本测试是模拟作答。')
        pick('保留初判，打开证据')
        if code in ui.SPECS:
            pick('记入本轮观察')
        rid=db.reports(student,code)[0]['id']
        key=route+'_'+code+'_'+str(rid)
        if lab.archive:
            a.radio(key=key+'critic').set_value(i%2)
            pick('保存质疑并核对')
            assert db.reports(student,code)[0]['data']['audit']['supported']==(i%2==0)
        a.multiselect(key=key+'evidence').set_value([0,3 if code in ui.SPECS else 1])
        a.radio(key=key+'post').set_value(0)
        a.text_area(key=key+'analysis').input('本次只核对教学样例。')
        a.text_input(key=key+'limit').input('不能据此推及全体。')
        pick('提交探究报告')
        report=db.reports(student,code)[0]
        assert report['step']==2 and report['data']['post']==0 and report['data']['pre']==i%3
        assert report['data']['explanation']=='本次只核对教学样例。'
        assert len(report['data']['evidence'])==2 and len(report['data']['trials'])==int(code in ui.SPECS)
        stats+=1
        if stats%10==0:print('verified',stats,flush=True)
    except Exception:
        print('failed on',code,[(v.label,v.key) for v in a.radio],[(v.label,v.key) for v in a.button][-4:]);raise
print('ALL',stats)
a.selectbox(key='db_toolbar_actor').set_value('教师')
run()
click('db_left_route_teacher_1')
assert len(a.selectbox(key='ix_focus').options)==110
print('teacher reports ok')
a.radio(key='ix_teacher').set_value('数据导出')
run()
print('export ok')
tmp.cleanup()
