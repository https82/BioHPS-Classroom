"""A student's explicit selections, kept separate from independently written answers."""
from .models import SPECS


def questions(lab, row, indices):
    numbers = [i+1 for i in indices]
    snaps = {s['number']: s['controls'] for s in row['data'].get('snapshots',())}
    if len(numbers)==2 and all(n in snaps for n in numbers):
        x,y=numbers
        if lab.id in SPECS and len(SPECS[lab.id][1])>1:
            labels=tuple(d.label for d in SPECS[lab.id][1])
            return (f'#{x} 和 #{y} 改了什么？',labels+('改了多项','设置相同'))
    if len(numbers)==2 and lab.values and all(n<=3 for n in numbers):
        x,y=numbers
        return ('比较'+lab.unit, (f'#{x} 较大',f'#{y} 较大','一样大','不能直接比'))
    return ('这些证据之间的关系',('支持同一说法','结果有差异','不能直接比','还看不出来'))


_LIMITS={
    'J01':('换目镜的结果','标本实际大小','是否更清晰'),
    'J24':('光更强会怎样','完全无二氧化碳时','另一种植物的表现'),
    'H10':('光更强会怎样','换温度会怎样','其他植物的表现'),
    'H16':('下一次的株数','其他亲本的结果','更大样本的比例'),
    'H24':('每个位置的密度','其他草地的密度','换个季节的结果'),
    'J21':('换一种种子','更高温度下的结果','实际萌发率'),
    'J46':('野外生存率','其他背景的结果','更多轮的结果'),
    'H18':('野外生存率','不同环境下的结果','更多代的变化'),
    'J34':('真实肺容量','运动时的变化','其他人的情况'),
}
_BY_KIND={
    '调查':('更大范围的情况','换个时间的结果','造成差异的原因'),
    '观察':('其他样本的情况','变化原因','长期变化'),
    '评议':('能否推广','是否存在因果关系','其他解释'),
    '建模':('现实中的结果','换条件的结果','其他模型的结果'),
    '对照':('未测过的条件','其他对象的结果','是否还有别的原因'),
}


def limits(lab):
    return _LIMITS.get(lab.id,_BY_KIND[lab.kind])+('暂不确定',)


def validate(lab,row,indices,picks,allow_empty=False):
    question,options=questions(lab,row,indices)
    if not isinstance(picks,dict) or set(picks)!={'observation','limit'}:
        raise ValueError('请重新点选观察和局限。')
    a,b=picks['observation'],picks['limit']
    if a not in options and not (allow_empty and a is None):
        raise ValueError('请点选一个观察结果。')
    if b not in limits(lab) and not (allow_empty and b is None):
        raise ValueError('请选择还不能确定的内容。')
    return question


def fields(lab,row,indices,picks):
    q=validate(lab,row,indices,picks)
    # No causal explanation, evaluation or fluent prose is supplied for the learner.
    return '【点选】'+q+'　'+picks['observation'], '【点选】还不能确定　'+picks['limit']


def report(lab,row,k,sid,material,answer,act):
    import streamlit as st
    from . import records as db,bench
    s=st.session_state
    d=row['data']
    pool=db.pool(row)
    draft=d.get('draft',{})
    saved=draft.get('indices',[])
    if d.get('studio_draft'):
        st.warning('自主研究还没完成。现在交报告，老师看不到这部分。')
    if d.get('studio'):
        st.caption('已附上自主研究记录。')
    if draft:
        st.caption('已保存草稿，尚未提交。')
    bench.references(k,d.get('snapshots',[]),pool,saved,material,lab.id)
    with st.container(key='ob_finish',border=True):
        selected=st.multiselect('引用证据',list(range(len(pool))),default=None if k+'evidence' in s else saved,
            format_func=lambda i:bench.short_label(pool,i),key=k+'evidence',max_selections=5,
            placeholder='选 2 到 5 条，或用上方按钮',label_visibility='collapsed')
        if selected:
            if lab.values and len(selected)>=2 and max(selected)<len(lab.values):
                from html import escape
                readings=''.join(f'<b>#{i+1}　{lab.values[i]}</b>' for i in selected)
                st.html(f'<div class="lt-facts"><span>{escape(lab.unit)}</span>{readings}</div>')
            with st.expander('查看原文　·　'+str(len(selected))+' 条'):
                bench.preview(pool,selected)
        choice=answer(lab,'现在你怎样判断？',k+'post',draft.get('choice'))
        modes=['点选作答','自己写']
        draft_mode=modes[0] if draft.get('picks') or not draft else modes[1]
        fast,write=st.tabs(modes,default=draft_mode,key=k+'answer_mode',on_change='rerun')
        with fast:
            saved_picks=(draft.get('picks') or {}) if saved==selected else {}
            question,options=questions(lab,row,selected)
            signature='_'.join(str(i) for i in selected)
            if len(selected)<2:
                if selected:st.caption('还差一条证据。')
                finding=limit=None
            else:
                finding=st.pills(question,options,default=saved_picks.get('observation'),
                                 key=k+'noticed_'+signature)
                limit=st.pills('还不能确定什么？',limits(lab),default=saved_picks.get('limit'),
                               key=k+'unknown_'+signature)
            picks={'observation':finding,'limit':limit}
            with st.container(horizontal=True,vertical_alignment='center',key='light_send'):
                send_fast=st.button('提交点选报告',key=k+'quick_send',type='primary')
                save_fast=st.button('存草稿',key=k+'quick_save')
            st.caption('老师会看到「点选」标记。')
            if send_fast:
                if len(selected)<2:st.warning('请先选至少两条证据。')
                elif choice is None:st.warning('请选择你现在的判断。')
                elif finding is None:st.warning('请点选观察结果。')
                elif limit is None:st.warning('请点选还不能确定的内容。')
                else:act(db.conclude,sid,row['id'],selected,choice,'','',picks)
            if save_fast:
                act(db.save_draft,sid,row['id'],selected,choice,'','',picks)
        with write:
            explanation=st.text_area('引用上面的现象或数字，解释它们怎样支持你的判断。',
                                     placeholder='用一句话说说依据',value=draft.get('explanation',''),
                                     max_chars=600,key=k+'analysis')
            boundary=st.text_input('这些证据还不能说明什么？',value=draft.get('boundary',''),
                                   max_chars=360,key=k+'limit',placeholder='写一条局限')
            with st.container(horizontal=True):
                send=st.button('提交探究报告',key=k+'send',type='primary')
                save=st.button('保存草稿，下次继续', key=k+'save')
            if save:act(db.save_draft,sid,row['id'],selected,choice,explanation,boundary)
            if send:
                if len(selected)<2:st.warning('请先选至少两条证据。')
                elif choice is None:st.warning('请选择你现在的判断。')
                elif not explanation.strip():st.warning('请写一句判断依据，或切换到「点选作答」。')
                elif not boundary.strip():st.warning('请补填「这些证据还不能说明什么？」。')
                else:act(db.conclude,sid,row['id'],selected,choice,explanation,boundary)
