"""A two-learner rehearsal. Fictional answers, ordinary record transactions, no class writes."""
import secrets
import streamlit as st

from . import records as db
from .catalog import lessons
from .present import CSS, e, report_html
from .ui import html, review_panel, submitted
from .insights import summarize, _charts

# Each pair endorses the same claim while giving different explanations.
ROSTER={'s1':'小禾','s2':'小川'}
EXAMPLES={
    'H16': ('孟德尔 · 两类就各一半吗？', (0,1), (
        ('Aa 能形成两类配子。','测交只有高茎和矮茎两种可能，所以不管配子怎么组合，两种总是各一半。','具体株数会有波动。',
         '前半句给出类别，后半句跳到了等概率。试着让学生用另一组亲本检验这个推断。'),
        ('要看每种配子的机会。','Aa 传出 A 和 a 的机会相同，aa 只传出 a。测交才有一半高茎。换成自交，同样两类却是四种组合中三种高茎。','样本中高茎比例可以偏离理论值。',
         '解释中有配子和另一组亲本。可继续检验能否从一次计数反推亲本。'))),
    'J01': ('显微镜 · 圆片变大了吗？', (0,2), (
        ('我想比较同一段标尺。','高倍下每一格标尺的实际长度变长了，当然只能看到 4.5 格。','我没测别的标尺。',
         '注意“实际长度”几个字。让学生区分标尺本身的长度与它所成的像。'),
        ('换高倍后，看到的范围可能更小。','同一把尺从能看到 18 格变成 4.5 格。每格的实际长度没变，但像变大了，视野能容纳的格数更少。','目镜条件改变后需要重新核对。',
         '已经区分像与实物。换成两张裁过的相片，检验能否用比例尺换算。'))),
    'H24': ('草地调查 · 每格都有 7 株吗？', (0,1,2), (
        ('密度要除以面积。','3、8、10 加起来 21，除以 3 得到每平方米 7 株。所以草地上任何一平方米都应该正好有 7 株。','只能说这块草地。',
         '把平均密度和每个样方的实际计数并排看。三条记录本身就是检查“任何”二字的依据。'),
        ('这些样方的面积相同。','3 平方米共 21 株，样本平均密度是每平方米 7 株。三个数都不同，不能据此断定每个位置一样。','还要看样方是否覆盖了不同位置。',
         '解释中保留了位置差异。可追问只在入口取样和全域取样结果接近时，能否认定两种方法等效。'))),
}

def opening(code):
    if code=='H24':
        return '三块草地各有 1 平方米。怎样算出平均每平方米有多少株车前草？'
    return lessons()[code].question


def counts(code):
    if code!='H24':
        return ''
    numbers=lessons()[code].values
    chart=''
    for group,number in zip('甲乙丙',numbers):
        marks=''.join(f'<circle cx="{8+i*12}" cy="8" r="4.4" fill="'+('#a6ecd0' if i<number else '#ffffff24')+'"/>' for i in range(10))
        chart+=(f'<div style="flex:1;min-width:72px"><div style="font-size:14px;color:#effffb">{group}　{number} 株</div>'
                f'<svg viewBox="0 0 124 16" width="100%" style="max-width:175px;display:block;margin-top:4px" aria-hidden="true">{marks}</svg></div>')
    return '<div style="max-width:650px;display:flex;gap:10px;margin:11px 0">'+chart+'</div>'

PLAIN={
    'H16':'从有红球和白球这两种球，能推出两种球一样多吗？这堂课要检查学生有没有把“类别数”当成“机会大小”。',
    'J01':'放大照片时，照片里的硬币看起来变大了，桌上的硬币也变大了吗？这堂课用同一把尺检验这个想法。',
    'H24':'班级平均身高能代表每一名同学的身高吗？这堂课检查学生是否分得清平均数和每个位置的实测值。',
}

STYLE="""
<style>
[data-testid="stMainBlockContainer"]{max-width:1120px!important;padding-top:2.6rem!important}
.sc-flag{font-size:14px;font-weight:700;color:#146959;letter-spacing:.06em;margin:7px 0}
.sc-head{border-radius:21px;background:#103e42;color:#f7fbf6;padding:24px 30px;margin:0 0 2px;position:relative;overflow:hidden}
.sc-head small{font-size:13px;color:#a8e7db;letter-spacing:.12em}
.sc-head strong{font-size:clamp(22px,2.4vw,30px);display:block;line-height:1.4;margin:8px 0 12px}
.sc-head span{display:block;font-size:16px;line-height:1.7;color:#e0f6ee}
.sc-tape{display:flex;align-items:center;gap:10px;border-top:1px solid #ffffff3a;margin-top:18px;padding-top:15px;flex-wrap:wrap}
.sc-tape b{color:#ffda91;font-size:13px}
.sc-card{border:1px solid #cadfdb;background:white;padding:20px 22px;border-radius:16px;min-height:198px;color:#1b3e47;height:100%}
.sc-card label{font-size:12px;color:#477178;letter-spacing:.05em}
.sc-card strong{font-size:17px;font-weight:680;margin-right:13px}
.sc-card .quote{line-height:1.72;font-size:17px;min-height:91px;margin:11px 0}
.sc-card .small{font-size:13px;color:#526d71}
.sc-card.selected{border-color:#0e806f;box-shadow:inset 0 3px #0e806f}
.sc-steps{display:flex;gap:5px;font-size:13px;text-align:center;color:#42635f;margin:12px 0}
.sc-steps span{flex:1;padding:10px 2px;border-radius:9px;background:#eaf2f2}
.sc-steps .current{color:#fff;background:#146e63;font-weight:680}
.sc-steps .past{background:#ceeae2}
@media(max-width:730px){
[data-testid="stMainBlockContainer"]{padding-left:1rem!important;padding-right:1rem!important}
.sc-head{padding:17px}.sc-card{min-height:0;padding:14px}.sc-card .quote{min-height:0;font-size:15px}
[data-testid="stHorizontalBlock"]:has(.sc-card){flex-direction:column!important;gap:8px!important}
[data-testid="stColumn"]:has(.sc-card){width:100%!important;flex:none!important}
.sc-flag{font-size:12px;letter-spacing:0}
.sc-card{margin-bottom:6px}
.sc-steps{font-size:12px}}
</style>
"""

def seed(code):
    if not db.in_rehearsal():
        raise RuntimeError('示范答案只能在隔离试讲中使用')
    title,selected,people=EXAMPLES[code]
    for sid,(reason,explanation,limit,_) in zip(ROSTER,people):
        ref=db.predict(sid,code,0,reason)
        db.conclude(sid,ref,selected,0,explanation,limit)


def leave(code=None):
    s=st.session_state
    for key in list(s):
        if key.startswith('sc_'):
            s.pop(key,None)
    s['bio_showcase']=False
    if code:
        stage=lessons()[code].stage
        s['student_grade']=s['db_toolbar_grade']=stage
        s['student_page']='实验中心'
        actor=s.get('demo_actor')
        if actor not in ('学生A','学生B','学生C','学生D'):
            actor=s.get('last_student_label','学生A')
        s['demo_actor']=s['db_toolbar_actor']=actor
        sid='s'+str(('学生A','学生B','学生C','学生D').index(actor)+1)
        s['ix_active_'+sid+'_'+stage]=code


def reset(code):
    st.session_state.pop('sc_data_'+code,None)


def run():
    s=st.session_state
    html('<style>'+CSS+'</style>'+STYLE)
    top,exitcol=st.columns([2.1,1])
    top.markdown('<div class="sc-flag">BioHPS　 /　互动试讲 · 虚构学生</div>',unsafe_allow_html=True)
    exitcol.button('退出试讲',key='sc_exit',on_click=leave,width='stretch')
    code=st.radio('选择试讲课题',['H24','J01','H16'],format_func=lambda c:EXAMPLES[c][0],horizontal=True,
                  label_visibility='collapsed',key='sc_choice')
    cache=s.setdefault('sc_data_'+code,{'session':secrets.token_hex(6)})
    k='sc_'+cache['session']+'_'
    lab=lessons()[code]
    with db.rehearsal(cache):
        if 'rows' not in cache:
            seed(code)
        reports={r['student']:r for r in db.reports()}
        sid=s.get(k+'target','s1')
        report=reports[sid]
        step=report['step']
        d=report['data']
        html('<div class="sc-head"><small>'+code+'　/　两人都选对了，该追问谁？</small><strong>'+
             e(opening(code))+'</strong>'+counts(code)+'<div class="sc-tape"><b>两人都选</b><span>'+e(lab.correct)+'</span></div></div>')
        html('<div class="sc-steps">'+''.join('<span class="'+('current' if i==step else 'past' if i<step else '')+
            '">'+label+'</span>' for i,label in enumerate(('01 教师复核','02 学生回答','03 评阅迁移','04 对照变化'),2))+'</div>')
        for col,student in zip(st.columns(2),ROSTER):
            row=reports[student]
            item=row['data']
            col.markdown('<div class="sc-card '+('selected' if sid==student else '')+'"><strong>'+ROSTER[student]+
                   '</strong><label>虚构作答　·　'+db.STATUS[row['step']]+'</label><div class="quote">'+e(item['explanation'])+
                   '</div><div class="small">自述局限　'+e(item['boundary'])+'</div></div>',unsafe_allow_html=True)
        st.radio('本次跟进',list(ROSTER),format_func=lambda a:'跟进'+ROSTER[a],key=k+'target',
                 horizontal=True,label_visibility='collapsed')
        if step==2:
            from .audit_demo import render as show_audit
            st.info('用生活经验想一想　'+PLAIN[code])
            show_audit(report,k+sid)
            with st.expander('查看本例的教师提示与材料'):
                st.caption('预先编写的试讲提示 · 未请求在线模型')
                st.write(EXAMPLES[code][2][list(ROSTER).index(sid)][3])
                st.write(lab.explanation)
            review_panel(report,ROSTER,k+sid)
        elif step==3:
            st.caption('现在扮演'+ROSTER[sid]+'。先读追问，再用自己的话作答。')
            submitted(report,sid,k+sid)
        elif step==4:
            review_panel(report,ROSTER,k+sid)
        elif step==5:
            st.markdown('#### '+ROSTER[sid]+'的推理发生了什么变化？')
            for label,key in [('原解释','explanation'),('收到的追问','prompt'),('迁移回答','reply'),('教师反馈','feedback')]:
                html('<div class="ix-record"><b>'+label+'</b>　'+e(d[key])+'</div>')
            st.caption('以下仅为本次虚构试讲数据。未评价的项目单独列出，不能据此推断教学效果。')
            html(_charts(summarize(list(reports.values()),code)))
            st.download_button('下载虚构试讲档案',report_html(report),f'BioHPS-虚构试讲-{code}-{sid}.html','text/html',key=k+'download'+sid)
    st.divider()
    st.caption('两份原答为编写示例。追问、回复和量规由你现场填写，仅保留在本次试讲会话中。退出试讲后清空，不计入课堂统计。')
    x,y=st.columns(2)
    x.button('重置本课试讲',on_click=reset,args=(code,),key='sc_reset',width='stretch')
    y.button('离开试讲，去做这项实验　→',on_click=leave,args=(code,),key='sc_open',width='stretch')
