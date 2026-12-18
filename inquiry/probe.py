"""One class, two independent responses. Keep probes separate from guided reports.

SQLite serializes writers. Student submissions are scoped to a seat and round.
Teacher actions use the revision that the teacher actually saw. A late submission
invalidates the close action instead of silently changing the attendance list.
"""
from datetime import datetime, timedelta, timezone
import json
import secrets

from . import records as db
from .catalog import lessons
from .probe_cases import PROBES

LOCAL = timezone(timedelta(hours=8))
DELAY = timedelta(hours=24)
DIMENSIONS = ('证据', '推理', '结论边界')
SESSIONS = ('pre', 'post')


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def _stamp(at):
    if not isinstance(at, datetime) or at.tzinfo is None or at.utcoffset() is None:
        raise ValueError('请核对日期和时间。')
    return at.astimezone(timezone.utc).isoformat()


def _date(s):
    return datetime.fromisoformat(s)


def local(s):
    return _date(s).astimezone(LOCAL).strftime('%Y-%m-%d %H:%M:%S')


def _table(con):
    con.execute('''CREATE TABLE IF NOT EXISTS inquiry_probes(
        id INTEGER PRIMARY KEY AUTOINCREMENT, lesson TEXT NOT NULL,
        revision INTEGER NOT NULL, phase TEXT NOT NULL, payload TEXT NOT NULL)''')


def _pack(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'))


def _unpack(row):
    if not row:
        raise ValueError('找不到这轮任务。')
    return dict(json.loads(row['payload']), ref=row['id'], code=row['lesson'],
                revision=row['revision'], phase=row['phase'])


def _read(con, ref):
    return _unpack(con.execute('SELECT * FROM inquiry_probes WHERE id=?', (ref,)).fetchone())


def _guard(run, roster):
    if not all(r['student'] in roster for r in run['rows']):
        raise ValueError('本轮有座号不在当前班级，请核对课堂目录。')


def teacher_runs(roster):
    with db.database() as con:
        _table(con)
        runs = [_unpack(r) for r in con.execute('SELECT * FROM inquiry_probes ORDER BY id DESC')]
        for run in runs:
            _guard(run, roster)
        return runs


def _write(con, run):
    data = {k: v for k, v in run.items() if k not in ('phase', 'ref', 'code', 'revision')}
    con.execute('UPDATE inquiry_probes SET payload=?, phase=?, revision=revision+1 WHERE id=?',
                (_pack(data), run['phase'], run['ref']))


def _change(ref, revision, roster, fn):
    with db.database() as con:
        con.execute('BEGIN IMMEDIATE')
        run = _read(con, ref)
        _guard(run, roster)
        if type(revision) is not int or revision != run['revision']:
            raise ValueError('本轮已有新提交或其他窗口已操作，请刷新后核对。')
        fn(run, con)
        _write(con, run)


def _people(sids, roster, *, empty=False):
    if (not isinstance(sids, (list, tuple)) or (not sids and not empty) or len(sids)>60
            or any(db._student(s) not in roster for s in sids) or len(set(sids)) != len(sids)):
        raise ValueError('请核对本轮座号，勿重复或遗漏。')
    return list(sids)


def create(code, roster, selected, mode):
    if code not in PROBES or mode not in ('paper', 'screen'):
        raise ValueError('请选择适用的课题和作答方式。')
    seats = _people(selected, roster)
    rng = secrets.SystemRandom()
    order = ['AB'[i % 2] for i in range(len(seats))]
    rng.shuffle(order)
    tickets = rng.sample(range(10000, 100000), 2 * len(seats))
    rows = [dict(student=sid, first=first, pre=None, post=None,
                 tickets={k: str(tickets.pop()) for k in SESSIONS})
            for sid, first in zip(seats, order)]
    data = dict(mode=mode, version=lessons()[code].version, cases=PROBES[code],
                created=_stamp(now()), rows=rows)
    with db.database() as con:
        _table(con)
        con.execute('BEGIN IMMEDIATE')
        earlier = [_unpack(r) for r in con.execute('SELECT * FROM inquiry_probes WHERE lesson=?', (code,))]
        if any(r['phase'] != 'closed' for r in earlier):
            raise ValueError('该课还有一轮进行中，请先处理已有任务。')
        # An earlier invitation can expose either case even without a saved response.
        past = {r['student'] for run in earlier for r in run['rows']}
        data['repeated'] = sorted(past.intersection(seats))
        return con.execute('INSERT INTO inquiry_probes(lesson,revision,phase,payload) VALUES(?,0,?,?)',
                           (code, 'pre', _pack(data))).lastrowid


def form(row, part):
    if part not in SESSIONS:
        raise ValueError('场次无效。')
    return row['first'] if part == 'pre' else ('B' if row['first'] == 'A' else 'A')


def stage(run):
    if run['phase'] == 'wait' and now() >= _date(run['due']):
        return 'post'
    return run['phase']


def _seat(run, sid):
    sid = db._student(sid)
    return next((r for r in run['rows'] if r['student'] == sid), None)


def tasks(sid):
    """Allowlist the student view. Never deliver the other prompt or teacher checks."""
    db._student(sid)
    result = []
    with db.database() as con:
        _table(con)
        for raw in con.execute('SELECT * FROM inquiry_probes ORDER BY id DESC'):
            run = _unpack(raw)
            row = _seat(run, sid)
            if not row or run['mode'] != 'screen':
                continue
            part = stage(run)
            view = dict(code=run['code'], ref=run['ref'], phase=part)
            if part in SESSIONS and row[part] is None:
                case = run['cases'][form(row, part)]
                view.update(context=case['context'], question=case['question'])
            elif part == 'closed':
                view['results'] = []
                for key in SESSIONS:
                    if row[key]:
                        case = run['cases'][form(row, key)]
                        view['results'].append(dict(part=key, text=row[key]['text'], marks=row[key]['marks'],
                                                   context=case['context'], question=case['question']))
                if not view['results']:
                    continue
            elif part == 'wait':
                view['due'] = run['due']
            result.append(view)
    return result


def submit(sid, ref, part, text):
    answer = db._text(text, 800)
    with db.database() as con:
        con.execute('BEGIN IMMEDIATE')
        run = _read(con, ref)
        row = _seat(run, sid)
        if (run['mode'] != 'screen' or not row or part not in SESSIONS or
                stage(run) != part or row[part] is not None):
            raise ValueError('本场尚未开放、已收卷或已提交，请刷新查看。')
        row[part] = dict(at=_stamp(now()), text=answer, marks=None)
        _write(con, run)


def collect(ref, revision, roster, part, present=None, at=None, assign=False):
    """Seal a sitting. On paper register the first finish or second start, in UTC."""
    def change(run, con):
        if part not in SESSIONS or stage(run) != part:
            raise ValueError('请核对场次和开放时间。')
        stamp = now()
        if run['mode'] == 'paper':
            ids = _people(present, {r['student'] for r in run['rows']}, empty=True)
            when = _stamp(at)
            if at > stamp or at < _date(run['created']).replace(second=0, microsecond=0):
                raise ValueError('请登记本轮创建后已经发生的时间，精确到分钟。')
            if part == 'post' and (when != run.get('opened') or at < _date(run['due'])):
                raise ValueError('请登记已发生的时间。第二场须在课堂结束至少 24 小时后开始。')
            for row in run['rows']:
                if row['student'] in ids:
                    row[part] = dict(at=when, marks=None)
            run[part + '_paper'] = when
        elif at is not None or present is not None:
            raise ValueError('机上提交以实际记录为准。')
        run[part + '_sealed'] = _stamp(stamp)
        if part == 'pre':
            if assign:
                if lessons()[run['code']].version != run['version']:
                    raise ValueError('课题版本有变，请取消同步布置。')
                for row in run['rows']:
                    report, added = db._start(con, row['student'], run['code'],
                                              '独立作答后，比较至少两条证据，写出解释和结论的适用范围。')
                    row['report'] = report
                    row['existing'] = not added
            run['phase'] = 'lesson'
        else:
            run['phase'] = 'review'
    _change(ref, revision, roster, change)


def finish_lesson(ref, revision, roster, at=None):
    def change(run, con):
        if run['phase'] != 'lesson':
            raise ValueError('请先收齐第一场，再确认课堂结束。')
        stamp = now()
        if run['mode'] == 'paper':
            _stamp(at)
            if not _date(run['pre_paper']) <= at <= stamp:
                raise ValueError('课堂结束时间须在第一场收卷后且不晚于现在。')
        elif at is not None:
            raise ValueError('机上作答按本机当前时间计时。')
        when = at if at is not None else stamp
        run.update(phase='wait', finished=_stamp(when), due=_stamp(when + DELAY))
    _change(ref, revision, roster, change)


def open_paper(ref, revision, roster, at):
    def change(run, con):
        when = _stamp(at)
        if run['mode'] != 'paper' or stage(run) != 'post' or run.get('opened'):
            raise ValueError('本场尚未开放或已登记。')
        if at > now() or at < _date(run['due']):
            raise ValueError('请用实际开考时间，且距离课堂结束须满 24 小时。')
        run['opened'] = when
    _change(ref, revision, roster, change)


def stack(run, *, marked=False):
    """Mix by random label. Keep the seat, sequence, prior answers and timing hidden."""
    if run['phase'] != 'review':
        return {}
    items = {}
    for row in run['rows']:
        for part in SESSIONS:
            item = row[part]
            if item and (item['marks'] is not None) == marked:
                items[row['tickets'][part]] = dict(form=form(row, part), text=item.get('text'),
                                                   marks=item['marks'])
    return dict(sorted(items.items()))


def grade(ref, revision, roster, ticket, marks):
    def change(run, con):
        if run['phase'] != 'review':
            raise ValueError('两场收卷后才能评阅。结轮后不可修改。')
        if (not isinstance(marks, (tuple, list)) or len(marks) != 3 or
                any(type(x) is not bool for x in marks)):
            raise ValueError('请逐项判断证据、推理和结论边界，也可先评另一份。')
        for row in run['rows']:
            for part in SESSIONS:
                if row['tickets'][part] == ticket and row[part]:
                    item = row[part]
                    if item['marks'] is not None and list(marks) != item['marks']:
                        item.setdefault('history', []).append(dict(at=item['graded'], marks=item['marks']))
                    item.update(marks=list(marks), graded=_stamp(now()))
                    return
        raise ValueError('该卷号没有登记交卷。')
    _change(ref, revision, roster, change)


def close(ref, revision, roster, abort=False):
    def change(run, con):
        if run['phase'] == 'closed' or (not abort and run['phase'] != 'review'):
            raise ValueError('请核对收卷和评阅进度。')
        run.update(phase='closed', closed=_stamp(now()), stopped=bool(abort))
    _change(ref, revision, roster, change)
