"""Interactive observation board. Nothing is transmitted until all four sheets are locked."""
from functools import lru_cache

from .moth import board
from .moth_art import bark, scene

HTML = """
<section class="desk">
  <div class="photo" role="group" aria-label="在图上依次点选纸蛾">
    <img class="tree" draggable="false" alt="纸蛾散落在树皮上，找到一只就点一下"/>
    <div class="targets"></div>
  </div>
  <aside>
    <div class="top"><span class="count"></span><div class="steps"></div></div>
    <h3 tabindex="-1"></h3>
    <p class="desc">按顺序点出先看到的 <strong>5</strong> 只。<br/>不挑颜色，不计时。</p>
    <div class="line"></div>
    <div class="progress"><div class="marks" aria-hidden="true"></div><span class="status" role="status" aria-live="polite"></span></div>
    <div class="actions"><button class="undo">撤销</button><button class="lock"></button></div>
    <div class="foot">四张图全部记录后，再比较两轮结果。</div>
  </aside>
</section>"""

CSS = """
.desk,.desk *{box-sizing:border-box;font-family:inherit}
.desk{font-family:system-ui,'Microsoft YaHei',sans-serif;display:grid;grid-template-columns:minmax(0,2.1fr) minmax(248px,1fr);
 background:#103d33;color:#fffef2;border-radius:21px;overflow:hidden;padding:12px;align-items:center;container-type:inline-size}
.photo{width:100%;position:relative;aspect-ratio:3/2;overflow:hidden;border-radius:13px;cursor:crosshair;user-select:none;touch-action:manipulation;background:#645c47}
.tree,.targets{width:100%;height:100%;display:block;position:absolute;inset:0;pointer-events:none;background-size:100% 100%}
.photo button{box-sizing:border-box;position:absolute;pointer-events:auto;translate:-50% -50%;cursor:inherit;
 padding:0;border:0;border-radius:50%;background:none;aspect-ratio:1;width:12.4%;-webkit-tap-highlight-color:transparent;color:#173a32}
.photo button:focus-visible{outline:3px dashed #fff;box-shadow:0 0 0 5px #18342c}
.photo button.picked{box-shadow:inset 0 0 0 3px #ffe490,0 0 0 1px #3c392591}
.picked span{position:absolute;right:-4%;top:-5%;width:38%;aspect-ratio:1;border-radius:50%;background:#fff2bf;
 display:grid;place-items:center;font-size:clamp(11px,1.5cqw,16px);font-weight:800;box-shadow:0 1px 5px #302d2144}
aside{padding:4% 9%;min-width:0}
.top,.progress,.actions{display:flex;align-items:center;justify-content:space-between;gap:10px}
.count{letter-spacing:.1em;font-size:13px;color:#cbe5be;font-weight:650}
.steps,.marks{display:flex;gap:5px;align-items:center}
.steps i{display:block;height:4px;border-radius:4px;width:15px;background:#487061}
.steps .done{background:#b8d99e}.steps .now{background:#ffcf81}
h3{margin:7% 0 3%;font-size:clamp(22px,2.8cqw,33px);line-height:1.4;letter-spacing:.035em;font-weight:720;color:#fffbed;outline:none}
p{margin:0;color:#e5efe3;font-size:clamp(14px,1.55cqw,17px);line-height:1.85}
.line{height:1px;background:#ffffff2b;margin:8% 0}
.marks i{display:block;height:16px;width:16px;border:1.5px solid #94afa4;border-radius:50%}
.marks .filled{background:#ffd584;border-color:#ffd584}
.status{font-variant-numeric:tabular-nums;font-weight:700;font-size:16px}
.actions{margin-top:6%}
.actions button{border:1px solid #ffffff77;background:none;color:white;border-radius:10px;cursor:pointer;font-weight:600;
 font-size:15px;line-height:1.5;padding:10px 12px;min-height:44px}
.actions button:focus-visible{outline:3px solid #c8ebff;outline-offset:3px}
.actions .lock{flex:1;color:#193b31;background:#ffdb91;border-color:transparent}
.actions button:disabled{opacity:.48;cursor:default}
.actions button:enabled:hover{filter:brightness(1.12)}
.foot{color:#bed4c9;font-size:12px;line-height:1.6;margin-top:5%}
@media(max-width:780px){
 .desk{display:flex;flex-direction:column;gap:12px;border-radius:16px;padding:9px}
 aside{display:contents}.photo{order:3}.top{order:1;align-self:stretch;padding:4px 4px 0}
 h3{order:2;position:absolute;margin:0;top:9px;font-size:17px}
 .desc{order:2;font-size:14px;line-height:1.5;text-wrap:balance;text-align:center}.desc br{display:none}
 .steps i{width:10px}.steps{gap:3px}.count{font-size:12px;letter-spacing:0}
 .progress{order:4;align-self:stretch;padding:0 6px}.actions{order:5;align-self:stretch;margin-top:0}
 .line,.foot{display:none}.desk{position:relative}
}
"""

JS = """
export default function({data, parentElement, setStateValue}) {
  const q = sel => parentElement.querySelector(sel);
  const root = q('.desk');
  if (root.dataset.group === String(data.seed)) return;
  root.dataset.group = String(data.seed);
  const locks = [], undo = q('.undo'), lock = q('.lock');
  let selected = [], buttons = [], busy = false;
  function ticks(count, fn) {
    return Array.from({length:count}, (_, i) => {
      const mark = document.createElement('i');
      mark.className = fn(i);
      return mark;
    });
  }
  function refresh() {
    buttons.forEach((btn, i) => {
      const order = selected.indexOf(i);
      btn.classList.toggle('picked',order>=0);
      btn.setAttribute('aria-pressed',String(order>=0));
      btn.setAttribute('aria-label','目标 '+(i+1)+(order<0?'':'，第 '+(order+1)+' 个发现'));
      btn.replaceChildren();
      if(order>=0) {
        const label = document.createElement('span');
        label.textContent = String(order+1);
        btn.append(label);
      }
    });
    q('.marks').replaceChildren(...ticks(5, i => i<selected.length?'filled':''));
    q('.status').textContent = '已找到 '+selected.length+' / 5';
    undo.disabled = selected.length===0;
    lock.disabled = selected.length!==5;
  }
  function display() {
    const n = locks.length, board = data.boards[n];
    selected = [];
    q('.tree').style.backgroundImage = 'url("'+data.bark[board.light?1:0]+'")';
    q('.tree').src = board.src;
    q('.count').textContent = '第 '+(n+1)+' / 4 张';
    q('h3').textContent = board.light?'浅色树皮':'深色树皮';
    q('.steps').replaceChildren(...ticks(4, i => i<n?'done':i===n?'now':''));
    lock.textContent = n===3?'查看两轮结果':'确认，下一张';
    buttons = board.pos.map(([x,y], i) => {
      const btn = document.createElement('button');
      btn.style.left = (x/9)+'%';
      btn.style.top = (y/6)+'%';
      btn.onclick = () => {
        if(busy || selected.length===5 || selected.includes(i)) return;
        selected.push(i);
        refresh();
      };
      return btn;
    });
    q('.targets').replaceChildren(...buttons);
    refresh();
    if(n) q('h3').focus({preventScroll:true});
  }
  undo.onclick = () => {
    if(!busy) { selected.pop(); refresh(); }
  };
  lock.onclick = () => {
    if(busy || selected.length!==5) return;
    locks.push(selected.slice());
    if(locks.length===4) {
      busy = true;
      lock.disabled = undo.disabled = true;
      lock.textContent = '正在汇总…';
      setStateValue('picks',locks);
    } else display();
  };
  display();
}
"""


@lru_cache(maxsize=1)
def _widget():
    import streamlit as st
    return st.components.v2.component('biohps_moth_field', html=HTML, css=CSS, js=JS)


def capture(seed, key):
    import streamlit as st
    previous = (st.session_state.get(key) or {}).get('picks')
    if previous is not None:
        return previous
    boards = []
    for i in range(4):
        b = board(seed, i)
        boards.append(dict(src=scene(b, transparent=True), light=b['light'], pos=[[s['x'], s['y']] for s in b['spots']]))
    _widget()(key=key, data=dict(seed=seed, boards=boards, bark=[bark(False), bark(True)]),
              on_picks_change=lambda: None)
    return None
