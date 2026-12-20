"""Illustrations for the public demonstration, always derived from lesson values."""
from base64 import b64encode
from functools import lru_cache
from html import escape

from .catalog import lessons


def _img(drawing, desc):
    encoded = b64encode(drawing.encode('utf-8')).decode('ascii')
    return f'<img alt="{escape(desc)}" src="data:image/svg+xml;base64,{encoded}">'


# Locations are illustrative, never used as measurements. Each rosette stands for one plant.
PLACEMENT = (
    ((24,25),(70,50),(37,74)),
    ((19,20),(54,20),(81,32),(35,43),(62,54),(20,74),(46,83),(78,79)),
    ((17,20),(48,16),(76,21),(32,39),(61,40),(84,54),(16,64),(46,62),(35,84),(71,80)),
)


def plot_svg(index, count):
    if len(PLACEMENT[index]) != count:
        raise ValueError('样方数值变化，请更新图例。')
    layers = []
    for i, (x,y) in enumerate(PLACEMENT[index]):
        angle = (i * 13 + index * 29) % 60
        size = (94,108,92,103,90)[(i+index)%5] / 100
        layers.append(f'<use href="#plant" x="0" y="0" transform="translate({x} {y}) rotate({angle}) scale({size})"/>')
    leaves = ''.join(
        f'<use href="#leaf" transform="rotate({a}) scale({s})"/>'
        for a,s in ((0,1),(60,.83),(133,.94),(190,.85),(245,1),(302,.88)))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
    <defs>
      <pattern id="grid" width="23" height="23" x="4" y="4" patternUnits="userSpaceOnUse">
        <rect width="23" height="23" fill="#e6ebd8"/><path d="M0 23V0H23" fill="none" stroke="#bbc7aa" stroke-width=".85"/>
        <circle cx="6" cy="18" r=".7" fill="#c8cdb7"/><circle cx="19" cy="7" r=".6" fill="#c8cdb7"/>
      </pattern>
      <linearGradient id="blade" x1="0" y1="1" x2=".5" y2="0">
        <stop stop-color="#0b4938"/><stop offset=".63" stop-color="#58834f"/><stop offset="1" stop-color="#96a653"/>
      </linearGradient>
      <g id="leaf"><path d="M0 0Q-7-7.3 0-12Q6-7 0 0" fill="url(#blade)" stroke="#235640" stroke-width=".55"/>
        <path d="M0 0V-10" stroke="#dbe9ac" stroke-width=".65"/></g>
      <g id="plant">{leaves}<circle r="1.5" fill="#ffcb68"/></g>
    </defs>
    <rect x="4" y="4" width="92" height="92" rx="3" fill="url(#grid)" stroke="#7d8e72" stroke-width=".7"/>
    <path d="M2 13V2H13M87 2H98V13M98 87V98H87M13 98H2V87" fill="none" stroke="#907041" stroke-width="1.7"/>
    {''.join(layers)}</svg>"""


@lru_cache(maxsize=1)
def plots():
    pieces = []
    for i,(label,count) in enumerate(zip('甲乙丙',lessons()['H24'].values)):
        image = _img(plot_svg(i,count),'')
        pieces.append(f'<div>{image}<span>{label}　<b>{count}</b> 株</span></div>')
    return '<div class="proof-plots" role="group" aria-label="车前草样方计数示意，每格一平方米">' + ''.join(pieces) + '</div>'


def evidence_art(code):
    if code == 'H24':
        return plots()
    if code == 'J01':
        pieces=[]
        for n in lessons()[code].values:
            ruler=''.join(f'<path d="M{8+84*i/n:.2f} 48v{15 if i%5==0 else 10}"/>' for i in range(int(n)+1))
            drawing=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
              <circle cx="50" cy="50" r="48" stroke="#d9c493" stroke-width="2" fill="#0c302a"/>
              <circle cx="50" cy="50" r="42" fill="#e8f2df"/>
              <path d="M8 48H92" stroke="#153b31"/><g stroke="#153b31" stroke-width="1.15">{ruler}</g></svg>'''
            pieces.append(f'<div>{_img(drawing,"")}<span><b>{n}</b> 格</span></div>')
        return '<div class="proof-plots">' + ''.join(pieces) + '</div>'
    return ('<div class="proof-cross"><b>Aa</b><i>×</i><b>aa</b></div>'
            '<div class="proof-cross-label">高茎与矮茎　·　测交</div>')


def invitation():
    """Surface a working comparison on the home page instead of burying it in an expander."""
    import streamlit as st
    with st.container(key='proof_invite'):
        st.html('<div class="proof-intro"><div class="proof-copy">'
                '<div class="proof-brow">AI 辅助教学　 /　 虚构课堂</div>'
                '<div class="proof-head" role="heading" aria-level="2">都算出平均 7 株，该追问谁？</div>'
                '<div class="proof-deck">对照两份解释，核查引用，再决定如何追问。</div></div>'
                + plots() + '</div>')
        st.button('进入互动试讲　→', key='open_trial', type='primary',
                  on_click=st.session_state.update,args=({'bio_showcase':True},))
