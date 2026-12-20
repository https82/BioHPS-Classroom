"""Deliberately change one reference. The very same verifier runs at generation and publication."""
from .review import validate

CASES=('引用与原文相符','把学生原话换掉','换成不存在的编号','把另一条材料放在同一编号下','保留真引文，故意把理由写错')

def simulated_suggestion(row,case):
    d=row['data']
    first,second=d['evidence'][:2]
    obj={'id':row['id'],'version':row['version'],'model':'校验测试 · 人工样例',
         '原句':d['explanation'],'证据号':d['evidence_numbers'][0],
         '证据原文':first,'判读':'还需追问','理由':'请核对引用材料能否支持这句话中的全部推断。',
         '追问':'这条证据能支持你解释中的哪一部分？'}
    if case==1:obj['原句']='每次都能严格符合我的预期。'
    if case==2:obj['证据号']=99
    if case==3:obj['证据原文']=second
    if case==4:obj['理由']='学生选对一次就证明以后永远不会再出错。'
    return obj


def check(row,obj):
    # Do not duplicate or simplify the checks used to accept an actual suggestion.
    try:
        validate(row,obj)
    except ValueError as exc:
        return str(exc)
    return ''


def render(row,k):
    import streamlit as st
    from html import escape as esc
    with st.container(key='proof_lab'):
        info,controls=st.columns([1.28,1],vertical_alignment='center')
        with controls:
            case=st.selectbox('挑一个测试条件',list(range(len(CASES))),index=3,
                              format_func=CASES.__getitem__,key=k+'tamper')
        obj=simulated_suggestion(row,case)
        d=row['data']
        fault=check(row,obj)
        reference=f'#{d["evidence_numbers"][0]}　{d["evidence"][0]}'
        quote=f'#{obj["证据号"]}　{obj["证据原文"]}'
        if case==1:
            reference,quote=d['explanation'],obj['原句']
        label='学生原话' if case==1 else '学生所引材料'
        status='已拦下' if fault else '引文核验通过'
        verdict=(fault if fault else
                 '引用真实，推理仍然错误。一次作答不能证明长期掌握，最终由教师判断。'
                 if case==4 else '原句与材料都能找到。理由和追问是否合适，还要由教师判断。')
        tone='block' if fault else 'inspect' if case==4 else 'ok'
        with info:
            summary = ('学生原话不符' if case==1 else '编号或原文不符') if fault else '需要检查推理' if case==4 else '引文相符'
            st.html(f'<div class="sc-h2">核对建议中的引文<span class="sc-chip {tone}">{summary}</span></div>'
                    '<div class="sc-note">人工样例 · 使用发布前的核验规则，不调用模型。</div>')
        st.markdown('<div class="sc-audit '+tone+'"><div class="sc-audit-pair"><div><b>'+label+
                    '</b><p>'+esc(reference)+'</p></div><div><b>建议中的引文</b><p>'+esc(quote)+'</p></div></div>'
                    '<div class="sc-reason"><b>建议的理由</b>'+esc(obj['理由'])+'</div>'
                    '<div class="sc-verdict"><b>'+status+'</b><span>'+esc(verdict)+'</span></div></div>',
                    unsafe_allow_html=True)
        with st.expander('自己改一句，看看能否通过'):
            st.caption('仅用于本页核对。请只使用虚构内容，不要填写姓名等个人信息。')
            baseline=simulated_suggestion(row,0)
            with st.form(k+'custom_check'):
                proposed=st.text_area('尝试改动学生原句',value=baseline['原句'],max_chars=160,
                                      key=k+'custom_quote',height=92)
                if st.form_submit_button('核对这句话'):
                    message=check(row,dict(baseline,原句=proposed))
                    if message:
                        st.warning('未通过　'+message)
                    else:
                        st.success('能找到相符的原句。引文核验不评价推理。')
