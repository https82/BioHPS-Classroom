"""Validated curriculum map. Counts refer to official directory rows, not simulations."""
from dataclasses import dataclass, asdict
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import math
import random

ROOT = Path(__file__).resolve().parent

def read(filename):
    return json.loads((ROOT / filename).read_text(encoding='utf-8-sig'))

DIRECTORY = read('directory.json')
SOURCE = DIRECTORY['pdf']
CRITIQUES = read('critique.json')
# Archive-only tasks use supplied teaching cases. No online generation, no lab protocols.
ARCHIVE = frozenset('J02 J07 J10 J11 J25 J29 J30 J32 J39 J40 J41 J48 J54 J55 J56 H11 H17 H19 H20 H25 H28 H32 H33 H34 H35 H36 H37 H38'.split())

@dataclass(frozen=True)
class Lesson:
    id: str
    title: str
    topic: str
    page: int
    pdf_page: int
    optional: bool
    kind: str
    question: str
    correct: str
    distractor: str
    exhibits: tuple
    unit: str
    values: tuple
    explanation: str
    limitation: str
    transfer: str

    @property
    def stage(self):
        return '初中' if self.id.startswith('J') else '高中'

    @property
    def archive(self):
        return self.id in ARCHIVE

    @property
    def source(self):
        return SOURCE+'#page='+str(self.pdf_page) if self.pdf_page else ''

    @property
    def version(self):
        snapshot=asdict(self)
        if self.archive:
            snapshot['challenge']=CRITIQUES[self.id]
        return hashlib.sha256(json.dumps(snapshot,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:12]

    @property
    def options(self):
        return (self.correct, self.distractor, '暂时不能判断，想先看证据')

    @property
    def keywords(self):
        from .brief import SHORT
        return ' '.join((self.id, self.topic, self.title, SHORT.get(self.id,''), self.question, self.explanation, ALIASES.get(self.id,''))).lower()

ALIASES = {'J01':'显微镜 目镜 物镜', 'J03':'动植物细胞 玻片', 'J12':'光对鼠妇的影响',
           'J24':'绿叶在光下制造有机物 淀粉 氧气 二氧化碳 光合作用','H16':'孟德尔 分离定律 豌豆 测交 自交',
           'H07':'质壁分离 渗透','H24':'样方法 样方 种群','H15':'减Ⅰ 减Ⅱ 同源染色体',
           'J34':'呼吸运动 膈肌 肺','H09':'绿叶中色素','H38':'PCR 电泳','J19':'桃花',
           'J20':'气孔 叶表皮','J26':'馒头','H06':'扩散 半透膜','H10':'光强 二氧化碳 光合速率'}

def _from_row(meta,row):
    n,kind,q,yes,no,ev,unit,values,why,limit,transfer=row
    if n != int(meta['id'][1:]) or kind not in ('观察','对照','建模','调查','评议'):
        raise ValueError('编号或任务类型错误 '+meta['id'])
    if len(ev)!=3 or any(len(x)!=2 for x in ev) or len({x[0] for x in ev})!=3:
        raise ValueError('证据不完整 '+meta['id'])
    if any(not isinstance(s,str) or not s.strip() for s in [q,yes,no,why,limit,transfer]+[s for p in ev for s in p]) or yes==no:
        raise ValueError('探究题内容缺失 '+meta['id'])
    if len(values)!=(3 if unit else 0) or any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in values):
        raise ValueError('量表与数值不匹配 '+meta['id'])
    return Lesson(**meta,kind=kind,question=q,correct=yes,distractor=no,exhibits=tuple(tuple(x) for x in ev),
                  unit=unit,values=tuple(values),explanation=why,limitation=limit,transfer=transfer)

@lru_cache(maxsize=1)
def lessons():
    if set(CRITIQUES)!=ARCHIVE or not all(len(v)==4 and all(str(s).strip() for s in v) for v in CRITIQUES.values()):
        raise ValueError('资料评议题与课题编号不一致')
    meta = {x['id']:x for x in DIRECTORY['items']}
    result={}
    for prefix,file,count in [('J','junior.json',56),('H','senior.json',38)]:
        rows=read(file)
        if [x[0] for x in rows]!=list(range(1,count+1)):
            raise ValueError(file+' 实验序号有重复、缺失或错序')
        for row in rows:
            key=prefix+str(row[0]).zfill(2)
            result[key]=_from_row(meta[key],row)
    if result.keys()!=meta.keys():
        raise ValueError('目录与任务集不一致')
    for number,title,topic,row in read('extension.json'):
        key=number
        if key in result: raise ValueError('拓展任务重号')
        result[key]=_from_row(dict(id=key,title=title,topic=topic,page=0,pdf_page=0,optional=True),row)
    return result

def search(stage,term='',topic='',kind=''):
    words=term.lower().split()
    return [x for x in lessons().values() if x.stage==stage and (not topic or x.topic==topic)
            and (not kind or x.kind==kind) and all(w in x.keywords for w in words)]

def option_order(size, salt):
    order=list(range(size))
    random.Random(str(salt)).shuffle(order)
    return order
