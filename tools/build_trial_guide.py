"""Build a self-contained rehearsal and classroom worksheet from the same teaching examples."""
import json
from pathlib import Path
import sys

PROJECT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT))
from inquiry import records as db
from inquiry.catalog import lessons
from inquiry.showcase import EXAMPLES, PLAIN, ROSTER, seed, opening, counts
from inquiry.review import prompts
from inquiry.sources import SOURCES
from inquiry.field_lab import Plan, draw, distribution
from inquiry.mendel_lab import compare, chance

def data():
    payload={}
    for code in ('H24','J01','H16'):
        lab=lessons()[code]
        with db.rehearsal({}):
            seed(code)
            people=[]
            for pos,(sid,name) in enumerate(ROSTER.items()):
                row=db.reports(sid)[0]
                choices=list(prompts(row).values())
                people.append(dict(name=name,text=row['data']['explanation'],limit=row['data']['boundary'],
                                   hints=EXAMPLES[code][2][pos][3],follow=choices[pos+1]))
            materials=row['data']['evidence']
        payload[code]=dict(title=EXAMPLES[code][0],intro=PLAIN[code],topic=opening(code),drawing=counts(code),answer=lab.correct,people=people,
                           transfer=lab.transfer,material=materials,history=vars(SOURCES[code]))
    d=distribution('甲',5)
    plan=Plan('甲',5,11,'全域随机',draw(5,11))
    a,b=(sum(plan.pop[i] for i in group)/plan.n for group in plan.groups.values())
    payload['H24']['counter']=(f'模拟甲地每平方米平均 6 株。各取 5 格，编号 11 的全域随机结果为 {a:g}，沿路为 {b:g}，这一轮沿路更近。'
                              f'在编号 1 至 300 中，全域更近 {d.wins[0]} 轮，沿路更近 {d.wins[1]} 轮，平手 {d.wins[2]} 轮。'
                              '换到丙地再试，两种方法的长期平均恰好相同。')
    p,q,_=compare(24,12)
    payload['H16']['counter']=(f'假定完全显性和独立抽样，24 株中恰有 12 株高茎的概率在测交下约为 {chance(p)}，在自交下约为 {chance(q)}。'
                              '都大于零。这两个数表示指定亲本后看到这组计数的机会，不能直接当作亲本类型的概率。')
    payload['J01']['counter']='模型的 A 片中，物镜从 10× 换到 40×。视野直径从 1800 µm 缩到 450 µm。同一圆片的像放大了，它的实际直径仍是 200 µm。'
    return payload

if __name__=='__main__':
    template=(PROJECT/'tools/trial_guide.html').read_text('utf-8')
    source=json.dumps(data(),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    assert template.count('__DATA__')==1
    (PROJECT/'BioHPS_Trial.html').write_text(template.replace('__DATA__',source),encoding='utf-8')
