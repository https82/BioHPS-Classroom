"""A classroom vignette confined to the current Streamlit session."""
from contextlib import contextmanager
from . import archive as a, bridge, records as db

ROSTER = {'s1':'甲同学','s2':'乙同学','s3':'丙同学'}
CASES = {
    'J63': ('先比较两组的重量。','重量之比不能代替含籽果比例。','100*(B-C)/B','100*B/A', (
        ('原先只看了已查的果实。要找最低比例，没查的果实也得计入总数。','最低值不等于实际比例。'),
        ('更重的那组含籽比例反而小。按查过的果实来算就行。','还有一些没查。'),
        ('至少有 22 个果实含籽。36 个果实里至少占 61.11%，这已经能区分排序。','未知果实会影响确切比例。'))),
    'J51': ('先看哪班活下来的株数多。','还要知道两班开始时各有多少株。','100*B/A','100*B/(A-C)', (
        ('先前只数了已确认存活的。找最高值时，10 株失访的也可能活着。','不知道这 10 株的状态就不能确定乙班的成活率。'),
        ('只看能找到标签的，乙班 40 株里活了 32 株，比甲班高。','我只比较了有记录的。'),
        ('甲班是 75%，乙班可能在 64% 到 84% 之间。只有找回失访记录才好比较。','这个区间包含 75%，目前不能定胜负。'))),
}


def seed():
    for code,(start,interim,wrong,retry,answers) in CASES.items():
        c = a.cases()[code]
        for n,sid in enumerate(ROSTER):
            ref = a.begin(sid,code,0,start)
            a.advance(sid,ref,1,'first',formula=c['steps'][0]['formula'])
            a.advance(sid,ref,2,'interim',choice=1,reason=interim)
            correct = c['steps'][1]['formula']
            a.advance(sid,ref,3,'second',formula=correct if n==2 else wrong)
            if n!=2:
                a.advance(sid,ref,4,'second',formula=retry if n==1 else correct)
            rev = 4 if n==2 else 5
            reason,limit = answers[n]
            a.advance(sid,ref,rev,'judge',choice=c['best'],reason=reason,weight=2,boundary=limit)
            a.advance(sid,ref,rev+1,'transfer',response='我会先查明记录缺失的原因，再比较两组。')


@contextmanager
def trial(cache):
    with db.rehearsal(cache):
        with bridge.connection() as con:
            con.executemany('INSERT INTO inquiry_archive VALUES (?,?,?,?,?,?,?)',cache.get('archive',()))
            con.executemany('INSERT INTO inquiry_bridge VALUES (?,?,?,?,?,?,?)',cache.get('bridge',()))
        if not cache.get('archive'):
            seed()
        try:
            yield
        finally:
            with bridge.connection() as con:
                cache['archive'] = [tuple(r) for r in con.execute('SELECT * FROM inquiry_archive ORDER BY id')]
                cache['bridge'] = [tuple(r) for r in con.execute('SELECT * FROM inquiry_bridge ORDER BY id')]


SAMPLES = [
    ('100*(B-C)/A','留下 42 个。42 除以 80 就是 52.5%，所以我同意另一组。','只看这根枝上的花。',
     1,'你找到了留下的 42 个。请把“80 朵花”和“50 个幼果”各画成一个起点。题目中哪几个字决定应该从哪一步算起？'),
    ('A*B*C*D/1000000','最少的是 50%，所以最后一步一定少得最多。','只讨论这 200 粒种子。',
     2,'总数算对了。请在每一关分别写下进去多少、出来多少。第一关未萌发的有 80 粒，最后一关少了几株？'),
    ('100*(C-D)/A','补种苗成活率高，所以一定是夏季栽树更好。','别的绿地应该也适用。',
     3,'你把两批树苗分开计数了。请对照两批树苗的观察时长，再想想现在能否把差异都归给季节。'),
]


def run():
    import streamlit as st
    from .bridge_ui import _assign,_student_task,_teacher_task,_download,STYLE,html
    from .field_study import mast, explanation, reset_values, STYLE as studio
    from .bridge import classroom,groups,personal
    S=st.session_state
    st.html(STYLE+'<style>'+studio+'</style>')

    def reset(exit_demo=False):
        reset_values()
        for k in list(S):
            if k.startswith('bxtrial_'):
                del S[k]
        if exit_demo:
            S.update(bio_bridge_demo=False,demo_actor='教师',teacher_page='实验教学',ix_teacher='跨课复核')

    def advance(step):
        def go(_):
            S['bxtrial_turn']=step
        return go

    step=S.get('bxtrial_turn',0)
    index=S.get('bxtrial_person','s2')
    student=ROSTER[index]
    st.html(mast(step,student))
    with trial(S.setdefault('bxtrial_cache',{})):
        if step==0:
            data=groups(a.classroom(ROSTER))
            left,right=st.columns([2.08,1],gap='medium')
            with left:
                labels={'s1':'复查后改对','s2':'仍需复查','s3':'首次算对'}
                sid=st.radio('查看两课原话',list(ROSTER),index=1,format_func=lambda s:'**'+ROSTER[s]+'** '+labels[s],
                             key='bxtrial_choice',horizontal=True,label_visibility='collapsed',width='stretch')
                S['bxtrial_person']=sid
                explanation(data[(sid,5)])
            with right.container(key='fs_decide'):
                _assign(ROSTER,data[(sid,5)],[],'bxtrial_'+sid,after=advance(1))
                st.caption('布置后自动进入学生视角。')
        else:
            row=classroom(ROSTER)[0] if step==2 else personal(index)[0]
            sample=SAMPLES[row['slot']]
            from .bridge_ui import _card,_work,_compare
            d=row['data']
            l,r=st.columns([1.05,1],gap='medium')
            with l.container(key='fs_source'):
                _card(d['card'])
                if step==1:
                    st.caption('算式请用表中大写字母和四则运算表示。提交后保留首次作答。')
                if step==2:
                    with st.expander('查看布置时的原话和选题理由'):
                        prior=d
                        st.text(prior['decision'])
                        _compare(prior['evidence'])
                    _work(d,True)
                if step==3:
                    from .change_one import lesson
                    lesson(row,'bxtrial_s')
            with r.container(key='fs_work'):
                if step==1:
                    answer={'bxtrial_s'+k:v for k,v in zip(('expr','reason','scope'),sample)}
                    st.button('载入虚构作答，供试讲核对',on_click=S.update,args=(answer,),key='bxtrial_fill',width='stretch')
                    _student_task(index,row,'bxtrial_s',after=advance(2),compact=True)
                elif step==2:
                    teacher_row=row
                    if (d['work']['formula'],d['reason'],d['limit'])==sample[:3]:
                        st.button('载入教师示例反馈，可继续修改',key='bxtrial_example',on_click=S.update,width='stretch',
                                  args=({'bxtrial_ttag':sample[3],'bxtrial_tcomment':sample[4]},))
                    _teacher_task(ROSTER,teacher_row,'bxtrial_t',after=advance(3),compact=True)
                else:
                    _work(d,True)
                    _download(classroom(ROSTER)[0])
    st.divider()
    foot,left,right=st.columns([2.4,1,1],vertical_alignment='center')
    foot.caption('虚构试讲　·　记录仅在当前会话保留，不写入班级，不调用模型。')
    left.button('重新试讲',key='bxtrial_reset',on_click=reset,width='stretch')
    right.button('进入教师工作区',key='bxtrial_exit',on_click=reset,args=(True,),width='stretch')
