"""Use a temporary class and the real Streamlit entry to complete the research notebook."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
os.chdir(root)
from streamlit.testing.v1 import AppTest
from inquiry import records as db,studio as lab


def run(a):
    a.run()
    assert not a.exception,[(x.message,x.stack_trace) for x in a.exception]
    assert not a.error
    return a


def pick(a,kind,text):
    items=getattr(a,kind)
    match=[x for x in items if x.label.startswith(text)]
    assert len(match)==1,(text,[(x.label,x.key) for x in items])
    return match[0]


def click(a,text):
    pick(a,'button',text).click()
    run(a)


def main():
    a=AppTest.from_file(str(root/'app.py'),default_timeout=25)
    a.query_params['view']='studio'
    run(a)
    assert pick(a,'radio','查看内容').value=='自主研究'
    for code,case in lab.cases().items():
        stage='初中' if code.startswith('J') else '高中'
        a.session_state['student_grade']=stage
        a.session_state['db_toolbar_grade']=stage
        route='ix_active_s1_'+stage
        run(a)
        assert pick(a,'radio','查看内容').value=='自主研究',('stage',stage,code)
        a.button(key=route+'studio'+code).click()
        run(a)
        pick(a,'radio','哪一种说法').set_value(0)
        click(a,'保留初判，打开证据')
        pick(a,'radio','你更倾向').set_value(0)
        pick(a,'text_area','回应资料').input('这只是教学检验。')
        click(a,'保留想法，开始设计')
        for i,(left,right) in enumerate(((0,7),(1,5),(1,3))):
            for side,n in zip('左右',(left,right)):
                for f,bit in zip(case['factors'],lab.bits(n)):
                    pick(a,'radio',side+'组 · '+f[0]).set_value(bit)
            pick(a,'radio','我预计').set_value(1)
            pick(a,'text_input','为什么选').input('一次比较一个因素。')
            click(a,'锁定预测并读取数据')
            r=db.reports('s1',code)[0]
            w=r['data']['studio_draft']
            assert len(w['tests'])==i+1 and (w['tests'][-1]['a'],w['tests'][-1]['b'])==(left,right)
        pick(a,'radio','仅用所选').set_value(1)
        pick(a,'text_area','写出两对').input('我需要对两对证据分别判断。')
        pick(a,'text_input','还有哪个').input('另一个背景没有检查。')
        click(a,'保留判断，进入新情境')
        assert any(case['transfer'] in x.value for x in a.markdown)
        pick(a,'text_area','写下你的').input('只解释自己的模拟记录。')
        click(a,'完成自主研究')
        assert any(case['anchor'] in x.value for x in a.markdown)
        click(a,'去写主报告')
        k=route+'_'+code+'_'+str(r['id'])
        a.multiselect(key=k+'evidence').set_value([3,4])
        a.radio(key=k+'post').set_value(0)
        a.text_area(key=k+'analysis').input('两条引证均由教学模型提供。')
        a.text_input(key=k+'limit').input('不能外推到真实情境。')
        click(a,'提交探究报告')
        d=db.reports('s1',code)[0]['data']
        assert d['evidence_numbers']==[4,5] and d['studio']['numbers']==[4,5]
        assert len(d['studio']['tests'])==3 and 'studio_draft' not in d
        click(a,'‹　返回实验中心')
        assert pick(a,'radio','查看内容').value=='自主研究',('return',code)
        print('PASS',code,flush=True)
    a.button(key='db_role_switch').click()
    run(a)
    a.button(key='db_left_route_teacher_1').click()
    run(a)
    a.radio(key='ix_teacher').set_value('研究记录')
    run(a)
    assert len(pick(a,'selectbox','查看研究课题').options)==18
    assert any('建议追问' in x.value for x in a.info)
    a.radio(key='ix_teacher').set_value('报告复核')
    run(a)
    assert '根据研究设计追问' in pick(a,'selectbox','选择追问角度').options
    print('ALL 18 investigations, report, class and teacher prompts PASS',flush=True)


if __name__=='__main__':
    with TemporaryDirectory() as t:
        os.environ['BIOHPS_DEMO_DB']=str(Path(t)/'temporary.sqlite')
        main()
