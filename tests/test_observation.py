"""Use real saved readings including non-adjacent record numbers."""
from copy import deepcopy
from itertools import permutations
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from inquiry import records as db, bench_demo
from inquiry.models import SPECS
from inquiry.observation import controls, changes, combine, cited_picture
from inquiry.present import report_html

ROOT=Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("code",sorted(SPECS))
def test_dual_view_in_teacher_and_standalone_report(code):
    with db.rehearsal({}):
        first=[d.default for d in SPECS[code][1]]
        other=next(v for v in SPECS[code][1][0].options if v!=first[0])
        second=[other]+first[1:]
        ref=db.predict('s1',code,0,'初判')
        db.record_model('s1',ref,first)
        db.observe('s1',ref,'自填观察（未经核实） · 第五条占位')
        db.record_model('s1',ref,second)
        assert not cited_picture(db.reports()[0])
        assert 'snapshots' not in db.teacher_copy(db.reports(),['s1'])[0]['data']
        indices=combine([1],(4,6),6)
        assert indices==[1,3,5]
        db.conclude('s1',ref,indices,0,'模拟对照','适用范围有限')
        report=db.reports()[0]
        teacher=db.teacher_copy([report],['s1'])[0]
        plot=cited_picture(teacher)
        assert plot==cited_picture(report)
        assert '观察 #4' in plot and '观察 #6' in plot and '观察 #5' not in plot
        assert '只改了 1 项' in plot and '第五条占位' not in plot
        assert plot in report_html(report).decode()
        assert not cited_picture(dict(report,version='old'))
        altered=deepcopy(report)
        altered['data']['snapshots'][1]['outcome']='改动原始记录'
        assert not cited_picture(altered)
        altered=deepcopy(report)
        altered['data']['evidence'][1]='错误引用'
        assert not cited_picture(altered)


def test_merge_is_explicit_idempotent_and_bounded():
    original=[0,1,2,3]
    assert combine(original,(2,5),6)==[0,1,2,3,4]
    with pytest.raises(ValueError):
        combine(original,(5,6),6)
    with pytest.raises(ValueError):
        combine([], (0,1),6)
    assert original==[0,1,2,3]


@pytest.mark.parametrize("code",bench_demo.CASES)
def test_exercises_are_calculated_for_each_distinct_pair(code):
    a,b=bench_demo.preset(code)
    labels=changes(controls(code,a),controls(code,b))
    assert labels==[bench_demo.CASES[code][2]]
    index=next(i for i,d in enumerate(SPECS[code][1]) if d.label==labels[0])
    for x,y in permutations(SPECS[code][1][index].options,2):
        a[index],b[index]=x,y
        _,options,correct,_=bench_demo.question(code,controls(code,a),controls(code,b))
        assert len(set(options))==3
        if code=='J01':
            assert options[correct]==f'{x/y:g} 倍'
        elif code=='H16' and x==16 and y==64:
            assert correct==0
        elif code=='H24':
            assert correct==2
            a[0]=b[0]=25
            assert bench_demo.question(code,controls(code,a),controls(code,b))[2]==0
            a[0]=b[0]=5


def sandbox_app(tmp_path,monkeypatch):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'isolated.sqlite'))
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS',raising=False)
    return AppTest.from_file(str(ROOT/'app.py'),default_timeout=25)


def test_bench_scope_change_and_return(tmp_path,monkeypatch):
    app=sandbox_app(tmp_path,monkeypatch)
    app.query_params.update(view='bench',lesson='J01',keep='yes')
    app.run()
    assert not app.exception
    base='ob_demo_J01_'
    app.selectbox(key=base+'dial0').set_value(15).run()
    app.button(key=base+'isolate物镜倍数').click().run()
    assert app.selectbox(key=base+'dial0').value==10
    assert app.selectbox(key=base+'dial1').value==40
    app.button(key=base+'freeze').click().run()
    assert app.session_state[base+'first'][1]==40
    app.button(key=base+'reset').click().run()
    assert app.session_state[base+'first'][1]==10
    app.button(key='ob_exit').click().run()
    assert not app.exception
    assert 'view' not in app.query_params and 'lesson' not in app.query_params
    assert 'keep' in app.query_params and base+'first' not in app.session_state
    db.initialize()
    assert db.reports()==[]


def test_quick_quote_includes_right_numbers_and_keeps_pending_text(tmp_path,monkeypatch):
    app=sandbox_app(tmp_path,monkeypatch)
    app.query_params.update(view='bench')
    app.run()
    app.button(key='ob_demo_J01_lesson').click().run()
    assert not app.exception
    route='ix_active_s1_初中_J01'
    app.radio(key=route+'newfirstpre').set_value(0)
    next(b for b in app.button if b.label=='保留初判，打开证据').click().run()
    ref=db.reports()[0]['id']
    key=route+'_'+str(ref)
    app.button(key=key+'pin').click().run()
    db.observe('s1',ref,'自填观察（未经核实） · 不应混入对照')
    app.selectbox(key=key+'dial1').set_value(40).run()
    app.button(key=key+'pin').click().run()
    app.multiselect(key=key+'evidence').set_value([1])
    app.text_area(key=key+'analysis').input('我想保留的草稿')
    app.button(key=key+'cite').click().run()
    assert not app.exception
    assert app.multiselect(key=key+'evidence').value==[1,3,5]
    assert app.text_area(key=key+'analysis').value=='我想保留的草稿'
    app.button(key=key+'save').click().run()
    assert db.reports()[0]['data']['draft']['indices']==[1,3,5]
    app.radio(key=key+'post').set_value(0)
    app.text_input(key=key+'limit').input('范围有限')
    app.button(key=key+'send').click().run()
    assert not app.exception
    assert db.reports()[0]['data']['evidence_numbers']==[2,4,6]


@pytest.mark.parametrize('code,answer', [('J01',2),('H16',1),('H24',0)])
def test_switch_to_contrasting_case_and_back(tmp_path,monkeypatch,code,answer):
    app=sandbox_app(tmp_path,monkeypatch)
    app.query_params.update(view='bench',lesson=code)
    app.run()
    key='ob_demo_'+code+'_'
    app.button(key=key+'next').click().run()
    assert not app.exception
    a,b=bench_demo.preset(code,True)
    assert app.session_state[key+'first']==a
    assert app.session_state[key+'last']==b
    question,options,right,_=bench_demo.question(code,controls(code,a),controls(code,b))
    assert right==answer
    next(r for r in app.radio if r.label==question).set_value(options[right]).run()
    assert any('判断正确' in n.value for n in app.success)
    app.button(key=key+'next').click().run()
    assert not app.exception
    assert not app.success
    assert app.session_state[key+'last']==bench_demo.preset(code)[1]
