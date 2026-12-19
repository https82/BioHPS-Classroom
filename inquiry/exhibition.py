"""Responsive editorial covers for the same Streamlit views and callbacks."""
from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st


@lru_cache(maxsize=3)
def photo(name):
    image = Path(__file__).with_name(name+'.jpg').read_bytes()
    return 'url("data:image/jpeg;base64,'+b64encode(image).decode('ascii')+'")'


def feature(*, teacher=False, student='s1', count=0):
    if teacher:
        art = 'teacher_table'
        kicker, title = '教学观察　 /　 隔日独立作答', '换道题，还会解释吗？'
        note = '隔天换份材料，看学生如何独立解释。'
        action, key = '进入教师试评　 →', 'teacher_probe'
        values = dict(teacher_page='实验教学', ix_teacher='隔日独立作答',pb_demo_course='J46')
        label = '八组双卷　 ·　 教师试评'
    else:
        art = 'woodland'
        kicker, title = '今日探究　 /　 保护色', '林间寻蛾'
        note = '换一种树皮，你会先发现哪五只纸蛾？'
        action, key = '开始寻蛾　 →', 'home_moth'
        values = dict(bio_moth_demo=True, moth_learner=student)
        label = '两轮观察　 ·　 四张图　 ·　 屏幕模拟'
    st.html('<style>.st-key-bio_exhibit{--cover:'+photo(art)+'}</style>')
    with st.container(key='bio_exhibit'):
        st.html('<div class="folio-copy'+(' teaching' if teacher else '')+'"><div class="folio-index">'+
                kicker+'</div><div class="folio-name" role="heading" aria-level="1">'+title+
                '</div><div class="folio-question">'+note+'</div></div>')
        st.button(action, key=key, on_click=st.session_state.update, args=(values,), type='primary')
        st.html('<div class="folio-legend">'+label+'</div>')


def shelves(title, hint, tiles, teacher=False):
    """Each photograph is a single native button, with a keyboard focus target."""
    st.html('<div class="folios-title"><b>'+escape(title)+'</b><span>'+escape(hint)+'</span></div>')
    st.html('<style>.st-key-folio_shelves{--plates:'+photo('collection')+'}</style>')
    with st.container(key='folio_shelves'):
        for i, (col, tile) in enumerate(zip(st.columns(3,gap='medium'),tiles)):
            label, tag, key, handler, args = tile
            with col:
                with st.container(key='plate_'+str(i)):
                    st.html('<span class="plate-index">0'+str(i+1)+'　 /　 '+escape(tag)+'</span>')
                    st.button(label+'　→', key=key, on_click=handler, args=args, width='stretch')


def lab_banner(stage,total,models,done):
    st.html('<div class="folios-lab" style=\'--cover:'+photo('teacher_table')+'\'>'
            '<div class="folio-index">'+escape(stage)+'生物　 /　 实验中心</div>'
            '<div class="folio-name">今天想验证什么？</div>'
            f'<div class="folio-question">{total} 项任务　·　{models} 项可调模型　·　已提交 {done} 项</div></div>')
