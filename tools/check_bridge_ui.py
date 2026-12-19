"""Exercise both cross-lesson handoffs with real Streamlit sessions and temporary SQLite."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from streamlit.testing.v1 import AppTest
import classroom
import demo_store
from inquiry import archive, bridge, bridge_trial


TRACK, SLOT = 5, 2
DECISION = '教师私记：两课都调整过取数，换到补种情境后再核对。'
REASON = '原有苗存活 36－10＝26 株。用原有的 40 株作分母，成活率是 65%。'
LIMIT = '两批苗的观察时间不同，不能据此证明哪个季节更适合栽树。'
COMMENT = '能区分原有苗和补种苗。下一步请把两批的观察时长也对齐。'


def run(app):
    app.run()
    assert not app.exception, [(x.message, x.stack_trace) for x in app.exception]
    assert not app.error, [x.value for x in app.error]
    return app


def start(view=None):
    app = AppTest.from_file(str(ROOT / ('app.py' if view else 'classroom.py')), default_timeout=35)
    if view:
        app.query_params['view'] = view
    return run(app)


def widget(items, label):
    matches = [x for x in items if x.label == label]
    assert len(matches) == 1, (label, [x.label for x in items])
    return matches[0]


def click(app, label):
    button = widget(app.button, label)
    assert not button.disabled, label
    button.click()
    run(app)


def view(app):
    types = ('markdown', 'caption', 'info', 'warning', 'success', 'text', 'text_area', 'text_input')
    return '\n'.join(w.value for kind in types for w in getattr(app, kind) if isinstance(w.value, str))


def assign(teacher, name):
    assert teacher.radio(key='ix_teacher').value == '跨课复核'
    assert teacher.selectbox(key='bx_group').value == ('s1', TRACK)
    assert len(teacher.selectbox(key='bx_group').options) == 3
    rows = bridge.groups(archive.classroom(['s1']))['s1', TRACK]
    assert [r['code'] for r in rows] == ['J63', 'J51']
    for r in rows:
        assert r['data']['judge']['reason'] in view(teacher)
        assert r['data']['work'][1][0]['formula'] in view(teacher)
    card = bridge.materials(TRACK)[SLOT]
    choices = widget(teacher.radio, '给' + name + '选择一份新材料')
    assert choices.value != SLOT
    choices.set_value(SLOT)
    run(teacher)
    assert card['anchor'] in view(teacher)
    widget(teacher.text_area, '布置理由，可按两课原话改写').input(DECISION)
    click(teacher, '确认布置给' + name)
    assert '任务在进行' in view(teacher)
    assert not bridge.personal('s2') and not bridge.classroom(['s2'])
    task, = bridge.personal('s1')
    assert task['phase'] == 'pending' and task['slot'] == SLOT
    assert not {'decision', 'evidence', 'ai', 'digest'} & task['data'].keys()
    assert not {'anchor', 'formula'} & task['data']['card'].keys()
    teacher.radio(key='bx_mode').set_value('作答与反馈')
    run(teacher)
    assert DECISION in view(teacher) and '等待学生独立提交' in view(teacher)
    return card


def respond(student, card):
    assert widget(student.radio, '查看内容').value == '跨课复核'
    assert card['title'] in view(student) and card['ask'] in view(student)
    assert not any(x in view(student) for x in (DECISION, card['anchor'], '教师核对依据'))
    assert 'ix_teacher' not in student.session_state and 'bx_mode' not in student.session_state
    expr = '我的算式'
    widget(student.text_input, expr).input('X+1')
    widget(student.text_area, '用表中的数或条件解释你的判断').input(REASON)
    widget(student.text_input, '你的结论适用于什么范围？还缺哪条信息？').input(LIMIT)
    click(student, '提交独立作答')
    assert student.warning and bridge.personal('s1')[0]['phase'] == 'pending'
    assert REASON in view(student) and LIMIT in view(student)
    widget(student.text_input, expr).input('(C-D)*100/A')
    click(student, '提交独立作答')
    task, = bridge.personal('s1')
    assert task['phase'] == 'answered' and task['data']['work'] == {'formula': '(C-D)*100/A'}
    assert REASON in view(student) and LIMIT in view(student)
    assert not any(x in view(student) for x in (DECISION, card['anchor'], '教师核对依据', '算式核对'))
    assert not any(x.label == '提交独立作答' for x in student.button)


def feedback(teacher, student, card):
    run(teacher)
    assert all(s in view(teacher) for s in (REASON, LIMIT, DECISION, card['anchor'], '已复核'))
    assert teacher.get('download_button')
    widget(teacher.radio, '结合计算、解释和适用范围，作出本题判断').set_value(0)
    widget(teacher.text_area, '指出一处具体证据，给出下一步建议').input(COMMENT)
    click(teacher, '发回反馈和核对依据')
    task, = bridge.classroom(['s1'])
    assert task['phase'] == 'reviewed' and task['data']['decision'] == DECISION
    exported = bridge.summary_csv([task]).decode('utf-8-sig')
    assert card['title'] in exported and all(x not in exported for x in (REASON, LIMIT, COMMENT, DECISION))
    run(student)
    assert all(s in view(student) for s in (REASON, LIMIT, card['anchor'], COMMENT, bridge.TAGS[0]))
    assert DECISION not in view(student)
    assert 'decision' not in bridge.personal('s1')[0]['data']
    teacher.radio(key='bx_mode').set_value('比较与布置')
    run(teacher)
    choices, = [x for x in teacher.radio if x.label.endswith('选择一份新材料')]
    assert len(choices.options) == 2 and all(card['title'] not in opt for opt in choices.options)


def other_student(app, card):
    widget(app.radio, '查看内容').set_value('跨课复核')
    run(app)
    assert '先完成同一专题' in view(app)
    assert all(x not in view(app) for x in (card['title'], card['anchor'], DECISION, REASON, LIMIT, COMMENT))
    assert not any(x.key in ('bx_student_s1', 'bx_record') for x in app.selectbox)
    assert 'ix_teacher' not in app.session_state and 'bx_mode' not in app.session_state


def demo():
    demo_store.initialize()
    bridge_trial.seed()
    teacher = start('bridge')
    card = assign(teacher, demo_store.DEMO_STUDENTS['s1']['label'])
    student = start('bridge-student')
    respond(student, card)
    feedback(teacher, student, card)
    student.selectbox(key='db_toolbar_actor').select('学生B')
    run(student)
    student.button(key='db_left_route_student_2').click()
    run(student)
    other_student(student, card)
    print('PASS demo links, two submitted sources, teacher choice, resubmission guard, feedback and switch', flush=True)


def login(app, code):
    widget(app.text_input, '个人邀请码').input(code)
    click(app, '进入课堂')
    assert '_class_code' not in app.session_state


def school():
    codes = classroom.create_classroom(3)
    teacher = start()
    login(teacher, codes['teacher'])
    assert demo_store.db_path() == classroom.database_path() and os.getenv('BIOHPS_LOCAL_CLASS') == '1'
    assert not bridge.classroom(['s1'])
    bridge_trial.seed()
    teacher.radio(key='ix_teacher').set_value('跨课复核')
    run(teacher)
    assert not any(x.label == '获取选题建议' or x.key == 'bx_try' for x in teacher.button)
    card = assign(teacher, '01号')
    student = start()
    login(student, codes['s1'])
    click(student, '跨课复核　·　待作答 1 份')
    respond(student, card)
    feedback(teacher, student, card)
    for app in (student, teacher):
        click(app, '退出课堂')
        assert classroom.SESSION not in app.session_state and not app.radio
        assert not any(k.startswith('bx_') for k in app.session_state)
        login(app, codes['s2'])
        other_student(app, card)
    print('PASS single-class inbox, feedback and same-device student/teacher logout to a second student', flush=True)


def trial_and_library():
    app=start('bridge-demo')
    for i,sid in enumerate(('s1','s2','s3')):
        app.radio(key='bxtrial_choice').set_value(sid)
        run(app)
        app.radio(key='bxtrial_lens').set_value('插条成活率')
        app.slider(key='fs_slider_J51').set_value(5)
        run(app)
        assert app.slider(key='fs_slider_J51').value==5
        app.button(key='fs_reset_limits').click()
        run(app)
        assert app.slider(key='fs_slider_J51').value==10
        next(x for x in app.radio if x.key.endswith('slot')).set_value(i)
        run(app)
        click(app,'确认布置给'+bridge_trial.ROSTER[sid])
        assert not app.text_input(key='bxtrial_sexpr').value
        assert bridge.materials(5)[i]['anchor'] not in view(app)
        app.button(key='bxtrial_fill').click()
        run(app)
        click(app,'提交独立作答')
        app.button(key='bxtrial_example').click()
        run(app)
        click(app,'发回反馈和核对依据')
        assert bridge_trial.SAMPLES[i][4] in view(app)
        assert app.get('download_button')
        pick=next(x for x in app.radio if x.key.endswith('pick'))
        pick.set_value('不变')
        click(app,'检验我的预测')
        assert '沿用你的原式' in view(app)
        click(app,'重新预测')
        assert '沿用你的原式' not in view(app)
        app.button(key='bxtrial_reset').click()
        run(app)
    assert not bridge.classroom(bridge_trial.ROSTER) and not archive.classroom(bridge_trial.ROSTER)
    app.button(key='bxtrial_exit').click()
    run(app)
    app.radio(key='bx_mode').set_value('备课题库与打印')
    run(app)
    app.selectbox(key='bx_plan').select(12)
    run(app)
    app.radio(key='bx_preview_12').set_value(2)
    run(app)
    assert bridge.materials(12)[2]['anchor'] in view(app)
    app.checkbox(key='bx_seen_12_2all').check()
    run(app)
    click(app,'登记已见过')
    assert bridge.seen(['s1'])=={('s1',12,2)}
    click(app,'去布置研读课')
    assert app.selectbox(key='arc_assign').value=='J22'
    demo_store.reset_demo(confirmed=True)
    print('PASS isolated three-scenario rehearsal, print library, exposure and related course',flush=True)


def main():
    os.chdir(ROOT)
    with TemporaryDirectory(prefix='biohps_bridge_') as temp, patch.dict(os.environ), \
            patch('service.call_ai', side_effect=AssertionError('Unexpected model call')) as call:
        os.environ.pop('BIOHPS_LOCAL_CLASS', None)
        os.environ['BIOHPS_DEMO_DB'] = str(Path(temp) / 'demo.sqlite')
        os.environ['BIOHPS_CLASS_DIR'] = str(Path(temp) / 'school')
        demo_store.initialize()
        trial_and_library()
        demo()
        school()
        call.assert_not_called()


if __name__ == '__main__':
    main()
