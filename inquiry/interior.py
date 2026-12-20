"""Chapter openings and reading furniture for the public classroom."""
from base64 import b64encode
from html import escape
from pathlib import Path
import streamlit as st

from .exhibition import photo

# Grid positions in the photographic plate. Colour is independent of image load.
SCENES = {
    'course': (0, '#103c2b', False),
    'ask':    (1, '#083541', False),
    'quiz':   (2, '#f4e8d3', True),
    'hps':    (3, '#f3e7ce', True),
    'record': (4, '#0c383a', False),
    'lab':    (5, '#073934', False),
    'tasks':  (6, '#efe0c5', True),
    'prep':   (7, '#f4ead4', True),
    'review': (8, '#0d392f', False),
}

STUDENT = {'course': '课程学习', 'labs': '实验中心', 'ask': 'AI学习助手',
           'quiz': '章节练习', 'hps': '科学探究', 'record': '学习档案'}
TEACHER = {'review': '实验教学', 'tasks': '课后问题与任务', 'prep': '备课与PPT'}
ROUTE = {title: ('lab' if code == 'labs' else code) for code, title in {**STUDENT, **TEACHER}.items()}


def styles():
    # Read CSS at render time so that a running installation picks up design changes.
    files = ('interior', 'reading', 'rooms', 'faculty')
    return '\n'.join(path.read_text(encoding='utf-8') for name in files
                     if (path := Path(__file__).with_name(name + '.css')).is_file())


def cover(scene, title, lead, label):
    n, color, paper = SCENES[scene]
    kind = ' paper' if paper else ''
    art = photo('specimens')
    legacy = ' folios-lab' if scene == 'lab' else ''
    st.html(f'<div class="volume{kind}{legacy}" data-volume="{scene}" '
            f"style='--scene:{color};--plate:{art};--plate-x:{(n%3)*50}%;--plate-y:{(n//3)*50}%'>"
            '<div class="volume-art" aria-hidden="true"></div><div class="volume-text">'
            f'<div class="volume-caption">{escape(label)}</div>'
            f'<div class="volume-title" role="heading" aria-level="1">{escape(title)}</div>'
            f'<div class="volume-lead">{escape(lead)}</div></div></div>')


def section(number, title, hint=''):
    st.html('<div class="chapter-line" role="heading" aria-level="2">'
            f'<i>{escape(str(number))}</i><b>{escape(title)}</b><span>{escape(hint)}</span></div>')


def note(tag, body):
    st.html(f'<div class="chapter-note"><b>{escape(tag)}</b><div>{escape(body)}</div></div>')


def question_art(index, senior):
    """Small ink drawings paired with starter prompts, deliberately independent of the text."""
    paths = [
        # Whale flukes and a surfacing back
        'M5 25Q22 9 42 22Q57 31 59 14Q52 13 51 6Q58 6 62 12Q66 5 74 6Q73 14 64 16'
        'Q63 39 32 37Q12 36 5 25ZM6 26Q19 30 26 24M34 30Q43 41 53 32M15 22L16 22M9 39Q17 43 25 40M27 12Q26 4 19 4M30 12Q32 5 37 6',
        # Two adjoining plant cells
        'M9 14L24 4L42 13L42 32L25 42L9 34ZM42 13L58 5L71 14V33L55 41L42 32M15 17L24 10L36 17L36 29L25 36L15 30Z'
        'M23 23a4 4 0 1 0 8 0a4 4 0 1 0 -8 0M50 24a6 6 0 1 0 12 0a6 6 0 1 0 -12 0M59 12L65 16M50 32L54 35',
        # Cotyledons
        'M12 39Q32 33 48 38T72 38M38 37Q41 22 29 15M36 22Q17 28 11 7Q35 5 36 22ZM38 29Q47 15 56 12'
        'M45 20Q47 1 69 5Q62 25 45 20ZM30 37L24 42M46 38L50 42',
        # Pea pod
        'M7 36Q26 11 62 10Q67 30 39 36Q25 40 7 36ZM61 10Q71 12 70 5Q66 2 65 6M14 33Q33 17 60 13'
        'M22 30a4 4 0 1 0 8 0a4 4 0 1 0 -8 0M33 25a5 5 0 1 0 10 0a5 5 0 1 0 -10 0M46 20a5 5 0 1 0 10 0a5 5 0 1 0 -10 0',
        # Chromosomes
        'M18 7C18 21 36 23 36 37M36 7C36 21 18 23 18 37M48 12C48 24 61 21 61 33M61 12C61 24 48 21 48 33'
        'M7 23H12M68 23H73M24 22H30M52 22H57',
        # Sun and leaf
        'M10 16a8 8 0 1 0 16 0a8 8 0 1 0 -16 0M18 2V4M18 28V30M4 16H6M30 16H32M8 6L10 8M26 24L28 26M28 6L26 8M10 24L8 26'
        'M36 34Q27 10 69 8Q65 41 36 34L28 41M36 34L59 16M45 27L45 20M51 22L58 23',
    ]
    path = paths[index + 3*int(senior)]
    name = (('遗传推理','比较辨析','科学史') if senior else ('动物分类','结构层次','实验设计'))[index]
    color = ('#226171', '#855526', '#365b43')[index]
    icon = (f'<svg xmlns="http://www.w3.org/2000/svg" width="80" height="46" viewBox="0 0 80 46" '
            f'fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" '
            f'stroke-linejoin="round"><path d="{path}"/></svg>')
    src = b64encode(icon.encode()).decode()
    st.html(f'<div class="ink-prompt"><img alt="" src="data:image/svg+xml;base64,{src}"><span>{name}</span></div>')


def quiz_heading(item, pos, pool, student):
    history = [st.session_state.get(f'quiz_feedback_{student}_{q["id"]}') for q in pool]
    # Display attempted count separately from the position so skipping a question never
    # earns progress. Do not use old question results from another user or chapter.
    seen = sum(bool(row) for row in history)
    states = [('correct' if row['correct'] else 'retry') if row else '' for row in history]
    marks = ''.join(f'<i class="{state}{" current" if i == pos else ""}"></i>'
                    for i, state in enumerate(states))
    st.html(f'<div class="quiz-folio"><div class="quiz-meta"><b>第 {pos+1} / {len(pool)} 题</b>'
            f'<span>{escape(item["type"])}</span><em>本次已答 {seen} 题</em></div>'
            f'<div class="quiz-track" aria-hidden="true">{marks}</div>'
            '<div class="quiz-question" role="heading" aria-level="2">'
            f'{escape(item["question"])}</div></div>')
