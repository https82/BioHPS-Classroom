"""An explorable bound on missing observations, linked to two frozen lesson records."""
from html import escape
from . import archive
from .atlas import art, stamp

LESSONS = {
    'J63':dict(name='石竹含籽果',art='dianthus',unit='个',yes='含籽',no='无籽',unknown='未查',limit='最低',verb='含籽',rate='含籽比例'),
    'J51':dict(name='插条成活率',art='cutting',unit='株',yes='存活',no='死亡',unknown='失访',limit='最高',verb='存活',rate='成活率'),
}


def bound(code,mat,n=None):
    a,b,c=(value for _,value in mat['data'])
    if code not in LESSONS or not all(type(v)==int and v>=0 for v in (a,b,c)) or a<=0:
        raise ValueError('记录格式已变更。')
    passed,failed,unknown=(b-c,c,a-b) if code=='J63' else (b,a-b-c,c)
    if min(passed,failed,unknown)<0:raise ValueError('各类数量需与总数一致。')
    initial=0 if code=='J63' else unknown
    if n is None:n=initial
    if type(n)!=int or not 0<=n<=unknown:raise ValueError('请选择记录范围内的假设。')
    def pct(x):return archive.pretty(100*(passed+x)/a)+'%'
    return dict(total=a,yes=passed,no=failed,missing=unknown,assumed=n,default=initial,
                positive=passed+n,percent=pct(n),lower=pct(0),upper=pct(unknown),target=pct(initial))


def picture(d):
    blocks=[]
    for cls,count in (('yes',d['yes']),('no',d['no']),('unknown imagined',d['assumed']),
                      ('unknown',d['missing']-d['assumed'])):
        blocks.extend([f'<i class="{cls}"></i>']*count)
    return '<div class="fs-counts" aria-hidden="true" style="--cols:'+str(9 if d['total']==36 else 10)+'">'+''.join(blocks)+'</div>'


def original(row):
    k=row['code']
    props=LESSONS[k]
    d=row['data']
    batch=d['work'][1]
    m=d['case']['steps'][1]
    w=batch[-1]
    good=w['issue']=='已复核'
    badge=('复查通过' if len(batch)>1 else '首次通过') if good else '仍待复查'
    text=''.join('<div class="fs-equation"><span>'+('初次','复查')[i]+'</span><code>'+escape(o['formula'])+'</code><b>'+escape(o['value'])+'%</b></div>' for i,o in enumerate(batch))
    return ('<div class="fs-evidence"><div class="fs-caption">学生原答 <em class="'+('done' if good else 'open')+'">'+badge+'</em></div>'+
            '<p>'+escape(m['ask'])+'</p>'+text+'<blockquote>'+escape(d['judge']['reason'])+'</blockquote></div>')


def model(row):
    import streamlit as st
    code=row['code']
    p=LESSONS[code]
    m=row['data']['case']['steps'][1]
    d=bound(code,m)
    key='fs_slider_'+code
    if key not in st.session_state:st.session_state[key]=d['default']
    d=bound(code,m,st.session_state[key])
    order=1 if code=='J63' else 2
    tag='史料转述' if not row['data']['case'].get('fiction') else '课堂编拟'
    labels=''.join(f'<span><i class="{cls}"></i>{label} <b>{count}</b></span>' for cls,label,count in (
        ('yes',p['yes'],d['yes']),('no',p['no'],d['no']),('unknown',p['unknown'],d['missing'])))
    with st.container(key='fs_plot_'+code):
        st.html(f'''<div class="fs-plate"><div class="fs-botany"><div><small>0{order}　/　{code}　·　{tag}</small>
        <strong>{p['name']}</strong></div>{art(p['art'])}</div><div class="fs-legend">{labels}</div>
        <div class="fs-visual">{picture(d)}<div class="fs-rate">
        <small>假设下的{p['rate']}</small><b>{d['percent']}</b><span>{d['positive']} ÷ {d['total']}</span>
        </div></div></div>''')
        st.slider(f"假设{p['unknown']}的 {d['missing']} {p['unit']}中有几{p['unit']}{p['verb']}？",
                  min_value=0,max_value=d['missing'],step=1,key=key)
        at_goal=d['assumed']==d['default']
        lead=('正是题目所求的'+p['limit']+'值' if at_goal else
              '题目求'+p['limit']+'值 '+d['target'])
        st.html('<div class="fs-bound">'+lead+'<span>'+d['lower']+' – '+d['upper']+'</span></div>'+original(row))


def reset_values():
    import streamlit as st
    for code in LESSONS:
        st.session_state['fs_slider_'+code]=bound(code,archive.cases()[code]['steps'][1])['default']


def explanation(pair):
    import streamlit as st
    from .bridge_ui import _compare
    st.html('<div class="fs-title">两节课的原始记录 <small>斜纹表示未知，拖动滑块试算</small></div>')
    st.radio('切换图解',['石竹含籽果','插条成活率'],key='bxtrial_lens',horizontal=True,label_visibility='collapsed',width='stretch')
    for col,r in zip(st.columns(2,gap='small'),pair):
        with col:model(r)
    y=st.session_state.get('fs_slider_J51',10)
    pct='高于' if 32+y>37.5 else '低于'
    st.html(f'<div class="fs-tip"><b>试着改变假设</b>　自交来源组即使未查的都无籽，仍高于另一组的 12/21。插条组若有 {y} 株失访的存活，成活率{pct}甲班的 75%。把滑块从 5 移到 6，比较结果会怎样变？</div>')
    st.button('恢复原题假设',key='fs_reset_limits',on_click=reset_values)
    with st.expander('查看原题、两次取数与史料出处'):
        _compare(pair)


def mast(step,student):
    title=['都选对了，谁还要复查？',student+'，换个情境试试看','算式和解释能相互支持吗？','回到作答，看看老师的建议'][step]
    sub=['比较三位同学的两次作答，给其中一人选一道新题。','先看记录，再列式并写出自己的判断。你也可以载入示例来体验后续环节。',
         '查看第一次提交的解释，为学生指出一条可以继续验证的线索。','核对原式、材料和教师反馈。你会如何改写自己的解释？'][step]
    steps=''.join('<div class="'+('here' if step==i else 'past' if step>i else '')+'"><i>'+('✓' if step>i else str(i+1))+'</i>'+s+'</div>'
                   for i,s in enumerate(('教师选题','学生作答','教师核对','学生回看')))
    return ('<div class="fs-mast">'+stamp()+'<div class="fs-path">'+steps+'</div><div class="fs-mode">虚构试讲</div></div>'+
            '<div class="fs-lead"><div class="nt-overline">跨课复核　 /　 从开花到成活</div><div class="fs-head">'+escape(title)+'</div><p>'+sub+'</p></div>')


STYLE="""
body [data-testid="stMainBlockContainer"].block-container:has(.fs-mast){max-width:1300px!important;padding:0 32px 40px!important}
body [data-testid="stMainBlockContainer"]:has(.fs-mast) [data-testid="stVerticalBlock"]{gap:.58rem}
.fs-mast{display:flex;align-items:center;justify-content:space-between;gap:18px;padding:13px 0 15px;border-bottom:1px solid #d5dfd3}
.fs-path{display:flex;align-items:center;gap:16px;justify-content:center}
.fs-path>div{display:flex;align-items:center;gap:8px;font-size:14px;font-weight:550;color:#65746d}
.fs-path>div:not(:last-child):after{content:"";width:34px;height:1px;background:#c8d3c9;margin-left:5px}
.fs-path i{width:26px;height:26px;display:grid;place-items:center;border-radius:50%;font:600 14px Georgia,serif;background:#e6eae1;color:#496258}
.fs-path .here{color:#064f3e;font-weight:750}.fs-path .here i{background:#10553e;color:#fff;box-shadow:0 0 0 4px #dbe9dd}
.fs-path .past i{background:#dceadc;color:#1d6045}.fs-mode{color:#77501d;background:#f6ebd8;padding:6px 13px;border-radius:30px;font-size:13px;font-weight:650}
.fs-lead{padding:15px 0 8px}.fs-head{font:800 clamp(28px,2.65vw,39px)/1.3 var(--nt-type);color:#103a2f;margin:5px 0 6px;letter-spacing:.02em}
.fs-lead p{margin:0;color:#506359;font-size:15px}
.fs-title{font-size:18px;color:#193e32;font-weight:750;line-height:1.5;margin:5px 0 2px}
.fs-title small{margin-left:12px;font-size:13px;font-weight:450;color:#5f7169}
.st-key-bxtrial_choice [role=radiogroup]{display:grid!important;grid-template-columns:repeat(3,1fr);gap:8px!important;width:100%}
.st-key-bxtrial_choice [role=radiogroup] label{background:#fffefa;color:#40554e;border-radius:11px;border:1px solid #d5e0d6;min-width:0;width:100%;padding:12px 10px;margin:0!important;justify-content:center!important}
.st-key-bxtrial_choice [role=radiogroup] label>div:first-child{position:absolute;opacity:0}
.st-key-bxtrial_choice [role=radiogroup] label:has(input:checked){background:#104e3f!important;border-color:#104e3f;color:#fff!important}
.st-key-bxtrial_choice [role=radiogroup] label:hover{border-color:#4b7866;cursor:pointer}
.st-key-bxtrial_choice [role=radiogroup] label p{color:inherit!important;font-size:14px!important;line-height:1.5!important;text-align:center}
.st-key-bxtrial_choice [role=radiogroup] label p strong{font-size:16px;font-weight:760;margin-right:9px;color:inherit!important}
[class*='st-key-fs_plot_'],.st-key-fs_decide,.st-key-fs_work,.st-key-fs_source{border-radius:18px;background:white;border:1px solid #dce3d8;box-shadow:0 4px 10px #1b351c03;padding:16px 18px;min-width:0}
.st-key-fs_decide{background:#fbfcf6;border-color:#d0dcd0;padding:17px 20px}
.fs-botany{display:flex;align-items:center;justify-content:space-between;min-height:83px;position:relative}
.fs-botany:before{content:"";width:72px;height:72px;background:#f0f1e4;border-radius:50%;position:absolute;right:4px}
.fs-botany img.flora{width:100px;height:98px;object-fit:contain;position:absolute;right:-7px;top:-10px;filter:drop-shadow(0 3px 2px #063d2515)}
.fs-botany small,.fs-caption{font-size:12px;letter-spacing:.065em;color:#587167;font-weight:600}
.fs-botany strong{display:block;color:#103b31;font:800 24px/1.45 var(--nt-type);margin-top:3px}
.fs-legend{display:flex;flex-wrap:wrap;gap:5px 12px;font-size:13px;color:#4d6259;margin:7px 0 9px}
.fs-legend span{display:flex;gap:4px;align-items:center}.fs-legend b{color:#203f36}
.fs-visual{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:12px 14px;background:#f4f6f0;border-radius:12px;min-height:110px}
.fs-counts{display:grid;grid-template-columns:repeat(var(--cols),1fr);gap:4px;flex:1;max-width:170px;align-content:center;min-width:0}
.fs-legend i,.fs-counts i{display:block;width:100%;aspect-ratio:1;border-radius:50%}
.fs-legend i{width:11px}.fs-legend .yes,.fs-counts .yes{background:#177c5c}.fs-legend .no,.fs-counts .no{border:1.4px solid #86988c;background:#fff}
.fs-legend .unknown,.fs-counts .unknown{background:repeating-linear-gradient(135deg,#f6e4c8 0 2.5px,#b86c2f 2.5px 4px);border:1px solid #c87c3c}
.fs-counts .imagined{background:repeating-linear-gradient(135deg,#218361 0 3px,#ffe6b6 3px 5px)}
.fs-rate{display:flex;flex-direction:column;text-align:right;flex:none;color:#52675b;font-size:13px;line-height:1.5;white-space:nowrap}
.fs-rate b{font:700 clamp(23px,2.1vw,30px)/1.4 Georgia,serif;color:#115842}.fs-rate small{font-size:12px}
[class*='st-key-fs_plot_'] [data-testid=stSlider] label p{font-size:14px!important}
.fs-bound{display:flex;gap:6px;justify-content:space-between;align-items:center;font-size:13px;color:#0c6148;font-weight:650;flex-wrap:wrap}
.fs-bound span{font-weight:450;color:#55695e}
.fs-evidence{padding-top:12px;margin-top:12px;border-top:1px solid #e2e7df}
.fs-caption{display:flex;align-items:center;justify-content:space-between}.fs-caption em{font-style:normal;padding:3px 8px;border-radius:6px;letter-spacing:0}
.fs-caption .open{background:#fae9d3;color:#984914}.fs-caption .done{background:#e5f0e5;color:#27634d}
.fs-evidence p{color:#23453c;line-height:1.65;font-size:14px;margin:7px 0}
.fs-equation{display:flex;align-items:center;gap:6px;font-size:13px;color:#5b6d61;margin:7px 0}
.fs-equation code{font:600 14px/1.5 Consolas,monospace;color:#1f4135;background:transparent;padding:0}
.fs-equation b{margin-left:auto;color:#294b40}
.fs-evidence blockquote{margin:10px 0 0;border-left:3px solid #96b49c;background:#f5f7f2;padding:9px 11px;color:#42594d;font-size:14px;line-height:1.65}
.fs-tip{background:#edeede;padding:12px 16px;color:#374c41;font-size:14px;line-height:1.7;border-radius:12px}
.fs-tip b{color:#115a42}
.st-key-fs_decide [data-testid="stRadio"] [role=radiogroup]{gap:7px!important;width:100%}
.st-key-fs_decide [data-testid="stRadio"] [role=radiogroup] label{background:#fff;border:1px solid #d9e1d9;border-radius:9px;width:100%;margin:0!important;padding:11px 12px}
.st-key-fs_decide [data-testid="stRadio"] [role=radiogroup] label:has(input:checked){background:#e6f2e7;border-color:#49906e}
.st-key-fs_decide [data-testid="stRadio"] [role=radiogroup] label p{font-size:14px!important}
.st-key-fs_decide [data-testid="stForm"]{background:none;padding:0!important;border:none}
.st-key-fs_decide [data-testid="stFormSubmitButton"] button,.st-key-fs_work [data-testid="stFormSubmitButton"] button{min-height:46px;width:100%}
.fs-choose{font:800 23px/1.5 var(--nt-type);color:#123d33;margin:4px 0}
.fs-why{font-size:14px;line-height:1.7;color:#4c645a;margin:4px 0 8px}
.fs-next{display:flex;justify-content:space-between;align-items:center;padding-bottom:10px;border-bottom:1px solid #dce4d9;margin-bottom:12px}
.fs-next img{width:72px;height:72px;flex:none}
@media(min-width:950px){[data-testid=stColumn]:has(>.st-key-fs_decide),[data-testid=stColumn]:has(>div>.st-key-fs_decide){position:sticky;top:16px}}
@media(max-width:970px){
body [data-testid="stMainBlockContainer"].block-container:has(.fs-mast){padding:0 16px 30px!important}
.fs-path>div:not(:last-child):after{width:12px}.fs-path{gap:8px}
[data-testid=stHorizontalBlock]:has(>[data-testid=stColumn] .st-key-fs_decide){flex-direction:column!important}
[data-testid=stHorizontalBlock]:has(>[data-testid=stColumn] .st-key-fs_decide)>[data-testid=stColumn]{width:100%!important;flex:1 1 auto!important}
}
@media(max-width:740px){
.fs-mast{flex-wrap:wrap;gap:15px;padding:10px 0}.fs-path{order:3;width:100%;justify-content:space-between;gap:4px}.fs-path>div{font-size:12px;gap:5px}
.fs-path i{width:19px;height:19px;font-size:12px}.fs-path>div:not(:last-child):after{display:none}.fs-title small{display:block;margin:4px 0 0}
.fs-lead{padding:4px 0}.fs-head{font-size:24px}.fs-lead p{font-size:14px}
.st-key-bxtrial_choice [role=radiogroup] label{padding:8px 3px}
.st-key-bxtrial_choice [role=radiogroup] label p strong{display:block;margin:0}.st-key-bxtrial_choice [role=radiogroup] label p{font-size:12px!important}
.fs-visual{gap:10px}.fs-legend{gap:4px 10px}.fs-botany strong{font-size:21px}
}

.st-key-bxtrial_lens{display:none}
:is(.st-key-bxtrial_choice,.st-key-bxtrial_lens,.st-key-fs_decide) [data-testid=stRadio],
:is(.st-key-bxtrial_choice,.st-key-bxtrial_lens,.st-key-fs_decide) [data-testid=stRadio]>div,
:is(.st-key-bxtrial_choice,.st-key-bxtrial_lens,.st-key-fs_decide) [role=radiogroup]>div{width:100%!important;max-width:100%!important}
:is(.st-key-bxtrial_choice,.st-key-bxtrial_lens) label>span:first-child{position:absolute;clip-path:inset(50%);width:1px!important;height:1px!important;overflow:hidden!important}
.st-key-bxtrial_choice [role=radiogroup]{align-items:stretch!important}
.st-key-bxtrial_choice [role=radiogroup] label{height:100%;align-items:center!important}
@media(max-width:740px){
.fs-head{font-size:clamp(20px,6.4vw,26px)}.fs-lead p{line-height:1.5;font-size:13px}.fs-lead{padding:1px 0 3px}
body [data-testid="stMainBlockContainer"].block-container:has(.fs-mast){padding:0 11px 30px!important}
.fs-mast{gap:10px}.fs-path>div{white-space:nowrap;gap:3px;font-size:11px}.fs-path{gap:2px}.fs-path i{font-size:11px;width:16px;height:16px}
.st-key-bxtrial_choice [role=radiogroup]{gap:5px!important}.st-key-bxtrial_choice [role=radiogroup] label p{font-size:11.5px!important}
.st-key-bxtrial_choice [role=radiogroup] label{padding:7px 1px}
.st-key-bxtrial_lens{display:block!important;margin-top:-6px}.st-key-bxtrial_lens [data-testid=stWidgetLabel]{display:none!important}
.st-key-bxtrial_lens [role=radiogroup]{display:grid!important;grid-template-columns:1fr 1fr;gap:4px;width:100%;border-radius:9px;background:#e5e9df;padding:3px}
.st-key-bxtrial_lens label{display:flex;margin:0!important;width:100%!important;justify-content:center;cursor:pointer;padding:6px!important;border-radius:7px}
.st-key-bxtrial_lens label:has(input:checked){background:white;color:#15543c;box-shadow:0 1px 5px #193a261c}
.st-key-bxtrial_lens label p{font-size:14px!important;font-weight:600!important}
body:has(.st-key-bxtrial_lens [role=radiogroup]>div:first-child input:checked) [data-testid=stColumn]:has(>div>div>.st-key-fs_plot_J51),
body:has(.st-key-bxtrial_lens [role=radiogroup]>div:nth-child(2) input:checked) [data-testid=stColumn]:has(>div>div>.st-key-fs_plot_J63){display:none!important}
[class*='st-key-fs_plot_'],.st-key-fs_decide,.st-key-fs_work,.st-key-fs_source{padding:12px 14px}
.fs-botany{min-height:64px}.fs-botany:before{height:58px;width:58px}.fs-botany img.flora{height:75px;width:78px;right:-2px;top:-6px}
.fs-visual{padding:10px 12px;min-height:90px}.fs-title{font-size:16px;margin:1px 0}.fs-title small{margin:1px 0;font-size:12px}
.fs-legend{gap:3px 8px;font-size:12px}.fs-bound{font-size:12px}.fs-legend span{gap:3px}
}
"""
