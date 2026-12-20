"""A two-learner rehearsal. Fictional answers, ordinary record transactions, no class writes."""
import secrets
from pathlib import Path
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
    from .plates import evidence_art
    return evidence_art(code)


PLAIN={
    'H16':'从有红球和白球这两种球，能推出两种球一样多吗？这堂课要检查学生有没有把“类别数”当成“机会大小”。',
    'J01':'放大照片时，照片里的硬币看起来变大了，桌上的硬币也变大了吗？这堂课用同一把尺检验这个想法。',
    'H24':'班级平均身高能代表每一名同学的身高吗？这堂课检查学生是否分得清平均数和每个位置的实测值。',
}


def header(code, lab, step):
    title = {'H24':'同样是 7 株，为什么还要追问？',
             'J01':'换高倍镜，尺子也变长了吗？',
             'H16':'只有两类，就一定各占一半吗？'}[code]
    if code == 'H24':
        lead = '三个样方各 1 平方米，两位学生算出的车前草平均密度都是每平方米 7 株。'
    else:
        lead = opening(code)
    html('<div class="sc-head"><div class="sc-topic"><div class="proof-brow">虚构课堂　 /　 '+code+
         '</div><div class="sc-h1" role="heading" aria-level="1">'+e(title)+'</div>'
         '<div class="sc-lead">'+e(lead)+'</div><div class="sc-tape"><b>共同选择</b><span>'+
         e(lab.correct)+'</span></div></div><div class="sc-art">'+counts(code)+'</div></div>')
    labels = ('教师复核','学生回答','评阅迁移','对照变化')
    steps = []
    for i,label in enumerate(labels,2):
        state = 'aria-current="step"' if i==step else 'class="past"' if i<step else ''
        steps.append(f'<li {state}><i>0{i-1}</i>{label}</li>')
    html('<ol class="sc-steps" aria-label="试讲流程">'+''.join(steps)+'</ol>')


def comparison(reports,sid,key):
    # Each example is authored. Emphasis follows the teacher's selection only.
    cards = []
    for student,name in ROSTER.items():
        row = reports[student]
        item = row['data']
        state = ' selected' if sid==student else ''
        cards.append('<div class="sc-card'+state+'"><div class="sc-speaker"><strong>'+name+
                     '</strong><span>'+e(db.STATUS[row['step']])+'</span></div>'
                     '<div class="quote">'+e(item['explanation'])+'</div>'
                     '<div class="small"><b>自述局限</b>'+e(item['boundary'])+'</div></div>')
    html('<div class="sc-cards">'+''.join(cards)+'</div>')
    st.radio('本次跟进',list(ROSTER),format_func=lambda a:'跟进'+ROSTER[a],key=key+'target',
             horizontal=True,label_visibility='collapsed')


def moderate(code,report,k,sid):
    from .audit_demo import render as show_audit
    names=['核验引用','发出追问','教师提示']
    key=k+sid+'station'
    test,ask,hints=st.tabs(names,key=key,on_change='rerun')
    with test:
        show_audit(report,k+sid)
        st.button('下一步，向'+ROSTER[sid]+'追问　→',key=k+sid+'proceed',
                  on_click=st.session_state.update,args=({key:names[1]},),type='primary')
    with ask:
        st.caption('可以直接用课内题，也可以改写。若选择 DeepSeek，发送材料前需另行确认。')
        review_panel(report,ROSTER,k+sid)
    with hints:
        st.markdown('#### 用生活经验想一想')
        st.write(PLAIN[code])
        st.markdown('#### 给教师的提示')
        st.write(EXAMPLES[code][2][list(ROSTER).index(sid)][3])
        st.write(lessons()[code].explanation)
        st.caption('预先编写的试讲提示 · 未请求在线模型')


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
    if st.query_params.get('view')=='trial':
        del st.query_params['view']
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
    old=st.session_state.pop('sc_data_'+code,None)
    if old:
        prefix='sc_'+old['session']+'_'
        for key in list(st.session_state):
            if key.startswith(prefix):
                st.session_state.pop(key,None)


def run():
    s=st.session_state
    from .atlas import stamp
    from .bench import install
    install()
    from .interior import styles
    html('<style>'+CSS+'</style>')
    st.html('<style>'+styles()+Path(__file__).with_name('seminar.css').read_text(encoding='utf8')+'</style>')
    with st.container(key='sc_nav',horizontal=True,vertical_alignment='center',horizontal_alignment='distribute'):
        with st.container(width='content'):
            st.html(stamp())
        st.button('退出试讲',key='sc_exit',on_click=leave)
    with st.container(key='interior_trial'):
        run_case(s)


def run_case(s):
    code=st.radio('选择试讲课题',['H24','J01','H16'],
                  format_func={'H24':'草地调查','J01':'显微镜','H16':'孟德尔'}.get,horizontal=True,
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
        header(code,lab,step)
        with st.container(key='sc_follow'):
            comparison(reports,sid,k)
        if step==2:
            moderate(code,report,k,sid)
        elif step==3:
            st.caption('现在扮演'+ROSTER[sid]+'。先读追问，再用自己的话作答。')
            submitted(report,sid,k+sid)
        elif step==4:
            review_panel(report,ROSTER,k+sid)
        elif step==5:
            st.markdown('#### '+ROSTER[sid]+'的推理发生了什么变化？')
            phases=[('原解释','explanation'),('收到的追问','prompt'),('迁移回答','reply'),('教师反馈','feedback')]
            html('<div class="sc-recap">'+''.join(
                '<div><b>'+label+'</b><p>'+e(d[key])+'</p></div>' for label,key in phases)+'</div>')
            st.caption('以下仅为本次虚构试讲数据。未评价的项目单独列出，不能据此推断教学效果。')
            html(_charts(summarize(list(reports.values()),code)))
            st.download_button('下载虚构试讲档案',report_html(report),f'BioHPS-虚构试讲-{code}-{sid}.html','text/html',key=k+'download'+sid)
    st.divider()
    st.caption('两份原答为编写示例。追问、回复和量规由你现场填写，仅保留在本次试讲会话中。退出试讲后清空，不计入课堂统计。')
    x,y=st.columns(2)
    x.button('重置本课试讲',on_click=reset,args=(code,),key='sc_reset',width='stretch')
    y.button('离开试讲，去做这项实验　→',on_click=leave,args=(code,),key='sc_open',width='stretch')
