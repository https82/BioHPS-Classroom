"""In-report coaching, plus teacher follow-up of the new explanation."""
import streamlit as st
from . import practice as work
from .catalog import lessons, option_order
from .present import e, strip


def _card(kicker,body):
    st.markdown('<div class="ix-record"><div class="ix-mini">'+e(kicker)+'</div>'+e(body)+'</div>',
                unsafe_allow_html=True)


def student(row,sid,key,act):
    p=row['data'].get('practice')
    k=key+'_practice_'
    ref=row['id']
    if not p or 'started' not in p:
        with st.container(border=True):
            old_focus=None
            if p:
                title=work.FOCUS[p['focus']]
                mode='重读证据' if p['mode']=='rewrite' else '复习情境' if p['repeat'] else '新情境'
                st.markdown(f'#### 下一步　{title}　·　{mode}')
                st.write(p['reason'])
            else:
                st.markdown('#### 下一步　自选练习')
                st.caption('这份历史报告未记录逐项确认，请自行选一个重点。')
                old_focus=st.selectbox('练习重点',list(work.FOCUS),format_func=work.FOCUS.get,index=None,key=k+'old')
            st.caption('自选练习，不改变已交报告或教师评价。开始时把反馈标为已读，未完成练习可从待办返回。')
            if st.button('开始巩固练习',key=k+'start',type='primary'):
                act(work.start,sid,ref,old_focus)
        return
    case=p['case']
    focus=work.FOCUS[p['focus']]
    q=p['mode']=='case'
    with st.container(border=True):
        st.markdown('#### 巩固练习　·　'+focus)
        st.caption(p['reason'])
        _card(('复习情境' if p['repeat'] else '新情境') if q else '原报告与实际引用',case['context'])
        if q and not p.get('first'):
            st.caption('先独立判断并写出理由。保存后不能替换初答，完成下一步再核对参考。')
            with st.form(k+'first_form'):
                choice=st.radio(case['question'],option_order(2,k+str(sid)+str(ref)),
                                format_func=lambda i:(case['correct'],case['foil'])[i],
                                key=k+'choice',index=None)
                reason=st.text_area('第一次解释',max_chars=400,key=k+'explain',placeholder='写下依据，不填写姓名或联系方式。')
                if st.form_submit_button('保留初答，查看提示',type='primary'):
                    act(work.answer,sid,ref,choice,reason)
            return
        if q:
            one=p['first']
            st.write(case['question'])
            _card('第一次选择和解释',one['selected']+'\n'+one['text'])
            _card('思考提示',case['hint'])
        else:
            _card('你上次的解释',row['data']['explanation'])
        if not p.get('response'):
            st.write(case['reflect'])
            with st.form(k+'work_form'):
                text=st.text_area('写出新的解释',max_chars=600,key=k+'new')
                st.caption('提交后，教师可以查看本次练习中的回答并单独点评。')
                if st.form_submit_button('提交巩固练习',type='primary'):
                    act(work.complete,sid,ref,text)
            return
        _card('新问题',case['reflect'])
        _card('你的新解释',p['response'])
        if q:
            st.markdown('**第一次选择与参考'+('一致' if p['first']['matched'] else '不同')+'**')
            st.write(case['why'])
            st.caption('只核对选择。新的解释由教师判断。')
        if p.get('review'):
            _card('教师点评　·　'+p['review']['decision'],p['review']['comment'])
            if not p.get('read') and st.button('已读练习点评',key=k+'read'):
                act(work.read,sid,ref)
        else:
            st.success('已交巩固练习。教师可在“练习点评”中查看。')


def assess_controls(k,form_only=False):
    labels=['引用了相关事实或数据','解释了证据与判断的关系','说清结论的适用范围']
    st.markdown('**逐项评价这一次迁移回答**')
    st.caption('未选择的项目不会记为待完善。证据不够时可暂缓提交。')
    marks=[]
    for i,label in enumerate(labels):
        value=st.radio(label,['已达到','待完善'],index=None,horizontal=True,key=k+'criterion'+str(i))
        marks.append(None if value is None else value=='已达到')
    focus=work.AUTOMATIC
    if not form_only:
        options={work.AUTOMATIC:'根据本次评价和同课历史推荐',**work.FOCUS}
        focus=st.selectbox('下一次练习重点',list(options),format_func=options.get,key=k+'assign_focus')
    return marks,focus


def teacher(rows,roster,act):
    items=work.teacher_view(rows,roster)
    st.markdown('#### 练习点评')
    st.caption('只列已提交的巩固练习。后续点评单独保存，不改变前一轮评价。')
    if not items:
        st.info('学生在收到教师评价后可自选练习。提交的新解释会出现在这里。')
        return
    codes=list(dict.fromkeys(r['lesson'] for r in items))
    code=st.selectbox('巩固练习范围',['全部']+codes,
                      format_func=lambda c:c if c=='全部' else c+'　'+lessons()[c].title,key='pr_filter')
    selected=[r for r in items if code=='全部' or r['lesson']==code]
    pending=[r for r in selected if 'review' not in r['data']['practice']]
    st.markdown(strip([('已交人数',len(set(r['student'] for r in selected))),('已交练习',len(selected)),
                       ('待点评',len(pending)),('已点评',len(selected)-len(pending))]),unsafe_allow_html=True)
    include=st.checkbox('只看待点评',value=bool(pending),key='pr_pending_'+code)
    targets=pending if include else selected
    if not targets:
        st.success('本范围内的练习已全部点评。')
        return
    refs={r['id']:r for r in targets}
    def title(ref):
        r=refs[ref]
        p=r['data']['practice']
        return f'{roster[r["student"]]}　#{ref}　{r["lesson"]}　{work.FOCUS[p["focus"]]} · {work.stage(p)}'
    ref=st.selectbox('选择已交练习',list(refs),format_func=title,key='pr_review_'+code+str(include))
    row=refs[ref]
    d=row['data']
    p=d['practice']
    k='pr_'+str(ref)
    with st.expander('回看原报告和上次反馈'):
        for label,name in [('初次解释','explanation'),('上次追问','prompt'),('迁移回答','reply'),('上次反馈','feedback')]:
            _card(label,d[name])
    st.caption(p['reason'])
    case=p['case']
    if p['mode']=='case':
        st.write(case['context'])
        st.write(case['question'])
        _card('第一次选择与理由',p['first']['selected']+'\n'+p['first']['text'])
        st.caption('学生之后看到的提示　'+case['hint'])
    else:
        _card('原题及引用',case['context'])
    _card('本次任务',case['reflect'])
    _card('学生的新解释',p['response'])
    if p['mode']=='case':
        with st.expander('核对选择题参考'):
            st.write(case['why'])
            st.caption('此处只解释首次选择题，请另行核对学生对新问题的推理。')
        _card('新问题的核对要点　·　仅教师可见',case['coach'])
    if 'review' in p:
        _card(p['review']['decision'],p['review']['comment'])
        if p.get('teacher_suggestion'):
            a=p['teacher_suggestion']
            _card('当时的 DeepSeek 建议　·　仅教师可见',a['新答判断']+'　'+a['理由'])
        return
    diagnostic=None
    if p['mode']=='case':
        from .practice_mentor import render
        diagnostic=render(row,k)
    with st.form(k+'form'):
        decision=st.radio('对新解释的判断',work.VERDICTS,index=None,horizontal=True,key=k+'decision')
        comment=st.text_area('给学生的练习点评',max_chars=400,key=k+'comment')
        if st.form_submit_button('发送练习点评',type='primary'):
            act(work.review,ref,roster,decision,comment,diagnostic)
