"""Reproducible structural checks, teacher-selected scaffolds and citation validation."""
from itertools import combinations
import re
from unicodedata import normalize

from .catalog import lessons

SCAFFOLDS = {
    'J01': (
        ('核对像与实物', '同一张图在屏幕上放大到原来的两倍，图中 100 μm 的标尺也随之放大。圆片和标尺的长度之比会怎样？据此说明哪一种长度变了。'),
        ('检验比例尺', '两幅图中的圆片看起来一样宽。甲图圆片横跨 3 格，每格 20 μm。乙图横跨 2 格，每格 40 μm。哪个圆片实际更大？请给出换算依据和前提。')),
    'H16': (
        ('检验两类是否等概率', '假设单基因完全显性，换成 Aa × Aa，仍只有两类表型。请列出四种等可能组合，并据此判断“两类就各占一半”在什么地方出了问题。'),
        ('检验能否反推亲本', '另一份记录在 8 株中恰好看到 4 株高茎。Aa × aa 和 Aa × Aa 两个模型都可能出现这个计数吗？如果都可能，应该怎样表达证据的强弱？')),
    'H24': (
        ('检验平均数的含义', '另一块草地有三个各 1 平方米的格子，平均每格 6 株。已知第一格有 2 株，另两格各有多少株？请给出两组可能的计数，说明哪些信息能确定、哪些不能。'),
        ('检验样方代表性', 'A 组在入口旁连续取 12 个样方，B 组在整片草地随机取 12 个同样大的样方。若两组结果接近，能否据此认定两种方案总是等效？请说明还缺少哪些信息。'),
        ('核对分母', '一块 1 m² 样方有 10 株，另一块 4 m² 样方有 10 株。分别计算两个密度的简单平均和合并区域的平均密度。二者回答的问题有何不同？')),
}


def observations(row):
    """Compare only controls of snapshots actually cited. Never infer a learner's intent."""
    d = row['data']
    numbers = set(d.get('evidence_numbers', ()))
    cited = [s for s in d.get('snapshots', ()) if s['number'] in numbers]
    hints = []
    if d.get('moth'):
        pair=set(d['moth']['numbers'])
        if len(numbers & pair)==1:
            hints.append('只引用了一种底色的寻蛾记录。若要说明底色的影响，还需对照另一种底色。')
        if row['lesson']=='H18' and numbers & pair:
            hints.append('纸蛾的颜色记录不含基因型和跨代繁殖信息。核对学生是否另外引用了跨代证据。')
    if d.get('studio'):
        from .studio import challenge
        work=d['studio']
        if work['expected']!=work['verdict']:
            hints.append('请复核学生的反例判断。'+challenge(work))
        if work['numbers'] and not numbers.intersection(work['numbers']):
            hints.append('研究对照没有被引用到主报告。可先确认两个问题之间的联系，勿直接代入。')
    for a,b in combinations(cited, 2):
        x,y = a['controls'], b['controls']
        if x.keys() != y.keys():
            continue
        changed = [name for name,v in x.items() if y[name] != v]
        if len(changed)>1:
            hints.append(f'引用 {a["number"]} 和 {b["number"]} 同时改变了'+'、'.join(changed)+'。若要把差异归给一项设置，请先核对是否另有配对记录。')
    check = d.get('source_check')
    if check and not check['supported']:
        hints.append(f'史料判断与教学参考有差异，可回看记录 {check["number"]} 和当时的判断。')
    if d.get('audit') and not d['audit']['supported']:
        hints.append('资料质疑与参考判断有差异。可让学生指出最能反驳原主张的材料。')
    if any(t.startswith('自填观察（未经核实）') for t in d['evidence']):
        hints.append('引用里有自填内容。请核对记录来源和观察条件。')
    return hints


def prompts(row):
    lab = lessons()[row['lesson']]
    result = {'课内迁移题':lab.transfer}
    result.update(SCAFFOLDS.get(lab.id,()))
    if row['data'].get('moth'):
        from .moth import teacher_prompts
        result.update(teacher_prompts(row['data']['moth'],lab.id))
    if row['data'].get('studio'):
        from .studio import followup
        from .studio_review import choices
        result['根据研究设计追问']=followup(row['data']['studio'])
        result.update({p['title']:p['prompt'] for p in choices(row['data']['studio'])})
    if not lab.archive:
        numbers = row['data'].get('evidence_numbers',())
        if len(numbers) >= 2:
            a,b=numbers[:2]
            result['追问所引证据']=f'对照你引用的第 {a} 和第 {b} 条记录，指出两条记录各自能支持的判断。去掉其中一条，你还会保留原来的结论吗？请解释。'
        if 'source_check' in row['data']:
            result['同伴复核']=row['data']['source_check']['debate']
    return result


_SENTENCE_END = re.compile(r'[。！？!?]+|\.(?=\s|$)|\n+')


def _meaningful(text):
    # Punctuation, formatting and spaces alone are not evidence.
    return sum(ch.isalnum() for ch in text) >= 4


def _sentences(text):
    """Keep Chinese clauses together. A comma or a decimal point is not a boundary."""
    start=0
    for match in _SENTENCE_END.finditer(text):
        yield text[start:match.end()].strip()
        start=match.end()
    if start<len(text):
        yield text[start:].strip()


def quotable(text):
    return any(len(s)<=160 and _meaningful(s) for s in _sentences(text))


def _complete_quote(text,quote):
    # Also accept the whole statement across several sentences. A paraphrase,
    # removed qualifier, or excerpt starting in the middle of a sentence fails.
    if not _meaningful(quote) or quote not in text:
        return False
    if quote==text:
        return True
    return any(quote in (s,s.rstrip('。！？!?.')) for s in _sentences(text))


def evidence_body(lab,number,record):
    """Use the catalogue title, including multi-part titles, only as metadata."""
    if 1<=number<=len(lab.exhibits):
        title,body=lab.exhibits[number-1]
        if record.startswith(title+' · '+body):
            return body
        return ''
    if record.startswith('模拟 · '):
        return record.partition(' → ')[2]
    if record.startswith(('史料转述 · ','模型对照 · ')):
        return record.partition(' ｜ ')[2]
    for prefix in ('模拟汇总 · ','自填观察（未经核实） · '):
        if record.startswith(prefix):
            return record[len(prefix):]
    return ''


def _question_key(text):
    # Preserve letter case (Aa and aa differ), ignore width, punctuation and spacing.
    return ''.join(ch for ch in normalize('NFKC',text) if ch.isalnum())


def validate(row, obj):
    from .records import _check
    lab = _check(row,2)
    if lab.archive or not isinstance(obj,dict) or obj.get('id')!=row['id'] or obj.get('version')!=row['version']:
        raise ValueError('不能沿用其他记录的建议。')
    data=row['data']
    if set(obj)!= {'判读','原句','证据号','证据原文','理由','追问','model','id','version'}:
        raise ValueError('建议字段不完整。')
    if (obj['判读'] not in ('理由可支持','理由有冲突','还需追问') or
        any(type(obj[k])!=str or not 0<len(obj[k].strip())<=160 or len(obj[k])>160
            for k in ('原句','证据原文','理由','追问','model'))):
        raise ValueError('建议格式不符合要求。')
    if not _complete_quote(data['explanation'],obj['原句']):
        raise ValueError('学生原句核对未通过，请保留完整句子和否定、限定条件。')
    choices=dict(zip(data.get('evidence_numbers',()),data['evidence']))
    num=obj['证据号']
    if type(num)!=int or num not in choices:
        raise ValueError('证据编号或原文核对未通过。')
    original=choices[num]
    body=evidence_body(lab,num,original)
    quote=obj['证据原文']
    if not _meaningful(body) or not (quote==original or _complete_quote(body,quote)):
        raise ValueError('证据原文核对未通过，请引用材料正文中的完整陈述。')
    key=_question_key(obj['追问'])
    known=(_question_key(text) for text in (lab.question,*prompts(row).values()))
    if not key or any(q and q in key for q in known):
        raise ValueError('追问为空或重复了题干、课内问题，请使用已有问题或另拟追问。')


def check_origin(row, prompt, origin, diagnostic):
    drafts=prompts(row)
    if diagnostic:
        drafts['DeepSeek 建议']=diagnostic['追问']
    if origin=='教师自拟':
        return dict(origin=origin, changed=False)
    if origin not in drafts:
        raise ValueError('问题来源无效，请重新选择。')
    return dict(origin=origin, draft=drafts[origin], changed=prompt!=drafts[origin])
