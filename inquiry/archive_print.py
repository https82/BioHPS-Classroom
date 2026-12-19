"""Print teacher-selected lessons without sending class records to the page."""
from html import escape as e
from . import archive as a
from .archive_tracks import TRACKS,INDEX

STYLE="""
@page{size:A4;margin:0}*{box-sizing:border-box;print-color-adjust:exact}
body{font:15px/1.53 'Microsoft YaHei','PingFang SC',sans-serif;margin:0;color:#193933;background:#ecf0ec}
article{background:white;position:relative;width:210mm;height:296.5mm;padding:13mm 15mm 14mm;margin:auto;break-after:page;--ink:#12614f;--light:#eaf4ed}
article:last-child{break-after:auto}article.teacher{--ink:#264e76;--light:#eaf1f9}
@media screen{article{margin:18px auto;box-shadow:0 3px 14px #18383320}}
header,footer,.flex{display:flex;align-items:center;justify-content:space-between;gap:15px}
header{color:var(--ink);font-weight:700;padding-bottom:11px;border-bottom:2px solid var(--ink);letter-spacing:.5px}
footer{position:absolute;bottom:9mm;left:15mm;right:15mm;border-top:1px solid #cbd9d0;padding-top:8px;font-size:13px;color:#52655c}
h1{font-size:26px;line-height:1.3;color:#122f31;margin:7px 0 9px}h2{font-size:17px;line-height:1.4;margin:0 0 5px;color:var(--ink)}p{margin:4px 0}
.tag{font-size:14px;color:var(--ink);margin-top:15px;font-weight:bold}.intro{margin-bottom:12px}
section{margin:12px 0 0;padding-top:9px;border-top:1px solid #cddbd3;break-inside:avoid}
small,.small{display:block;font-size:13px;line-height:1.45;color:#4b6259}a{color:var(--ink);text-underline-offset:2px}
.options{padding:9px 13px;background:var(--light);border-left:3px solid var(--ink)}
.options div{padding:1px 0}.options b{margin-right:12px;color:var(--ink)}
.nums{display:flex;flex-wrap:wrap;gap:4px 16px;background:#f3f6f4;padding:7px 10px;margin:6px 0}
.nums span{white-space:nowrap}.nums b{color:var(--ink);margin-right:5px}i{display:block;height:27px;border-bottom:1px solid #a2b1a8}
.line{display:flex;align-items:center;gap:12px;font-size:14px;line-height:31px;color:#446356}
.line i{flex:1;height:22px}.answer{color:var(--ink);font-weight:700;margin:7px 0 3px}.compact{font-size:14px;line-height:1.4}
.compact h1{font-size:24px}.compact section{margin-top:9px;padding-top:6px}.compact p{margin:2px 0}
.compact i{height:22px}.compact .line{line-height:26px}.compact .intro{margin-bottom:7px}.compact .nums{margin:4px 0;padding:5px 9px}
.dense{font-size:13.5px;line-height:1.34}.dense h2{font-size:16px;margin-bottom:3px}.dense .tag{margin-top:9px}.dense .options{padding:6px 10px}
.dense section{margin-top:6px;padding-top:5px}.dense .answer{margin:3px 0}.dense .nums{margin:3px 0;padding:4px 9px}
.directory h1{font-size:31px;margin:18px 0 9px}.directory section{padding:14px 0 0;margin-top:17px}
.directory h2{font-size:19px}.directory strong{font-size:14px;color:var(--ink)}
.directory .nums{font-size:14px;justify-content:space-between;padding:9px 12px;gap:6px}
.directory a{text-decoration:none}.directory .options{margin:14px 0 20px;padding:12px 16px}
"""


def _page(body,title,foot,page,teacher,directory=False,compact=False):
    role='教师核对册' if teacher else '学生研读册'
    cls=('teacher ' if teacher else '')+('directory compact' if directory else ('compact dense' if teacher else 'compact') if compact else '')
    return (f'<article class="{cls}" id="p{page}"><header><span>探知 · BioHPS　 / 　{role}</span><span>{e(title)}</span></header>'
            f'<main>{body}</main><footer><span>{e(foot)}</span><strong>{page:02}</strong></footer></article>')


def _directory(n,teacher):
    intro=('先收初判和第一份解释，再揭开第二份记录。比较同一终判背后的不同理由。算式正确、推理成立、知道适用范围三项分别核对。'
           if teacher else '先用纸遮住两份记录，独立写下初判。一次只揭开一份，先写理由再往下读。可以坚持原判断，也可以改判。')
    body='<h1>证据研读　/　专题索引</h1><p>60 课　 ·　 120 份数据记录　 ·　 60 道迁移题</p>'
    body+='<div class="options">'+intro+' 点击课号可跳页。J 代表初中，H 代表高中。科学史记录附原文链接，其余均为课堂编拟。</div>'
    for i in range(n*6,(n+1)*6):
        name,focus,codes=TRACKS[i]
        page=3+i*5
        links=''.join(f'<a href="#p{page+j}"><b>{v}</b>第 {page+j} 页</a>' for j,v in enumerate(codes.split()))
        body+=f'<section><h2>{i+1:02}　{e(name)}</h2><p>{e(focus)}</p><div class="nums">{links}</div></section>'
    return _page(body,'使用说明与选课','按课号在主平台「实验中心 / 证据研读」查找同一课题。',n+1,teacher,True)


def _sheet(code,page,teacher):
    c=a.cases()[code]
    i,topic,focus,_=INDEX[code]
    meta=('课堂编拟　/　虚构数据' if c.get('fiction') else c['era']+'　/　'+c['person']+'　/　科学史材料转述')
    b='<div class="tag">'+e(code+'　·　'+meta)+'</div><h1>'+e(c['title'])+'</h1><p class="intro">'+e(c['scene'])+'</p>'
    if c['focus']!=c['title']:b+='<p><strong>'+e(c['focus'])+'</strong></p>'
    b+='<div class="options">'+''.join(f'<div><b>{k}</b>{e(s)}</div>' for k,s in zip('甲乙丙',c['positions']))+'</div>'
    if teacher:
        b+='<p class="answer">参考判断　'+'甲乙丙'[c['best']]+'　·　'+e(c['positions'][c['best']])+'</p>'
    else:b+='<div class="line">初判　甲 / 乙 / 丙 / 暂不判断　　理由<i></i></div>'
    for j,m in enumerate(c['steps']):
        b+='<section><h2>记录'+('一','二')[j]+'　'+e(m['title'])+'</h2>'
        if not c.get('fiction'):
            b+='<small><a href="'+e(m['url'],quote=True)+'">'+e(m['cite'])+'</a></small><p>'+e(m['note'])+'</p>'
        b+='<div class="nums">'+''.join(f'<span><b>{k}</b>{e(label)}　{v}</span>' for k,(label,v) in zip(a.LETTERS,m['data']))+'</div>'
        b+='<p>'+e(m['ask'])+'</p>'
        if teacher:
            w=a.calculation(m,m['formula'])
            b+='<div class="answer">'+e(w['reference']+' = '+w['answer']+' '+m['unit'])+'</div><p>'+e(m['why'])+'</p>'
        else:
            b+='<div class="line">算式与结果<i></i></div>'
            if not j:b+='<div class="line">阶段判断与证据<i></i></div>'
        b+='</section>'
    if teacher:
        b+='<section><h2>两份证据合看</h2><p>'+e(c['rationale'])+'</p><p>'+e(c['community'])+'</p></section>'
        if not c.get('fiction'):b+='<section><h2>复核追问</h2><p>'+e(c['probe'])+'</p></section>'
    else:
        b+='<section><h2>终判　甲 / 乙 / 丙 / 暂不判断</h2><p>写下改变或保留判断的依据。指出两份材料还不能说明什么。</p><i></i><i></i></section>'
    b+='<section><h2>换个情境，独立回答</h2><p>'+e(c['transfer'])+'</p>'
    b+=('<p class="answer">核对要点　'+e(c['anchor'])+'</p>' if teacher else '<i></i><i></i>')
    b+='</section>'
    if teacher:b+='<section class="small">本专题复核重点　'+e(focus)+'</section>'
    foot='请按具体证据接受合理的等价解法。计算显示值最多保留两位小数。' if teacher else '用字母指代读数，写出单位。可先遮住后续材料。　　　　　　　　　座号 ______'
    return _page(b,f'{i:02}　{topic}',foot,page,teacher,compact=not c.get('fiction'))


def sheets(codes=None,teacher=False):
    role='教师核对册' if teacher else '学生研读册'
    body='' if codes else _directory(0,teacher)+_directory(1,teacher)
    body+=''.join(_sheet(k,i,teacher) for i,k in enumerate(codes or INDEX,1 if codes else 3))
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>探知 BioHPS · '+role+
            '</title><style>'+STYLE+'</style></head><body>'+body+'</body></html>').encode()
