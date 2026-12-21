"""The live and saved instruments use the same control and comparison logic."""
import streamlit as st
from .models import SPECS, compute
from .observation import changes, controls, esc, plates, reading, picture, styles, combine


def install():
    st.html('<style>'+styles()+'</style>')


def _apply(k, values):
    for i,value in enumerate(values):
        st.session_state[k+'dial'+str(i)] = value


def _control(d, key, initial):
    if key not in st.session_state:
        st.session_state[key]=initial
    if type(d.default)==int and len(d.options)>5 and len(set(y-x for x,y in zip(d.options,d.options[1:])))==1:
        return st.slider(d.label,d.options[0],d.options[-1],step=d.options[1]-d.options[0],key=key)
    return st.selectbox(d.label,d.options,key=key)


def _card(code, k, base, initial, *, practice=False):
    dials = SPECS[code][1]
    with st.container(key='ob_controls'):
        columns=st.columns(len(dials))
        values=[]
        for i,(col,dial) in enumerate(zip(columns,dials)):
            with col:
                values.append(_control(dial,k+'dial'+str(i),initial[i]))
    current = controls(code,values)
    frame,_ = compute(code,values)
    views = []
    if base:
        title = '参照组' if practice else '已存观察 #'+str(base['number'])
        views.append((title,base['controls'],reading(code,base)[0]))
    views.append(('当前设置' if practice else '当前观察', current,frame))
    st.html(plates(code,views))
    if base:
        delta = changes(base['controls'],current)
        if len(delta)>1:
            with st.container(horizontal=True,key='ob_isolate'):
                for label in delta:
                    fixed = [current[d.label] if d.label==label else base['controls'][d.label] for d in dials]
                    st.button('只改'+label,key=k+'isolate'+label,on_click=_apply,args=(k,fixed))
    return values,frame


def instrument(code,k,history):
    _,dials,_=SPECS[code]
    with st.container(key='ix_instrument'):
        base=None
        if history:
            if len(history)>1:
                labels=[item['number'] for item in history]
                selected=st.selectbox('左侧参照记录',labels,format_func=lambda n:f'观察 #{n}',
                                      key=k+'base')
                base=history[labels.index(selected)]
            else:
                base=history[0]
        else:
            st.html('<div class="ob-kicker">先记一次，再改一项。</div>')
        values,frame=_card(code,k,base,[d.default for d in dials])
        with st.container(horizontal=True,vertical_alignment='center',key='ob_live_actions'):
            pin=st.button('记入本轮观察',key=k+'pin',type='primary')
            if base:
                st.button('还原参照设置',key=k+'restore',on_click=_apply,
                          args=(k,[base['controls'][d.label] for d in dials]))
            if history:
                st.caption(f'已存 {len(history)} 次模型观察，最新记录 #{history[-1]["number"]}')
        with st.expander('模型怎样计算？'):
            st.write(frame.principle)
            st.caption('下方三份教学材料相互独立。调整模型不会改写原始材料。')
    return values if pin else None


def _include(k, numbers, pool_size, saved):
    key=k+'evidence'
    s=st.session_state
    try:
        s[key] = combine(s.get(key,saved),numbers,pool_size)
    except ValueError as error:
        s[k+'notice']=str(error)


def references(k,history,pool,saved,material,code):
    """Add citations explicitly. Keep text and any previous evidence selection intact."""
    keys=[h['number'] for h in history]
    present=set(st.session_state.get(k+'evidence',saved))
    with st.container(key='ob_citations'):
        if len(keys)>=2:
            revisit=st.expander('回看或更换观察')
            left,right=revisit.columns(2)
            a=left.selectbox('观察甲',keys,index=len(keys)-2,key=k+'left'+str(len(keys)),
                             format_func=lambda n:f'观察 #{n}')
            options=[n for n in keys if n!=a]
            b=right.selectbox('观察乙',options,index=len(options)-1,key=k+'right'+str(len(keys))+'_'+str(a),
                              format_func=lambda n:f'观察 #{n}')
            revisit.html(picture(code,[history[keys.index(n)] for n in (a,b)]))
        with st.container(horizontal=True,key='ob_add',vertical_alignment='center'):
            if not present:
                st.caption('先选两条证据')
            if len(keys)>=2:
                st.button(f'引用观察 #{a} 和 #{b}',key=k+'cite',on_click=_include,
                          args=(k,(a,b),len(pool),saved))
            x,y=[i+1 for i in material]
            if not set(material)<=present:
                st.button(f'引用材料 #{x} 和 #{y}',key=k+'cite_material',on_click=_include,
                          args=(k,(x,y),len(pool),saved))
        if k+'notice' in st.session_state:
            st.warning(st.session_state.pop(k+'notice'))


def short_label(pool,i):
    title=pool[i].split(' ｜ ')[0].split(' · ',1)[0] if i<3 else pool[i].split(' ｜ ')[0]
    if i>=3 and title.startswith('模拟 · '):
        title=pool[i].split(' → ')[-1]
    if len(title)>22:title=title[:21]+'…'
    return f'#{i+1} · '+title


def preview(pool,selected):
    if not selected:
        return
    items=''.join(f'<div><b>#{i+1}</b><span>{esc(pool[i])}</span></div>' for i in selected)
    st.html('<div class="ob-refs">'+items+'</div>')
