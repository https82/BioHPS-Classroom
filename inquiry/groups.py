"""Teacher chooses recipients after checking their own reasons. No automatic grouping or grading."""
import hashlib

from . import records as db
from .catalog import lessons
from .review import SCAFFOLDS, observations
from .present import e


def candidates(rows):
    latest={}
    for row in rows:
        code=row['lesson']
        if (row['step'] not in (2,3,4,5) or code not in lessons() or row['version']!=lessons()[code].version
                or not row['data'].get('submitted')):
            continue
        key=(code,row['student'])
        if key not in latest or latest[key]['id']<row['id']:
            latest[key]=row
    return sorted((r for r in latest.values() if r['step']==2),key=lambda r:r['id'])


def common_prompts(code):
    return {'课内迁移题':lessons()[code].transfer,**dict(SCAFFOLDS.get(code,())),'教师自拟':''}


def publish(code, ids, roster, draft, origin):
    if not ids or len(ids)>60 or any(type(ref)!=int for ref in ids) or len(set(ids))!=len(ids):
        raise ValueError('请选择 1 至 60 份不同的报告。')
    prompt=db._text(draft,400)
    if code not in lessons() or origin not in common_prompts(code):
        raise ValueError('请核对课题和追问角度。')
    with db.database() as con:
        con.execute('BEGIN IMMEDIATE')
        pending=[]
        people=set()
        for ref in ids:
            row=db._select(con,ref)
            lab=db._check(row,2)
            person=row['student']
            if lab.id!=code or person not in roster or person in people or not row['data'].get('submitted'):
                raise ValueError('请核对课题、名单及所选报告。本轮没有发布。')
            newer=con.execute('SELECT 1 FROM inquiry_reports WHERE student=? AND lesson=? AND version=? '
                              'AND id>? AND step BETWEEN 2 AND 5 LIMIT 1',(person,code,row['version'],ref)).fetchone()
            if newer:
                raise ValueError('有学生已交新一轮报告。请刷新名单重选，本轮没有发布。')
            people.add(person)
            pending.append(row)
        stamp=db._now()
        for row in pending:
            initial=common_prompts(code)[origin]
            trace={'origin':origin,'changed':bool(initial and initial!=prompt),'group':True}
            if initial:
                trace['draft']=initial
            db._save(con,row,3,prompt=prompt,decision='还需追问',suggestion={},prompt_trace=trace,published=stamp)
        return len(pending)


def render(rows,roster):
    import streamlit as st
    items=candidates(rows)
    st.markdown('#### 分组追问')
    st.caption('先筛选同一课的原答，再为需要同一个问题的学生发题。每人只显示本课最新已交且待复核的报告，旧轮仍可单独复核。')
    message=st.session_state.pop('ix_group_done',None)
    if message:
        st.success(message)
    if not items:
        st.info('暂无可分组的报告。待评价的迁移回答请到“报告复核”逐份查看。')
        return
    labs=lessons()
    codes=list(dict.fromkeys(r['lesson'] for r in items))
    code=st.selectbox('选择待复核课题',codes,format_func=lambda c:c+'　'+labs[c].title,key='ix_group_code')
    active=[r for r in items if r['lesson']==code]
    lab=labs[code]
    st.write(lab.question)
    with st.expander('核对课内参考与局限'):
        st.write(lab.explanation)
        st.caption(lab.limitation)
    labels=['全部待复核','选项与参考一致','选项与参考不同','还不能判断','有记录需核对']
    hint={r['id']:observations(r) for r in active}
    pools=[active]+[[r for r in active if r['data']['post']==i] for i in range(3)]+[[r for r in active if hint[r['id']]]]
    options={f'{name}（{len(group)}）':group for name,group in zip(labels,pools) if group}
    choice=st.selectbox('先看哪一组？',list(options),key='ix_group_filter_'+code)
    group=options[choice]
    keys={r['id']:r for r in group}
    def name(ref):
        return f'{roster[keys[ref]["student"]]}　#{ref}'
    # Include every visible report ID in the selection key to discard stale checkboxes.
    sig=hashlib.sha256((choice+str(list(keys))).encode()).hexdigest()[:12]
    key='ix_group_'+code+'_'+sig
    st.caption('选项相同仍可能理由不同。请按解释逐人勾选，不会自动给学生下结论。')
    st.dataframe([{'报告':name(r['id']),'学生解释':r['data']['explanation'],'结论局限':r['data']['boundary'],
                   '引证编号':'、'.join(map(str,r['data'].get('evidence_numbers',[])))} for r in group],
                 hide_index=True,width='stretch')
    selected=st.multiselect('选择需要同一追问的报告',list(keys),format_func=name,key=key+'refs')
    if not selected:
        return
    st.markdown('**发题前核对原答**')
    for ref in selected:
        r=keys[ref]
        d=r['data']
        st.markdown('<div class="ix-record"><b>'+e(name(ref))+'</b>　'+e(d['final'])+'<br>'+e(d['explanation'])+
                    '<br>局限　'+e(d['boundary'])+'</div>',unsafe_allow_html=True)
        for flag in hint[ref]:
            st.caption(flag)
        with st.expander('核对 '+name(ref)+' 的引证'):
            for n,t in zip(d.get('evidence_numbers',()),d['evidence']):
                st.text(f'{n}　{t}')
    choices=common_prompts(code)
    source=st.selectbox('共同追问的角度',list(choices),key=key+'angle')
    version=hashlib.sha256((str(selected)+source).encode()).hexdigest()[:12]
    with st.form(key+'send'+version):
        question=st.text_area('共同问题',choices[source],max_chars=400,key=key+version+'prompt')
        st.caption('分别发送给　'+'、'.join(name(ref) for ref in selected)+'。每人仅看到自己的问题。')
        checked=st.checkbox('已逐份查看解释，确认这些学生都需要这道追问',key=key+version+'agree')
        if st.form_submit_button(f'向 {len(selected)} 人分别发出追问',type='primary'):
            if not checked:
                st.warning('请先核对所选报告。')
                return
            try:
                count=publish(code,selected,roster,question,source)
            except ValueError as ex:
                st.warning(str(ex))
                return
            st.session_state['ix_group_done']=f'{code} 已向 {count} 人分别发出追问。复测后请逐份评价。'
            st.rerun()
