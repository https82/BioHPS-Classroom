"""A session-only starting point for three live model comparisons."""
import streamlit as st

from .atlas import stamp
from .bench import _card, _apply, install
from .catalog import lessons
from .models import SPECS
from .observation import controls, changes, esc
from . import ui  # register the same model catalogue as the classroom

CASES={
    'J01': ('显微镜','放大了，为什么看得反而少了？','物镜倍数',40,
            '换一档物镜，留意标尺和能看到的范围。'),
    'H24': ('草地调查','同样取样，为什么结果不同？','选择方式','只看最密集区',
            '把随机抽取和只看密集区放在一起，比较选样位置。'),
    'H16': ('孟德尔','样本扩大，比例一定更接近理论值吗？','后代数',64,
            '保持亲本和随机编号不变，比较两组高茎比例与理论值的距离。'),
}


SECOND={
    'J01': ('只换目镜','总倍率提高，视野一定变窄吗？','目镜倍数',15,
            '保持物镜和视场数不变，只换目镜。两幅图的圆形视野显示为同样大小。'),
    'H24': ('统计全场','每一格都数过时，顺序还重要吗？','选择方式','只看最密集区',
            '从较小样本转到全部 25 格，比较两条累计均值曲线的终点。'),
    'H16': ('更换亲本','换成自交，这次扩样的结果如何？','后代数',64,
            '两组都换成 Aa × Aa。先确认新的理论比例，再判断哪次更接近。'),
}


def invite(stage):
    code='J01' if stage=='初中' else 'H16'
    with st.container(key='ob_invite',horizontal=True,vertical_alignment='center'):
        with st.container():
            st.html('<div class="ob-lead"><i aria-hidden="true"></i><div><b>双屏观察台</b>'
                    '<span>显微镜 / 草地调查 / 孟德尔</span></div></div>')
        st.button('试一组对照　→',key='ob_open',on_click=st.session_state.update,
                  args=({'bio_bench':True,'ob_demo_choice':code},))


def leave(code=None,local_sid=None):
    s=st.session_state
    for key in list(s):
        if key.startswith('ob_demo_'):
            del s[key]
    s['bio_bench']=False
    if st.query_params.get('view')=='bench':
        del st.query_params['view']
        st.query_params.pop('lesson',None)
    if code:
        stage=lessons()[code].stage
        if local_sid is not None:
            sid=local_sid
            s['class_stage']=stage
        else:
            label=s.get('demo_actor','学生A')
            if label not in ('学生A','学生B','学生C','学生D'):
                label='学生A'
            sid='s'+str('ABCD'.index(label[-1])+1)
            s.update(student_page='实验中心',student_grade=stage,db_toolbar_grade=stage,
                     demo_actor=label,db_toolbar_actor=label)
        route='ix_active_'+sid+'_'+stage
        from .tasks import close_task
        close_task(route)
        s[route]=code
        s[route+'view']='实验目录'


def preset(code,second_case=False):
    ds=SPECS[code][1]
    label,next_value=(SECOND if second_case else CASES)[code][2:4]
    first=[d.default for d in ds]
    if second_case and code=='H24':first[0]=25
    if second_case and code=='H16':first[0]='Aa × Aa'
    second=[next_value if d.label==label else v for d,v in zip(ds,first)]
    return first,second


def _reset(k,first,second):
    st.session_state[k+'first']=first
    _apply(k,second)


def _switch(k,code,second_case):
    st.session_state[k+'swap']=second_case
    _reset(k,*preset(code,second_case))


def _target(k,code,base):
    _,_,label,prefer,_=(SECOND if st.session_state.get(k+'swap') else CASES)[code]
    vals=[]
    for d in SPECS[code][1]:
        if d.label==label:
            vals.append(prefer if base[label]!=prefer else d.default)
        else:
            vals.append(base[d.label])
    _apply(k,vals)


def question(code,a,b):
    if code=='J01':
        if a['物镜倍数']==b['物镜倍数']:
            return ('只换目镜，保持视场数为 18 mm。视野直径怎样变化？',
                    ['随总倍率提高而增大','随总倍率提高而减小','这两组相同'],2,
                    f'本模型的物镜都是 {a["物镜倍数"]} 倍，视野直径均为 {18/a["物镜倍数"]:g} mm。'
                    '总倍率还取决于目镜。实际更换目镜时还应检查视场数是否相同。')
        ratio=b['物镜倍数']/a['物镜倍数']
        return ('视场数不变。乙的视野直径约为甲的多少倍？',
                [f'{ratio:g} 倍',f'{1/ratio:g} 倍','直径不变'],1,
                f'本模型用视场数 18 mm 除以物镜倍数。甲为 {18/a["物镜倍数"]:g} mm，'
                f'乙为 {18/b["物镜倍数"]:g} mm。变化的是可见范围，标本本身没有变大。')
    if code=='H24':
        n=a['抽取样方数']
        if n==25:
            return ('为什么两种方法得到相同的平均值？',
                    ['两组都覆盖了全部 25 格','密集区和稀疏区的株数相等','任何样方数都会得到相同的均值'],0,
                    '这里是全数计数。只要每格都统计一次，先后顺序不改变总株数。试着减少样方再比较。')
        return ('想估计整块样地的平均密度，怎样选取这组样方更合适？',
                ['专挑植株最多的格子','哪次结果更高就用哪次','让每格都有相同的入选机会'],2,
                f'两组各取 {n} 格。专挑密集区会偏向高值，随机抽取能减少这种偏差，但一次抽样仍可能有误差。')
    from .models import compute
    from hps_models import expected_phenotypes
    target=expected_phenotypes(*a['亲本组合'].split(' × '))['高茎']
    def distance(setting):
        f=compute(code,[setting[d.label] for d in SPECS[code][1]])[0]
        return abs(dict(f.metrics)['显性']/setting['后代数']-target)*100
    left,right=distance(a),distance(b)
    return ('比较高茎比例与理论值的距离。这两组里，哪组更接近？',
            ['甲更接近','乙更接近','一样接近'],0 if left<right else 1 if left>right else 2,
            f'理论值为 {target:.0%}。甲相差 {left:.2f} 个百分点，乙相差 {right:.2f} 个百分点。'
            '这里较大样本包含较小样本，只能描述这一次扩样。')


def reflect(k,code,base,current):
    target=(SECOND if st.session_state.get(k+'swap') else CASES)[code][2]
    if changes(base,current)!=[target]:
        st.button('回到问题，单独比较'+target,key=k+'target',on_click=_target,args=(k,code,base))
        return
    text,options,correct,reason=question(code,base,current)
    # A choice applies only to this exact pair. Returning to other settings starts afresh.
    indices='-'.join(str(d.options.index(c[d.label])) for c in (base,current) for d in SPECS[code][1])
    with st.container(key='ob_check'):
        st.html('<div class="ob-replay-title">读图检验<small>根据当前两组结果作答</small></div>')
        choice=st.radio(text,options,index=None,horizontal=True,key=k+'think'+indices)
        if choice is not None:
            if choice==options[correct]:
                st.success('判断正确。'+reason)
            else:
                st.info('再看一次。'+reason)


def run(local_sid=None):
    from .interior import styles
    install()
    st.html('<style>'+styles()+'</style>')
    s=st.session_state
    with st.container(key='ob_nav',horizontal=True,vertical_alignment='center',horizontal_alignment='distribute'):
        with st.container(width='content'):
            st.html(stamp())
        st.button('返回平台',key='ob_exit',on_click=leave)
    with st.container(key='interior_bench'):
        code=st.radio('选择观察主题',list(CASES),format_func=lambda c:CASES[c][0],
                      horizontal=True,label_visibility='collapsed',key='ob_demo_choice')
        k='ob_demo_'+code+'_'
        second_case=s.get(k+'swap',False)
        name,title,label,_,lead=(SECOND if second_case else CASES)[code]
        first,second=preset(code,second_case)
        base=controls(code,s.setdefault(k+'first',first))
        second=s.get(k+'last',second)
        tag='对照二' if second_case else '对照一'
        st.html('<div class="ob-head"><div class="ob-meta">双屏观察台　 /　 '+esc(code)+'　 ·　 '+tag+'　 ·　 教学模拟</div>'
                '<div role="heading" aria-level="1">'+esc(title)+'</div><div>'+esc(lead)+'</div></div>')
        with st.container(key='ix_instrument'):
            values,frame=_card(code,k,{'controls':base},second,practice=True)
            s[k+'last']=values
            current=controls(code,values)
            with st.container(key='ob_demo_actions',horizontal=True,vertical_alignment='center'):
                swap_label='回到对照一' if second_case else '再试一组　·　'+SECOND[code][0]
                st.button(swap_label,type='primary',key=k+'next',on_click=_switch,args=(k,code,not second_case))
                st.button('将乙设为参照组',key=k+'freeze',on_click=s.update,
                          args=({k+'first':values},),disabled=current==base)
                st.button('恢复示例',key=k+'reset',on_click=_reset,args=(k,*preset(code,second_case)))
                st.caption('调整上方设置只改变乙组。')
        reflect(k,code,base,current)
        with st.expander('查看模型假设与局限'):
            st.write(frame.principle)
        with st.container(horizontal=True,vertical_alignment='center',key='ob_demo_footer'):
            st.button('进入本课探究　→',type='primary',key=k+'lesson',on_click=leave,args=(code,local_sid))
            st.caption('这里的尝试不会写入班级。进入课程后从已有进度继续。')
