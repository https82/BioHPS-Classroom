"""Subject-specific, source-linked evidence investigations in the student and teacher workspaces."""
import streamlit as st
from . import archive as a
from . import archive_coach as coach
from .catalog import lessons
from .archive_tracks import TRACKS,INDEX,next_case
from .present import e,strip
from .light_notes import keypad, pick_note

S=st.session_state
PAGE='证据研读'
CSS="""<style>
.arc-sheet{border:1px solid #d8e4df;border-radius:15px;padding:18px 20px;background:#f7faf7;color:#173b34;line-height:1.65;margin:3px 0 12px}
.arc-sheet b{display:block;font-size:21px;line-height:1.38;margin:7px 0}
.arc-sheet small,.arc-meta{display:block;color:#27675a;font-size:14px;font-weight:650}
.arc-title{font-size:19px;line-height:1.48;font-weight:700;margin:9px 0;color:#143e35}
.arc-card{min-height:130px;color:#52665f;font-size:15px;line-height:1.65}
.arc-sheet table{font-size:16px;border-collapse:collapse;width:100%;margin:16px 0}
.arc-sheet td{border:0!important;border-bottom:1px solid #d6e2da!important;padding:9px 4px!important}
.arc-sheet td:first-child{color:#14745d;font-weight:700;width:32px}
.arc-sheet td:last-child{font-size:20px;text-align:right;font-variant-numeric:tabular-nums;font-weight:700}
.arc-log{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:10px 0 16px}
.arc-log div{padding:13px;border-radius:12px;border:1px solid #dbe8df;color:#23483e;line-height:1.6;overflow-wrap:anywhere;background:#f9fbf9}
.arc-log strong{display:block;margin:6px 0}.arc-log div:last-child{background:#e8f5ed}
.arc-log p{font-size:15px;white-space:pre-wrap}.arc-sheet a{color:#156150}
@media(max-width:650px){.arc-log{grid-template-columns:1fr}.arc-card{min-height:0}.arc-sheet{padding:13px}.arc-sheet td{font-size:14px}.arc-sheet td:last-child{font-size:17px}}
</style>"""


def html(x):
    st.markdown(x,unsafe_allow_html=True)


def _save(fn,*args,**kwargs):
    try:fn(*args,**kwargs)
    except ValueError as exc:
        st.warning(str(exc))
        return
    st.rerun()


def origin(c):
    return '课堂编拟 · 虚构数据' if c.get('fiction') else c['era']+'　'+c['person']+' · 史料转述'


def go(sid,stage,code=''):
    route='ix_active_'+sid+'_'+stage
    import os
    if os.getenv('BIOHPS_LOCAL_CLASS')=='1':
        S['class_stage']=stage
    else:
        S.update(student_page='实验中心',student_grade=stage,db_toolbar_grade=stage)
    S[route]=''
    S[route+'view']=PAGE
    S[route+'_arc']=code
    S[route+'_retake']=False


def _current(rows):
    active={}
    for r in rows:active.setdefault(r['code'],r)
    return active


def home(sid,stage):
    from .bridge_ui import inbox
    inbox(sid,'ix_active_'+sid+'_'+stage,home=True)
    rows=a.personal(sid)
    pending=next((r for p in ('asked','start','transfer','judge','second','interim','first')
                  for r in rows if r['phase']==p),None)
    if pending:
        code=pending['code']
        stage=lessons()[code].stage
        label=a.STATE[pending['phase']]+'　·　'+a.cases()[code]['title']
    else:
        code=''
        label=PAGE+'　·　9 则科学史与 51 个课堂案例'
    st.button(label,key='home_arc_'+sid,on_click=go,args=(sid,stage,code),width='stretch')


def _open(route,code,again=False):
    S[route+'_arc']=code
    S[route+'_retake']=again


def student(sid,stage,route):
    html(CSS)
    rows=a.personal(sid)
    active=_current(rows)
    bank={k:c for k,c in a.cases().items() if lessons()[k].stage==stage}
    code=S.get(route+'_arc')
    if code in bank:
        st.button('‹　返回研读目录',key=route+'arc_back',on_click=_open,args=(route,''))
        r=active.get(code)
        if r and r['phase']=='done' and S.get(route+'_retake'):r=None
        _student_case(sid,code,r,route)
        return
    from .atlas import cover
    submitted=sum(any(r['code']==k and r['phase'] in a.VISIBLE for r in rows) for k in bank)
    incomplete=[r for r in rows if r['code'] in bank and (r['phase'] not in a.VISIBLE or r['phase']=='asked')]
    incomplete.sort(key=lambda r:0 if r['phase']=='asked' else 1 if r['phase']!='start' else 2)
    st.html(cover(stage+'　 /　 证据研读　 /　 已交 '+str(submitted)+' 课，共 '+str(len(bank))+' 课',
                  '第二份记录会改变你的判断吗？','先选答案，再核对两份记录。',
                  'dianthus' if stage=='初中' else 'butterfly'))
    if incomplete:
        next_row=incomplete[0]
        item=next_row['code']
        st.button(a.STATE[next_row['phase']]+'　·　'+bank[item]['title']+'　→',key=route+'arc_resume',
                  on_click=_open,args=(route,item),type='primary',width='stretch')
    with st.expander('按专题连读'):
        group=st.selectbox('学习专题',TRACKS,format_func=lambda x:x[0],key=route+'arc_group')
        st.write(group[1])
        for v in group[2].split():
            status=a.STATE[active[v]['phase']] if v in active else lessons()[v].stage
            st.button(v+'　·　'+a.cases()[v]['title']+'　/　'+status,on_click=go,
                      args=(sid,lessons()[v].stage,v),key=route+'group_'+v,width='stretch')
    kinds=['全部','科学史','课堂案例','我的研读']
    part=st.radio('研读材料',kinds,horizontal=True,key=route+'arc_mode',label_visibility='collapsed')
    filters=bool(S.get(route+'arc_search') or S.get(route+'arc_filter'))
    with st.expander('搜索与筛选'+(' · 已筛选' if filters else ''),expanded=filters):
        find,theme=st.columns(2)
        term=find.text_input('搜索研读',placeholder='课号、人物或关键词',key=route+'arc_search',label_visibility='collapsed').strip().lower()
        strand=theme.selectbox('专题筛选',[0]+sorted({INDEX[k][0] for k in bank}),
              format_func=lambda i:TRACKS[i-1][0] if i else '全部专题',label_visibility='collapsed',key=route+'arc_filter')
        if strand:st.caption(TRACKS[strand-1][1])
    def keep(code,c):
        if strand and INDEX[code][0]!=strand:return False
        if part=='科学史' and c.get('fiction'):return False
        if part=='课堂案例' and not c.get('fiction'):return False
        if part=='我的研读' and code not in active:return False
        return term in (code+c['title']+c['person']+lessons()[code].title+INDEX[code][1]+c['scene']).lower()
    keys=[key for key,c in bank.items() if keep(key,c)]
    keys.sort(key=lambda code: {'asked':0,'start':1,'done':5}.get(active[code]['phase'],2) if code in active else 4)
    if not keys:
        st.info('当前学段没有符合条件的课。可切换学段或清空关键词。')
        return
    count=len(keys)
    pages=(count+5)//6
    if pages>1:
        page=st.selectbox('研读翻页',list(range(pages)),format_func=lambda i:f'共 {count} 课　·　第 {i+1} / {pages} 页',key=route+'arc_pages'+''.join(keys),label_visibility='collapsed')
        keys=keys[page*6:page*6+6]
    for offset in range(0,len(keys),2):
        for col,code in zip(st.columns(2),keys[offset:offset+2]):
            c=bank[code]
            row=active.get(code)
            with col.container(key='ix_reading_'+code,height='stretch'):
                st.html('<div class="arc-card"><span class="arc-meta">'+e(code+'　/　'+INDEX[code][1])+'</span>'+
                     '<div class="arc-title" role="heading" aria-level="2">'+e(c['title'])+'</div></div>'+
                     '<div class="nt-note">'+e('虚构案例' if c.get('fiction') else origin(c))+'</div>')
                st.button(a.STATE[row['phase']]+' · 查看' if row else '打开研读',on_click=_open,args=(route,code),
                          key=route+'arc_'+code,width='stretch',type='primary' if row and row['phase']=='asked' else 'secondary')
    if rows:
        with st.expander('历次已交研读记录'):
            for r in rows:
                if r['phase'] in a.VISIBLE and r['code'] in bank:
                    download(r,'old_arc_'+str(r['id']))


def download(r,key):
    name=f"{r['code']}-研读-{r['id']}.html"
    st.download_button('下载 '+name,a.report(r),name,'text/html',key=key,on_click='ignore')


def _table(m,i,fiction):
    source='课堂编拟 · 虚构数据' if fiction else '<a href="'+e(m['url'])+'" target="_blank" rel="noopener noreferrer">'+e(m['cite'])+'</a>'
    rows=''.join('<tr><td>'+k+'</td><td>'+e(name)+'</td><td>'+e(value)+'</td></tr>' for k,(name,value) in zip(a.LETTERS,m['data']))
    html('<div class="arc-sheet"><small>记录 '+('一','二')[i]+'</small><b>'+e(m['title'])+'</b>'+
         e(m['note'])+'<table>'+rows+'</table><small>'+source+'</small></div>')


def _trail(d):
    c=d['case']
    steps=[]
    for k,title in [('start','初判'),('interim','读完第一份'),('judge','合看两份')]:
        if k not in d:break
        x=d[k]
        steps.append('<div><span class="arc-meta">'+title+'</span><strong>'+e(a.pos(c,x['choice']))+'</strong><p>'+e(x['reason'])+'</p></div>')
    html('<div class="arc-log">'+''.join(steps)+'</div>')


def _math(d,i):
    c=d['case']
    m=c['steps'][i]
    _table(m,i,c.get('fiction'))
    st.write(m['ask'])
    for j,w in enumerate(d['work'][i]):
        st.text(('首次' if not j else '复查')+'　'+w['formula']+' = '+w['value']+' '+m['unit']+'　'+w['issue'])
    if d['work'][i]:
        w=d['work'][i][-1]
        st.success('核对式　'+w['reference']+' = '+w['answer']+' '+m['unit'])
        st.write(m['why'])


def _glance(d,i):
    m=d['case']['steps'][i]
    w=d['work'][i][-1]
    html('<div class="arc-sheet"><small>记录 '+('一','二')[i]+'　·　'+e(m['title'])+
         '</small><b>'+e(w['reference'])+' = '+e(w['answer'])+' '+e(m['unit'])+'</b>'+e(m['why'])+'</div>')
    with st.expander('查看记录'+('一','二')[i]+'与我的算式'):
        _math(d,i)


def _student_case(sid,code,r,route):
    c=r['data']['case'] if r else a.cases()[code]
    d=r['data'] if r else {}
    phase=r['phase'] if r else 'start'
    key=route+'arc'+code+('_'+str(r['id'])+'_'+str(r['revision']) if r else '_new')
    st.caption(code+'　/　'+INDEX[code][1]+'　/　'+origin(c))
    st.subheader(c['title'])
    if phase=='start':
        st.write(c['scene'])
    else:
        with st.expander('回看问题背景'):
            st.write(c['scene'])
    if d.get('assigned'):st.text('教师任务　'+d['assigned'])
    def advance(**f):
        _save(a.advance,sid,r['id'],r['revision'],phase,**f)
    if phase not in a.VISIBLE:
        point=list(a.STATE).index(phase)
        st.progress(point/6,text=f'{point+1} / 6　'+a.STATE[phase])
    if phase in ('first','second'):
        i=int(phase=='second')
        if i:
            with st.expander('回看第一份记录与自己的判断'):
                _math(d,0)
                _trail(d)
        m=c['steps'][i]
        left,right=st.columns([1.1,1])
        with left:_table(m,i,c.get('fiction'))
        with right:
            st.markdown('**'+m['ask']+'**')
            st.caption('用字母列式。'+('求百分数时乘 100。' if m['unit']=='%' else ''))
            work=d['work'][i]
            if work:
                w=work[0]
                st.text('首次　'+w['formula']+' = '+w['value'])
                feedback={'取数不同':'你引用的数据项与核对式不同。请核对统计对象和分母。',
                          '算法不同':'取数一致，结果有差异。请检查运算顺序、方向和单位。',
                          '同数异式':'这批数刚好算出相同结果。换一个输入后结果分开了，检查算式是否保留了原来的关系。'}
                st.warning(feedback[w['issue']]+' '+m['hint'])
                st.caption('再试一次。两次算式都会保留。')
            formula=keypad(key,a.LETTERS[:len(m['data'])],work[0]['formula'] if work else '')
            with st.form(key+'calc',border=False):
                if st.form_submit_button('再次核对' if work else '核对我的算式',type='primary'):
                    if not formula.strip():st.warning('先点字母和符号，组成你的算式。')
                    else:advance(formula=formula)
            if not work:
                with st.expander('看提示'):
                    st.write(m['hint'])
                    st.caption('例如，B 张图分成 3 份，平均每份用 B ÷ 3。')
        return
    if phase in ('interim','judge'):
        if phase=='interim':_glance(d,0)
        else:
            for i,col in enumerate(st.columns(2)):
                with col:_glance(d,i)
        with st.expander('之前我怎样判断'):_trail(d)
    if phase in ('start','interim','judge'):
        with st.form(key+'position'):
            answers=a.options(c)
            choice=st.radio(c['focus'],range(4),format_func=answers.__getitem__,index=None,key=key+'pos')
            if phase=='judge':
                weight=st.radio('哪份记录对你最关键？',range(3),format_func=a.WEIGHTS.__getitem__,index=None,key=key+'weight')
            if phase=='start':
                reason=pick_note('你依据什么？',('生活经验','学过的知识','直觉','还想看数据'),
                                 key+'reason','为什么这样想？',500,multiline=True)
            elif phase=='interim':
                reason=pick_note('第一份记录和这次判断吻合吗？',('支持','有矛盾','还看不出'),
                                 key+'reason','第一份记录支持你这样判断吗？写出依据。',500,multiline=True)
            else:
                reason=st.text_area('比较两份记录，解释你改变或保留判断的理由。',key=key+'reason',max_chars=500,
                                    placeholder='写一句，带上关键数字。')
                scope=pick_note('还不能确定什么？',('换个样本是否一样','换个条件是否成立','是否有其他解释'),
                                key+'scope','这两份记录仍不能说明什么？',300)
            if st.form_submit_button({'start':'保留初判，打开第一份记录','interim':'保留阶段解释，揭开第二份记录','judge':'保留判断，独立回答新问题'}[phase],type='primary'):
                if choice is None:st.warning('先选一种判断，也可以选「暂不判断」。')
                elif not reason.strip():st.warning('请写一句你的理由。' if phase=='judge' else '请选择依据或自己写一句。')
                elif phase=='judge' and weight is None:st.warning('选出对你最关键的记录。')
                elif phase=='judge' and not scope:st.warning('请选择还有什么不能确定，或自己写一句。')
                elif phase=='start':_save(a.begin,sid,code,choice,reason)
                elif phase=='judge':advance(choice=choice,reason=reason,weight=weight,boundary=scope)
                else:advance(choice=choice,reason=reason)
        return
    if phase=='transfer':
        st.write(c['transfer'])
        with st.expander('查看之前的两张记录'):
            for i in (0,1):_math(d,i)
        with st.form(key+'transfer'):
            text=st.text_area('独立解释，提交后再看核对说明',max_chars=600,key=key+'response')
            if st.form_submit_button('提交研读记录',type='primary'):
                if text.strip():advance(response=text)
                else:st.warning('先写下你对新问题的解释。')
        return
    st.info(a.STATE[phase]+'　·　已交研读 #'+str(r['id']))
    if 'prompt' in d:
        st.markdown('#### 教师追问')
        st.text(d['prompt'])
        if phase=='asked':
            with st.form(key+'reply'):
                msg=st.text_area('结合自己的记录回应',max_chars=600,key=key+'answer')
                if st.form_submit_button('提交回应',type='primary'):advance(reply=msg)
        else:st.text('我的回应　'+d['reply'])
    if phase=='done':
        st.success('教师点评　'+d['tag'])
        st.text(d['comment'])
    st.markdown('**两份记录能说明什么？**')
    st.write(c['rationale'])
    with st.expander('回看我的判断和讨论'):
        _trail(d)
        st.write(c['community'])
    with st.expander('回看计算、结论范围与独立作答'):_detail(d)
    if code in ('J63','J51') and d['case']==a.cases()[code]:
        with st.expander('图解未知记录　·　拖动滑块验证结论'):
            from .field_study import model, STYLE
            st.html('<style>'+STYLE+'</style>')
            st.caption('实心为已确认，空心为已排除，斜纹为未知。仅改变假设，不改写已提交的作答。')
            model(r)
    download(r,key+'download')
    group=INDEX[code]
    next_id=next_case(code,a.personal(sid))
    if next_id:
        st.caption('同一方法，换个情境　·　'+group[2])
        st.button('继续研读　'+next_id+'　'+a.cases()[next_id]['title'],key=key+'continue',
                  on_click=go,args=(sid,lessons()[next_id].stage,next_id),width='stretch')
    if phase=='done':
        st.button('保留原记录，再做一轮',key=key+'repeat',on_click=_open,args=(route,code,True))


def _detail(d):
    for i,col in enumerate(st.columns(2)):
        with col:_math(d,i)
    st.text('主要依据　'+a.WEIGHTS[d['weight']]+'\n结论范围　'+d['boundary'])
    st.write(d['case']['transfer'])
    st.text(d['response'])


def teacher(roster):
    from .interior import cover
    html(CSS)
    rows=a.classroom(roster)
    cover('review','核对计算和推理，可以分开看','先看学生怎样读数，再核对他用这些数字说明了什么。','实验教学 · 证据研读')
    st.button('跨课复核　·　对照同一专题的两节课',key='arc_open_bridge',on_click=S.update,args=({'ix_teacher':'跨课复核'},))
    submitted=[r for r in rows if r['phase'] in a.VISIBLE]
    html(strip([('已交人数',len({r['student'] for r in submitted})),('已交份数',len(submitted)),
                ('待追问',sum(r['phase']=='submitted' for r in rows)),('待点评',sum(r['phase']=='replied' for r in rows))]))
    with st.expander('选课、查看核对要点与布置研读',expanded=not submitted):
        sel=st.selectbox('研读题目',list(a.cases()),format_func=lambda k:k+'　'+a.cases()[k]['title'],key='arc_assign')
        c=a.cases()[sel]
        st.caption(origin(c))
        st.write(c['scene'])
        for m in c['steps']:
            w=a.calculation(m,m['formula'])
            st.caption(m['title']+'　'+a.numbers(m))
            st.write(m['ask']+'　'+w['reference']+' = '+w['answer']+m['unit'])
        st.write(c['rationale'])
        st.write(c['transfer'])
        st.caption('教师核对　'+c['anchor'])
        track=INDEX[sel]
        multiple=st.checkbox('布置整个专题　·　'+track[1]+'（5 课，可跨学段）',key='arc_multi_'+sel)
        codes=track[3] if multiple else [sel]
        from .archive_print import sheets
        paper,guide=st.columns(2)
        ident='专题'+str(track[0]) if multiple else sel
        paper.download_button('学生用卷　·　打印',sheets(codes),ident+'-学生卷.html','text/html',key='arc_paper',on_click='ignore')
        guide.download_button('教师核对页　·　单独保管',sheets(codes,True),ident+'-教师页.html','text/html',key='arc_guide',on_click='ignore')
        if multiple:
            st.caption(track[2])
            for v in codes:st.write(v+'　'+a.cases()[v]['title'])
        everyone=st.checkbox('布置给全班',key='arc_every')
        ids=list(roster) if everyone else st.multiselect('指定研读学生',list(roster),format_func=roster.get,key='arc_people')
        msg=st.text_input('给学生的任务说明','保留两次计算，说明哪一份证据改变了你的判断。',max_chars=300,key='arc_task')
        if st.button('布置研读',key='arc_send',disabled=not ids):
            try:
                count=a.assign_many(codes,ids,msg)
                st.success(f'新增 {count} 份，保留 {len(ids)*len(codes)-count} 份进行中的记录。学生从对应学段的「证据研读」进入。')
            except ValueError as ex:st.warning(str(ex))
    if not submitted:
        st.info('学生提交后可比较三次判断、复核两轮计算并追问。未提交的个人初判和草稿不向教师展示。')
        return
    counts={tag:sum(tag in a.flags(r) for r in submitted) for tag in ('重新列式','算式待核','新证据后改判','结论待讨论')}
    html(strip(list(counts.items())))
    st.caption('按已交份数统计，各项可重叠。改判只指第二份记录出现后的选项变化。算式差异需要人工核对，不自动评分。')
    st.download_button('导出研读明细（不含作答原文）',a.summary_csv(submitted),'研读明细.csv','text/csv',key='arc_csv',on_click='ignore')
    filter1,filter2=st.columns(2)
    code=filter1.selectbox('研读范围',['全部课题']+list(dict.fromkeys(r['code'] for r in submitted)),key='arc_code')
    kind=filter2.selectbox('复核线索',['全部记录','待教师复核','待教师点评']+list(counts),key='arc_kind')
    visible={r['id']:r for r in submitted if code in ('全部课题',r['code']) and
             (kind in ('全部记录',a.STATE[r['phase']]) or kind in a.flags(r))}
    if not visible:
        st.info('当前条件下没有待查看的研读。')
        return
    ref=st.selectbox('选择已交研读',list(visible),format_func=lambda v:roster[visible[v]['student']]+'　'+visible[v]['code']+'　#'+str(v)+'　'+a.STATE[visible[v]['phase']],key='arc_select')
    r=visible[ref]
    d=r['data']
    c=d['case']
    k='arc_review'+str(ref)+'_'+str(r['revision'])
    st.markdown('#### '+c['title'])
    _trail(d)
    _detail(d)
    with st.expander('教师核对与同结论对读'):
        st.write(c['rationale'])
        st.write(c['anchor'])
        others={x['id']:x for x in submitted if x['code']==r['code'] and x['student']!=r['student']
                and x['data']['judge']['choice']==d['judge']['choice'] and x['data']['case']==c}
        if others:
            other=st.selectbox('同一终判的其他学生',list(others),format_func=lambda x:roster[others[x]['student']]+' #'+str(x),key=k+'other')
            _trail(others[other]['data'])
        else:st.caption('还没有其他学生提交相同终判。')
    if r['phase']=='submitted':
        pick=coach.assist(r,k+'ai')
        choices=coach.questions(r)
        choices['教师自拟']=''
        src=st.selectbox('按哪条线索追问',list(choices),key=k+'source')
        with st.form(k+'send'):
            question=st.text_area('给学生的追问',choices[src],max_chars=400,key=k+str(list(choices).index(src)))
            if st.form_submit_button('确认并发给这位学生',type='primary'):
                _save(a.feedback,roster,ref,r['revision'],r['phase'],prompt=question,source=src,ai=pick)
    else:
        st.text('教师追问　'+d['prompt'])
        if 'reply' in d:st.text('学生回应　'+d['reply'])
        if r['phase']=='replied':
            with st.form(k+'finish'):
                tag=st.radio('重点反馈',range(len(a.TAGS)),format_func=a.TAGS.__getitem__,index=None,key=k+'tag')
                comment=st.text_area('具体评语',max_chars=400,key=k+'comment')
                if st.form_submit_button('发回点评',type='primary'):
                    _save(a.feedback,roster,ref,r['revision'],r['phase'],tag=tag,comment=comment)
        if r['phase']=='done':st.text(d['tag']+'　'+d['comment'])
