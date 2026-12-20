"""Exercise the real public page controls using synthetic data and no model requests."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from inquiry.interior import STUDENT, TEACHER


@pytest.fixture
def app(tmp_path,monkeypatch):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'pages.sqlite'))
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS',raising=False)
    return AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=25)


@pytest.mark.parametrize('view',list(STUDENT)+list(TEACHER))
def test_bookmarks_open_once_and_leave_normally(app,view):
    teacher=view in TEACHER
    app.query_params['view']=view
    app.run()
    assert not app.exception
    assert app.session_state['teacher_page' if teacher else 'student_page']==(TEACHER if teacher else STUDENT)[view]
    assert app.session_state['demo_actor']==('教师' if teacher else '学生A')
    if teacher:
        app.button(key='db_role_switch').click().run()
    else:
        app.button(key='db_left_route_student_0').click().run()
    assert not app.exception
    assert app.session_state['student_page']=='首页'


def test_course_to_matched_exercise_and_blank_submission(app):
    app.query_params['view']='course'
    app.run()
    app.button(key='jr_quiz_s1_BIO-001').click().run()
    assert not app.exception
    assert app.session_state['q_topic_s1_初中_基础与理解_生物体的结构层次']=='细胞的基本结构'
    answer=app.radio(key='answer_choice_s1_BIO-001-initial')
    assert answer.value is None
    next(b for b in app.button if b.label=='提交并查看反馈').click().run()
    assert any('请先选择' in alert.value for alert in app.warning)
    assert 'quiz_feedback_s1_BIO-001-initial' not in app.session_state
    answer=app.radio(key='answer_choice_s1_BIO-001-initial')
    answer.set_value('细胞壁、叶绿体和大液泡')
    next(b for b in app.button if b.label=='提交并查看反馈').click().run()
    assert not app.exception
    assert not app.session_state['quiz_feedback_s1_BIO-001-initial']['correct']
    app.button(key='db_left_route_student_6').click().run()
    assert not app.exception
    assert '细胞的基本结构' in app.button(key='fc_drill_s1').label
    app.button(key='fc_drill_s1').click().run()
    assert not app.exception
    assert app.session_state['q_topic_s1_初中_基础与理解_生物体的结构层次']=='细胞的基本结构'


def test_no_direct_question_uses_current_theme(app):
    app.query_params['view']='course'
    app.run()
    app.selectbox(key='course_card_初中_生物体的结构层次').select('BIO-002').run()
    assert app.button(key='jr_quiz_s1_BIO-002').label=='练习本主题'
    app.button(key='jr_quiz_s1_BIO-002').click().run()
    assert not app.exception
    assert app.session_state['q_chapter_s1_初中_基础与理解']=='生物体的结构层次'
