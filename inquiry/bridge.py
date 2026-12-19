"""Cross-lesson review. Each assignment preserves exactly two submitted sources."""
import csv
import io
import json
from contextlib import contextmanager

from . import archive as a, records as db
from .archive_tracks import INDEX, TRACKS
from .practice_mentor import fingerprint

AXES = ('选取记录', '运算关系', '结论范围')
TAGS = ('能用数据解释并说清适用范围', '还需核对选取的记录', '还需解释运算关系', '还需限定结论', '证据不足，继续追问')
PHASES = {'pending':'待独立作答', 'answered':'待教师核对', 'reviewed':'已反馈'}


def materials(track):
    from .bridge_first import BANK as first
    from .bridge_last import BANK as last
    if type(track) is not int or not 1 <= track <= len(TRACKS):
        raise ValueError('请选择已有专题。')
    return (first if track <= 6 else last)[track]


def axis(entry):
    return {'取数不同':0, '算法不同':1, '同数异式':1}.get(entry['issue'])


def signals(row):
    """Count a cue at most once per lesson. A tentative choice is not a failure."""
    d = row['data']
    first = {axis(batch[0]) for batch in d['work']} - {None}
    last = {axis(batch[-1]) for batch in d['work']} - {None}
    resolved = {v for v in first if all(batch[-1]['issue']=='已复核'
                for batch in d['work'] if axis(batch[0])==v)}
    choice = d['judge']['choice']
    if d.get('tag')==a.TAGS[3] or choice not in (d['case']['best'], 3):
        first.add(2)
    return first, last, resolved


def groups(rows):
    latest = {}
    for r in rows:
        code, d = r['code'], r['data']
        if r['phase'] not in a.VISIBLE or code not in INDEX or not d.get('submitted'):
            continue
        key = (r['student'], code)
        stamp = (d['submitted'], r['id'])
        if key not in latest or stamp > latest[key][0]:
            latest[key] = stamp, r
    buckets = {}
    for stamp, r in sorted(latest.values(),key=lambda x:x[0]):
        if r['data']['case'] != a.cases()[r['code']]:
            continue
        key = (r['student'], INDEX[r['code']][0])
        buckets.setdefault(key, []).append(r)
    return buckets


def profile(rows):
    records = [signals(r) for r in rows]
    hits = [sum(i in s for s,_,_ in records) for i in range(3)]
    recurring = [i for i in range(3) if hits[i]>=2]
    open_count = [sum(i in end for _,end,_ in records) for i in range(2)]
    revised = [sum(i in fixed for _,_,fixed in records) for i in range(2)]
    recurring.sort(key=lambda i:(-(open_count+[0])[i],-hits[i],i))
    focus = recurring[0] if recurring else None
    pair = [r for r,(s,_,_) in zip(rows,records) if focus is None or focus in s][-2:]
    return dict(hits=hits, recurring=recurring, open=open_count, revised=revised, pair=pair)


@contextmanager
def connection(write=False):
    with a._connection(write) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS inquiry_bridge(
            id INTEGER PRIMARY KEY AUTOINCREMENT, student TEXT NOT NULL, track INTEGER NOT NULL,
            slot INTEGER NOT NULL, phase TEXT NOT NULL, updated TEXT NOT NULL, body TEXT NOT NULL,
            UNIQUE(student,track,slot))""")
        con.execute("""CREATE UNIQUE INDEX IF NOT EXISTS bridge_open
            ON inquiry_bridge(student,track) WHERE phase!='reviewed'""")
        con.execute("""CREATE TABLE IF NOT EXISTS inquiry_bridge_seen(
            student TEXT NOT NULL,track INTEGER NOT NULL,slot INTEGER NOT NULL,marked TEXT NOT NULL,
            PRIMARY KEY(student,track,slot))""")
        yield con


def _read(raw, teacher):
    r = dict(raw)
    d = json.loads(r.pop('body'))
    if not teacher:
        for name in ('evidence','decision','ai','digest'):
            d.pop(name,None)
        if r['phase']!='reviewed':
            for name in ('formula','anchor'):
                d['card'].pop(name,None)
            if 'work' in d:
                d['work'] = {'formula':d['work']['formula']}
    return dict(r,data=d)


def personal(sid):
    with connection() as con:
        return [_read(r,False) for r in con.execute(
            'SELECT * FROM inquiry_bridge WHERE student=? ORDER BY id DESC',(db._student(sid),))]


def classroom(roster):
    with connection() as con:
        return [_read(r,True) for r in con.execute('SELECT * FROM inquiry_bridge ORDER BY id DESC')
                if r['student'] in roster]


def seen(roster):
    with connection() as con:
        return {tuple(r) for r in con.execute('SELECT student,track,slot FROM inquiry_bridge_seen') if r[0] in roster}


def mark(roster,students,track,slot,exposed):
    materials(track)
    db._option(slot)
    if not students or type(exposed)!=bool or any(db._student(s) not in roster for s in students):
        raise ValueError('请在当前名册内指定学生。')
    with connection(True) as con:
        for sid in set(students):
            if exposed:
                con.execute('INSERT OR IGNORE INTO inquiry_bridge_seen VALUES(?,?,?,?)',(sid,track,slot,db._now()))
            else:
                con.execute('DELETE FROM inquiry_bridge_seen WHERE student=? AND track=? AND slot=?',(sid,track,slot))


def available(rows,sid,track,excluded=()):
    past = [r for r in rows if (r['student'],r['track'])==(sid,track)]
    if any(r['phase']!='reviewed' for r in past):
        return {}
    used = {r['slot'] for r in past}
    used.update(i for s,t,i in excluded if (s,t)==(sid,track))
    return {i:m for i,m in enumerate(materials(track)) if i not in used}


def snapshot(r):
    d = r['data']
    return dict(id=r['id'],revision=r['revision'],code=r['code'],phase=r['phase'],
                data={k:d[k] for k in ('case','work','judge','boundary','submitted','tag','comment') if k in d})


def signature(rows):
    return fingerprint([snapshot(r) for r in rows])


def issue(roster, sid, track, source_ids, digest, slot, decision, ai=None):
    if db._student(sid) not in roster or len(source_ids)!=2 or any(type(v)!=int for v in source_ids):
        raise ValueError('请在班级内选择两节不同的课。')
    materials(track)
    db._option(slot)
    with connection(True) as con:
        raw = con.execute('SELECT * FROM inquiry_archive WHERE student=?',(sid,))
        lessons = groups(a._load(r,True) for r in raw).get((sid,track),[])
        pair = [r for r in lessons if r['id'] in source_ids]
        if len(pair)!=2 or signature(lessons)!=digest:
            raise ValueError('两课记录不完整或已有更新，请刷新后重新核对。')
        past = [dict(r) for r in con.execute('SELECT student,track,slot,phase FROM inquiry_bridge WHERE student=?',(sid,))]
        excluded=con.execute('SELECT student,track,slot FROM inquiry_bridge_seen WHERE student=? AND track=?',(sid,track))
        cards = available(past,sid,track,excluded)
        if slot not in cards:
            raise ValueError('请先完成已有任务，或选择尚未布置的情境。')
        now = db._now()
        data = dict(card=cards[slot],created=now,decision=db._text(decision,300),
                    evidence=[snapshot(r) for r in pair],digest=digest)
        if ai is not None:
            from .bridge_coach import verify
            before,after,suggestion = verify(pair,cards,ai)
            data['ai'] = dict(before=before,after=after,slot=suggestion)
        return con.execute("""INSERT INTO inquiry_bridge(student,track,slot,phase,updated,body)
            VALUES(?,?,?,'pending',?,?)""",(sid,track,slot,now,json.dumps(data,ensure_ascii=False))).lastrowid


def _active(con,ref,roster,phase):
    if type(ref)!=int:
        raise ValueError('请重新选择任务。')
    row = con.execute('SELECT * FROM inquiry_bridge WHERE id=?',(ref,)).fetchone()
    if not row or row['student'] not in roster or row['phase']!=phase:
        raise ValueError('这份任务已更新或不可用，请刷新。')
    return json.loads(row['body'])


def _save(con,ref,phase,d,now):
    con.execute('UPDATE inquiry_bridge SET phase=?,updated=?,body=? WHERE id=?',
                (phase,now,json.dumps(d,ensure_ascii=False),ref))


def respond(sid,ref,formula,reason,limit):
    with connection(True) as con:
        d = _active(con,ref,{db._student(sid)},'pending')
        now = db._now()
        d.update(work=a.calculation(d['card'],formula),reason=db._text(reason,600),
                 limit=db._text(limit,300),answered=now)
        _save(con,ref,'answered',d,now)


def review(roster,ref,tag,comment):
    with connection(True) as con:
        d = _active(con,ref,roster,'answered')
        now = db._now()
        d.update(tag=TAGS[db._option(tag,len(TAGS)-1)],comment=db._text(comment,400),reviewed=now)
        _save(con,ref,'reviewed',d,now)


def summary_csv(rows):
    buf = io.StringIO(newline='')
    out = csv.writer(buf)
    out.writerow('任务,学生代号,专题,来源课一,来源轮一,来源课二,来源轮二,题目,复核重点,状态,算式核对,教师判断,模型建议重点,布置UTC,提交UTC,反馈UTC'.split(','))
    for r in rows:
        d = r['data']
        x,y = d['evidence']
        out.writerow(map(db._safe_cell,[r['id'],r['student'],TRACKS[r['track']-1][0],
            x['code'],x['id'],y['code'],y['id'],d['card']['title'],AXES[r['slot']],PHASES[r['phase']],
            d.get('work',{}).get('issue',''),d.get('tag',''),AXES[d['ai']['slot']] if 'ai' in d else '',
            d['created'],d.get('answered',''),d.get('reviewed','')]))
    return buf.getvalue().encode('utf-8-sig')
