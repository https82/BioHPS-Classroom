"""Safe HTML for classroom display and standalone UTF-8 reports."""
from html import escape
from .records import STATUS, compare_snapshots

CSS="""
.ix-banner{background:linear-gradient(115deg,#103e42,#176965);color:#f6fcfa;position:relative;
border-radius:20px;padding:24px 28px;overflow:hidden;margin:3px 0 12px}
.ix-banner:after{position:absolute;content:"";right:-36px;top:-80px;border:1px solid #ffffff30;
width:246px;height:246px;box-shadow:0 0 0 22px #ffffff08,0 0 0 49px #ffffff07,0 0 0 78px #ffffff07;border-radius:50%}
.ix-banner>div{position:relative;z-index:1}
.ix-kicker{color:#a4e7d5;letter-spacing:.105em;font-weight:650;font-size:12px}
.ix-title{font-size:clamp(22px,2.4vw,32px);font-weight:720;line-height:1.42;margin:7px 0}
.ix-sub{font-size:14px;color:#d4f2ec;line-height:1.7;max-width:830px}
.ix-mini{color:#187569;letter-spacing:.04em;font-weight:700;font-size:13px}
.ix-lesson{padding:1px 0 6px;min-height:135px}
.ix-name{font-size:17px;color:#183c43;font-weight:720;line-height:1.55;margin:6px 0}
.ix-muted{font-size:14px;line-height:1.68;color:#4a636b}
.ix-strip{display:flex;gap:6px 16px;flex-wrap:wrap;margin:6px 0 12px;color:#193f45}
.ix-strip>span{flex:1;min-width:115px;padding:12px 15px;background:#eef6f4;border-radius:12px;font-size:13px}
.ix-strip b{font-size:24px;display:block;line-height:1.25;color:#0e6960}
.ix-record{padding:12px 17px;border-left:3px solid #15917d;border-radius:2px 12px 12px 2px;background:#e8f5ef;color:#1b4346;font-size:15px;white-space:pre-wrap;
overflow-wrap:anywhere;margin-bottom:8px;line-height:1.7}
.ix-bars{padding:12px 17px;border-radius:14px;background:#f5f8f7}
.ix-line{display:grid;grid-template-columns:minmax(86px,32%) 1fr minmax(38px,auto);gap:10px;align-items:center;
font-size:14px;color:#21404d;line-height:1.5;margin:10px 0;font-variant-numeric:tabular-nums}
.ix-line>div{height:12px;background:#dce9e7;border-radius:4px;overflow:hidden}
.ix-line i{display:block;height:100%;background:#168779;border-radius:4px}
.ix-line:nth-child(2n) i{background:#506aaa}
.ix-icon{display:inline-flex;align-items:center;justify-content:center;background:#e6f4ec;
color:#08736a;height:35px;width:35px;border-radius:11px;margin-right:9px;vertical-align:middle}
.ix-lesson .ix-mini{display:flex;align-items:center}
[data-testid="stVerticalBlockBorderWrapper"]:has(.ix-lesson){background:#fff;border-radius:16px}
.ix-lesson .ix-name{line-height:1.42}
.ix-lesson .ix-muted{font-size:14px}
@media(max-width:740px){
 .st-key-ix_instrument [data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:column-reverse!important;gap:7px!important}
 .st-key-ix_instrument [data-testid="stColumn"]{min-width:100%!important;width:100%!important;flex:none!important}
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .ix-lesson),
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .ix-exhibit){
 display:flex!important;flex-direction:column!important;gap:9px!important}
 [data-testid="stColumn"]:has(.ix-lesson),[data-testid="stColumn"]:has(.ix-exhibit){
 min-width:100%!important;width:100%!important;flex:none!important}
 .ix-banner{padding:17px}.ix-title{font-size:22px}
 .ix-strip>span{padding:8px 10px}.ix-strip b{font-size:19px}
}
@media(max-width:580px){.ix-banner{padding:19px}.ix-lesson{min-height:0}.ix-strip{gap:6px}}
"""
def e(value):
    return escape(str(value),quote=True)

ICONS={
 '观察':'<circle cx="10" cy="10" r="6.6"/><path d="m15 15 6 6M7 10h6m-3-3v6"/>',
 '建模':'<path d="m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10"/>',
 '对照':'<path d="M7 4v8l-4 6q-2 3 2 3h14q4 0 2-3l-4-6V4M5 4h14M6 15h12"/><circle cx="13" cy="10" r="1"/>',
 '调查':'<path d="M3 4v16h18M7 16v-5m5 5V5m5 11V8"/>',
 '评议':'<rect x="4" y="3" width="16" height="18" rx="3"/><path d="M8 8h8m-8 6 3 3 5-6"/>',
}

def icon(kind):
    return ('<span class="ix-icon"><svg viewBox="0 0 24 24" width="23" height="23" fill="none" '
            'stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.7">'
            +ICONS[kind]+'</svg></span>')

def banner(kicker,title,subtitle):
    return ('<div class="ix-banner"><div class="ix-kicker">'+e(kicker)+'</div><div class="ix-title">'+
            e(title)+'</div><div class="ix-sub">'+e(subtitle)+'</div></div>')

def strip(pairs):
    return '<div class="ix-strip">'+''.join(f'<span><b>{e(value)}</b>{e(label)}</span>' for label,value in pairs)+'</div>'

def bars(pairs,caption=''):
    high=max([abs(float(v)) for _,v in pairs]+[1e-10])
    rows=''
    for label,v in pairs:
        part=abs(v)*100/high
        rows+=f'<div class="ix-line"><span>{e(label)}</span><div><i style="width:{part:.3f}%"></i></div><b>{e(v)}</b></div>'
    return '<div class="ix-bars"><div class="ix-mini">'+e(caption)+'</div>'+rows+'</div>'

def transcript(r,teacher=False):
    d=r['data']
    yield '探究问题',d['question']
    yield '任务说明',d.get('instruction')
    yield '初始判断',d.get('prediction')
    yield '初始理由',d.get('reason')
    if d.get('moth'):
        from .moth import lines as moth_lines
        yield from moth_lines(d['moth'])
    if d.get('studio'):
        from .studio import lines
        yield from lines(d['studio'],teacher)
    if 'source_check' in d:
        src=d['source_check']
        yield '史料核对 · 记录 '+str(src['number']),src['cite']+'\n'+src['url']
        yield src['question'], src['selected']
        yield '史料辨析参考',src['reason']
        yield '同伴复核',src['debate']
    if 'audit' in d:
        audit=d['audit']
        yield '待审主张',audit['claim']
        yield '学生质疑',audit['selected']
        yield '材料评议参考',audit['rationale']
    for i,t in enumerate(d.get('trials',[]),1):
        yield '观察记录 '+str(i+3),t
    snapshots=d.get('snapshots',[])
    numbers=d.get('evidence_numbers',[])
    cited=[s for s in snapshots if s['number'] in numbers]
    if len(cited)==2:
        yield '所引两轮对照',compare_snapshots(*cited)
    elif not numbers and len(snapshots)>1:
        yield '最近两轮对照',compare_snapshots(*snapshots[-2:])
    for i,t in enumerate(d.get('evidence',[]),1):
        yield '引用证据 '+str(numbers[i-1] if numbers else i),t
    yield '修订判断',d.get('final')
    yield '学生解释',d.get('explanation')
    yield '证据局限',d.get('boundary')
    if teacher and d.get('suggestion'):
        a=d['suggestion']
        yield '模型建议（仅供复核）',str(a.get('model',''))+' · '+a['判读']+' · '+a['理由']
        if '证据号' in a:
            yield '核对原文',f'学生解释　{a["原句"]}\n记录 {a["证据号"]}　{a["证据原文"]}'
    if teacher and d.get('draft_comparison'):
        info=d['draft_comparison']
        yield '教师试评 · 仅表示对两题的偏好',f'甲 · {info["甲"]["source"]}　乙 · {info["乙"]["source"]}\n{info["vote"]} · {info["reason"]}'
    if d.get('prompt_trace'):
        trace=d['prompt_trace']
        if teacher and trace.get('research_choice'):
            choice=trace['research_choice']
            yield 'DeepSeek 选题记录',choice['sentence']+'\n建议 '+choice['title']+('，教师选用了此题。' if choice['matched'] else '，教师另选了角度。')
        yield '问题来源',trace['origin']+(' · 教师已改写' if trace['changed'] else '')+(' · 分组追问' if trace.get('group') else '')+' · 教师确认发布'
    yield '教师复核',d.get('decision')
    yield '教师追问',d.get('prompt')
    yield '迁移回答',d.get('reply')
    if 'rubric' in d:
        yield '教师评价',' / '.join(k+(' ✓' if v else ' 待完善') for k,v in zip(('证据','推理','边界'),d['rubric']))
    yield '教师反馈',d.get('feedback')
    if d.get('practice') and (not teacher or d['practice'].get('finished')):
        from .practice import lines
        yield from lines(d['practice'])

def report_html(r):
    title=r['lesson']+' · '+r['data']['title']
    blocks=''.join('<h3>'+e(label)+'</h3><div class="ix-record">'+e(text)+'</div>' for label,text in transcript(r) if text)
    if r['data'].get('moth'):
        from .moth_ui import gallery
        blocks+='<h3>林间寻蛾 · 逐图回放</h3>'+gallery(r['data']['moth'])
    header=banner('BIOHPS　/　'+('虚构试讲 · ' if r['data'].get('rehearsal') else '')+'探究档案　'+r['student']+'　#'+str(r['id']),title,
                  STATUS[r['step']]+'　·　教材任务版本 '+r['version']+'　·　更新时间 '+r['updated'])
    markup='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(title)+'</title><style>'+CSS+"""
    body{margin:28px auto;padding:0 16px;max-width:840px;color:#174946;font:16px/1.6 system-ui,sans-serif}
    h3{font-size:15px;margin:14px 0 4px;break-after:avoid}.ix-record{break-inside:avoid}small{color:#536975}
    </style><body>"""+header+blocks+'<small>教学材料和模型结果仅供解释练习。用户自填观察单独标注，未经平台核实。时间按 UTC 记录。</small></body></html>'
    return markup.encode('utf-8')
