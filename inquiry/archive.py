"""Independent source-reading investigations in the active classroom database."""
import ast
import csv
import io
import json
import re
from contextlib import contextmanager
from fractions import Fraction
from functools import lru_cache
from html import escape

from . import records as db
from .catalog import lessons


@lru_cache(maxsize=1)
def cases():
    from .archive_plants import CASES as plants
    from .archive_counts import CASES as counts
    from .archive_ecology import CASES as ecology
    from .archive_challenges import CASES as classroom_cases
    return {**counts, **plants, **ecology, **classroom_cases}


STATE = {'start':'待初判','first':'核查第一份记录','interim':'写阶段解释','second':'核查第二份记录',
         'judge':'重新判断','transfer':'独立迁移','submitted':'待教师复核','asked':'待回应追问',
         'replied':'待教师点评','done':'完成'}
VISIBLE = ('submitted','asked','replied','done')
LETTERS = 'ABCDEFGHI'
TAGS = ('证据与解释相符','需要复查计算','需要补充论证','需要限定范围')


def parse(expression, length):
    raw=db._text(expression,90).upper().translate(str.maketrans('×÷（）－＋−','*/()-+-')).strip()
    if not re.fullmatch(r'[A-I0-9.+*/() -]+',raw) or re.search(r'[0-9.]E',raw):
        raise ValueError('只填算式，使用表内字母、数字、四则运算和括号。单位不用输入。')
    try:
        expr=ast.parse(raw,mode='eval').body
    except (SyntaxError,ValueError):
        raise ValueError('算式未能读出。请检查括号和运算符，两个字母之间要写运算符。') from None
    if len(list(ast.walk(expr)))>65:
        raise ValueError('请把算式写得更简洁。')
    names=set()
    for node in ast.walk(expr):
        if isinstance(node,ast.Name):
            if node.id not in list(LETTERS[:length]):
                raise ValueError('请仅用表格中存在的单个字母指代每项记录。')
            names.add(node.id)
        elif isinstance(node,ast.Constant):
            if type(node.value) not in (int,float) or abs(node.value)>10**12:
                raise ValueError('请核对常数，用字母代替长数字。')
        elif type(node) not in (ast.BinOp,ast.UnaryOp,ast.Add,ast.Sub,ast.Mult,ast.Div,
                                ast.USub,ast.UAdd,ast.Load):
            raise ValueError('只支持四则运算。')
    if not names:
        raise ValueError('请在算式中用字母引用原始记录，这样换一行数据也能复核。')
    return raw,expr,names


def compute(node, values):
    if isinstance(node,ast.Name):
        return values[node.id]
    if isinstance(node,ast.Constant):
        return Fraction(str(node.value))
    if isinstance(node,ast.UnaryOp):
        v=compute(node.operand,values)
        return -v if isinstance(node.op,ast.USub) else v
    a,b=compute(node.left,values),compute(node.right,values)
    if isinstance(node.op,ast.Add):return a+b
    if isinstance(node.op,ast.Sub):return a-b
    if isinstance(node.op,ast.Mult):return a*b
    if not b:raise ValueError('除数为零，请重新检查分母。')
    return a/b


def pretty(v):
    if abs(v)>10**16:raise ValueError('结果过大，请先核对算式。')
    return f'{float(v):.2f}'.rstrip('0').rstrip('.')


def calculation(material, expression):
    """Check provenance separately from the displayed value. No executed user code."""
    values={k:Fraction(str(item[1])) for k,item in zip(LETTERS,material['data'])}
    raw,tree,names=parse(expression,len(values))
    ref,target,expected=parse(material['formula'],len(values))
    observed=compute(tree,values)
    wanted=compute(target,values)
    if names!=expected:
        issue='取数不同'
    elif observed!=wanted:
        issue='算法不同'
    else:
        issue='已复核'
        # Spot a coincidental numerical match by varying each source value separately.
        # This is a method check, never treated as a general equivalence proof.
        for key in expected:
            test={**values,key:values[key]+Fraction(1,3)}
            try:
                diverges=compute(tree,test)!=compute(target,test)
            except ValueError:
                diverges=True
            if diverges:
                issue='同数异式'
                break
    return dict(formula=raw,value=pretty(observed),issue=issue,letters=sorted(names),
                same=observed==wanted,reference=ref,answer=pretty(wanted))


def pos(case,i):
    return '暂不判断' if i==3 else case['positions'][i]


def options(case):
    return [*case['positions'],'暂不判断']


@contextmanager
def _connection(write=False):
    with db.database() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS inquiry_archive(
            id INTEGER PRIMARY KEY AUTOINCREMENT,student TEXT NOT NULL,code TEXT NOT NULL,
            phase TEXT NOT NULL,revision INTEGER NOT NULL,updated TEXT NOT NULL,body TEXT NOT NULL)''')
        con.execute("""CREATE UNIQUE INDEX IF NOT EXISTS archive_current
                       ON inquiry_archive(student,code) WHERE phase!='done'""")
        if write:con.execute('BEGIN IMMEDIATE')
        yield con


def _load(row,teacher=False):
    r=dict(row)
    data=json.loads(r.pop('body'))
    if teacher and r['phase'] not in VISIBLE:
        data={k:data[k] for k in ('assigned','created') if k in data}
    if not teacher:
        data.pop('ai',None)
    return dict(r,data=data)


def personal(sid):
    with _connection() as con:
        return [_load(r) for r in con.execute('SELECT * FROM inquiry_archive WHERE student=? ORDER BY id DESC',
                                               (db._student(sid),))]


def classroom(roster):
    with _connection() as con:
        return [_load(r,True) for r in con.execute('SELECT * FROM inquiry_archive ORDER BY id DESC')
                if r['student'] in roster]


def _case(code):
    if code not in cases() or code not in lessons():
        raise ValueError('请从现有史料课中选择。')
    return cases()[code]


def _new(con,sid,code,instruction):
    sid=db._student(sid)
    prior=con.execute("SELECT id FROM inquiry_archive WHERE student=? AND code=? AND phase!='done'",
                      (sid,code)).fetchone()
    if prior:return prior[0],False
    now=db._now()
    data=dict(case=_case(code),created=now,assigned=instruction,work=[[],[]])
    ref=con.execute("INSERT INTO inquiry_archive(student,code,phase,revision,updated,body) VALUES(?,?,'start',0,?,?)",
                    (sid,code,now,json.dumps(data,ensure_ascii=False))).lastrowid
    return ref,True


def assign(code,students,instruction):
    return assign_many([code],students,instruction)


def assign_many(codes,students,instruction):
    from .archive_tracks import INDEX
    if not students:raise ValueError('请选择学生。')
    if not codes or codes[0] not in INDEX or (len(codes)>1 and list(codes)!=INDEX[codes[0]][3]):
        raise ValueError('请重新选择课题或专题。')
    instruction=db._text(instruction,300)
    with _connection(True) as con:
        return sum(_new(con,sid,code,instruction)[1] for code in reversed(codes) for sid in dict.fromkeys(students))


def begin(sid,code,choice,reason):
    with _connection(True) as con:
        ref,_=_new(con,sid,code,'')
        _apply(con,ref,0,'start',sid,dict(choice=choice,reason=reason))
        return ref


def advance(sid,ref,revision,phase,**fields):
    if phase not in ('first','interim','second','judge','transfer','asked'):
        raise ValueError('该步骤须由教师操作。')
    with _connection(True) as con:
        _apply(con,ref,revision,phase,db._student(sid),fields)


def feedback(roster,ref,revision,phase,**fields):
    if phase not in ('submitted','replied'):raise ValueError('该步骤须由学生操作。')
    with _connection(True) as con:
        _apply(con,ref,revision,phase,None,fields,roster=roster)


def _apply(con,ref,revision,phase,sid,f,roster=None):
    if type(ref)!=int or type(revision)!=int:raise ValueError('请重新选择记录。')
    row=con.execute('SELECT * FROM inquiry_archive WHERE id=?',(ref,)).fetchone()
    if not row or not (row['student']==sid if sid else row['student'] in roster):
        raise ValueError('这份记录不可用。')
    if row['revision']!=revision or row['phase']!=phase:
        raise ValueError('本轮已更新，请刷新后查看下一步。')
    r=_load(row,teacher=not sid)
    d=r['data']
    now=db._now()
    if phase in ('start','interim','judge'):
        d[phase]=dict(choice=db._option(f.get('choice'),3),reason=db._text(f.get('reason'),500))
        if phase=='judge':
            d['boundary']=db._text(f.get('boundary'),300)
            d['weight']=db._option(f.get('weight'),2)
        after={'start':'first','interim':'second','judge':'transfer'}[phase]
    elif phase in ('first','second'):
        i=int(phase=='second')
        record=d['work'][i]
        entry=calculation(d['case']['steps'][i],f.get('formula'))
        record.append(entry)
        after=('judge' if i else 'interim') if entry['issue']=='已复核' or len(record)>=2 else phase
    elif phase=='transfer':
        d.update(response=db._text(f.get('response'),600),submitted=now)
        after='submitted'
    elif phase=='submitted':
        from .archive_coach import questions,verify
        bank=questions(r)
        source=f.get('source','教师自拟')
        if source not in (*bank,'教师自拟'):raise ValueError('请重新选择追问。')
        ai=f.get('ai')
        if ai is not None:
            verify(r,ai)
            d['ai']=ai
        prompt=db._text(f.get('prompt'),400)
        d.update(prompt=prompt,source=source,edited=source in bank and prompt!=bank[source],asked=now)
        after='asked'
    elif phase=='asked':
        d.update(reply=db._text(f.get('reply'),600),replied=now)
        after='replied'
    else:
        d.update(tag=TAGS[db._option(f.get('tag'),len(TAGS)-1)],comment=db._text(f.get('comment'),400),closed=now)
        after='done'
    # A student read never exposes the private suggestion, nor drops it when responding.
    if phase=='asked':
        private=json.loads(row['body']).get('ai')
        if private:d['ai']=private
    con.execute('UPDATE inquiry_archive SET phase=?,revision=revision+1,updated=?,body=? WHERE id=?',
                (after,now,json.dumps(d,ensure_ascii=False),ref))


def flags(row):
    d=row['data']
    if row['phase'] not in VISIBLE:return []
    out=[]
    if any(len(batch)>1 for batch in d['work']):out.append('重新列式')
    if any(batch[-1]['issue']!='已复核' for batch in d['work']):out.append('算式待核')
    if d['interim']['choice']!=d['judge']['choice']:out.append('新证据后改判')
    if d['judge']['choice']!=d['case']['best']:out.append('结论待讨论')
    return out


WEIGHTS=('第一份记录','第二份记录','需要两份放在一起')


def transcript(row):
    d=row['data']
    case=d['case']
    yield '研究问题',case['focus']
    for i,(phase,label) in enumerate([('start','初判'),('interim','看到第一份记录后'),('judge','两份记录合看')]):
        if phase not in d:break
        item=d[phase]
        yield label,pos(case,item['choice'])+'\n'+item['reason']
        if i==2 or not d['work'][i]:break
        mat=case['steps'][i]
        yield mat['title'],mat['cite']+'\n'+mat['url']+'\n'+mat['note']+'\n'+numbers(mat)+'\n'+mat['ask']
        for j,w in enumerate(d['work'][i]):
            yield '第'+str(j+1)+'次列式',w['formula']+' = '+w['value']+' '+mat['unit']+'　'+w['issue']
        yield '核对算式',w['reference']+' = '+w['answer']+' '+mat['unit']
    if 'judge' in d:
        yield '主要依据与适用范围',WEIGHTS[d['weight']]+'\n'+d['boundary']
    if 'response' in d:yield case['transfer'],d['response']
    if 'prompt' in d:yield '教师追问',d['prompt']
    if 'reply' in d:yield '我的回应',d['reply']
    if 'comment' in d:yield '教师点评',d['tag']+'\n'+d['comment']


def numbers(mat):
    return '　'.join(f'{letter} {label} {v}' for letter,(label,v) in zip(LETTERS,mat['data']))


def report(row):
    if row['phase'] not in VISIBLE:raise ValueError('提交后才可下载。')
    title=escape(row['code']+' · '+row['data']['case']['title'])
    blocks=''.join('<h3>'+escape(label)+'</h3><div>'+escape(value)+'</div>' for label,value in transcript(row))
    return ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>'+title+'</title><style>body{margin:32px auto;padding:0 18px;max-width:820px;font:16px/1.65 system-ui;color:#163d38}'
            'h3{margin:16px 0 4px;color:#146950;break-after:avoid}div{white-space:pre-wrap;overflow-wrap:anywhere}</style>'
            '<body>探知 · BioHPS　 / 　证据研读<h1>'+title+'</h1>'+blocks+'</body></html>').encode()


def summary_csv(rows):
    output=io.StringIO(newline='')
    writer=csv.writer(output)
    writer.writerow('轮次,学生代号,课号,题名,进度,初判,阶段判断,终判,首份初次,首份末次,次份初次,次份末次,主要依据,追问来源,教师改写,教师点评分类'.split(','))
    for row in rows:
        if row['phase'] not in VISIBLE:continue
        d=row['data']
        vals=[row['id'],row['student'],row['code'],d['case']['title'],STATE[row['phase']]]
        vals.extend(pos(d['case'],d[p]['choice']) for p in ('start','interim','judge'))
        vals.extend(b[i]['issue'] for b in d['work'] for i in (0,-1))
        vals.extend([WEIGHTS[d['weight']],d.get('source',''),'是' if d.get('edited') else '否' if 'edited' in d else '',d.get('tag','')])
        writer.writerow(map(db._safe_cell,vals))
    return output.getvalue().encode('utf-8-sig')
