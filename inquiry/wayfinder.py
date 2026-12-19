"""Choose a learner's next action without counting another attempt as a new topic."""
from . import archive, bridge, tasks
from .catalog import lessons


def agenda(sid, reports):
    rows=[]
    def append(priority,key,kind,code,ref,label,title,description):
        rows.append(dict(order=(priority,key,ref),kind=kind,code=code,ref=ref,label=label,title=title,detail=description))
    for r in tasks.queue([r for r in reports if r['student']==sid]):
        lab=lessons()[r['lesson']]
        d=r['data']
        tag=tasks.followup(r) or tasks.ACTIONS[r['step']]
        note={3:'教师已针对原报告发来追问，回到那一份报告继续回答。',1:'上次的初判已保存。比较记录，完成你的解释。',
              0:'读完任务说明，先写下自己的判断。',5:'查看教师的建议，再决定怎样修改自己的解释。'}[r['step']]
        if tasks.followup(r):note='继续查看与这份报告相连的练习和反馈。'
        append({3:0,0:2,1:3,5:4}[r['step']],r['updated'],'lab',lab.id,r['id'],tag,lab.title,note)
    for r in archive.personal(sid):
        if r['phase'] in archive.VISIBLE and r['phase']!='asked':continue
        phase=r['phase']
        title=r['data']['case']['title']
        append({'asked':0,'start':2}.get(phase,3),r['updated'],'archive',r['code'],r['id'],archive.STATE[phase],
               title,'回到教师的问题，用材料中的记录回应。' if phase=='asked' else
               '先独立判断，再打开第一份记录。' if phase=='start' else '已保存前面的步骤。接着比较两份记录，说明你的判断。')
    for r in bridge.personal(sid):
        if r['phase']=='pending':
            append(1,r['updated'],'bridge','',r['id'],'待独立作答',r['data']['card']['title'],
                '老师发来一份新材料。独立列式，再解释结论适用于什么范围。')
    return sorted(rows,key=lambda r:r['order'])


def directory(sid,stage,view):
    import streamlit as st
    route='ix_active_'+sid+'_'+stage
    st.session_state.update(student_page='实验中心',student_grade=stage,db_toolbar_grade=stage)
    tasks.close_task(route)
    st.session_state[route+'view']=view
    if view=='证据研读':st.session_state[route+'_arc']=''


def open_item(sid,stage,item):
    import streamlit as st
    if item['kind']=='lab':
        tasks.target(sid,item['code'],item['ref'])
    elif item['kind']=='archive':
        from .archive_ui import go
        go(sid,lessons()[item['code']].stage,item['code'])
    elif item['kind']=='bridge':
        directory(sid,stage,'跨课复核')
        if any(r['id']==item['ref'] for r in bridge.personal(sid)):
            st.session_state['bx_student_'+sid]=item['ref']


def feature(sid,stage,reports):
    import streamlit as st
    from .atlas import cover
    from .archive_ui import go
    items=agenda(sid,reports)
    def button(item,first):
        stage_text=lessons()[item['code']].stage if item['code'] else '跨课'
        kind={'lab':'实验中心','bridge':'复核','archive':'证据研读'}[item['kind']]
        key={'lab':'todo_home_','bridge':'bx_next_','archive':'arc_next_'}[item['kind']]+str(item['ref'])
        if first:
            st.html(cover(stage_text+'　 /　 '+kind+'　 /　 '+item['label'],item['title'],item['detail'],
                          'orchard' if item['kind']=='bridge' else 'dianthus' if item['kind']=='archive' else 'cutting',True))
        label=item['label']+'　→' if first else stage_text+'　·　'+item['label']+'　/　'+item['title']
        st.button(label,key=key,width='stretch',type='primary' if first else 'secondary',
                  on_click=open_item,args=(sid,stage,item))
    if items:
        button(items[0],True)
        if len(items)>1:
            with st.expander('还有 '+str(len(items)-1)+' 项待办'):
                for r in items[1:]:button(r,False)
    else:
        code='J63' if stage=='初中' else 'H16'
        c=archive.cases()[code]
        st.html(cover(stage+'　 /　 科学史研读　 /　 '+c['person'],c['title'],c['scene'],
                      'dianthus' if stage=='初中' else 'cutting',True))
        st.button('打开这节研读　→',key='nt_launch_read',type='primary',on_click=go,args=(sid,stage,code),width='stretch')
    return items
