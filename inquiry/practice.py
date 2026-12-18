"""Optional practice anchored to a completed teacher assessment.

Every event stays inside its source report. Prior assessments are scoped by
student, lesson and version. Final feedback never overwrites the original rubric.
"""
from . import records as db
from .catalog import lessons
from .transfer_cases import CASES

FOCUS = {'evidence':'选择证据','reasoning':'解释推理','boundary':'结论边界','extend':'综合迁移'}
DIMENSIONS = tuple(FOCUS)[:3]
VERDICTS = ('解释有依据','还需要补充')
AUTOMATIC = 'auto'


def _rubric(row):
    marks=row['data'].get('rubric')
    return isinstance(marks,(tuple,list)) and len(marks)==3 and all(type(v) is bool for v in marks)


def prior(con,row):
    result=[]
    for raw in con.execute('SELECT * FROM inquiry_reports WHERE student=? AND lesson=? AND version=? '
                           'AND step=5 AND id<? ORDER BY id DESC LIMIT 2',
                           (row['student'],row['lesson'],row['version'],row['id'])):
        other=db._unpack(raw)
        if _rubric(other) and other['data'].get('rubric_confirmed'):
            result.append(other)
    return result


def recommendation(marks,history,override=AUTOMATIC):
    """Prefer a recurring gap among currently unmarked criteria, never a quiz score."""
    if override!=AUTOMATIC:
        if override not in FOCUS:
            raise ValueError('请选择可用的练习重点。')
        return override,'教师根据这次迁移回答，指定练习「'+FOCUS[override]+'」。'
    gaps=[i for i,met in enumerate(marks) if not met]
    if not gaps:
        return 'extend','本次教师评价的三项都已达到，接下来换一个角度检验解释。'
    streak={i:1 for i in gaps}
    for i in gaps:
        for other in history:
            if other['data']['rubric'][i]:
                break
            streak[i]+=1
    index=max(gaps,key=lambda i:streak[i])
    field=DIMENSIONS[index]
    if streak[index]>1:
        ids='、'.join('#'+str(r['id']) for r in history[:streak[index]-1])
        reason=f'本次与此前同课报告 {ids} 中，连续 {streak[index]} 份的「{FOCUS[field]}」都待完善。'
    else:
        reason='本次教师评价中，「'+FOCUS[field]+'」待完善。'
    if len(gaps)>1:
        reason+='多项待完善时优先练习连续出现的项，次数相同按证据、推理、边界排序。'
    return field,reason


def _rewrite(row,focus):
    """For lessons without a fresh case, use only the learner's actual citations."""
    d=row['data']
    items=[f'记录 {i}　{v}' for i,v in zip(d['evidence_numbers'],d['evidence'])]
    context='\n'.join([d['question'],*items])
    questions={
        'evidence':'从这些记录中选出最关键的两条。分别说明它们提供了什么信息，为什么适合放在一起看。',
        'reasoning':'用自己的话补全一段推理。先给出记录编号和事实，再解释为什么这些事实支持或削弱你的判断。',
        'boundary':'找出这组证据仍无法排除的一种解释，再把原结论改写得更准确。请注明依据。',
        'extend':'假如同伴质疑你的判断，哪个事实最能回应？再指出一个即使保留了它也无法回答的问题。',
    }
    return dict(context=context,reflect=questions[focus])


def plan(con,row,marks,override=AUTOMATIC):
    history=prior(con,row)
    focus,reason=recommendation(marks,history,override)
    case=CASES.get(row['lesson'],{}).get(focus)
    repeat=bool(case and any(r['data'].get('practice',{}).get('case')==case and
                              r['data']['practice'].get('first') for r in history))
    return dict(focus=focus,reason=reason,manual=override!=AUTOMATIC,
                mode='case' if case else 'rewrite',repeat=repeat,case=dict(case) if case else _rewrite(row,focus))


def _load(con,sid,ref):
    row=db._select(con,ref,db._student(sid))
    db._check(row,5)
    if not _rubric(row) or row['data'].get('rehearsal'):
        raise ValueError('需要先完成教师评价。')
    return row,row['data'].get('practice')


def start(sid,ref,old_focus=None):
    with db.database() as con:
        con.execute('BEGIN IMMEDIATE')
        row,p=_load(con,sid,ref)
        if p is None:
            if old_focus not in FOCUS:
                raise ValueError('旧报告需要先选择练习重点。')
            p=plan(con,row,row['data']['rubric'],old_focus)
            p.update(manual=False,reason='来自旧报告，本次练习重点由你自行选择。')
        if p.get('started'):
            raise ValueError('练习已开始，请刷新后继续。')
        p['started']=db._now()
        db._save(con,row,5,practice=p,feedback_read=row['data'].get('feedback_read') or p['started'])


def answer(sid,ref,choice,reason):
    with db.database() as con:
        con.execute('BEGIN IMMEDIATE')
        row,p=_load(con,sid,ref)
        if not p or not p.get('started') or 'first' in p or p['mode']!='case':
            raise ValueError('本次练习不接受重复初答。')
        index=db._option(choice,1)
        p['first']=dict(selected=p['case']['correct' if index==0 else 'foil'],matched=index==0,
                        text=db._text(reason,400),at=db._now())
        db._save(con,row,5,practice=p)


def complete(sid,ref,text):
    with db.database() as con:
        con.execute('BEGIN IMMEDIATE')
        row,p=_load(con,sid,ref)
        if not p or not p.get('started') or 'response' in p or (p['mode']=='case' and 'first' not in p):
            raise ValueError('练习进度已变化，请刷新后核对。')
        p.update(response=db._text(text),finished=db._now())
        db._save(con,row,5,practice=p)


def review(ref,roster,decision,comment,diagnostic=None):
    with db.database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=db._select(con,ref)
        db._check(row,5)
        p=row['data'].get('practice')
        if row['student'] not in roster or not p or not p.get('finished') or 'review' in p:
            raise ValueError('这份练习不能重复点评，或不属于当前班级。')
        if decision not in VERDICTS:
            raise ValueError('请先核对学生的新解释。')
        if diagnostic is not None:
            from .practice_mentor import check
            check(row,diagnostic)
            p['teacher_suggestion']=diagnostic
        p['review']=dict(decision=decision,comment=db._text(comment,400),at=db._now())
        db._save(con,row,5,practice=p)


def read(sid,ref):
    with db.database() as con:
        con.execute('BEGIN IMMEDIATE')
        row,p=_load(con,sid,ref)
        if not p or not p.get('review'):
            raise ValueError('暂时没有新的点评。')
        p['read']=db._now()
        db._save(con,row,5,practice=p)


def followup(row):
    p=row['data'].get('practice') or {}
    if p.get('review') and not p.get('read'):
        return '查看练习点评'
    if p.get('started') and not p.get('finished'):
        return '继续巩固练习'
    return ''


def stage(p):
    if 'review' in p:
        return '已点评'
    if 'response' in p:
        return '待点评'
    if 'started' in p:
        return '练习中'
    return '可选练习'


def lines(p):
    yield '后续练习 · '+FOCUS[p['focus']],p['reason']
    if not p.get('started'):
        return
    case=p['case']
    if p['mode']=='case':
        yield '复习情境' if p['repeat'] else '迁移情境',case['context']
        yield '情境问题',case['question']
        if p.get('first'):
            yield '第一次选择',p['first']['selected']
            yield '第一次解释',p['first']['text']
            yield '练习提示',case['hint']
    else:
        yield '重读原报告',case['context']
    if p.get('response'):
        yield '独立解释任务',case['reflect']
        yield '独立解释',p['response']
        if p['mode']=='case':
            yield '选择核对 · 仅核对选项','与参考选项一致' if p['first']['matched'] else '和参考选项不同'
            yield '情境参考',case['why']
    if p.get('review'):
        yield '练习点评 · '+p['review']['decision'],p['review']['comment']


def teacher_view(rows,roster):
    """Current-version student responses, never original drafts or artificial scores."""
    return sorted((r for r in rows if r['student'] in roster and r['step']==5
                   and r['lesson'] in lessons() and r['version']==lessons()[r['lesson']].version
                   and r['data'].get('practice',{}).get('finished')),
                  key=lambda r:r['data']['practice']['finished'],reverse=True)
