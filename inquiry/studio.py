"""A design notebook. Only a completed pair of comparisons enters a report.

The look-up table contains fictional triplicates. It is fixed across visits.
No learner text, model response or client-supplied values can change a reading.
"""
from copy import deepcopy
from itertools import combinations
from fractions import Fraction
import math

from . import records as db

PREDICTIONS = ('右组均值更高', '右组均值更低', '两组均值相同', '还难判断')
START = ('更倾向甲', '更倾向乙', '两种解释都可能漏掉条件', '暂不判断')
VERDICTS = ('这两对记录还不能排除任何一种', '只找到反驳甲的记录',
            '只找到反驳乙的记录', '甲和乙各有反例')
MAX_TESTS = 12


def validate_case(case):
    fields = 'title scene source url history bridge metric unit hint analysis transfer anchor'.split()
    if (any(not isinstance(case.get(s),str) or not case[s].strip() for s in fields)
            or not case['url'].startswith('https://') or len(case['claims']) != 2
            or len(case['factors']) != 3 or len(case['trials']) != 8):
        raise ValueError('请核对研究任务材料。')
    if (len(set(case['claims'])) != 2 or len({f[0] for f in case['factors']})!=3 or
        any(len(f)!=3 or f[1]==f[2] or not all(isinstance(v,str) and v.strip() for v in f)
            for f in case['factors'])):
        raise ValueError('需要两种解释和三个各有两档的条件。')
    for row in case['trials']:
        if len(row)!=3 or any(type(n) not in (int,float) or not math.isfinite(n) for n in row):
            raise ValueError('每组应有三个可核对的有限数值。')


def cases():
    from .studio_plants import CASES as plants
    from .studio_eco import CASES as eco
    from .studio_structure import CASES as structure
    return {**plants, **structure, **eco}


def bits(n):
    if type(n) is not int or not 0<=n<8:
        raise ValueError('请按三个条件选择一组。')
    return (n>>2, (n>>1)&1, n&1)


def describe(case, n):
    return '、'.join(f[0]+'='+f[x+1] for f,x in zip(case['factors'],bits(n)))


def mean(case, n):
    return sum(Fraction(str(x)) for x in case['trials'][n])/3


def number(x):
    return f'{float(x):.6g}'


def compare(case, a, b):
    changed=[i for i,(x,y) in enumerate(zip(bits(a),bits(b))) if x!=y]
    axis=changed[0] if len(changed)==1 else None
    left,right=mean(case,a),mean(case,b)
    delta=right-left
    direction=0 if delta>0 else 1 if delta<0 else 2
    labels=[case['factors'][i][0] for i in changed]
    if not changed:
        message='两组条件完全相同。重读同一组固定数据没有增加新观察。'
    elif len(changed)>1:
        message='同时改变了'+'、'.join(labels)+'。即便均值不同，也无法把变化单独归给某一项。'
    elif axis==2:
        message='只改了背景条件「'+labels[0]+'」。两种解释都限定在相同背景下，这对记录能帮助检查背景影响。'
    else:
        message='只改变「'+labels[0]+'」，可检验它在本组条件下是否影响读数。'
    # A excludes the second factor, B excludes the first. A matching pair
    # can contradict an exclusion, but equal means never establish a law.
    against=(2 if axis==0 else 1 if axis==1 else 0) if delta else 0
    return dict(a=a,b=b,changed=changed,axis=axis,direction=direction,against=against,
                means=[number(left),number(right)],delta=number(delta),note=message)


def useful_pairs(work):
    return [(i,j) for (i,x),(j,y) in combinations(enumerate(work['tests']),2)
            if {x['axis'],y['axis']}=={0,1}]


def suggestion(work):
    """Pick an untried contrast using the design alone, never future readings."""
    tests=work['tests']
    used={tuple(sorted((t['a'],t['b']))) for t in tests}
    base=tests[-1]['a'] if tests else 0
    axes={t['axis'] for t in tests}
    if 0 not in axes or 1 not in axes:
        axis=0 if 0 not in axes else 1
        return base,base^(4>>axis),'只改变一个尚未单独比较的因素，保持另外两个条件一致。'
    for t in reversed(tests):
        if t['axis'] in (0,1) and not t['against']:
            bit=2 if t['axis']==0 else 4
            a,b=t['a']^bit,t['b']^bit
            if tuple(sorted((a,b))) not in used:
                return a,b,'刚才的均值相同。把另一个因素同时调到另一档，再做相同对照，看看它是否限制了变化。'
    for t in reversed(tests):
        if t['axis'] in (0,1):
            a,b=t['a']^1,t['b']^1
            if tuple(sorted((a,b))) not in used:
                return a,b,'把上次对照的两组一起换到另一种背景。原来的差距还在吗？'
    for a,b in combinations(range(8),2):
        if a^b in (2,4) and (a,b) not in used:
            return a,b,'换一组尚未比较过的条件，寻找能挑战原判断的记录。'
    return None


def observation(case, test):
    a,b=test['a'],test['b']
    factors=case['factors']
    i=test['axis']
    if i not in (0,1):
        raise ValueError('只收录独立改变争议因素的记录。')
    constants='、'.join(f[0]+'='+f[bits(a)[j]+1] for j,f in enumerate(factors) if j!=i)
    factor=factors[i]
    return ('模型对照 · '+case['metric']+' ｜ '+constants+'时，'+factor[0]+'从'+
            factor[1+bits(a)[i]]+'变为'+factor[1+bits(b)[i]]+'，两组三次读数的均值依次是'+
            test['means'][0]+' 和 '+test['means'][1]+' '+case['unit']+'。')


def _text(v, limit=400):
    s=db._text(v, limit)
    if sum(c.isalnum() for c in s)<2:
        raise ValueError('请写下你的想法，不能只填符号。')
    return s


def _update(sid, ref, rev, stage, action):
    with db.database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=db._select(con,ref,db._student(sid))
        lab=db._check(row,1)
        data=row['data']
        if db.in_rehearsal() or 'studio' in data:
            raise ValueError('本轮无法重复提交研究记录。')
        work=data.get('studio_draft',{})
        if type(rev) is not int or work.get('rev',0)!=rev or work.get('stage','new')!=stage:
            raise ValueError('研究记录已变化，请刷新后继续。')
        if not work:
            case=cases().get(lab.id)
            if not case:
                raise ValueError('该课没有研究任务。')
            validate_case(case)
            work.update(code=lab.id,case=deepcopy(case),tests=[])
        action(work,data)
        work['rev']=rev+1
        if work['stage']=='finished':
            data.pop('studio_draft',None)
            db._save(con,row,1,studio=work)
        else:
            db._save(con,row,1,studio_draft=work)


def begin(sid,ref,choice,reason):
    def start(w,d):
        w.update(pre=db._option(choice,3),reason=_text(reason),started=db._now(),stage='design')
    _update(sid,ref,0,'new',start)


def test_plan(sid,ref,rev,a,b,prediction,reason):
    def run(w,d):
        test=compare(w['case'],a,b)
        if len(w['tests'])>=MAX_TESTS:
            raise ValueError('已达本轮记录上限，请选择对照进行解释。')
        if a==b:
            raise ValueError(test['note'])
        if any({t['a'],t['b']}=={a,b} for t in w['tests']):
            raise ValueError('已有这对记录。交换左右不会得到新观察，请改变设计。')
        if len(w['tests'])>=MAX_TESTS-2:
            missing={0,1}-{t['axis'] for t in w['tests']}
            if MAX_TESTS-len(w['tests'])<=len(missing) and test['axis'] not in missing:
                raise ValueError('剩余位置留给还未单独检验的条件，可以采用建议对照。')
        test.update(prediction=db._option(prediction,3),reason=_text(reason,240),at=db._now())
        w['tests'].append(test)
    _update(sid,ref,rev,'design',run)


def argue(sid,ref,rev,i,j,verdict,explanation,boundary):
    def record(w,d):
        if type(i) is not int or type(j) is not int or (i,j) not in useful_pairs(w):
            raise ValueError('请选择各自单独改变一种争议因素的两对记录。')
        expected=w['tests'][i]['against'] | w['tests'][j]['against']
        w.update(chosen=[i,j],verdict=db._option(verdict,3),expected=expected,
                 explanation=_text(explanation,600),boundary=_text(boundary,360),stage='transfer')
    _update(sid,ref,rev,'design',record)


def finish(sid,ref,rev,reply):
    def record(w,d):
        w.update(reply=_text(reply,600),stage='finished',finished=db._now())
        w['numbers']=[]
        # A full observation book must never block the transfer response.
        if len(d['trials'])<=18:
            for i in w['chosen']:
                text=observation(w['case'],w['tests'][i])
                d['trials'].append(text)
                w['numbers'].append(3+len(d['trials']))
    _update(sid,ref,rev,'transfer',record)


def challenge(work):
    """Surface the actual counterexample or what would make a stronger test."""
    case=work['case']
    messages=[]
    for i in work['chosen']:
        t=work['tests'][i]
        factor=case['factors'][t['axis']][0]
        if t['against']:
            who='甲' if t['against']==1 else '乙'
            messages.append(f'第 {i+1} 对只改了{factor}，均值不同，与{who}排除该因素的说法矛盾。')
        else:
            messages.append(f'第 {i+1} 对均值相同，只能说在这组条件下没有观察到{factor}带来的均值变化。')
    return ''.join(messages)


def counterexample(work):
    """After transfer, distinguish a valid local inference from an overgeneralization."""
    case=work['case']
    used=[{t['a'],t['b']} for t in work['tests']]
    measured=[(t['a'],t['b']) for t in work['tests']]
    for a,b in [*measured,*combinations(range(8),2)]:
        t=compare(case,a,b)
        if not (t['against'] & ~work['expected']):
            continue
        who='甲' if t['against']==1 else '乙'
        label='另一对做过但未引用的比较' if {a,b} in used else '一对未做过的比较'
        return f'{label}还能反驳{who}。'+observation(case,t)
    return '你所选的两对已经找齐这张模型表中能排除的解释。仍不能排除其他机制或推到表外的条件。'


def followup(work):
    if work['verdict']!=work['expected']:
        return '回到你引用的两对研究记录。哪一种解释认为其中一个条件无关？请用实际均值说明这一判断能否保留。'
    for i in work['chosen']:
        t=work['tests'][i]
        other={t['a']^1,t['b']^1}
        if not any({u['a'],u['b']}==other for u in work['tests']):
            f=work['case']['factors']
            return f'第 {i+1} 对只改变了{f[t["axis"]][0]}。如果两组一起换到另一档{f[2][0]}，什么结果会让你缩小原结论的适用范围？'
    return work['case']['bridge']+'请对照你自己的记录，说明史料与模型能各自支持什么判断。'


def lines(work,teacher=False):
    case=work['case']
    yield '独立研究',case['title']
    yield '资料转述',case['source']+'　'+case['url']+'\n'+case['history']
    yield '两种解释','甲　'+case['claims'][0]+'\n乙　'+case['claims'][1]
    yield case['bridge'],START[work['pre']]+'　'+work['reason']
    for i,t in enumerate(work['tests']):
        rows=[describe(case,n)+' ｜ '+str(case['trials'][n]) for n in (t['a'],t['b'])]
        yield f'设计 {i+1}'+('　·　选作论据' if i in work['chosen'] else ''),(
            PREDICTIONS[t['prediction']]+'　'+t['reason']+'\n'+'\n'.join(rows)+'\n'+case['metric']+
            '均值 '+ ' → '.join(t['means'])+' '+case['unit']+'。'+t['note'])
    yield '反例判断',VERDICTS[work['verdict']]+'\n'+work['explanation']
    yield '研究结论边界',work['boundary']
    yield case['transfer'],work['reply']
    if teacher:
        yield '仅核对选定记录',challenge(work)
        yield '与完整模型对照',counterexample(work)
        yield '迁移核对要点',case['anchor']
