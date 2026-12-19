"""Exercise every reading with separate temporary demo data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,os
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
os.chdir(root)
from streamlit.testing.v1 import AppTest
from inquiry import archive as lab


def run(a):
    a.run()
    assert not a.exception,[(x.message,x.stack_trace) for x in a.exception]
    assert not a.error


def submit(a):
    next(x for x in a.button if x.key and x.key.startswith('FormSubmitter:')).click()
    run(a)


def main():
    a=AppTest.from_file(str(root/'app.py'),default_timeout=25)
    a.query_params.update(view='history',case='H16')
    run(a)
    assert a.radio(key='ix_active_s1_高中view').value=='证据研读'
    for code,c in lab.cases().items():
        stage='初中' if code.startswith('J') else '高中'
        route='ix_active_s1_'+stage
        a.session_state['student_grade']=stage
        a.session_state['db_toolbar_grade']=stage
        a.session_state[route+'view']='证据研读'
        a.session_state[route+'_arc']=''
        run(a)
        a.text_input(key=route+'arc_search').input(code)
        run(a)
        a.button(key=route+'arc_'+code).click()
        run(a)
        for i in range(3):
            if i:
                if i==1:
                    next(x for x in a.text_input if x.key.endswith(('input','scope'))).input('A+1700')
                    submit(a)
                    assert a.warning,([x.label for x in a.button],[x.key for x in a.text_input],[(x['phase'],x['revision']) for x in lab.personal('s1')[:2]])
                next(x for x in a.text_input if x.key.endswith(('input','scope'))).input(c['steps'][i-1]['formula'])
                submit(a)
            next(x for x in a.radio if x.key.endswith('pos')).set_value(i)
            a.text_area[0].input('根据材料判断，需要核对分母。')
            if i==2:
                next(x for x in a.radio if x.key.endswith('weight')).set_value(2)
                next(x for x in a.text_input if x.key.endswith(('input','scope'))).input('不能外推到全体。')
            submit(a)
        assert any(c['transfer'] in x.value for x in a.markdown)
        a.text_area[0].input('独立核算后查看定义。')
        submit(a)
        latest=lab.personal('s1')[0]
        assert latest['code']==code and latest['phase']=='submitted'
        print('PASS',code,flush=True)
    a.button(key='db_role_switch').click()
    run(a)
    a.button(key='db_left_route_teacher_1').click()
    run(a)
    a.radio(key='ix_teacher').set_value('证据研读')
    run(a)
    assert len(a.selectbox(key='arc_select').options)==len(lab.cases())
    submit(a)
    row=lab.personal('s1')[0]
    assert row['phase']=='asked'
    lab.advance('s1',row['id'],row['revision'],'asked',reply='已重查分母。')
    run(a)
    next(x for x in a.radio if x.key.endswith('tag')).set_value(0)
    next(x for x in a.text_area if x.key.endswith('comment')).input('解释有引用计算。')
    submit(a)
    assert lab.personal('s1')[0]['phase']=='done'
    print('ALL',len(lab.cases()),'WITH RETRY AND TEACHER LOOP PASS')


if __name__=='__main__':
    with TemporaryDirectory() as t:
        os.environ['BIOHPS_DEMO_DB']=str(Path(t)/'archive.sqlite')
        os.environ.pop('BIOHPS_LOCAL_CLASS',None)
        main()
