"""Transactions for one proposal, investigation, moderated follow-up and review.
Use the configured class database. Rows never overwrite the original prediction.
"""
import csv
from datetime import datetime, timezone
from io import StringIO
import json
import re
from contextlib import contextmanager
from contextvars import ContextVar
import sqlite3
from demo_store import database as regular_database
from .catalog import lessons, CRITIQUES

# Only the explicit rehearsal entry uses an isolated connection. No process-wide
# environment changes or files, and no shared SQLite connection across reruns.
_scratch = ContextVar('inquiry_rehearsal', default=None)

def in_rehearsal():
    return _scratch.get() is not None

@contextmanager
def database():
    scratch = _scratch.get()
    if scratch is None:
        with regular_database() as con:
            yield con
    else:
        with scratch:
            yield scratch

@contextmanager
def rehearsal(cache):
    con = sqlite3.connect(':memory:')
    con.row_factory = sqlite3.Row
    token = _scratch.set(con)
    try:
        initialize()
        with con:
            con.executemany('INSERT INTO inquiry_reports(id,student,lesson,version,step,updated,data) VALUES(?,?,?,?,?,?,?)',
                            cache.get('rows', ()))
        try:
            yield
        finally:
            cache['rows'] = [tuple(r) for r in con.execute(
                'SELECT id,student,lesson,version,step,updated,data FROM inquiry_reports ORDER BY id')]
    finally:
        _scratch.reset(token)
        con.close()

STATUS = ('待开始','探究中','待教师复核','待学生复测','待教师评价','已完成','旧版存档')

def initialize():
    with database() as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS inquiry_reports(
          id INTEGER PRIMARY KEY AUTOINCREMENT, student TEXT NOT NULL, lesson TEXT NOT NULL,
          version TEXT NOT NULL, step INTEGER NOT NULL, updated TEXT NOT NULL, data TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS inquiry_owner ON inquiry_reports(student,lesson,step);
        CREATE UNIQUE INDEX IF NOT EXISTS inquiry_active
          ON inquiry_reports(student,lesson) WHERE step<2;
        ''')
        # Release open-task slots without discarding the original learner submissions.
        for code,version in con.execute('SELECT DISTINCT lesson,version FROM inquiry_reports WHERE step<5').fetchall():
            if code in lessons() and version!=lessons()[code].version:
                con.execute('UPDATE inquiry_reports SET step=6 WHERE lesson=? AND version=? AND step<5',(code,version))

def _now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def _text(v, length=600, required=True):
    v=v.strip() if isinstance(v,str) else ''
    if (not v and required) or len(v)>length:
        raise ValueError('请填写内容并检查字数。')
    return v

def _student(s):
    if not isinstance(s,str) or not re.fullmatch(r's[1-9][0-9]{0,2}',s):
        raise ValueError('学生编号无效')
    return s

def _option(x,maximum=2):
    if type(x)!=int or not 0<=x<=maximum:
        raise ValueError('请先做出选择。')
    return x

def _unpack(row):
    if not row:raise ValueError('记录不存在或不属于当前学生。')
    d=dict(row)
    d['data']=json.loads(d['data'])
    return d

def reports(student=None,lesson=None):
    where=[];params=[]
    if student is not None:
        where.append('student=?');params.append(_student(student))
    if lesson:
        where.append('lesson=?');params.append(lesson)
    with database() as con:
        return [_unpack(r) for r in con.execute('SELECT * FROM inquiry_reports'+
            (' WHERE '+' AND '.join(where) if where else '')+' ORDER BY id DESC',params)]

def _select(con,ref,student=None):
    query='SELECT * FROM inquiry_reports WHERE id=?'
    if student is not None:
        return _unpack(con.execute(query+' AND student=?',(ref,_student(student))).fetchone())
    return _unpack(con.execute(query,(ref,)).fetchone())

def _start(con,student,lesson,instruction):
    lab=lessons()[lesson]
    prior=con.execute('SELECT id FROM inquiry_reports WHERE student=? AND lesson=? AND step<2',
                      (_student(student),lesson)).fetchone()
    if prior:return prior[0],False
    ts=_now()
    data=dict(title=lab.title,question=lab.question,created=ts,instruction=instruction,trials=[])
    if in_rehearsal():
        data['rehearsal']=True
    ref=con.execute('INSERT INTO inquiry_reports(student,lesson,version,step,updated,data) VALUES(?,?,?,?,?,?)',
                    (student,lesson,lab.version,0,ts,json.dumps(data,ensure_ascii=False))).lastrowid
    return ref,True

def assign(lesson,recipients,instruction):
    note=_text(instruction,300)
    if not recipients:raise ValueError('请选择接收的学生。')
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        return sum(_start(con,s,lesson,note)[1] for s in dict.fromkeys(recipients))

def _save(con,row,step,**values):
    data=row['data']
    data.update(values)
    con.execute('UPDATE inquiry_reports SET step=?,updated=?,data=? WHERE id=?',
                (step,_now(),json.dumps(data,ensure_ascii=False),row['id']))

def _check(row,step):
    if row['step']!=step:
        raise ValueError('状态已经变化，请刷新后再查看。')
    lesson=lessons()[row['lesson']]
    if row['version']!=lesson.version:
        raise ValueError('任务版本已更新。请先导出旧记录，再由教师核对。')
    return lesson

def predict(student,lesson,choice,reason):
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        ref,_=_start(con,student,lesson,'')
        row=_select(con,ref,student)
        lab=_check(row,0)
        _save(con,row,1,prediction=lab.options[_option(choice)],pre=choice,reason=_text(reason,400,False),predicted_at=_now())
        return ref

def observe(student,ref,observation):
    return _record(student,ref,observation,None)

def consult(student,ref,answer):
    from .sources import SOURCES
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=_select(con,ref,_student(student))
        lab=_check(row,1)
        src=SOURCES.get(lab.id)
        data=row['data']
        if not src or 'source_check' in data:
            raise ValueError('本轮无法重复收录史料。')
        if len(data['trials'])>=20:
            raise ValueError('本轮观察簿已满。')
        i=_option(answer,1)
        check=dict(cite=src.cite,url=src.url,question=src.question,selected=src.alternatives[i],
                   supported=i==0,reason=src.reason,debate=src.debate,number=4+len(data['trials']),recorded=_now())
        _save(con,row,1,trials=data['trials']+[src.evidence()],source_check=check)

def record_model(student,ref,values):
    """Recompute from the dial values. Free text cannot impersonate model readings."""
    return _record(student,ref,None,values)

def _record(student,ref,observation,values):
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=_select(con,ref,_student(student))
        lab=_check(row,1)
        if lab.archive:
            raise ValueError('资料评议限定使用所给材料。')
        trials=row['data']['trials']
        snapshots=row['data'].get('snapshots',[])
        if values is not None:
            from .models import SPECS, compute
            frame,observation=compute(lab.id,values)
            controls={dial.label:v for dial,v in zip(SPECS[lab.id][1],values)}
            snapshots.append(dict(number=len(trials)+4,controls=controls,outcome=frame.observation))
        elif not isinstance(observation,str) or not observation.startswith(('自填观察（未经核实） · ','模拟汇总 · ')):
            raise ValueError('请注明观察来源。')
        record=_text(observation,650)
        if record in trials: return False
        if len(trials)>=20: raise ValueError('本轮已收集 20 条记录，请先完结报告。')
        _save(con,row,1,trials=trials+[record],snapshots=snapshots)
        return True

def compare_snapshots(a,b):
    if a['controls'].keys()!=b['controls'].keys():
        return '两轮模型设置不同，请分别检查。'
    changed=[f'{label} 从 {v} 到 {b["controls"][label]}'
             for label,v in a['controls'].items() if b['controls'][label]!=v]
    prefix=f'观察 {a["number"]} 与 {b["number"]}　'
    if not changed:return prefix+'所有控件相同。'
    return prefix+'，'.join(changed)+('。只有一项设置不同，请比较观察结果。' if len(changed)==1 else
               '。多项设置同时变化，不能把差异仅归给其中一项。')

def critique(student,ref,choice):
    """Preserve the learner's first source critique separately from empirical evidence."""
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=_select(con,ref,_student(student))
        lab=_check(row,1)
        if not lab.archive or 'audit' in row['data']:
            raise ValueError('当前报告不可重复评议。')
        claim,yes,no,why=CRITIQUES[lab.id]
        choice=_option(choice,1)
        _save(con,row,1,audit=dict(claim=claim,selected=(yes,no)[choice],supported=choice==0,
                                   rationale=why,recorded=_now()))

def pool(row):
    lab=lessons()[row['lesson']]
    return [str(t)+' · '+v+(' ｜ '+lab.unit+' '+str(lab.values[i]) if lab.values else '')
            for i,(t,v) in enumerate(lab.exhibits)]+row['data']['trials']

def save_draft(student,ref,selected,choice,explanation,boundary,picks=None):
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=_select(con,ref,_student(student))
        _check(row,1)
        maximum=len(pool(row))-1
        indices=list(dict.fromkeys(_option(i,maximum) for i in selected))
        if len(indices)>5:
            raise ValueError('最多暂存五条引用。')
        draft=dict(indices=indices,choice=None if choice is None else _option(choice),
                   explanation=_text(explanation,600,False),boundary=_text(boundary,360,False),saved=_now())
        if picks is not None:
            from .short_report import validate
            validate(lessons()[row['lesson']],row,indices,picks,allow_empty=True)
            draft['picks']=picks
        _save(con,row,1,draft=draft)

def teacher_copy(rows,roster):
    visible=[]
    for row in rows:
        if row['student'] not in roster:
            continue
        data=row['data']
        if 'submitted' not in data:
            data={k:data[k] for k in ('title','instruction','created','question') if k in data}
        else:
            data={k:v for k,v in data.items() if k not in ('draft','studio_draft')}
            if 'practice' in data and not data['practice'].get('finished'):
                data.pop('practice')
        visible.append(dict(row,data=data))
    return visible

def conclude(student,ref,selected,choice,explanation,boundary,picks=None):
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=_select(con,ref,_student(student))
        lab=_check(row,1)
        options=pool(row)
        indices=list(dict.fromkeys(selected))
        if not 2<=len(indices)<=5:
            raise ValueError('选择 2 至 5 条不同证据进行比较。')
        evidence=[options[_option(x,len(options)-1)] for x in indices]
        if picks is not None:
            from .short_report import fields
            explanation,boundary=fields(lab,row,indices,picks)
            row['data']['picks']=picks
        row['data'].pop('draft',None)
        _save(con,row,2,final=lab.options[_option(choice)],post=choice,explanation=_text(explanation),
              boundary=_text(boundary,360),evidence=evidence,evidence_numbers=[i+1 for i in indices],submitted=_now())

def publish(ref,prompt,decision,diagnostic=None,origin='教师自拟',ballot=None,study_pick=None):
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=_select(con,ref)
        _check(row,2)
        if decision not in ('理由可支持','理由有冲突','还需追问'):
            raise ValueError('请先复核该份报告。')
        if diagnostic and (diagnostic.get('id')!=ref or diagnostic.get('version')!=row['version']):
            raise ValueError('不能沿用其他记录的建议。')
        from .review import check_origin, validate
        if diagnostic:
            validate(row,diagnostic)
        prompt=_text(prompt,400)
        trace=check_origin(row,prompt,origin,diagnostic)
        if study_pick:
            from .studio_review import check
            sentence,item=check(row,study_pick)
            trace['research_choice']=dict(sentence=sentence,title=item['title'],matched=origin==item['title'])
        from .question_pair import result
        comparison=result(row,diagnostic,ballot) if ballot is not None else {}
        _save(con,row,3,prompt=prompt,decision=decision,suggestion=diagnostic or {},prompt_trace=trace,
              draft_comparison=comparison,published=_now())

def respond(student,ref,text):
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=_select(con,ref,_student(student))
        _check(row,3)
        _save(con,row,4,reply=_text(text),replied=_now())

def assess(ref,rubric,feedback,focus='auto'):
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=_select(con,ref)
        _check(row,4)
        if len(rubric)!=3 or any(type(x)!=bool for x in rubric):raise ValueError('请逐项选择已达到或待完善，未选择的项目不会自动评分。')
        additions={}
        if not row['data'].get('rehearsal'):
            from .practice import plan
            additions['practice']=plan(con,row,rubric,focus)
        _save(con,row,5,rubric=rubric,rubric_confirmed=True,feedback=_text(feedback,400),closed=_now(),**additions)

def mark_read(student,ref):
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=_select(con,ref,_student(student))
        _check(row,5)
        if not row['data'].get('feedback_read'):
            _save(con,row,5,feedback_read=_now())

def _safe_cell(s):
    s=str(s)
    return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s

def csv_bytes(rows):
    buf=StringIO(newline='')
    w=csv.writer(buf)
    keys=['title','instruction','prediction','reason','evidence','final','explanation','boundary','decision','prompt','reply','rubric','feedback']
    fields='报告编号,学生代号,实验编号,版本,进度,UTC更新时间,实验,任务说明,初判,初判理由,证据,修订结论,解释,局限,教师复核,教师追问,迁移回答,量规三个维度,教师反馈,资料质疑,观察簿,引用源编号,史料出处,史料问题,史料判断,追问来源,教师改写,虚构试讲,试评甲来源,试评乙来源,教师偏好,试评依据,巩固练习重点,推荐依据,练习类型,首次练习选择,首次练习解释,新问题,学生新解释,点评判断,练习点评'.split(',')
    study_fields='自主研究题目,研究设计对数,首对改变因素数,单独改变争议因素对数,选用设计序号,反例判断,判断与所选记录一致,研究解释,研究局限,研究迁移题,研究迁移回答'.split(',')
    w.writerow(fields+study_fields)
    for r in rows:
        line=[r['id'],r['student'],r['lesson'],r['version'],STATUS[r['step']],r['updated']]
        line.extend(r['data'].get(k,'') for k in keys)
        line.extend([r['data'].get('audit',{}).get('selected',''),r['data'].get('trials',[]),r['data'].get('evidence_numbers',[])])
        src=r['data'].get('source_check',{})
        trace=r['data'].get('prompt_trace',{})
        line.extend([src.get('url',''),src.get('question',''),src.get('selected',''),trace.get('origin',''),
                     trace.get('changed',''),'是' if r['data'].get('rehearsal') else ''])
        comp=r['data'].get('draft_comparison',{})
        line.extend([comp.get(k,{}).get('source','') for k in ('甲','乙')]+[comp.get('preference',''),comp.get('reason','')])
        p=r['data'].get('practice',{})
        if p.get('finished'):
            from .practice import FOCUS
            first=p.get('first',{})
            review=p.get('review',{})
            line.extend([FOCUS[p['focus']],p['reason'],'重读证据' if p['mode']=='rewrite' else '复习情境' if p['repeat'] else '情境练习',
                         first.get('selected',''),first.get('text',''),p['case']['reflect'],p['response'],
                         review.get('decision',''),review.get('comment','')])
        else:
            line.extend(['']*9)
        study=r['data'].get('studio',{})
        if study.get('stage')=='finished':
            from .studio import VERDICTS
            tests=study['tests']
            line.extend([study['case']['title'],len(tests),len(tests[0]['changed']),
                         sum(t['axis'] in (0,1) for t in tests),[i+1 for i in study['chosen']],
                         VERDICTS[study['verdict']],'是' if study['verdict']==study['expected'] else '否',
                         study['explanation'],study['boundary'],study['case']['transfer'],study['reply']])
        else:
            line.extend(['']*len(study_fields))
        w.writerow([_safe_cell(' / '.join(map(str,x)) if isinstance(x,list) else x) for x in line])
    return buf.getvalue().encode('utf-8-sig')
