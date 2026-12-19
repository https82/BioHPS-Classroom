from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from inquiry.probe_kit import kit, EXAMPLES, DISCUSSION, TARGETS
from inquiry.probe_cases import PROBES


def test_public_samples_and_prompts_match_the_available_topics():
    assert set(TARGETS) == set(EXAMPLES) == set(PROBES) == set(DISCUSSION)
    page=kit().decode()
    for code, pair in EXAMPLES.items():
        assert set(pair)=={'A','B'} and pair['A']!=pair['B']
        assert all(v in page for v in [*pair.values(), DISCUSSION[code],TARGETS[code]])


@pytest.mark.parametrize('view',['review','labs','trial','unknown'])
def test_demo_bookmarks_only_apply_on_entry(view,monkeypatch,tmp_path):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'demo.sqlite'))
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS',raising=False)
    app = AppTest.from_file(str(Path(__file__).parents[1]/'app.py'),default_timeout=20)
    app.query_params['view']=view
    app.run()
    assert not app.exception
    if view=='trial':
        app.button(key='sc_exit').click().run()
    elif view=='labs':
        assert any('带回家练习' in item.label for item in app.expander)
        app.button(key='db_left_route_student_0').click().run()
    elif view=='review':
        assert app.radio(key='ix_teacher').value=='隔日独立作答'
        app.button(key='db_role_switch').click().run()
    assert app.session_state['student_page']=='首页'
    app.button(key='open_probe').click().run()
    assert app.radio(key='ix_teacher').value=='隔日独立作答'
    assert app.selectbox(key='pb_demo_course').value=='H24'
    app.radio(key='ix_teacher').set_value('报告复核').run()
    assert app.radio(key='ix_teacher').value=='报告复核'
    assert not app.exception
