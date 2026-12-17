"""Optional, masked comparison of two drafts. A preference is not a learning outcome."""
from hashlib import sha256
import secrets

from .review import prompts, validate

BASE='课内迁移题'
MODEL='DeepSeek 建议'
VOTES=('更倾向甲','更倾向乙','两题都可用','两题都需改写','暂时无法区分')
CRITERIA=('能定位原解释中的疑点','需要用新证据推理','学生读得懂','避免直接泄露答案','其他或说不清')


def pair(row, diagnostic, swap):
    if type(swap)!=bool:
        raise ValueError('请重新生成题目顺序。')
    drafts=prompts(row)
    if diagnostic:
        validate(row,diagnostic)
        name=MODEL
        alternate=diagnostic['追问']
    else:
        name=next((name for name in drafts if name!=BASE),None)
        if not name:
            return None
        alternate=drafts[name]
    if ''.join(drafts[BASE].split())==''.join(alternate.split()):
        return None
    ordered=((BASE,drafts[BASE]),(name,alternate))
    return ordered[::-1] if swap else ordered


def result(row,diagnostic,ballot):
    if type(ballot)!=dict or set(ballot)!={'swap','vote','reason'}:
        raise ValueError('请核对试评记录。')
    options=pair(row,diagnostic,ballot['swap'])
    if not options or ballot['vote'] not in VOTES or ballot['reason'] not in CRITERIA:
        raise ValueError('请选择一个判断和依据。')
    pos=VOTES.index(ballot['vote'])
    return {'甲':dict(zip(('source','text'),options[0])),'乙':dict(zip(('source','text'),options[1])),
            'vote':ballot['vote'],'reason':ballot['reason'],
            'preference':options[pos][0] if pos<2 else ballot['vote']}


def render(row,diagnostic,k):
    import streamlit as st
    from .present import e
    if not diagnostic and not row['data'].get('rehearsal'):
        return None
    tag=sha256((diagnostic['追问'] if diagnostic else 'offline').encode()).hexdigest()[:10]
    key=k+'blind_'+tag
    flip=st.session_state.setdefault(key+'order',bool(secrets.randbits(1)))
    options=pair(row,diagnostic,flip)
    if not options:
        st.caption('两个版本的文字相同，本次略过比较。')
        return None
    with st.expander('比较两道追问　·　哪一道更能检验刚才的理由？',expanded=bool(diagnostic)):
        st.caption(('课内题和本次 DeepSeek 草稿各一道。' if diagnostic else
                    '两题均由课程作者预先编写，供离线练习比较方法。本次没有模型输出。')+
                   '甲乙顺序随机。先独立选择再看来源。可以跳过，判断不会自动选用题目。')
        for col,label,(_,text) in zip(st.columns(2),('甲','乙'),options):
            col.markdown('<div class="ix-record"><b>'+label+'</b>　'+e(text)+'</div>',unsafe_allow_html=True)
        ballot=st.session_state.get(key+'ballot')
        if not ballot:
            with st.form(key+'form'):
                vote=st.radio('哪道更适合这份解释？',VOTES,index=None,horizontal=True,key=key+'vote')
                reason=st.selectbox('你最看重的依据',CRITERIA,index=None,placeholder='选择一项',key=key+'reason')
                if st.form_submit_button('锁定选择并显示来源'):
                    if not vote or not reason:
                        st.warning('请选择判断和依据。')
                    else:
                        ballot=dict(swap=flip,vote=vote,reason=reason)
                        st.session_state[key+'ballot']=ballot
        if ballot:
            record=result(row,diagnostic,ballot)
            st.info(f'甲 · {record["甲"]["source"]}　 /　乙 · {record["乙"]["source"]}。你的选择为“{record["vote"]}”，依据为“{record["reason"]}”。')
            st.caption('定向发布时一并保留这次试评。这里只记录教师对这两道题的偏好，无法证明学生学得更好。')
        return ballot
