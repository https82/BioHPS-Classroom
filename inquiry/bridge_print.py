"""Teacher copy of two source lessons and a signed follow-up. No AI or roster metadata."""
from html import escape
from . import archive
from .archive_tracks import TRACKS


def field(name,value):
    return '<p><b>'+escape(name)+'</b>　'+escape(str(value))+'</p>'


def papers(items,teacher=False):
    from .bridge import materials,AXES
    name='教师核对页' if teacher else '学生用卷'
    html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>跨课复核</title><style>
    body{font:16px/1.6 system-ui;color:#1b403b;margin:0}section{max-width:740px;margin:25px auto;padding:0 18px;break-after:page}
    section:last-child{break-after:auto}small,b{color:#096956}h1{font-size:24px}h2{font-size:18px}h1,h2,p{margin:10px 0}
    header{border-bottom:2px solid #196953;padding-bottom:12px}table{width:100%;border-collapse:collapse;margin:12px 0}
    td{padding:6px 12px;border-bottom:1px solid #a6bdb2}td:last-child{text-align:right;font-weight:700}
    hr{border:none;border-bottom:1px solid #b3c7bf;margin:30px 0 0}aside{background:#eff5f1;padding:14px}
    @page{size:A4;margin:17mm}@media print{body{font-size:11pt}section{margin:0;padding:0}hr{margin-top:9mm}}
    </style><body>'''
    for t,i in items:
        m=materials(t)[i]
        html+=f'<section><header>探知 · BioHPS　/　跨课复核　/　{name}　　{t:02d}–{i+1:02d}</header>'
        if teacher:
            html+=field('专题',TRACKS[t-1][0]+'　·　'+AXES[i])
        else:
            html+='<p>代号 __________________　　日期 __________________</p>'
        html+='<h1>'+escape(m['title'])+'</h1><small>课堂编拟 · 虚构数据</small><p>'+escape(m['context'])+'</p><table>'
        for letter,(label,v) in zip(archive.LETTERS,m['data']):
            html+='<tr><td>'+letter+'</td><td>'+escape(label)+'</td><td>'+escape(str(v))+'</td></tr>'
        html+='</table>'
        for n,q in enumerate((m['ask'],m['explain'],'你的结论适用于什么范围？还缺哪条信息？')):
            html+='<h2>'+str(n+1)+'　'+escape(q)+'</h2>'
            if not teacher:
                if not n:html+='<small>写出算式，并标出你用了哪些记录。</small>'
                html+='<hr>'*(2,4,3)[n]
        if teacher:
            ans=archive.calculation(m,m['formula'])
            html+='<aside>'+field('核对式',ans['reference']+' = '+ans['answer']+' '+m['unit'])+field('讨论依据',m['anchor'])+'</aside>'
            html+=field('关联研读',TRACKS[t-1][2])+field('继续追问',TRACKS[t-1][1])
            html+='<p>将取数、运算和结论分开记录。若学生给出其他列式，请先核对量纲和理由。</p>'
        html+='</section>'
    return (html+'</body></html>').encode()


def _source(r):
    d=r['data']
    c=d['case']
    buf='<section><small>'+escape(r['code'])+'　/　'+escape(d['submitted'][:10])+'</small><h2>'+escape(c['title'])+'</h2>'
    for mat,log in zip(c['steps'],d['work']):
        buf+='<h3>'+escape(mat['ask'])+'</h3><p>'+escape(archive.numbers(mat))+'</p>'
        for label,w in zip(('首式','复查'),log):
            buf+=field(label,w['formula']+' = '+w['value']+' '+mat['unit']+'　'+w['issue'])
        buf+=field('核对',log[-1]['reference']+' = '+log[-1]['answer']+' '+mat['unit'])
    buf+=field('终判',archive.pos(c,d['judge']['choice']))+field('原话',d['judge']['reason'])+field('范围',d['boundary'])
    return buf+'</section>'


def sheet(row,trial=False):
    d=row['data']
    if row['phase']!='reviewed' or 'evidence' not in d:
        raise ValueError('教师发回反馈后才可生成完整记录。')
    m,w=d['card'],d['work']
    tag='虚构试讲 · 不能作为学习成效证据' if trial else '教师留存 · 含课堂作答原文'
    title=TRACKS[row['track']-1][0]
    html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>探知 · 跨课复核记录</title><style>
    body{max-width:1050px;margin:24px auto;padding:0 15px;color:#153d38;font:15px/1.55 system-ui;overflow-wrap:anywhere}
    small,b{color:#0f6354}h1,h2,h3,p{margin:5px 0}h1{font-size:1.65em}h2{font-size:1.2em}h3{font-size:1em}
    div{display:grid;grid-template-columns:1fr 1fr;gap:10px}section{padding:12px;border:1px solid #bed6cd;border-radius:10px;margin:5px 0}
    p{white-space:pre-wrap}footer{border-top:2px solid #176152;margin-top:10px;padding:7px}
    @media screen and (max-width:700px){div{grid-template-columns:1fr}}
    @page{size:A4;margin:13mm}@media print{body{font-size:9.5pt;margin:0;padding:0}section{padding:8px}p,h2,h3{break-inside:avoid}h2,h3{break-after:avoid}}
    </style><body>'''
    html+='<small>探知 · BioHPS　/　'+tag+'</small><h1>跨课复核　·　'+escape(title)+'</h1>'
    html+='<div>'+''.join(_source(r) for r in d['evidence'])+'</div>'
    html+=field('教师选题理由',d['decision'])
    html+='<section><small>独立作答　/　课堂编拟 · 虚构题目数据</small><h2>'+escape(m['title'])+'</h2>'
    html+=field('情境',m['context'])+field('数据',archive.numbers(m))+field('问题',m['ask']+' '+m['explain'])
    html+=field('原式',w['formula']+' = '+w['value']+' '+m['unit']+'　'+w['issue'])
    html+=field('解释',d['reason'])+field('范围',d['limit'])+field('核对依据',m['anchor'])+'</section>'
    html+='<footer>'+field('教师判断',d['tag'])+field('反馈原文',d['comment'])
    html+='<small>本记录仅反映所列任务中的表现，不能据此判定稳定掌握或教学成效。</small></footer></body></html>'
    return html.encode()
