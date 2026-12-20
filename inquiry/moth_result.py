"""A field notebook drawn entirely from validated screen selections."""
from base64 import b64encode
from functools import lru_cache
from html import escape

from . import moth
from .moth_art import paper


@lru_cache(maxsize=2)
def _specimen(pale):
    # Use the actual wing patterns from the observation. An upright silhouette
    # makes colour easier to read without duplicating the full bark textures.
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-49 -34 98 68">'
           + paper(pale) + '</svg>')
    return 'data:image/svg+xml;base64,' + b64encode(svg.encode()).decode()


def _strip(data, index):
    board = data['boards'][index]
    shade = '浅底' if board['light'] else '深底'
    deep = data['rounds'][index//2]['light' if board['light'] else 'dark']
    marks = []
    for rank, number in enumerate(data['picks'][index], 1):
        pale = board['spots'][number]['pale']
        tint = '浅' if pale else '深'
        name = f'第 {rank} 只，{tint}蛾，编号 {number+1}'
        marks.append(f'<img src="{_specimen(pale)}" alt="{name}" title="{name}">')
    return (f'<div class="mf-row"><div class="mf-id"><span>图 {index+1}</span>{shade}</div>'
            f'<div class="mf-strip">{"".join(marks)}</div>'
            f'<div class="mf-count"><b>{deep}</b> 深　{5-deep} 浅</div></div>')


def _round(data, index):
    row = data['rounds'][index]
    label = '初次观察' if index == 0 else '原位换色'
    delta = row['delta']
    outcome = '两底相同' if delta == 0 else f'浅底{"多" if delta > 0 else "少"} {abs(delta)} 只深蛾'
    # Align like backgrounds across rounds. Original image numbers still
    # indicate exposure order, which is reversed in the second round.
    a, b = sorted([index*2, index*2+1], key=lambda i: not data['boards'][i]['light'])
    return (f'<div class="mf-round"><div class="mf-tag"><b>第 {index+1} 轮</b>{label}</div>'
            + _strip(data, a) + _strip(data, b)
            + f'<div class="mf-diff"><span>{outcome}</span>'
              f'<b>{row["light"]} − {row["dark"]} = {delta:+d}</b></div></div>')


def notebook(data):
    title, prompt = moth.finding(data)
    return (_STYLE + '<div class="mf-notes">'
            '<div class="mf-top"><div class="mf-tag">观察发现　 /　 4 张图，20 次点选</div>'
            f'<div class="mf-finding" role="heading" aria-level="2">{escape(title)}</div>'
            f'<div class="mf-prompt">{escape(prompt)}</div></div>'
            '<div class="mf-lead"><b>先点到的五只</b>'
            '<span>从左往右看点选顺序，图号表示出图顺序。</span></div>'
            '<div class="mf-grid">' + _round(data, 0) + _round(data, 1) + '</div>'
            '<div class="mf-fine">每轮差值 = 浅底深蛾数 − 深底深蛾数。第二轮保留位置，互换纸蛾颜色，倒转出图顺序。</div>'
            f'<div class="mf-limit"><b>证据边界</b><span>{escape(moth.LIMIT)}</span></div></div>')


_STYLE = """<style>
.mf-notes{--ff:var(--folio-serif,"Songti SC","SimSun",serif);line-height:1.6;color:#163c32;background:#fffefa;border-radius:20px;border:1px solid #dce2d6;overflow:hidden;container-type:inline-size}
.mf-top{background:linear-gradient(115deg,#0f392f,#1c5241);color:#fffdf5;padding:21px 3% 24px}
.mf-tag{display:flex;gap:12px;align-items:center;font-size:13px;letter-spacing:.07em;font-weight:600;color:#92632a}
.mf-top .mf-tag{color:#f4d497}
.mf-top .mf-tag:before{content:"";width:27px;height:1px;background:currentColor}
.mf-finding{font:700 clamp(23px,2.1vw,32px)/1.45 var(--ff);margin:6px 0 4px;letter-spacing:.02em;text-wrap:balance}
.mf-prompt{color:#edf5e9;font-size:15px;text-wrap:pretty}
.mf-lead{padding:17px 3% 11px;display:flex;align-items:baseline;flex-wrap:wrap;gap:2px 16px}
.mf-lead b,.mf-round .mf-tag b{color:#163c32;font:700 19px/1.5 var(--ff)}
.mf-lead span,.mf-fine{color:#53665b;font-size:13px}
.mf-fine{padding:11px 3% 16px}
.mf-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(355px,100%),1fr));gap:14px;padding:0 3%}
.mf-round{padding:13px 18px 11px;background:#f4f5ee;border-radius:14px;border:1px solid #e4e7dc}
.mf-round .mf-tag{margin-bottom:7px}
.mf-row,.mf-diff{display:flex;align-items:center;gap:12px;justify-content:space-between;font-size:14px}
.mf-row+.mf-row{margin-top:7px}
.mf-id{display:flex;gap:11px;align-items:center;font-weight:600}
.mf-id span{color:#577064;font-weight:450;font-size:12px}
.mf-strip{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;flex:1;max-width:245px;align-items:center}
.mf-strip img{width:100%;display:block}
.mf-count{white-space:nowrap;font-variant-numeric:tabular-nums;font-size:13px}
.mf-count b,.mf-diff b{font:700 19px/1.5 Georgia,serif;color:#6d4c28}
.mf-diff{margin-top:10px;border-top:1px solid #d9dfd2;padding-top:7px}
.mf-diff b{font-size:17px}
.mf-limit{display:flex;align-items:baseline;gap:5px 18px;line-height:1.7;background:#f7efdd;padding:13px 3%;color:#554630;font-size:14px}
.mf-limit b{white-space:nowrap;color:#845421;letter-spacing:.055em}
@container (max-width:520px){
 .mf-top{padding:17px}.mf-tag{font-size:12px;gap:7px}.mf-prompt{font-size:14px}
 .mf-lead{padding:14px 14px 9px}.mf-grid{gap:9px;padding:0 10px}.mf-round{padding:10px 12px}
 .mf-id{flex-direction:column;gap:0;line-height:1.3}.mf-strip{gap:2px}
 .mf-row{gap:7px}.mf-count{font-size:12px}.mf-count b{font-size:16px}
 .mf-diff{font-size:13px}.mf-diff b{font-size:15px}.mf-round .mf-tag b{font-size:17px}
 .mf-limit{display:block;padding:12px 15px;font-size:13px}.mf-limit b{display:block;margin-bottom:3px}
 .mf-fine{padding:9px 15px 11px}
}
.st-key-moth_next{border-radius:15px;background:#eaf0e4;border:1px solid #dce5d5;padding:16px 20px}
.mf-next{font-size:14px;line-height:1.75;color:#345143}
.mf-next b{display:block;font:700 19px/1.6 var(--folio-serif,serif);color:#153d32}
@media(max-width:580px){.st-key-moth_next{padding:13px}.mf-next{font-size:13px}}
</style>"""
