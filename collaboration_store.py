"""Persistent reviewed learning tasks; learners can submit only their own tasks."""
import json
from datetime import datetime,timezone,timedelta
import demo_store as ds
from question_bank import BANK
from teaching_exchange import (validate_task, json_text, task_card, read_attempts,
                               question_at_submission, COURSES)


REASON_MAX = 300
_ADDITIONS = {
    'learning_tasks': {'source_attempt_id': 'INTEGER', 'origin': "TEXT NOT NULL DEFAULT 'mentor'"},
    'learning_task_answers': {'reason': "TEXT NOT NULL DEFAULT ''", 'snapshot': 'TEXT'},
}


def initialize():
    with ds.database() as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS learning_tasks (
          id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL,
          student_id TEXT NOT NULL, created_at TEXT NOT NULL, payload TEXT NOT NULL,
          source_attempt_id INTEGER, origin TEXT NOT NULL DEFAULT 'mentor',
          UNIQUE(task_id,student_id));
        CREATE TABLE IF NOT EXISTS learning_task_answers (
          task_row_id INTEGER NOT NULL, question_id TEXT NOT NULL, attempt_id INTEGER NOT NULL,
          reason TEXT NOT NULL DEFAULT '', snapshot TEXT,
          PRIMARY KEY(task_row_id,question_id));
        CREATE INDEX IF NOT EXISTS idx_task_attempt ON learning_task_answers(attempt_id);
        CREATE TABLE IF NOT EXISTS model_requests (
          id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT NOT NULL, scene TEXT NOT NULL,
          created_at TEXT NOT NULL);
        ''')
        # A second browser tab may be opening the same older demo for the first time.
        for table, fields in _ADDITIONS.items():
            def missing():
                return fields.keys() - {r[1] for r in con.execute(f'PRAGMA table_info({table})')}
            if missing():
                if not con.in_transaction:
                    con.execute('BEGIN IMMEDIATE')
                for name in missing():
                    con.execute(f'ALTER TABLE {table} ADD COLUMN {name} {fields[name]}')


def reserve_request(actor,scene):
    """Bound cost per demo identity, including failed upstream calls; no key in DB."""
    initialize()
    if actor not in (*ds.DEMO_STUDENTS,'teacher'):raise ValueError('无效工作区')
    cutoff=(datetime.now(timezone.utc)-timedelta(hours=1)).isoformat(timespec='seconds')
    limit=12 if actor=='teacher' else 30
    with ds.database() as con:
        con.execute('BEGIN IMMEDIATE')
        count=con.execute('SELECT count(*) FROM model_requests WHERE actor=? AND created_at>=?',(actor,cutoff)).fetchone()[0]
        if count>=limit:return False
        con.execute('INSERT INTO model_requests(actor,scene,created_at) VALUES (?,?,?)',(actor,scene,ds._now()))
    return True


def _insert_task(con, card, student, *, source=None, origin='mentor'):
    return con.execute('''INSERT OR IGNORE INTO learning_tasks
        (task_id, student_id, created_at, payload, source_attempt_id, origin)
        VALUES (?,?,?,?,?,?)''',
        (card['task_id'], student, ds._now(), json_text(card), source, origin)).rowcount


def publish_task(card,recipients):
    initialize();card=validate_task(json_text(card))
    if not recipients or any(s not in ds.DEMO_STUDENTS for s in recipients):raise ValueError('请选择有效接收学生')
    with ds.database() as con:
        return sum(_insert_task(con, card, s) for s in dict.fromkeys(recipients))


def import_task(student, card):
    """A student's copy of a portable task never implies teacher publication."""
    ds._student_ok(student)
    card = validate_task(json_text(card))
    initialize()
    with ds.database() as con:
        return _insert_task(con, card, student, origin='import')


def student_tasks(student):
    ds._student_ok(student);initialize()
    with ds.database() as con:
        con.execute('BEGIN')
        rows=[dict(r) for r in con.execute('SELECT * FROM learning_tasks WHERE student_id=? ORDER BY id DESC',(student,))]
        by_id = {row['id']: row for row in rows}
        for row in rows:
            row['card']=validate_task(row.pop('payload'))
            row['answers'] = {}
        for answer in read_attempts(con, student=student, task_only=True):
            task = by_id[answer['task_row_id']]
            qid = answer['question_id']
            if qid not in task['card']['question_ids']:
                raise ValueError('该作答记录与学习任务不匹配')
            task['answers'][qid] = dict(
                question_id=qid, answer_idx=answer['answer_idx'], correct=answer['correct'],
                attempt_id=answer['id'], created_at=answer['created_at'], reason=answer['reason'],
                question=question_at_submission(answer))
    return rows


def submit_task_answer(student,task_row_id,question_id,answer_idx,reason=''):
    ds._student_ok(student);initialize()
    with ds.database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=con.execute('SELECT * FROM learning_tasks WHERE id=? AND student_id=?',(int(task_row_id),student)).fetchone()
        if row is None:raise ValueError('该学习任务不属于当前学生')
        card=validate_task(row['payload'])
        if question_id not in card['question_ids']:raise ValueError('题目不属于本任务')
        existing=con.execute('''SELECT a.id,a.correct FROM learning_task_answers t
            LEFT JOIN attempts a ON a.id=t.attempt_id AND a.question_id=t.question_id AND a.student_id=?
            WHERE t.task_row_id=? AND t.question_id=?''',(student,int(task_row_id),question_id)).fetchone()
        if existing:
            if existing['id'] is None:
                raise ValueError('学习任务与作答记录不匹配，请联系导师核对')
            return dict(existing)
        if not isinstance(reason, str) or len(reason.strip()) > REASON_MAX:
            raise ValueError(f'理由应为不超过{REASON_MAX}字的文本')
        q=BANK[question_id]
        if type(answer_idx) is not int or not 0<=answer_idx<len(q['options']):raise ValueError('请选择有效选项')
        correct=answer_idx==q['answer']
        cur=con.execute('''INSERT INTO attempts(student_id,created_at,question_id,card_id,stage,topic,
            answer_idx,correct,error_tag,question_type) VALUES (?,?,?,?,?,?,?,?,?,?)''',
            (student,ds._now(),q['id'],q['card_id'],q['grade'],q['topic'],answer_idx,int(correct),q['error_tag'],q['type']))
        con.execute('''INSERT INTO learning_task_answers(task_row_id,question_id,attempt_id,reason,snapshot)
            VALUES (?,?,?,?,?)''', (int(task_row_id),question_id,cur.lastrowid,reason.strip(),json_text(q)))
        return {'id':cur.lastrowid,'correct':correct}


def _unseen(con, student, course_id):
    seen = {r[0] for r in con.execute('SELECT question_id FROM attempts WHERE student_id=?', (student,))}
    for row in con.execute('SELECT payload FROM learning_tasks WHERE student_id=?', (student,)):
        seen.update(validate_task(row['payload'])['question_ids'])
    return [qid for qid, q in BANK.items()
            if q['card_id'] == COURSES[course_id]['card_id'] and qid not in seen]


def recheck_choices(student, course_id):
    ds._student_ok(student)
    initialize()
    with ds.database() as con:
        return _unseen(con, student, course_id)


def publish_recheck(student, source_attempt_id, question_id, instructions):
    """One distinct follow-up per reviewed answer, addressed to its owner only."""
    ds._student_ok(student)
    initialize()
    with ds.database() as con:
        con.execute('BEGIN IMMEDIATE')
        row = con.execute('''SELECT t.payload,a.question_id FROM attempts a
            JOIN learning_task_answers b ON b.attempt_id=a.id AND b.question_id=a.question_id
            JOIN learning_tasks t ON t.id=b.task_row_id AND t.student_id=a.student_id
            WHERE a.student_id=? AND a.id=?''', (student, source_attempt_id)).fetchone()
        if row is None:
            raise ValueError('找不到属于当前学生的原任务作答')
        original = validate_task(row['payload'])
        if row['question_id'] not in original['question_ids']:
            raise ValueError('原题与任务不匹配')
        if con.execute('''SELECT 1 FROM learning_tasks
                          WHERE source_attempt_id=? AND student_id=?''',
                       (source_attempt_id, student)).fetchone():
            return 0
        if question_id not in _unseen(con, student, original['course_id']):
            raise ValueError('请选择同一专题下尚未作答或分配的新题')
        card = task_card({**original,'recommended_question_ids':[question_id]}, instructions)
        return _insert_task(con, card, student, source=source_attempt_id)


def task_progress():
    initialize()
    with ds.database() as con:
        rows=[dict(r) for r in con.execute('''SELECT t.*,count(a.id) answered FROM learning_tasks t
            LEFT JOIN learning_task_answers b ON b.task_row_id=t.id
            LEFT JOIN attempts a ON a.id=b.attempt_id AND a.student_id=t.student_id
              AND a.question_id=b.question_id GROUP BY t.id ORDER BY t.id DESC''')]
    for row in rows:
        card=validate_task(row.pop('payload'));row['topic']=card['topic'];row['total']=len(card['question_ids'])
    return rows
