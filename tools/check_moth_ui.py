"""Exercise the two classroom routes using an isolated database and simulated click events."""
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
os.chdir(root)
tmp = tempfile.TemporaryDirectory()
os.environ['BIOHPS_DEMO_DB'] = str(Path(tmp.name)/'moth.sqlite')
from streamlit.testing.v1 import AppTest
from inquiry import records as db, moth
from inquiry.catalog import lessons

app = AppTest.from_file(str(root/'app.py'), default_timeout=35)


def run():
    app.run()
    assert not app.exception, [(e.message, e.stack_trace[:3]) for e in app.exception]


def click(key):
    app.button(key=key).click()
    run()


def action(label):
    next(b for b in app.button if b.label == label).click()
    run()


picks = [list(range(5)), list(range(1,6)), list(range(2,7)), list(range(3,8))]
app.query_params['view'] = 'moth'
run()
assert not Path(os.environ['BIOHPS_DEMO_DB']).exists()
with patch('inquiry.moth_ui.capture', return_value=picks):
    run()
    assert app.session_state['moth_try_result']['picks'] == picks
    key = 'moth_try_'+str(app.session_state['moth_try_seed'])
    app.radio(key=key+'predict').set_value(3)
    run()
    assert app.table
    assert not Path(os.environ['BIOHPS_DEMO_DB']).exists()
click('moth_try_junior')
for i, code in enumerate(moth.LESSONS):
    if i:
        app.session_state['student_page']='首页'
        app.session_state['bio_moth_demo']=True
        run()
        click('moth_try_senior')
    route = 'ix_active_s1_'+lessons()[code].stage+'_'+code
    app.radio(key=route+'newfirstpre').set_value(2)
    action('保留初判，打开证据')
    rid = db.reports('s1', code)[0]['id']
    key = route+'_'+str(rid)
    click(key+'moth_go')
    with patch('inquiry.moth_ui.capture', return_value=picks):
        run()
    row, = db.reports('s1', code)
    assert row['data']['moth']['picks'] == picks
    assert 'moth' not in db.teacher_copy([row], ['s1'])[0]['data']
    click(key+'moth_back')
    app.multiselect(key=key+'evidence').set_value([3,4])
    app.radio(key=key+'post').set_value(2)
    app.text_area(key=key+'analysis').input('比较两轮中先点到的纸蛾。')
    app.text_input(key=key+'limit').input('不能直接推论存活率。')
    action('提交探究报告')
    row, = db.reports('s1', code)
    assert row['data']['evidence_numbers'] == [4,5]
    print(code,'observation and report ok',flush=True)
app.selectbox(key='db_toolbar_actor').set_value('教师')
run()
click('db_left_route_teacher_1')
for code in moth.LESSONS:
    app.selectbox(key='ix_focus').set_value(code)
    run()
    rid = db.reports('s1',code)[0]['id']
    key = 'ix_review_'+str(rid)
    assert any('全班 1 人' in e.label for e in app.expander)
    app.selectbox(key=key+'origin').set_value('回看两轮寻蛾')
    run()
    app.radio(key=key+'decision').set_value('还需追问')
    action('确认并定向发出')
    row, = db.reports('s1',code)
    assert row['step']==3 and '两轮记录' in row['data']['prompt']
    print(code,'teacher class panel and question ok',flush=True)
tmp.cleanup()
