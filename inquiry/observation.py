"""A pair of model readings for the live instrument, report and offline export."""
from base64 import b64encode
from html import escape
from pathlib import Path

from .models import compute, SPECS
from .catalog import lessons


def styles():
    return Path(__file__).with_name('bench.css').read_text(encoding='utf-8')


def esc(value):
    return escape(str(value), quote=True)


def controls(code, values):
    return {d.label: x for d, x in zip(SPECS[code][1], values, strict=True)}


def changes(a, b):
    if a.keys() != b.keys():
        raise ValueError('两轮设置不同，请重新选择。')
    return [key for key in a if a[key] != b[key]]


def reading(code, snap):
    dials = SPECS[code][1]
    if {d.label for d in dials} != set(snap['controls']):
        raise ValueError('该记录使用了旧版设置。')
    values = [snap['controls'][d.label] for d in dials]
    return compute(code, values)


def figure(frame, ceiling, alt, code):
    # Each SVG has its own document. Two lenses must never share filter / clip IDs.
    diagram = ''
    if frame.diagram:
        src = b64encode(frame.diagram.encode('utf-8')).decode('ascii')
        diagram = f'<img alt="{esc(alt)}" src="data:image/svg+xml;base64,{src}">'
    if frame.metrics and code not in ('H16','J44'):
        rows = []
        for label, val in frame.metrics:
            percent = 100 * val / (ceiling or 1)
            rows.append(f'<div><span>{esc(label)}</span><i><b style="width:{percent:.4f}%"></b></i>'
                        f'<strong>{esc(val)}</strong></div>')
        diagram += '<div class="ob-metrics">' + ''.join(rows) + '</div>'
    return diagram


def summary(a, b):
    changed = changes(a, b)
    badge = '设置相同' if not changed else '只改了 1 项' if len(changed)==1 else f'同时改了 {len(changed)} 项'
    delta = '　·　'.join(f'{esc(k)}　{esc(a[k])} → {esc(b[k])}' for k in changed)
    same = '　·　'.join(f'{esc(k)} {esc(a[k])}' for k in a if k not in changed)
    if not changed:
        delta = '调整一项设置，再看两幅图有什么不同。'
    detail = ('<div class="ob-same">保持不变　'+same+'</div>') if same else ''
    if len(changed)>1:
        detail += '<div class="ob-tip">多项条件一起变化，不能把结果只归给其中一项。</div>'
    return ('<div class="ob-delta' + (' multi' if len(changed)>1 else '') + '">'
            f'<div><b>{badge}</b><span>{delta}</span></div>{detail}</div>')


def plates(code, readings):
    """Receive one or two (label, controls, frame) tuples. Use one bar scale for both."""
    cap = max((value for _, _, frame in readings for _, value in frame.metrics), default=0)
    double = len(readings) == 2
    diff = changes(readings[0][1],readings[1][1]) if double else []
    cards = []
    for i,(name, settings, frame) in enumerate(readings):
        info = '　·　'.join(f'{esc(k)} {esc(v)}' for k,v in settings.items() if k in diff)
        art = figure(frame, cap, name+' · '+SPECS[code][0]+'示意图',code)
        cards.append('<div class="ob-card"><div class="ob-cardhead"><b>'
                     + ('乙' if i else '甲' if double else '图') + '</b>'+esc(name)
                     +f'<span>{info}</span></div>{art}<div class="ob-outcome">{esc(frame.observation)}</div></div>')
    note = summary(readings[0][1],readings[1][1]) if double else ''
    return ('<div class="ob-board"><div class="ob-panes'+(' duo' if double else '')+'">'
            + ''.join(cards) + '</div>'+ note + '</div>')


def picture(code, pair):
    views = []
    for snap in pair:
        frame,_ = reading(code,snap)
        views.append((f'观察 #{snap["number"]}',snap['controls'],frame))
    return plates(code,views)


def cited_picture(row):
    """Rebuild only verifiable cited observations, never infer settings from free text."""
    code = row['lesson']
    data = row['data']
    if not data.get('snapshots') or not data.get('submitted') or code not in SPECS:
        return ''
    if code not in lessons() or row.get('version') != lessons()[code].version:
        return ''
    numbers = data.get('evidence_numbers', [])
    quotes = data.get('evidence', [])
    snaps = {s['number']:s for s in data['snapshots']}
    if len(numbers)!=len(quotes) or len(set(numbers)) != len(numbers):
        return ''
    pair = []
    try:
        for n,text in zip(numbers,quotes):
            if n not in snaps:
                continue
            item=snaps[n]
            frame, record = reading(code,item)
            if (type(n)!=int or n<4 or record!=text or record!=data['trials'][n-4]
                    or item['outcome']!=frame.observation):
                return ''
            pair.append(item)
    except (ValueError, KeyError, IndexError, TypeError):
        return ''
    if len(pair)<2:
        return ''
    head = '报告引用的两次观察' if len(pair)==2 else f'所引 {len(pair)} 次模型观察中的前两次'
    return ('<div class="ob-replay"><div class="ob-replay-title">'+head+
            '<small>依据所存设置重绘 · 教学模型</small></div>'+picture(code,pair[:2])+'</div>')


def combine(selected, numbers, length):
    """Model snapshots use one-based numbers in the entire pool, even after manual notes."""
    added=[n-1 for n in numbers]
    merged=list(dict.fromkeys([*selected,*added]))
    if any(type(i)!=int or i<0 or i>=length for i in merged):
        raise ValueError('这两条记录已更新，请重新选择。')
    if len(merged)>5:
        raise ValueError('加入后将超过 5 条。已保留原选择，请先移除不需要的证据。')
    return merged
