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

def render(row,k):
    import streamlit as st
    with st.expander('当场验一验　·　引用编错了，能拦住吗？'):
        st.caption('以下五组为人工测试，调用发布前的同一套校验程序。本项不请求模型，不发布题目。')
        case=st.selectbox('挑一个测试条件',list(range(len(CASES))),format_func=CASES.__getitem__,key=k+'tamper')
        obj=simulated_suggestion(row,case)
        st.write(f'待核原句　{obj["原句"]}')
        st.write(f'待核证据 #{obj["证据号"]}　{obj["证据原文"]}')
        st.write('待核理由　'+obj['理由'])
        try:
            validate(row,obj)
        except ValueError as exc:
            st.warning('已拦下　'+str(exc))
        else:
            st.success('两处引文均存在。仍须教师复核。')
            if case==4:
                st.warning('引用真实，推理仍然错误。一次作答无法保证长期掌握。即使核验通过，系统也不会自动发题或评分。')
        st.caption('本次实际引用的编号　'+'、'.join(map(str,row['data']['evidence_numbers'])))
