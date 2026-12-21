"""Short, learner-chosen notes and a keypad for building one's own expression."""
import streamlit as st


def pick_note(label, choices, key, prompt, limit, *, multiline=False):
    """Leave every choice blank until selected. Preserve provenance in all exports."""
    choice=st.pills(label,choices,key=key+'pick')
    with st.expander('自己写（优先采用）'):
        field=st.text_area if multiline else st.text_input
        written=field(prompt,max_chars=limit,key=key)
    return written.strip() or ('【点选】'+choice if choice else '')


def edit_expression(key, sign):
    current=st.session_state.get(key,'')
    if sign=='退格':
        current=current[:-1]
    elif sign=='清空':
        current=''
    elif len(current+sign)<=90:
        current+=sign
    st.session_state[key]=current


# These symbols cover all current source expressions. The pad never sees the
# expected operation, answer, or variables used in the reference expression.
OPS=('+','−','×','÷','(',')')
DIGITS=('1','2','3','4','5','6','7','8','9','0','.','100')


def keypad(key, letters, previous):
    target=key+'input'
    if target not in st.session_state:
        st.session_state[target]=previous
    st.text_input('我的算式',max_chars=90,key=target,placeholder='点下方按键，也能直接输入')
    st.html("""<style>
    body [data-testid=stMainBlockContainer] [data-testid=stHorizontalBlock][class*=st-key-arcPad]{
      display:grid!important;grid-template-columns:repeat(6,minmax(0,1fr))!important;
      gap:5px!important;flex-direction:row!important}
    body [data-testid=stMainBlockContainer] [data-testid=stHorizontalBlock][class*=st-key-arcPad]>div{
      min-width:0!important;width:100%!important;flex:none!important}
    body [data-testid=stMainBlockContainer] [class*=st-key-arcPad] button{
      width:100%!important;padding:2px!important;min-width:0!important;min-height:40px!important}
    body [data-testid=stMainBlockContainer] [class*=st-key-arcPad] button p{
      font-weight:600!important;white-space:nowrap!important}
    body [data-testid=stMainBlockContainer] .st-key-arcPadVars button{
      background:#e6f0e8!important;color:#15513d!important}
    body [data-testid=stMainBlockContainer] .st-key-arcPadVars button:hover{background:#d4e6d8!important}
    </style>""")
    def row(name,symbols):
        with st.container(key='arcPad'+name,horizontal=True):
            for index,x in enumerate(symbols):
                st.button(x,key=key+'pad'+name+str(index),on_click=edit_expression,args=(target,x),width='stretch')
    row('Vars',tuple(letters)+('退格','清空'))
    row('Ops',OPS)
    with st.expander('数字与小数点'):
        row('Digits',DIGITS)
    return st.session_state[target]
