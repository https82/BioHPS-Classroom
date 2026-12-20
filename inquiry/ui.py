"""Student and teacher interfaces shared by the demo and isolated local classroom."""
import hashlib
import json
import os
import secrets
from html import escape
import streamlit as st

from . import records as db
from .catalog import lessons, search, option_order, CRITIQUES
from .present import CSS, banner, strip, bars, report_html, transcript, e, specimen, illustration
from .interior import cover, section as chapter
from .models import SPECS, compute, sample_check
from . import senior_models, junior_models   # register all authored instruments
from . import nature_models, body_models, ecology_models
from .mentor import suggest
from . import sources, review, tasks
from . import practice_ui, practice

S=st.session_state
def html(s):
    st.markdown(s,unsafe_allow_html=True)

def prepare():
    db.initialize()
    html('<style>'+CSS+'</style>')
    if 'ix_nonce' not in S: S.ix_nonce=secrets.token_hex(6)

def note(s):
    html('<div class="ix-record">'+e(s)+'</div>')

def jump(key,target):
    S[key]=target

def label(lab):
    return lab.id+'　'+lab.title

def genre(lab):
    return '资料评议' if lab.archive else '可调模型' if lab.id in SPECS else '数据比较' if lab.values else '证据研读'

def show_origin(lab):
    if lab.source:
        st.caption(f'{lab.stage} · {lab.topic}　｜　[基本目录第 {lab.page} 页]({lab.source})'+
                   ('　·　按条件选择开展' if lab.optional else ''))
    else:st.caption(lab.stage+' · '+lab.topic+'　｜　教材拓展，未计入基本目录')
    if lab.archive: st.info('本课只评议给定材料，不提供实验操作指导。真实实践请遵循学校安全要求。')

def _run(fn,*args):
    try:
        result=fn(*args)
    except (ValueError,KeyError) as ex:
        st.warning(str(ex));return
    if result is False:
        st.info('已记录相同结果，请改变条件后重新观察。');return
    st.rerun()

def card(lab,route,status=''):
    from .studio import cases
    tags=[]
    if lab.id in sources.SOURCES: tags.append('史料挑战')
    if lab.id in cases(): tags.append('自主研究')
    if not lab.page: tags.append('拓展')
    with st.container(key='ix_specimen_'+lab.id,height='stretch'):
        st.html(specimen(lab,genre(lab),tags))
        st.button(status or '开始探究　→',key=route+'card'+lab.id,on_click=jump,args=(route,lab.id),width='stretch')

def _route(sid,stage):
    return 'ix_active_'+sid+'_'+stage

def student(sid,stage):
    prepare()
    route=_route(sid,stage)
    rows=db.reports(sid)
    active=S.get(route,'')
    by_stage=search(stage)
    permitted={l.id for l in by_stage}
    mine=[r for r in rows if r['lesson'] in permitted]
    if active in permitted:
        lab=lessons()[active]
        st.button('‹　返回实验中心',on_click=tasks.close_task,args=(route,),key=route+'_back')
        matches=[r for r in mine if r['lesson']==active]
        focus=S.get(route+'_focus')
        if focus is not None:
            item=next((r for r in matches if r['id']==focus),None)
            if item is None:
                st.info('待办已更新，请返回实验中心刷新。')
                return
            if item['step']>=2:
                html(banner(label(lab),db.STATUS[item['step']],item['data']['question']))
                submitted(item,sid,route+'_task')
                return
        section(sid,lab,matches,route)
        return
    if os.environ.get('BIOHPS_LOCAL_CLASS')=='1':
        from .probe_ui import student_panel
        if student_panel(sid):
            return
    completed={r['lesson'] for r in mine if 'submitted' in r['data']}
    pages=['实验目录','我的任务与反馈','自主研究','证据研读','跨课复核']
    other=_route(sid,'高中' if stage=='初中' else '初中')
    if route+'view' not in S and S.get(other+'view') in pages[2:]:
        S[route+'view']=S[other+'view']
    view=st.radio('查看内容',pages,horizontal=True,label_visibility='collapsed',key=route+'view',width='stretch')
    if view==pages[4]:
        from .bridge_ui import student as bridge_student
        return bridge_student(sid)
    if view in pages[:2]:
        from .bridge_ui import inbox
        inbox(sid,route)
    if view==pages[3]:
        from .archive_ui import student as study
        return study(sid,stage,route)
    if view==pages[2]:
        from .studio_ui import directory
        return directory(stage,route,rows)
    if view==pages[0]:
        cover('lab','今天想验证什么？',
              f'{len(by_stage)} 项任务 · {sum(l.id in SPECS for l in by_stage)} 项可调模型 · 已交 {len(completed)} 项',
              stage+'生物 · 实验目录')
        from .archive import personal,STATE
        inbox=[r for r in personal(sid) if r['phase'] in ('start','asked') and lessons()[r['code']].stage==stage]
        for r in inbox:
            st.button('证据研读　·　'+STATE[r['phase']]+'　'+r['data']['case']['title'],key=route+'arc_todo'+str(r['id']),
                      on_click=S.update,args=({route+'view':pages[3],route+'_arc':r['code']},))
        tasks.lesson_queue(sid,rows,os.environ.get('BIOHPS_LOCAL_CLASS')=='1')
        with st.expander('带回家练习　·　8 课 32 道离线巩固题'):
            from .workbook import workbook
            st.caption('下载后用浏览器打开，可独立练习并打印单题。文件不含班级数据，不会自动提交给老师。')
            st.download_button('下载课后巩固本',workbook(),'BioHPS_Practice.html','text/html',key=route+'workbook')
    if view==pages[1]:
        cover('lab','我的任务与反馈','从上次的观察继续，查看教师追问和已交报告。',stage+'生物 · 探究记录')
        if not mine:
            st.info('本学段暂时没有报告。可以从目录自主探究，或请教师分配一项任务。')
            st.button('打开实验目录　→',key=route+'empty_catalog',on_click=jump,args=(route+'view',pages[0]))
        for r in sorted(mine,key=lambda r: [3,0,1,5,4,2,6].index(r['step'])):
            with st.container(border=True):
                lab=lessons()[r['lesson']]
                st.markdown('**'+label(lab)+'**')
                st.caption(f'报告 #{r["id"]}　/　'+db.STATUS[r['step']])
                if r['data'].get('instruction'):note(r['data']['instruction'])
                if r['step'] in (0,1):
                    st.button('继续探究',key=route+'go'+str(r['id']),on_click=jump,args=(route,lab.id))
                else:submitted(r,sid,route+'records')
        return
    with st.container(key='lab_filters'):
        left,right,kinds,modes=st.columns([1.35,1.15,.88,.88])
    term=left.text_input('名称或编号',placeholder='例如 气孔、光合作用、H16',key=route+'query')
    topic=right.selectbox('章节或主题',['全部主题']+list(dict.fromkeys(x.topic for x in by_stage)),key=route+'topic')
    kind=kinds.selectbox('探究方式',['全部方式','观察','对照','建模','调查','评议'],key=route+'kind')
    mode=modes.selectbox('活动材料',['全部材料','可调模型','资料评议','定量数据','仅基本目录','仅拓展','未交报告'],key=route+'material')
    labs=search(stage,term,'' if topic=='全部主题' else topic,'' if kind=='全部方式' else kind)
    labs=[l for l in labs if mode in ('全部材料',genre(l)) or (mode=='仅基本目录' and l.page) or (mode=='仅拓展' and not l.page)
          or (mode=='定量数据' and l.values) or (mode=='未交报告' and l.id not in completed)]
    if not labs:st.info('当前筛选没有结果，试着修改关键词或调整学段与主题。');return
    if not term and mode=='全部材料' and topic=='全部主题' and kind=='全部方式':
        favorites=['J01','J21','J34','J24','J04','J46'] if stage=='初中' else ['H16','H07','H24','H15','H39','H06']
        labs.sort(key=lambda v:favorites.index(v.id) if v.id in favorites else 100)
    group=(len(labs)+5)//6
    signature=hashlib.sha256(','.join(l.id for l in labs).encode()).hexdigest()[:10]
    with st.container(key='ix_pagination'):
        brief,turn=st.columns([3,1],vertical_alignment='center')
    page=turn.selectbox('翻页',list(range(group)),format_func=lambda p:f'第 {p+1} / {group} 页',
                      key=route+'page'+signature,label_visibility='collapsed') if group>1 else 0
    brief.html(f'<div class="ix-folio"><strong>课题索引</strong><span>{page*6+1} – {min(len(labs),page*6+6)}　/　{len(labs)} 项</span><small>每项可独立提交</small></div>')
    shown=labs[page*6:page*6+6]
    for i in range(0,len(shown),3):
        for col,lab in zip(st.columns(3),shown[i:i+3]):
            state=next((r['step'] for r in mine if r['lesson']==lab.id),None)
            with col:card(lab,route,('继续探究' if state==1 else '查看报告' if state is not None and state>=2 else ''))
    with st.expander('直接按编号跳到任一实验'):
        code=st.selectbox('全部实验',[l.id for l in by_stage],format_func=lambda v:label(lessons()[v]),key=route+'locator')
        st.button('进入这一项',on_click=jump,args=(route,code),key=route+'jump')
        st.caption('基本目录按教育部教育技术与资源发展中心 2023 年版第七、十三部分编排。覆盖目录项目和部分教材拓展。线上任务不替代真实操作考核。')

def _answer(lab,text,key,saved=None):
    order=option_order(2,S.ix_nonce+key)+[2]
    return st.radio(text,order,index=order.index(saved) if saved is not None else None,format_func=lambda i:lab.options[i],key=key)

def section(sid,lab,rows,route):
    k=route+'_'+lab.id
    st.html('<div class="ix-front ix-'+e(lab.kind)+'"><div><div class="ix-stamp">'+
            e(f'{lab.id}　/　{lab.kind} · {genre(lab)}')+'</div><div role="heading" aria-level="1" class="ix-head">'+
            e(lab.title)+'</div><div class="ix-question">'+e(lab.question)+'</div></div>'+illustration(lab)+'</div>')
    show_origin(lab)
    from .archive import cases as readings
    if lab.id in readings():
        st.button('关联研读　·　'+readings()[lab.id]['title'],key=k+'_reading',on_click=S.update,
                  args=({route:'',route+'view':'证据研读',route+'_arc':lab.id},))
    latest=rows[0] if rows else None
    if latest and latest['step']>=2 and S.get(k+'again')!=latest['id']:
        submitted(latest,sid,k)
        st.button('再做一轮，保留原记录',on_click=jump,args=(k+'again',latest['id']),key=k+'next')
        if len(rows)>1:st.caption('历次回答与待复测问题保存在“我的任务与反馈”。')
        return
    if latest and latest['step']<2 and latest['data'].get('instruction'):
        st.caption('教师任务');note(latest['data']['instruction'])
    if not latest or latest['step']!=1:
        chapter('01','先独立判断','下一步 · 打开证据')
        tag=k+'new'+str(latest['id'] if latest else 'first')
        with st.form(tag):
            guess=_answer(lab,'哪一种说法更有根据？',tag+'pre')
            reason=st.text_area('你为什么这样想？',placeholder='暂时说不清也可以留空。不要填写姓名和联系方式。',max_chars=400,key=tag+'reason')
            start=st.form_submit_button('保留初判，打开证据',type='primary')
        if start:_run(db.predict,sid,lab.id,guess,reason)
        return
    r=latest
    k+='_'+str(r['id'])
    d=r['data']
    st.caption('已保存初判，刷新后可继续。')
    note(d['prediction']+'　｜　'+(d['reason'] or '尚未说明理由'))
    if lab.id in ('J46','H18'):
        from .moth_ui import panel
        if panel(r,sid,k):
            return
    from .studio_ui import notebook
    if notebook(r,sid,k,route,_run):
        return
    if lab.id in sources.SOURCES:
        if lab.id=='J01':
            from .optics_lab import render
            with st.expander('进阶挑战　换了物镜，圆片变大了吗？'):
                observation=render(k)
        elif lab.id=='H24':
            from .field_lab import render
            observation=render(k)
        else:
            from .mendel_lab import render
            observation=render(k)
        if observation:
            _run(db.observe,sid,r['id'],observation)
        answer=sources.render(lab.id,r,k)
        if answer is not None:
            _run(db.consult,sid,r['id'],answer)
    if lab.id in SPECS:device(lab,r,k,sid)
    exhibits(lab,r,k,sid)
    chapter('03','用证据解释','提交前可以保存草稿')
    if d.get('studio_draft'):
        st.warning('还有未完成的自主研究。提交主报告后本轮将结束，未完成的研究不会交给教师。')
    if d.get('studio'):
        st.caption('提交时会附上完整研究过程。引用模型对照前，先检查它与本课主问题的关系。')
    st.caption('选出 2 至 5 条能相互比较的记录。改变主意和保留原判断都可以，关键是说出依据。')
    pool=db.pool(r)
    draft=d.get('draft',{})
    if draft:
        st.caption('已保存个人草稿，尚未提交。切换设备或离开页面前请再次保存修改。')
    with st.form(k+'finish'):
        selected=st.multiselect('引用证据',list(range(len(pool))),default=draft.get('indices',[]),format_func=lambda i:f'{i+1} · '+pool[i],key=k+'evidence',max_selections=5)
        choice=_answer(lab,'现在你怎样判断？',k+'post',draft.get('choice'))
        explanation=st.text_area('引用上面的现象或数字，解释它们怎样支持你的判断。',value=draft.get('explanation',''),max_chars=600,key=k+'analysis')
        boundary=st.text_input('这些证据还不能说明什么？',value=draft.get('boundary',''),max_chars=360,key=k+'limit')
        save=st.form_submit_button('保存草稿，下次继续')
        send=st.form_submit_button('提交探究报告',type='primary')
    if save:_run(db.save_draft,sid,r['id'],selected,choice,explanation,boundary)
    if send:_run(db.conclude,sid,r['id'],selected,choice,explanation,boundary)

def device(lab,r,k,sid):
    title,dials,_=SPECS[lab.id]
    chapter('02', title,'可调教学模型')
    st.caption('可调教学模型　·　先改一个变量，记录两组进行对照。下方三份教学材料相互独立，调整模型不会改写原始材料。')
    with st.container(border=True,key='ix_instrument'):
        a,b=st.columns([.9,1.35])
        values=[]
        for i,p in enumerate(dials):
            key=k+'dial'+str(i)
            if type(p.default)==int and len(p.options)>5 and len(set(y-x for x,y in zip(p.options,p.options[1:])))==1:
                v=a.slider(p.label,p.options[0],p.options[-1],p.default,p.options[1]-p.options[0],key=key)
            else:v=a.selectbox(p.label,p.options,index=p.options.index(p.default),key=key)
            values.append(v)
        frame,record=compute(lab.id,values)
        with b:
            if frame.diagram:html(frame.diagram)
            if frame.metrics:html(bars(frame.metrics,'本轮示意'))
            note(frame.observation)
        a.caption(frame.principle)
        if a.button('记入本轮观察',key=k+'pin',type='primary'):_run(db.record_model,sid,r['id'],values)
    history=r['data'].get('snapshots',[])
    if len(history)>=2:
        st.markdown('**比较两次观察**')
        chosen=history[-2:]
        if len(history)>2:
            earlier=st.selectbox('与最近一轮对照',range(len(history)-1),index=len(history)-2,
                                 format_func=lambda i:'观察 '+str(history[i]['number']),key=k+'compare'+str(len(history)))
            chosen=[history[earlier],history[-1]]
        note(db.compare_snapshots(*chosen))
        for col,item in zip(st.columns(2),chosen):
            col.caption('观察 '+str(item['number']))
            col.write(item['outcome'])
    if lab.id=='H16':
        with st.expander('挑战　每次扩大样本都会更接近理论比例吗？'):
            st.write('选 Aa × aa、编号 55，从 16 株扩展到 64 株。比较高茎比例与 50% 的距离，再把它和许多轮的平均值对照。')
            if st.checkbox('核对 1,000 个编号',key=k+'1000'):
                stats,worse=sample_check()
                html(bars(list(zip(('16 株','64 株','256 株','1,024 株'),stats)),'平均绝对偏差（百分点）'))
                st.write(f'模拟编号 1 至 1,000，扩到 64 株后有 {worse} 组离 50% 更远。同一编号的前 16 株包含在 64 株内。')
                st.caption('回看本页的科学史档案。为什么要区分原始记录和这里的模拟？')
                if st.button('记录多轮汇总',key=k+'aggregate'):
                    _run(db.observe,sid,r['id'],f'模拟汇总 · Aa × aa 由 16 扩至 64 株，1,000 轮中 {worse} 轮更远，两档平均偏差为 {stats[0]}、{stats[1]} 个百分点。')

def exhibits(lab,r,k,sid):
    chapter('02' if lab.id not in SPECS else '↔','对照证据','选择两份材料进行比较')
    st.caption('以下是编写的教学情境、示意数据或理论值。没有使用真实学生或患者资料。')
    for i,(col,(name,value)) in enumerate(zip(st.columns(3),lab.exhibits)):
        with col:
            with st.container(key='ix_evidence_'+str(i),height='stretch'):
                html(f'<div class="ix-mini ix-exhibit">材料 {i+1}</div><div class="ix-name">{e(name)}</div><div class="ix-muted">{e(value)}</div>')
                if lab.values:st.caption(lab.unit+'　'+str(lab.values[i]))
    pairs=[(0,1),(0,2),(1,2)]
    selected=st.radio('挑两份材料并排检查',pairs,format_func=lambda p:f'材料 {p[0]+1} 与 {p[1]+1}',horizontal=True,key=k+'pair')
    x,y=selected
    if lab.values:
        html(bars([(lab.exhibits[i][0],lab.values[i]) for i in selected],lab.unit))
        a,b=lab.values[x],lab.values[y]
        st.caption(f'两值相差 {abs(b-a):.5g}。先检查分母、单位和样本是否可比。百分率之差用百分点表示。')
    else:
        note('　↔　'.join(lab.exhibits[i][1] for i in selected))
        st.caption('寻找一处共同点和一处不同点。如果缺少这组对照，你还能作出原来的判断吗？')
    if lab.archive:
        claim,yes,no,why=CRITIQUES[lab.id]
        with st.container(border=True):
            st.markdown('**小小审稿人　·　找出结论里的漏洞**')
            st.caption('下面这条待审主张由课程编写者设置，请先核对材料。')
            note('“'+claim+'”')
            audit=r['data'].get('audit')
            if audit:
                st.caption('你的质疑　'+audit['selected'])
                if audit['supported']:st.success('你指出了关键问题。'+why)
                else:st.info('再检查一下依据。'+why)
            else:
                with st.form(k+'audit'):
                    choice=st.radio('哪一条质疑更有依据？',option_order(2,S.ix_nonce+k+'audit'),
                              format_func=lambda i:(yes,no)[i],index=None,key=k+'critic')
                    if st.form_submit_button('保存质疑并核对'):_run(db.critique,sid,r['id'],choice)
    else:
        with st.expander('补充我的课堂观察（可选）'):
            st.caption('只填写经教师允许的非个人观察。自填记录与程序模拟分开标注。')
            with st.form(k+'record'):
                new=st.text_input('来源、观察对象和现象',max_chars=250,key=k+'field')
                if st.form_submit_button('保存自填记录'):
                    if new.strip():_run(db.observe,sid,r['id'],'自填观察（未经核实） · '+new.strip())
                    else:st.warning('请填写观察内容。')
    if r['data']['trials']:
        st.markdown('**本轮观察簿**')
        for i,t in enumerate(r['data']['trials'],4):
            note(f'{i}　'+t)

def show_report(r,teacher=False):
    if r['data'].get('moth'):
        from .moth_ui import replay
        replay(r['data']['moth'])
    for key,val in transcript(r,teacher):
        if val:
            st.caption(key)
            note(val)

def submitted(r,sid,k):
    d=r['data'];lab=lessons()[r['lesson']]
    key=k+'done'+str(r['id'])
    st.caption('报告 #'+str(r['id'])+'　/　'+db.STATUS[r['step']])
    if r['step']==3:
        st.markdown('#### 老师的追问')
        note(d['prompt'])
        with st.form(key+'redo'):
            response=st.text_area('换一个情境，独立写下你的解释',max_chars=600,key=key+'reply')
            if st.form_submit_button('提交迁移回答',type='primary'):_run(db.respond,sid,r['id'],response)
    if r['step']==5:
        st.success('教师已反馈')
        note(d['feedback'])
        if 'rubric' in d:
            st.caption('　·　'.join(name+(' 已达到' if ok else ' 待完善') for name,ok in zip(('证据','推理','边界'),d['rubric'])))
        if not d.get('feedback_read') and r['version']==lab.version:
            if st.button('已读反馈，移出待办',key=key+'read'):
                _run(db.mark_read,sid,r['id'])
        if r['version']==lab.version and not d.get('rehearsal'):
            practice_ui.student(r,sid,key,_run)
    if r['step']==4:st.success('已保存迁移回答，等待教师评价。')
    if r['step']==2:st.success('报告已交给教师，第一版判断和修订内容都已保留。')
    with st.expander('对照原答和教学解释' if r['step']>=4 else '查看已交报告',expanded=r['step']==2 and k.endswith(lab.id)):
        show_report(r)
        if r['version']==lab.version and r['step'] in (2,3):
            st.caption('完成迁移回答后可查看教学参考。')
        elif r['version']==lab.version:
            st.markdown('**教学参考**')
            st.write(lab.explanation)
            st.caption('结论范围　'+lab.limitation)
        else:st.info('本课资料已更新，原答已保留。可从实验目录进入新一轮。')
    st.download_button('下载本次探究档案',report_html(r),f'BioHPS-{lab.id}-{r["id"]}.html','text/html',key=key+'html')

def personal_summary(sid):
    prepare()
    rows=db.reports(sid)
    if not rows:return
    st.markdown('#### 实验探究档案')
    st.caption('在实验中心的“我的任务与反馈”可以回答教师追问。')
    for row in rows[:8]:
        with st.expander(label(lessons()[row['lesson']])+' · '+db.STATUS[row['step']]+' #'+str(row['id'])):
            show_report(row)
            st.download_button('下载探究档案',report_html(row),f'BioHPS-{row["id"]}.html','text/html',key='ix_archive_'+str(row['id']))

def teacher(roster):
    prepare()
    all_rows=db.teacher_copy(db.reports(),roster)
    view=st.radio('工作区',['报告复核','分组追问','练习点评','学习变化','隔日独立作答','研究记录','证据研读','布置实验','数据导出','跨课复核'],horizontal=True,key='ix_teacher',label_visibility='collapsed',width='stretch')
    intros={
        '报告复核':('学生如何得出这个结论？','对照初判与修订，看看哪些证据让学生改变了想法。'),
        '分组追问':('相同的答案，不同的理由','按学生的解释分组，再选择值得追问的地方。'),
        '练习点评':('给下一次尝试的反馈','回看练习中的解释，指出一处可以继续推敲的地方。'),
        '学习变化':('从初判到修订','对照两次判断，回到报告中寻找改变的依据。'),
        '跨课复核':('同一个问题，换一份材料','结合两份研读记录，挑选下一份独立作答材料。'),
        '布置实验':('发起一次班级探究','选择课题、查看材料，再写下这次希望学生回答的问题。'),
        '数据导出':('整理探究档案','按实验筛选已保存的记录，妥善保管学生的作答。'),
    }
    if view in intros:
        title,lead=intros[view]
        cover('review',title,lead,'实验教学 · '+view)
    if view in ('报告复核','分组追问','练习点评','布置实验','数据导出'):
        html(strip([('已交报告人数',len({r['student'] for r in all_rows if 'submitted' in r['data']})),
                    ('待复核报告',sum(r['step']==2 for r in all_rows)),('待学生复测',sum(r['step']==3 for r in all_rows)),
                    ('待教师评价',sum(r['step']==4 for r in all_rows)),
                    ('待点评练习',sum(1 for r in practice.teacher_view(all_rows,roster) if 'review' not in r['data']['practice']))]))
    if view=='跨课复核':
        from .bridge_ui import teacher as bridge_teacher
        return bridge_teacher(roster)
    if view=='证据研读':
        from .archive_ui import teacher as read_reports
        return read_reports(roster)
    if view=='研究记录':
        from .studio_ui import teacher
        return teacher(all_rows,roster)
    if view=='隔日独立作答':
        from .probe_ui import teacher_panel
        teacher_panel(roster,all_rows,demo=os.environ.get('BIOHPS_LOCAL_CLASS')!='1')
        return
    if view=='练习点评':
        practice_ui.teacher(all_rows,roster,_run)
        return
    if view=='分组追问':
        from .groups import render
        render(all_rows,roster)
        return
    if view=='学习变化':
        from .insights import render
        render(all_rows,demo=os.environ.get('BIOHPS_LOCAL_CLASS')!='1')
        return
    if view=='布置实验':
        stg=st.radio('学段',['初中','高中'],horizontal=True,key='ix_assign_stage')
        code=st.selectbox('选择实验，支持按名称或编号查找',[x.id for x in search(stg)],format_func=lambda v:label(lessons()[v]),key='ix_assign_'+stg)
        lab=lessons()[code];show_origin(lab);note(lab.question)
        with st.expander('预览教学材料与追问'):
            for i,(name,desc) in enumerate(lab.exhibits):
                st.write(name+' · '+desc+('　'+lab.unit+' '+str(lab.values[i]) if lab.values else ''))
            st.write(lab.explanation);st.caption(lab.limitation);st.write('迁移问题　'+lab.transfer)
        all_class=st.checkbox(f'全班发布（{len(roster)} 人）',key='ix_assign_all_'+code)
        people=list(roster) if all_class else st.multiselect('指定学生',list(roster),format_func=roster.get,key='ix_targets_'+code)
        instruction=st.text_area('本次要学生完成什么？','保留初始判断，比较至少两条记录，写明它们能说明什么、不能说明什么。',max_chars=300,key='ix_instr_'+code)
        if st.button('发布给 '+str(len(people))+' 人',type='primary',key='ix_confirm_'+code,disabled=not people):
            try:
                count=db.assign(code,people,instruction)
                st.success(f'新增 {count} 份，{len(people)-count} 人已有未交的同一实验。原记录已保留。')
            except ValueError as ex:st.warning(str(ex))
        return
    if not all_rows:
        st.info('暂时还没有实验记录。可先布置实验，学生进入“实验中心 → 我的任务与反馈”即可查看。')
        st.button('选择要布置的实验　→',key='ix_empty_assign',on_click=jump,args=('ix_teacher','布置实验'))
        return
    ids=list(dict.fromkeys(r['lesson'] for r in all_rows))
    if view=='数据导出':
        labid=st.selectbox('导出范围',['全部']+ids,format_func=lambda i:label(lessons()[i]) if i in lessons() else i,key='ix_export')
        chosen=[r for r in all_rows if r['lesson']==labid or labid=='全部']
        st.caption(f'共 {len(chosen)} 条。仅供授权教师本地存档，含学生自由作答，请按学校要求保管。')
        st.download_button('下载报告汇总 CSV',db.csv_bytes(chosen),'BioHPS-inquiry.csv','text/csv',key='ix_csv')
        st.download_button('下载完整记录 JSON',json.dumps(chosen,ensure_ascii=False,indent=2).encode('utf8'),'BioHPS-inquiry.json','application/json',key='ix_json')
        return
    a,b=st.columns([1.3,1])
    labid=a.selectbox('查看实验',ids,format_func=lambda i:label(lessons()[i]),key='ix_focus')
    chosen=[r for r in all_rows if r['lesson']==labid]
    if labid in ('J46','H18'):
        from .moth_class import render as moth_class
        moth_class(chosen,labid)
    status=b.selectbox('筛选状态',['全部']+[s for i,s in enumerate(db.STATUS) if any(r['step']==i for r in chosen)],key='ix_filter'+labid)
    candidates=[r for r in chosen if status in ('全部',db.STATUS[r['step']])]
    if not candidates:return
    def getname(r):
        return roster[r['student']]+'　#'+str(r['id'])+'　'+db.STATUS[r['step']]
    st.caption(f'{len(set(r["student"] for r in candidates))} 人，{len(candidates)} 份。初判或结论相同，推理仍可能不同。')
    st.dataframe([{'学生':roster[r['student']],'报告':r['id'],'状态':db.STATUS[r['step']],
                   '初判':r['data'].get('prediction','—'),'修订判断':r['data'].get('final','—'),
                   '学生解释':r['data'].get('explanation','—')} for r in candidates],hide_index=True,width='stretch')
    refs={r['id']:r for r in sorted(candidates,key=lambda v:[2,4,3,1,0,5,6].index(v['step']))}
    ref=st.selectbox('选择主报告',list(refs),format_func=lambda i:getname(refs[i]),key='ix_focus_'+labid+status)
    row=refs[ref];lab=lessons()[labid];k='ix_review_'+str(ref)
    d=row['data']
    if row['step']<2:
        st.info('尚未提交报告。学生完成探究并提交后再复核。');return
    if row['version']!=lab.version:
        st.info('旧版记录仅供回看。请使用当前版本重新布置任务。')
        show_report(row,teacher=True)
        return
    other=[r for r in chosen if r['student']!=row['student'] and 2<=r['step']<=5 and r['version']==lab.version]
    other.sort(key=lambda r:r['data']['post']!=d['post'])
    if other:
        lookup={r['id']:r for r in other}
        paired=st.selectbox('对照另一份报告（优先同结论）',[None]+list(lookup),format_func=lambda i:getname(lookup[i]) if i else '暂不对照',key=k+'pair')
        if paired:
            for col,item in zip(st.columns(2),[row,lookup[paired]]):
                with col:
                    st.write('**'+getname(item)+'**')
                    for part in ['final','explanation','boundary']:note(item['data'][part])
            st.caption('只有主报告会收到本次追问。')
    with st.expander('主报告　·　'+getname(row),expanded=row['step']!=2):
        show_report(row,teacher=True)
    with st.expander('对照教学参考'):
        st.write(lab.explanation);st.caption(lab.limitation)
    review_panel(row,roster,k)

def review_panel(row,roster,k):
    d=row['data']
    lab=lessons()[row['lesson']]
    ref=row['id']
    if row['step']==2:
        st.markdown('#### 复核理由并发出追问')
        st.caption('题目选项与参考判断'+('一致' if d['post']==0 else '有差异' if d['post']==1 else '尚未形成明确判断')+'。请独立检查原话，选对不代表理解。')
        if not db.in_rehearsal():
            st.caption('修订判断　'+d['final'])
            note(d['explanation'])
            st.caption('学生写下的局限')
            note(d['boundary'])
        with st.expander('逐条检查学生引用的证据',expanded=not db.in_rehearsal()):
            for num,source in zip(d.get('evidence_numbers',[]),d['evidence']):
                note(f'{num}　{source}')
        for hint in review.observations(row):
            st.info('本地核对　'+hint)
        study_pick=None
        if d.get('studio'):
            from .studio_review import render
            study_pick=render(row,k)
        if len(d['explanation'].strip())<4:
            st.info('学生解释很短，请先追问。本次不请求模型。')
        elif os.environ.get('BIOHPS_LOCAL_CLASS')!='1' and not lab.archive:
            from service import call_ai, config_status
            from collaboration_store import reserve_request
            if config_status()['ready']:
                from .mentor import packet_for
                packet=None
                try:
                    packet=packet_for(row)
                except ValueError as exc:
                    st.info(str(exc))
                if packet:
                    with st.expander('发送前检查本次作答与材料'):
                        st.caption('仅限虚构教学内容。请逐项检查自由文本中没有姓名和其他个人信息。')
                        st.json(packet)
                allowed=bool(packet and st.checkbox('确认是虚构内容，允许把该份作答和课内材料交给 DeepSeek 辅助分析',key=k+'allow'))
                if st.button('DeepSeek 复核原句',key=k+'ai',disabled=not allowed):
                    S.pop(k+'suggestion',None)
                    S.pop(k+'adopt',None)
                    if not reserve_request('teacher','inquiry'):st.warning('本小时请求已达上限，请使用教学参考。')
                    else:
                        try:
                            with st.spinner('正在核对当前原句…'):S[k+'suggestion']=suggest(row,call_ai)
                        except ValueError as ex:st.warning(str(ex))
            else:st.caption('当前使用课内备选题，未请求在线模型。')
        else:st.caption('本项使用本地教学材料，由教师人工复核。')
        ai=S.get(k+'suggestion')
        if ai:
            try:review.validate(row,ai)
            except ValueError:
                ai=None
                S.pop(k+'suggestion',None)
        from .question_pair import render as compare_drafts
        ballot=compare_drafts(row,ai,k)
        choices=review.prompts(row)
        if ai:
            with st.expander('查看 DeepSeek 的判读与核验原文',expanded=bool(ballot)):
                note('DeepSeek 建议 · '+ai['判读']+'\n学生原句　'+ai['原句']+'\n证据 '+str(ai['证据号'])+'　'+ai['证据原文']+
                     '\n依据　'+ai['理由']+'\n备选问题　'+ai['追问'])
                st.caption('已逐字核对原句、证据编号和引文。推理是否恰当由教师判断。')
            choices['DeepSeek 建议']=ai['追问']
        choices['教师自拟']=''
        origin=st.selectbox('选择追问角度，下一步可改写',list(choices),key=k+'origin')
        with st.form(k+'moderate'):
            decision=st.radio('你的判断',['理由可支持','理由有冲突','还需追问'],index=None,horizontal=True,key=k+'decision')
            draft_key=hashlib.sha256((origin+choices[origin]).encode()).hexdigest()[:12]
            prompt=st.text_area('发给 '+roster[row['student']]+' 的迁移问题',choices[origin],max_chars=400,key=k+'prompt'+draft_key)
            if st.form_submit_button('确认并定向发出',type='primary'):
                _run(db.publish,ref,prompt,decision,ai,origin,ballot,study_pick)
    elif row['step']==4:
        st.markdown('#### 对照原解释和迁移回答')
        note('原解释　'+d['explanation']+'\n教师追问　'+d['prompt']+'\n新回答　'+d['reply'])
        with st.form(k+'assess'):
            marks,focus=practice_ui.assess_controls(k,db.in_rehearsal())
            feedback=st.text_area('老师的一句话反馈',max_chars=400,key=k+'feedback')
            if st.form_submit_button('保存评价并反馈',type='primary'):_run(db.assess,ref,marks,feedback,focus)
