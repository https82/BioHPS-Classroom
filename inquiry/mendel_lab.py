"""Two competing predictions for a single count. Finite-sample likelihood, not a posterior."""
from math import comb
from .models import txt, line, circle


def distribution(n, p):
    if type(n) is not int or n not in (8, 16, 24, 64) or p not in (0.5, 0.75):
        raise ValueError('不支持的样本或模型')
    return tuple(comb(n, i) * p**i * (1-p)**(n-i) for i in range(n+1))


def chance(value):
    rate = value*100
    return f'{rate:.2f}%' if rate >= .01 else f'{rate:.2e}%'


def compare(n, count):
    a, b = (distribution(n, p) for p in (.5, .75))
    if type(count) is not int or not 0 <= count <= n:
        raise ValueError('观察数不能超过总数')
    pa, pb = a[count], b[count]
    return (pa, pb, '测交' if pa > pb else '自交' if pb > pa else '两者相同')


def figure(n, count):
    curves = [distribution(n,p) for p in (.5,.75)]
    top = max(max(d) for d in curves)
    x = lambda j: round(48+470*j/n, 2)
    y = lambda v: round(198-145*v/top, 2)
    s = [txt(123,24,'测交  ·  1/2','#00766d',17),txt(386,24,'自交  ·  3/4','#6747a2',17)]
    for i in range(3):
        v=top*i/2
        s += [txt(22,y(v)+4,f'{v:.0%}',size=13),line(48,y(v),518,y(v),'#d2e3e1',1)]
    for i in range(0,n+1,n//8):
        s.append(txt(x(i),218,i,size=14))
    s += [txt(283,241,'恰好出现的高茎株数',size=14),
          line(x(count),42,x(count),198,'#b76431',1.6)]
    for j,(ps,c) in enumerate(zip(curves,('#00766d','#6747a2'))):
        for i,v in enumerate(ps):
            cx=x(i)+(1 if j else -1)*min(7,106/n)
            width=min(11,185/n)
            if v>0.000001:
                s.append(f'<rect x="{cx-width/2:.2f}" y="{y(v)}" width="{width:.2f}" height="{198-y(v):.2f}" fill="{c}" rx="1.5"/>')
            if i==count:
                s.append(circle(cx,y(v),4.5,'#fff',c))
    return ('<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="两种模型下高茎株数的概率分布" '
            'viewBox="0 0 560 254" width="100%" style="display:block;max-height:305px;background:#f5f9f8;border-radius:15px">'
            + ''.join(s) + '</svg>')


def render(k):
    import streamlit as st
    k += '_duel_'
    with st.expander('进阶挑战　看到一半高茎，能认定是测交吗？'):
        st.write('两份标签弄混了。一份来自 Aa × aa，一份来自 Aa × Aa。给定同一份计数，比较两种模型产生它的机会。')
        st.caption('虚构计数。假设完全显性、配子随机结合，各株相互独立且记录无遗漏。')
        a,b=st.columns([1,1.2])
        n=a.selectbox('总株数',[8,16,24,64],index=2,key=k+'n')
        observed=b.slider('其中高茎株数',0,n,n//2,key=k+'tall'+str(n))
        state=k+f'{n}-{observed}'
        options=('更支持测交，仍有其他可能','更支持自交，仍有其他可能','这组数字可以唯一确定亲本','两种模型给出这一计数的机会相同')
        if state not in st.session_state:
            with st.form(k+'guess'+state):
                choice=st.radio('你的预测',options,index=None,key=k+'vote'+state)
                if st.form_submit_button('锁定预测，比较两种解释'):
                    if choice is None:
                        st.warning('请选择一项，或者先调整上方计数。')
                    else:
                        st.session_state[state]=choice
                        st.rerun()
            return None
        vote=st.session_state[state]
        pa,pb,which=compare(n,observed)
        st.caption(f'你的预测　{vote}')
        st.markdown(figure(n,observed),unsafe_allow_html=True)
        st.caption('纵轴表示恰好出现对应株数的概率。竖线标出当前计数，两侧空心圆标记各模型给出的概率。')
        a,b=st.columns(2)
        a.metric(f'测交中恰有 {observed} 株高茎',chance(pa))
        b.metric(f'自交中恰有 {observed} 株高茎',chance(pb))
        correct=options[0 if pa>pb else 1 if pb>pa else 3]
        intro='预测与比较结果一致。' if vote==correct else '再看两种模型在这组数字上的取值。'
        st.write(intro+f'在{which}模型中，这个计数更常见。另一种模型给出的概率也大于零，单凭计数不能唯一确定亲本。')
        st.caption('计算方法为二项分布，P(X = k) = C(n,k) × pᵏ × (1−p)ⁿ⁻ᵏ。这里给定亲本算计数的概率，不能倒过来当成给定计数时亲本为某组合的概率。')
        if st.button('记录两种解释的比较',key=k+'save'):
            return (f'模拟汇总 · 虚构计数，高茎 {observed}/{n}。预测“{vote}”。在单基因完全显性、各株独立等假设下，'
                    f'恰好出现该计数的概率在 Aa × aa 下为 {chance(pa)}，在 Aa × Aa 下为 {chance(pb)}。')
    return None
