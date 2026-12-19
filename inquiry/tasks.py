"""Surface outstanding reports without confusing the latest attempt and a specific teacher prompt."""
from .catalog import lessons, search
from .present import e
from . import records as db
from .practice import followup, FOCUS

ACTIONS={3:'回答老师的追问',1:'继续未完成的探究',0:'开始老师布置的实验',5:'查看老师的反馈'}
PRIORITY={3:0,1:1,0:2,5:3}


def queue(rows):
    labs=lessons()
    live=[r for r in rows if r['step'] in ACTIONS and r['lesson'] in labs
          and r['version']==labs[r['lesson']].version and (not r['data'].get('feedback_read') or followup(r))]
    return sorted(live,key=lambda r:(PRIORITY[r['step']],r['updated'],r['id']))


def learner_events(rows):
    main=[{'created_at':r['data'][key]} for r in rows for key in ('predicted_at','submitted','replied')
          if r['data'].get(key)]
    return main+[{'created_at':r['data']['practice']['finished']} for r in rows if r['data'].get('practice',{}).get('finished')]


def target(sid,code,ref=None,local=False):
    import streamlit as st
    state=st.session_state
    stage=lessons()[code].stage
    if local:
        state['class_stage']=stage
    else:
        state['student_grade']=state['db_toolbar_grade']=stage
        state['student_page']='实验中心'
    route='ix_active_'+sid+'_'+stage
    state[route]=code
    state[route+'_focus']=ref
    state.pop(route+'_'+code+'again',None)


def close_task(route):
    import streamlit as st
    source=st.session_state.pop(route+'_from_studio',None)
    if source and source==st.session_state.get(route):
        st.session_state[route+'view']='自主研究'
    st.session_state[route]=''
    st.session_state.pop(route+'_focus',None)
    st.session_state.pop(route+'_research',None)


def next_lesson(stage,rows):
    seen={r['lesson'] for r in rows if r['step']!=6}
    featured=['J01','J24','J34','J46'] if stage=='初中' else ['H24','H16','H07','H18']
    return next((code for code in featured+[lab.id for lab in search(stage)] if code not in seen),featured[0])


def action(sid,r,local,key):
    import streamlit as st
    code=r['lesson']
    lab=lessons()[code]
    label=f'{lab.stage} · {code}　{followup(r) or ACTIONS[r["step"]]}　#{r["id"]}'
    st.button(label,key=key+str(r['id']),on_click=target,args=(sid,code,r['id'],local),width='stretch',
              type='primary' if key!='todo_item_' else 'secondary')


def panel(sid,stage,rows):
    """Home in the shared demo; all inputs have been selected by student ID."""
    import streamlit as st
    todos=queue(rows)
    waiting=sum(r['step'] in (2,4) for r in rows)
    done=sum(r['step']==5 for r in rows)
    current=todos[0] if todos else None
    lab=lessons()[current['lesson'] if current else next_lesson(stage,rows)]
    if current:
        d=current['data']
        message={0:d.get('instruction'),1:d.get('prediction'),3:d.get('prompt'),5:d.get('feedback')}[current['step']]
        extra=followup(current)
        if extra:
            p=d['practice']
            message=p['review']['comment'] if p.get('review') else '本轮重点　'+FOCUS[p['focus']]
        kicker=f'{lab.stage}　 /　{extra or ACTIONS[current["step"]]}'
    else:
        message=lab.question
        kicker=lab.stage+'　 /　自主探究'
    st.markdown(f'<section class="task-lead"><div class="task-next">{e(kicker)}</div>'
                f'<h2>{e(lab.title)}</h2><p>{e(message)}</p></section>',unsafe_allow_html=True)
    if current:
        action(sid,current,False,'todo_home_')
    else:
        st.button('进入本课探究　→',type='primary',on_click=target,args=(sid,lab.id),key='todo_start_'+sid,width='stretch')
    st.caption(f'两个学段共 {len(todos)} 项待处理　·　{waiting} 份待教师跟进　·　{done} 份已评价')
    if len(todos)>1:
        with st.expander('查看其余 '+str(len(todos)-1)+' 项'):
            for item in todos[1:]:
                st.caption(lessons()[item['lesson']].title)
                action(sid,item,False,'todo_item_')


def lesson_queue(sid,rows,local):
    import streamlit as st
    todos=queue(rows)
    if not todos:
        return
    select={'#'+str(r['id'])+'　'+(followup(r) or ACTIONS[r['step']])+'　·　'+lessons()[r['lesson']].stage+
            ' '+lessons()[r['lesson']].title:r for r in todos}
    st.caption('两个学段的待办　·　可直接打开指定报告')
    if len(todos)==1:
        st.markdown('**'+lessons()[todos[0]['lesson']].title+'**')
        r=todos[0]
    else:
        item=st.selectbox('选择待办',list(select),key='todo_pick_'+sid)
        r=select[item]
    action(sid,r,local,'todo_lab_')
