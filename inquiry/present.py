"""Safe HTML for classroom display and standalone UTF-8 reports."""
from base64 import b64encode
from functools import lru_cache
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

# Small editorial illustrations. They are decorative, never evidence or a
# diagram to be interpreted by the learner. Each has a common 160 × 100 plate.
_MOTIFS = {
    'lens': 'J01 J02 J03 J05 J06 J07 J11 J29 J30 J36 H04 H12',
    'seed': 'J17 J18 J21 J22 J23 J50 J51 H22 H36 H43',
    'leaf': 'J08 J20 J24 H03 H09 H10 H46',
    'moth': 'J46 J52 H18 H42',
    'peas': 'J44 J45 H16 H41',
    'breath': 'J33 J34 J48',
    'cell': 'J04 H02 H05 H06 H07',
    'helix': 'J43 H13 H17 H37 H38 H44',
    'chromosomes': 'H14 H15 H40',
    'field': 'J13 J14 J15 J16 J49 J53 H24 H26 H27 H29 H30 H31 H45',
}
_CODE_MOTIF = {code: name for name, codes in _MOTIFS.items() for code in codes.split()}
_DEFAULT_MOTIF = dict(观察='lens',建模='cube',对照='flask',调查='book',评议='book')

_DRAWINGS = {
    'lens': ('<path fill="url(#metal)" d="M84 29C123 25 131 70 102 82H86C122 63 110 37 81 40Z"/>'
             '<path fill="#153d3a" d="M77 69H87L103 85H69Z"/><rect x="45" y="82" width="71" height="8" rx="4" fill="url(#metal)"/>'
             '<g transform="rotate(30 71 39)"><path fill="#173d3b" d="M64 12H78V59H64Z"/>'
             '<rect x="62" y="17" width="18" height="32" rx="2" fill="url(#metal)"/>'
             '<path d="M61 10H81V15H61ZM59 49H83V53H59Z" fill="#193932"/><path d="M65 20V46M63 25H79" stroke="#fff7da"/></g>'
             '<circle cx="86" cy="35" r="8.5" fill="#1c4640"/><circle cx="86" cy="35" r="5" fill="url(#metal)"/>'
             '<rect x="37" y="61" width="52" height="5" rx="2" fill="#22524b"/><ellipse cx="65" cy="74" rx="10" ry="4" transform="rotate(-16 65 74)" fill="#fffbdf"/>'),
    'seed': ('<path d="M26 76Q75 71 135 76M41 80L113 82" stroke="#997850"/>'
             '<path d="M74 89Q70 83 83 74C100 56 68 48 77 31" stroke="#3b7046" stroke-width="4"/>'
             '<path d="M72 91L80 84M77 85L71 82M81 77L91 85" stroke="#7d5930"/>'
             '<path d="M83 72C52 82 48 53 67 55Q77 57 83 72Z" fill="url(#metal)"/>'
             '<path d="M76 36Q38 54 31 15Q75 8 76 36Z" fill="url(#jade)"/>'
             '<path d="M76 34Q84 -3 127 15Q106 49 76 34Z" fill="url(#lime)"/>'
             '<path d="M42 20Q69 30 76 36Q92 22 114 17M62 29L55 19M60 28L49 31M92 24L99 15M88 28L105 29" stroke="#e9e7b6"/>'),
    'leaf': ('<path d="M46 78C16 20 81 29 122 6C128 62 103 98 46 78Z" fill="url(#jade)"/>'
             '<path d="M46 78C89 90 117 60 122 6Q72 60 46 78" stroke="none" fill="#e2c965" opacity=".33"/>'
             '<path stroke="#e7ecae" d="M43 80Q79 57 119 10M54 72Q40 57 46 46M65 63Q56 44 63 33M77 51Q70 37 80 25M93 38L98 22M56 71Q76 76 93 65M71 57Q94 60 107 46M88 42Q102 45 114 30M48 68L45 57M43 63L38 58M82 70L94 69"/>'
             '<path d="M28 91Q37 86 47 78" stroke-width="3"/><circle cx="87" cy="31" r="4.5" fill="#ecffed" opacity=".7"/><circle cx="85" cy="29" r="1.8" stroke="none" fill="#fff"/>'),
    'breath': ('<path d="M71 31C48 10 27 66 37 84Q42 91 68 75Q74 70 71 31ZM89 31C112 10 133 66 123 84Q118 91 92 75Q86 70 89 31Z" fill="url(#coral)"/>'
               '<path d="M76 9V34L59 49L63 54L80 41L97 54L101 49L84 34V9Z" fill="#ffe1c1"/>'
               '<path stroke="#ffedcf" stroke-width="2.6" d="M61 51L47 55M57 53L50 69M54 61L61 66M99 51L113 55M103 53L110 69M106 61L99 66M103 52L103 42M57 52L57 42"/>'
               '<path d="M77 16H83M77 21H83M77 26H83M77 31H83"/>'),
    'cell': ('<g transform="rotate(-20 80 50)"><rect x="29" y="17" rx="15" width="101" height="66" fill="url(#lime)"/>'
             '<rect x="34" y="22" width="91" height="56" rx="12" fill="#eff4c9"/><path d="M50 39Q72 24 111 39Q123 55 101 67Q71 76 50 60Z" fill="#b3dcd0"/>'
             '<circle cx="59" cy="43" r="13" fill="url(#jade)"/><circle cx="57" cy="45" r="5" fill="#f8cd86"/>'
             '<path d="M80 31Q73 26 75 35T89 33M42 56Q32 56 42 63T50 59M92 70Q83 72 95 74T105 69M109 39Q113 22 119 38T110 47" fill="#74a847"/></g>'),
    'field': ('<path fill="url(#lime)" d="M12 66Q39 48 79 56T148 62L128 79H32Z"/>'
              '<path d="M38 69L62 49L123 52L103 73ZM56 56L116 59M46 62L110 66M81 50L58 70M102 51L80 72" stroke="#faf7dc" stroke-width="2"/>'
              '<path d="M50 65Q54 35 27 18Q44 53 39 65M37 67L23 47L30 66M115 56Q119 26 139 17Q125 38 124 57M125 62Q128 50 150 43L132 63M64 55Q57 40 61 21L69 57" fill="url(#jade)"/>'
              '<path stroke="#8f613c" d="M115 59L109 15M106 20L112 16M107 25L114 21M103 15L109 18" stroke-width="2"/>'),
    'cube': ('<path d="M39 29L82 10L122 30L122 73L80 93L39 74Z" fill="url(#lime)"/>'
             '<path fill="url(#jade)" d="M39 29L81 49V93L39 74Z"/><path fill="#fff6c8" d="M39 29L82 10L122 30L81 49Z"/>'
             '<path stroke="#c09244" d="M59 20L102 39M59 39L102 20"/><path d="M60 40V84M102 40V83M39 51L81 71L122 51" stroke="#fff7db"/>'),
    'flask': ('<path d="M65 14H95V22H91V43L118 78Q125 89 111 89H49Q37 89 43 78L69 43V22H65Z" fill="#ecfffb"/>'
              '<path d="M48 81L64 59Q85 64 96 59L112 81Q114 85 102 85H54Q45 85 48 81Z" fill="url(#jade)"/>'
              '<path d="M69 22H91M73 28V44L62 60M88 38H82M88 32H83"/><g fill="url(#metal)"><circle cx="85" cy="52" r="5"/><circle cx="74" cy="70" r="3"/><circle cx="95" cy="77" r="6"/></g>'),
    'book': ('<path fill="url(#jade)" d="M20 23H137V87H20Z"/><path fill="#fff7d7" d="M80 26Q94 14 131 17V80Q98 76 80 86Q58 75 26 80V17Q64 14 80 26V86"/>'
             '<path stroke="#aa8c5b" d="M36 29L69 34M36 38L69 43M36 47L61 50M36 56L69 61M36 65L57 66"/>'
             '<path fill="url(#lime)" d="M101 60Q84 33 121 30Q124 57 101 60Z"/><path d="M94 68L116 37"/>'),
    'peas': ('<path d="M18 70C46 18 95 56 132 15Q124 80 18 70Z" fill="url(#jade)"/>'
             '<path d="M23 68Q48 40 81 41Q116 40 132 15Q128 48 93 59Q65 70 23 68Z" fill="#cedf83"/>'
             + ''.join(f'<circle cx="{x}" cy="{y}" r="10" fill="url(#pea)"/>' for x,y in [(47,55),(68,51),(89,46),(108,37)])+
             '<path d="M18 70Q96 67 132 15Q113 80 18 70Z" fill="url(#lime)"/><path d="M132 15Q145 13 143 32C139 41 134 22 150 24"/>'),
    'chromosomes': ''.join(
        f'<g transform="translate({x} {y}) rotate({angle})" stroke="{color}" stroke-width="10">'
        '<path d="M-12 -27Q12 6 12 27M12 -27Q-12 6 -12 27"/><circle r="4" stroke="#e6c46a" fill="#e6c46a" stroke-width="2"/></g>'
        for x,y,angle,color in [(55,41,-21,'#196b58'),(104,59,26,'#b97345')]),
    'helix': ('<g transform="rotate(-22 80 50)"><path stroke="#a37b3f" stroke-width="2.3" d="M28 39V61M35 34V66M43 31V69M51 34V66M59 40V60M74 42V58M82 36V64M90 31V69M98 31V69M106 36V64M114 42V58M129 40V60"/>'
              '<path stroke="#17634c" stroke-width="6" d="M17 50Q43 10 69 50T121 50L135 33"/><path stroke="#d28e46" stroke-width="6" d="M17 50Q43 90 69 50T121 50L135 67"/></g>'),
    'moth': (''.join(f'<g transform="translate(80 49) scale({sign} 1)">'
                     '<path d="M0 -12Q36 -45 65 -24Q73 -7 35 4Q44 28 25 35Q9 39 0 9Z" fill="url(#metal)"/>'
                     '<path d="M6 -9Q26 -15 30 7Q24 16 11 22M7 -14Q39 -19 45 1M24 -29Q47 -19 47 0M7 3L35 4M2 -10Q12 -34 25 -39"/>'
                     '<circle cx="23" cy="-12" r="4" fill="#fff6c0"/><circle cx="22" cy="20" r="6" fill="#32594c"/><circle cx="22" cy="20" r="3" fill="#f9e9cb"/></g>' for sign in (-1,1))
             + '<ellipse cx="80" cy="50" rx="6" ry="25" fill="#604530"/>')
}


@lru_cache(maxsize=None)
def _miniature(name):
    gradients = ''.join(
        f'<linearGradient id="{key}" x2=".85" y2="1"><stop stop-color="{a}"/>'
        f'<stop offset=".55" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient>'
        for key,a,b,c in [('jade','#97b960','#438451','#164a39'),('lime','#edf2b6','#adc85c','#4b8550'),
                          ('coral','#f5c5a5','#d98e76','#a64b47'),('metal','#986332','#f8dc8f','#9f642a')]
    )
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 100"><defs>' + gradients +
           '<radialGradient id="pea" cx=".3" cy=".3" r=".7"><stop stop-color="#eafca7"/>'
           '<stop offset="1" stop-color="#50842d"/></radialGradient></defs>'
           '<g stroke="#284c3d" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round" fill="none">' +
           _DRAWINGS[name] + '</g></svg>')
    return '<img class="ix-print" alt="" src="data:image/svg+xml;base64,' + b64encode(svg.encode()).decode() + '">'


def illustration(lab):
    return _miniature(_CODE_MOTIF.get(lab.id, _DEFAULT_MOTIF[lab.kind]))


def specimen(lab,medium,tags):
    return ('<div class="ix-lesson"><div class="ix-plate ix-'+e(lab.kind)+'"><div><strong>'+e(lab.id)+'</strong>'
            '<span>'+e(lab.kind)+'　/　'+e(medium)+'</span></div>'+illustration(lab)+'</div>'
            '<div class="ix-copy"><div class="ix-name" role="heading" aria-level="3">'+e(lab.title)+'</div>'
            '<div class="ix-muted">'+e(lab.question)+'</div></div>'+
            ('<div class="ix-labels">'+''.join('<span>'+e(tag)+'</span>' for tag in tags)+'</div>' if tags else '')+'</div>')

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

_CORE={'探究问题','初始判断','初始理由','修订判断','学生解释','证据局限'}


def reasoning(r):
    d=r['data']
    if not d.get('submitted') or not d.get('final') or not d.get('prediction'):
        return ''
    status='保留初判' if d['prediction']==d['final'] else '修订初判'
    return ('<div class="ob-story"><div class="ob-replay-title">判断与依据<small>'+status+
            '</small></div><div class="ob-topic">'+e(d['question'])+'</div>'
            '<div class="ob-thinking"><div><b>初始判断</b><strong>'+e(d['prediction'])+
            '</strong><span>初始理由</span>'+e(d.get('reason') or '未填写')+'</div>'
            '<div><b>修订判断</b><strong>'+e(d['final'])+
            '</strong><span>学生解释</span>'+e(d.get('explanation',''))+'</div></div>'
            '<div class="ob-bound"><b>证据局限</b>'+e(d.get('boundary',''))+'</div></div>')


def remaining(r,teacher=False):
    core=_CORE if reasoning(r) else set()
    for label,text in transcript(r,teacher):
        if label not in core and text:
            yield label,text


def report_html(r):
    from .observation import cited_picture, styles
    title=r['lesson']+' · '+r['data']['title']
    blocks=reasoning(r)+cited_picture(r)
    blocks+=''.join('<h3>'+e(label)+'</h3><div class="ix-record">'+e(text)+'</div>'
                    for label,text in remaining(r))
    if r['data'].get('moth'):
        from .moth_ui import gallery
        blocks+='<h3>林间寻蛾 · 逐图回放</h3>'+gallery(r['data']['moth'])
    stamp=r['updated'].replace('T',' ').replace('+00:00',' UTC')
    header=banner('BIOHPS　/　'+('虚构试讲 · ' if r['data'].get('rehearsal') else '')+'探究档案　'+r['student']+'　#'+str(r['id']),title,
                  STATUS[r['step']]+'　·　'+stamp)
    markup='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(title)+'</title><style>'+CSS+styles()+"""
    body{margin:26px auto;padding:0 16px;max-width:960px;color:#133f34;background:#f8f7f1;font:16px/1.6 system-ui,sans-serif}
    .ix-banner{background:linear-gradient(110deg,#0d372c,#18523e)}.ix-kicker{color:#ffdc9b}
    .ix-title{font-family:"Songti SC",SimSun,serif}.ix-sub{color:#e6eee3}
    h3{font-size:15px;margin:16px 0 5px;break-after:avoid}
    .ix-record{break-inside:avoid;background:white;border-color:#82a797;color:#244139}
    footer{padding:20px 0;color:#536957;font-size:13px;line-height:1.8}
    @media(max-width:540px){body{margin:14px auto;padding:0 12px}.ix-banner{padding:18px}.ix-sub{font-size:12px}}
    @media print{body{margin:0;print-color-adjust:exact;background:white}.ix-banner,.ob-thinking>div{break-inside:avoid}}
    </style><body>"""+header+blocks+'<footer>教材任务版本 '+e(r['version'])+'<br>教学材料和模型结果仅供解释练习。用户自填观察单独标注，未经平台核实。时间按 UTC 记录。</footer></body></html>'
    return markup.encode('utf-8')
