"""Local regression checks for mentor review, linked rechecks and legacy task data."""
from concurrent.futures import ThreadPoolExecutor

import pytest

import collaboration_store as tasks
import demo_store as store
from question_bank import BANK
from teaching_exchange import build_evidence, json_text, plan_template, task_card


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setenv('BIOHPS_DEMO_DB', str(tmp_path / 'tasks.sqlite'))
    store.initialize()


def card_for(qid='V10-M05', course='B2-S01'):
    plan = plan_template(build_evidence(course))
    plan['recommended_question_ids'] = [qid]
    return task_card(plan, '请说明支持你选择的依据。')


def test_legacy_records_keep_their_evidence_version_and_can_accept_new_tasks():
    card = card_for()
    previous = store.add_attempt('s1', BANK['V10-M05'], 0)
    with store.database() as con:
        con.executescript('''
            CREATE TABLE learning_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,task_id TEXT,student_id TEXT,
                created_at TEXT,payload TEXT, UNIQUE(task_id,student_id));
            CREATE TABLE learning_task_answers (
                task_row_id INTEGER,question_id TEXT,attempt_id INTEGER,
                PRIMARY KEY(task_row_id,question_id));
        ''')
        con.execute('INSERT INTO learning_tasks VALUES (1,?,?,?,?)',
                    (card['task_id'], 's1', store._now(), json_text(card)))
        con.execute('INSERT INTO learning_task_answers VALUES (1,?,?)',
                    ('V10-M05', previous['id']))
    before = build_evidence('B2-S01')
    assert tasks.student_tasks('s1')[0]['answers']['V10-M05']['reason'] == ''
    assert before == build_evidence('B2-S01')
    assert tasks.task_progress()[0]['answered'] == 1
    assert tasks.publish_recheck('s1', previous['id'], 'V10-M06', '请解释配子来源。') == 1
    assert len(tasks.student_tasks('s1')) == 2


def test_duplicate_tabs_and_reimports_keep_one_immutable_response(monkeypatch):
    card = card_for()
    assert tasks.import_task('s1', card) == 1
    assert tasks.import_task('s1', card) == 0
    assert tasks.publish_task(card, ['s1']) == 0
    task = tasks.student_tasks('s1')[0]
    assert task['origin'] == 'import'
    qid = 'V10-M05'
    q = BANK[qid]
    with pytest.raises(ValueError, match='理由'):
        tasks.submit_task_answer('s1', task['id'], qid, 0, '字' * (tasks.REASON_MAX + 1))
    assert not store.student_attempts('s1')
    def submit(i):
        return tasks.submit_task_answer('s1', task['id'], qid, q['answer'], f'依据 {i}')
    with ThreadPoolExecutor(max_workers=3) as pool:
        ids = {result['id'] for result in pool.map(submit, range(6))}
    assert len(ids) == len(store.student_attempts('s1')) == 1
    saved = tasks.student_tasks('s1')[0]['answers'][qid]
    assert saved['reason'].startswith('依据 ')
    tasks.submit_task_answer('s1', task['id'], qid, 0, '事后改写')
    monkeypatch.setitem(BANK, qid, {**q, 'question': '后续题库修订', 'options':['甲','乙','丙']})
    assert tasks.student_tasks('s1')[0]['answers'][qid] == saved
    result = build_evidence('B2-S01', 's1')['evidence'][0]
    assert result['reason'] == saved['reason']
    assert (result['question'], result['selected_answer']) == (q['question'], q['options'][q['answer']])
    assert not build_evidence('B2-S01', 's2')['evidence']


def test_recheck_uses_only_owned_unseen_questions_and_filters_out_of_scope_source():
    assert tasks.publish_task(card_for('V10-J01', 'B2-S03'), ['s1', 's2']) == 2
    first = tasks.student_tasks('s1')[0]
    source = tasks.submit_task_answer('s1', first['id'], 'V10-J01', 0, '依据甲')['id']
    assert not tasks.student_tasks('s2')[0]['answers']
    with pytest.raises(ValueError):
        tasks.publish_recheck('s2', source, 'V10-J02', '禁止跨人')
    store.add_attempt('s1', BANK['V10-J03'], 0)
    tasks.publish_task(card_for('V10-J04', 'B2-S03'), ['s1'])
    for blocked in ['V10-J01','V10-J03','V10-J04','V10-M05','missing']:
        assert blocked not in tasks.recheck_choices('s1', 'B2-S03')
        with pytest.raises(ValueError):
            tasks.publish_recheck('s1', source, blocked, '已经做过、分配过或超出范围')
    assert tasks.publish_recheck('s1', source, 'V10-J02', '再看配对对象。') == 1
    assert tasks.publish_recheck('s1', source, 'V10-J02', '再看配对对象。') == 0
    follow = tasks.student_tasks('s1')[0]
    assert follow['source_attempt_id'] == source
    result = tasks.submit_task_answer('s1', follow['id'], 'V10-J02', 0, '依据乙')
    packet = build_evidence('B2-S03')
    recheck = packet['evidence'][-1]
    assert recheck['reason'] == '依据乙' and recheck['recheck_of'] == f'A-{source}'
    assert not build_evidence('B2-S03', 's2')['evidence']
    with store.database() as con:
        con.execute("UPDATE attempts SET created_at='2001-01-01' WHERE id=?", (source,))
    recent = build_evidence('B2-S03', since='2001-01-02')
    assert 'recheck_of' not in recent['evidence'][-1]
    assert recent['evidence'][-1]['evidence_id'] == f'A-{result["id"]}'
    store.reset_demo(confirmed=True)
    assert not tasks.task_progress() and not tasks.student_tasks('s1')


def test_mismatched_legacy_link_cannot_reveal_another_learners_response():
    tasks.publish_task(card_for(), ['s1','s2'])
    task = tasks.student_tasks('s1')[0]
    peer = tasks.student_tasks('s2')[0]
    result = tasks.submit_task_answer('s1', task['id'], 'V10-M05', 2, '甲的理由')
    with store.database() as con:
        con.execute('UPDATE learning_task_answers SET task_row_id=?', (peer['id'],))
    assert not tasks.student_tasks('s2')[0]['answers']
    assert not build_evidence('B2-S01', 's2')['evidence']
    assert all(t['answered'] == 0 for t in tasks.task_progress())
    with pytest.raises(ValueError):
        tasks.publish_recheck('s2', result['id'], 'V10-M06', '核对依据')
    with pytest.raises(ValueError):
        tasks.submit_task_answer('s2', peer['id'], 'V10-M05', 1)


def test_review_and_recheck_remain_available_without_ai_or_with_a_stale_draft(monkeypatch):
    from streamlit.testing.v1 import AppTest
    import exchange_ui
    monkeypatch.setattr(exchange_ui, 'config_status', lambda: {'ready':False})
    teacher = AppTest.from_string(
        'from exchange_ui import render_mentor_exchange\nrender_mentor_exchange()'
    ).run(timeout=30)
    assert not teacher.exception
    teacher.multiselect(key='manual_questions_B2-S01').select('V10-M05')
    teacher.text_area(key='manual_prompt_B2-S01').input('为什么？')
    teacher.multiselect(key='manual_recipients_B2-S01').select('s1')
    next(b for b in teacher.button if '接收人' in b.label).click().run(timeout=30)
    assert not teacher.exception and not tasks.student_tasks('s2')
    row = tasks.student_tasks('s1')[0]
    teacher.session_state['mentor_generated_B2-S01'] = {'packet_id':build_evidence('B2-S01')['packet_id']}
    student = AppTest.from_string(
        "from exchange_ui import render_student_exchange\nrender_student_exchange('s1')"
    ).run(timeout=30)
    assert not student.exception
    stem = f'published_task_s1_{row["id"]}_V10-M05'
    assert student.radio(key=stem+'_choice').value is None
    student.radio(key=stem+'_choice').set_value(BANK['V10-M05']['answer'])
    student.text_area(key=stem+'_reason').input('两种情况都一样多。')
    next(b for b in student.button if b.label == '提交本题').click().run(timeout=30)
    assert not student.exception
    teacher.button(key='refresh_mentor_tasks').click().run(timeout=30)
    assert not teacher.exception
    assert any('专题记录已变化' in msg.value for msg in teacher.info)
    assert any('两种情况都一样多' in block.value for block in teacher.text)
    first = tasks.student_tasks('s1')[0]['answers']['V10-M05']
    assert first['correct']
    stem = f'recheck_s1_{first["attempt_id"]}'
    teacher.selectbox(key=stem+'_question').select('V10-M06')
    teacher.text_area(key=stem+'_note').input('请比较配子来源。')
    next(b for b in teacher.button if '确认并仅发给' in b.label).click().run(timeout=30)
    assert not teacher.exception
    follow = tasks.student_tasks('s1')[0]
    tasks.submit_task_answer('s1', follow['id'], 'V10-M06', 1, '隐性亲本只提供 a。')
    teacher.button(key='refresh_mentor_tasks').click().run(timeout=30)
    assert not teacher.exception
    assert any('隐性亲本只提供' in item.value for item in teacher.text)
    assert any('两种情况都一样多' in item.value for item in teacher.text)
    assert not tasks.student_tasks('s2')
