"""H24. Compare a fixed student's sample with two reproducible sampling frames."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from math import isfinite

import streamlit as st


# Counts of simulated plantain in 1 m² quadrats. Rotate the same patch relative
# to the path to isolate the effect of which quadrats are accessible.
_PATCH = (
    (1, 1, 2, 3, 2, 0, 0, 2),
    (1, 2, 0, 3, 2, 1, 1, 3),
    (5, 4, 6, 6, 7, 4, 2, 1),
    (4, 6, 6, 6, 10, 6, 5, 3),
    (6, 4, 5, 8, 10, 7, 6, 6),
    (8, 7, 8, 7, 8, 7, 7, 7),
    (10, 12, 14, 10, 11, 8, 7, 7),
    (11, 14, 15, 11, 12, 10, 8, 8),
)
FIELDS = {
    '甲': sum(_PATCH, ()),
    '乙': sum(_PATCH, ())[::-1],
    '丙': sum(tuple(zip(*_PATCH))[::-1], ()),
}
ALL = tuple(range(64))
NEAR = ALL[-16:]  # rows G and H
NAMES = tuple(f'{"ABCDEFGH"[i//8]}{i%8+1}' for i in ALL)
SIZES = (3, 5, 8, 12)
ROUNDS = 300
PREDICTIONS = ('偏高', '偏低', '相同', '暂时拿不准')
METHODS = ('点图选方', '全域随机', '按编号选方')


@lru_cache(maxsize=2 * ROUNDS)
def _order(trial, near):
    # Rank by independent, reproducible pseudorandom keys. The same order is
    # used across maps and sample sizes. Prefixes never repeat a quadrat.
    salt = f'BioHPS/H24/v1/{trial}/{int(near)}/'
    return tuple(sorted(NEAR if near else ALL, key=lambda i: sha256((salt + str(i)).encode()).digest()))


def draw(n, trial, near=False):
    if type(n) is not int or n not in SIZES or type(trial) is not int or not 1 <= trial <= ROUNDS:
        raise ValueError('请核对样方数与抽样编号。')
    return _order(trial, near)[:n]


def valid(cells, n):
    return (isinstance(cells, (tuple, list)) and len(cells) == n
            and all(type(i) is int and i in ALL for i in cells) and len(set(cells)) == n)


def total(pop, cells):
    return sum(pop[i] for i in cells)


@dataclass(frozen=True)
class Plan:
    site: str
    n: int
    trial: int
    method: str
    cells: tuple

    def __post_init__(self):
        sample = draw(self.n, self.trial)
        if self.site not in FIELDS or self.method not in METHODS or not valid(self.cells, self.n):
            raise ValueError('请按要求选择不同的样方。')
        if self.method == '全域随机' and self.cells != sample:
            raise ValueError('全域随机样方与编号不符。')

    @property
    def pop(self):
        return FIELDS[self.site]

    @property
    def groups(self):
        ref = {'全域随机': draw(self.n, self.trial), '沿路随机': draw(self.n, self.trial, True)}
        return ref if self.method == '全域随机' else {'自主选方': self.cells, **ref}


@dataclass(frozen=True)
class Distribution:
    # Errors are counts scaled by 64*n so ties and bin edges are exact.
    full: tuple
    near: tuple
    scale: int

    @property
    def wins(self):
        results = [abs(a) - abs(b) for a, b in zip(self.full, self.near)]
        return (sum(d < 0 for d in results), sum(d > 0 for d in results), results.count(0))

    def means(self, errors):
        divisor = self.scale * len(errors)
        return sum(errors) / divisor, sum(map(abs, errors)) / divisor

    def bins(self, errors):
        # Nine intervals centred on even integer errors, outer tails pooled.
        hist = [0] * 9
        for error in errors:
            slot = (error + self.scale) // (2 * self.scale) + 4
            hist[max(0, min(8, slot))] += 1
        return hist


@lru_cache(maxsize=len(FIELDS) * len(SIZES))
def distribution(site, n):
    pop = FIELDS[site]
    target = sum(pop) * n

    def errors(near):
        return tuple(total(pop, draw(n, trial, near)) * len(pop) - target
                     for trial in range(1, ROUNDS + 1))

    return Distribution(errors(False), errors(True), n * len(pop))


def _labels(cells):
    return ' '.join(NAMES[i] for i in cells)


def record(plan, estimate, prediction):
    """Recompute from the locked plan. Don't trust browser-provided outcomes."""
    if prediction not in PREDICTIONS or type(estimate) not in (int, float) or not isfinite(estimate) or not 0 <= estimate <= 999:
        raise ValueError('请完成估算和预测。')
    pop = plan.pop
    truth = sum(pop) / len(pop)
    results = []
    for label, cells in plan.groups.items():
        count = total(pop, cells)
        results.append(f'{label}[{_labels(cells)}]共{count}株，估计{count/plan.n:.2f}')
    d = distribution(plan.site, plan.n)
    a, b = d.means(d.full), d.means(d.near)
    wins = d.wins
    return (f'模拟汇总 · H24 草地 v1 {plan.site}地，编号{plan.trial}，每组{plan.n}格，每格1㎡。'
            f'学生估算{estimate:.2f}株/㎡，预测沿路长期均值{prediction}。' + '。'.join(results)
            + f'。全地{sum(pop)}株/64㎡，密度{truth:.2f}株/㎡。沿路仅抽G、H行。'
            f'编号1至{ROUNDS}，全域/沿路的平均误差{a[0]:+.2f}/{b[0]:+.2f}，'
            f'平均绝对误差{a[1]:.2f}/{b[1]:.2f}株/㎡。全域更近{wins[0]}轮，沿路更近{wins[1]}轮，平手{wins[2]}轮。')


_GRID_CSS = """
.field {font:600 14px system-ui,sans-serif;color:#164748;background:#f3f7ec;
    margin:0 auto;max-width:440px;padding:10px 12px;border-radius:18px}
.grid {display:grid;grid-template-columns:1.25em repeat(8,minmax(0,1fr));align-items:center;
    justify-items:stretch;gap:3px;text-align:center;font-size:clamp(12px,3.6vw,16px)}
.cell {position:relative;display:grid;place-items:center;border:0;aspect-ratio:1;
    background:var(--tone);border-radius:15%;padding:0;font:inherit;color:#163d37}
button.cell {cursor:pointer;touch-action:manipulation}
button.cell:focus-visible,button.cell:hover {outline:2px solid #25477c;outline-offset:1px;z-index:2}
.cell svg {width:88%;height:88%;position:absolute;opacity:.83}
.cell b {font-size:clamp(12px,3.4vw,17px);color:#103e37;font-variant-numeric:tabular-nums}
.cell.picked {box-shadow:inset 0 0 0 2px #f7ba50;background:#143f42}
.cell.picked b {color:#fff}
.path {background:repeating-linear-gradient(125deg,#f1ddb9,#f1ddb9 8px,#eddbb8 8px,#eddbb8 11px);
    color:#6b4b26;letter-spacing:.18em;font-size:12px;text-align:center;padding:5px 0;
    margin:6px 0 8px 1.5em;border-radius:4px}
.tip {font-size:13px;line-height:1.55;text-align:center}
"""

_GRID_JS = """
export default function({data, parentElement, setStateValue}) {
  const grid = parentElement.querySelector('.grid'), tip = parentElement.querySelector('.tip');
  const tones = ['#e9ecce','#c8e3ac','#95c993','#69af88'];
  const shades = ['浅','较浅','较深','深'];
  const chosen = new Set(data.selected);
  function paint() {
    grid.querySelectorAll('.cell').forEach((el,i)=>{
      const active=chosen.has(i), count=data.counts[i];
      el.classList.toggle('picked',active);
      if(data.manual) el.setAttribute('aria-pressed',String(active));
      el.setAttribute('aria-label',data.names[i]+(count===null?'，草色'+shades[data.tint[i]]:'，'+count+'株'));
      if(count!==null || active) {
        const tag = document.createElement('b');
        tag.textContent = count===null?data.names[i]:count;
        el.replaceChildren(tag);
      } else {
        el.innerHTML = '<svg aria-hidden="true" viewBox="0 0 40 40"><g fill="none" stroke="#245f44" stroke-width="1.4" stroke-linecap="round"><path d="M19 27Q14 17 10 19 M19 27Q17 14 21 10 M19 27Q24 17 30 17"/></g><path d="M10 31h5m10-3h3" stroke="#fff9db" stroke-width="1.5" stroke-linecap="round"/></svg>';
      }
    });
    tip.textContent = data.manual ? '已选 '+chosen.size+' / '+data.n+' 格　·　再点一次撤销'
                                  : '金边标出本组样方　·　每格 1 ㎡';
  }
  if(!grid.children.length) {
    const axis = text => {const el=document.createElement('span');el.textContent=text;grid.append(el)};
    axis('');for(let i=1;i<=8;i++)axis(i);
    for(let i=0;i<64;i++){
      if(i%8===0)axis('ABCDEFGH'[i/8]);
      const cell=document.createElement(data.manual?'button':'div');
      cell.className='cell';grid.append(cell);
    }
  }
  grid.querySelectorAll('.cell').forEach((el,i)=>{
    el.style.setProperty('--tone',tones[data.tint[i]]);
    if(data.manual) el.onclick=()=>{
      if(chosen.has(i))chosen.delete(i);
      else if(chosen.size<data.n)chosen.add(i);
      else {tip.textContent='已选满，请先点一格金边样方撤销';return}
      paint();
      setStateValue('cells',Array.from(chosen));
    };
  });
  paint();
}
"""


@lru_cache(maxsize=1)
def _grid_component():
    return st.components.v2.component(
        'biohps_quadrat',
        html='<div class="field"><div class="grid"></div><div class="path">步 行 小 路</div>'
             '<div role="status" class="tip"></div></div>',
        css=_GRID_CSS, js=_GRID_JS,
    )


def _map(key, site, n, cells, *, manual=False, count=False, reveal=False):
    pop = FIELDS[site]
    if manual:
        previous = (st.session_state.get(key) or {}).get('cells', [])
        cells = previous if isinstance(previous, list) and len(previous) <= n and valid(previous, len(previous)) else []
    data = dict(n=n, manual=manual, names=NAMES, selected=cells, tint=[v//4 for v in pop],
                counts=[v if reveal or (count and i in cells) else None for i, v in enumerate(pop)])
    _grid_component()(key=key, data=data, on_cells_change=lambda: None)
    return tuple(cells)


def _histogram(d):
    full, near = d.bins(d.full), d.bins(d.near)
    high = max(*full, *near)
    cols = []
    for i, (a, b) in enumerate(zip(full, near)):
        tag = ('＜−7', '−6', '−4', '−2', '0', '+2', '+4', '+6', '≥7')[i]
        bars = ''.join(
            f'<i style="width:38%;height:{100*v/high:.3f}%;background:{color};border-radius:3px 3px 0 0"></i>'
            for v, color in ((a, '#087568'), (b, '#bb6216')))
        cols.append(f'<div style="text-align:center;background:{"#deeee9" if i==4 else "transparent"}">'
                    f'<b style="color:#087568">{a}</b><br><b style="color:#9a4f0e">{b}</b>'
                    f'<div style="height:84px;display:flex;gap:1px;align-items:end;justify-content:center;'
                    f'border-bottom:1px solid #9daea6">{bars}</div>{tag}</div>')
    return ('<div style="border-radius:12px;padding:12px 4px;background:#f6f9f8;color:#173f44">'
            '<div style="font-weight:650;padding:0 8px 8px;font-size:14px">'
            '误差分布　<span style="color:#087568">全域</span> / '
            '<span style="color:#9a4f0e">沿路</span>　·　轮数</div>'
            '<div style="display:grid;grid-template-columns:repeat(9,1fr);font-size:clamp(11px,2.5vw,14px);'
            'font-variant-numeric:tabular-nums">' + ''.join(cols) + '</div></div>')


def _repeat(plan, prediction):
    d = distribution(plan.site, plan.n)
    a, b = d.means(d.full), d.means(d.near)
    wins = d.wins
    pop = plan.pop
    target, along = sum(pop) / len(pop), total(pop, NEAR) / len(NEAR)
    direction = '偏高' if along > target else '偏低' if along < target else '相同'
    st.markdown(f'**同样的 {plan.n} 格，重复抽取 {ROUNDS} 轮**')
    st.caption('每轮从头抽取。全域可选 64 格，沿路只在 G、H 两行的 16 格中随机抽。每组内部不重复，两组允许重合。自主选点只比较这一轮。')
    plot, review = st.columns([1.1, 1])
    with plot:
        st.markdown(_histogram(d), unsafe_allow_html=True)
        st.caption('横轴为误差（株/㎡）。中间各组按中心值标记，组距为 2，含左端不含右端。0 组含 −1 到小于 1 的误差。')
    with review:
        st.write(f'全域更接近真值 {wins[0]} 轮，沿路更近 {wins[1]} 轮，平手 {wins[2]} 轮。')
        st.markdown(f'| 每轮误差的平均（株/㎡） | 全域 | 沿路 |\n|:---|---:|---:|\n'
                    f'| 保留正负 | {a[0]:+.2f} | {b[0]:+.2f} |\n'
                    f'| 先取绝对值 | {a[1]:.2f} | {b[1]:.2f} |')
        st.caption('正负误差可能互相抵消。若想知道一次估计通常离真值多远，应看平均绝对误差。')
    st.info(f'你的预测为“{prediction}”。沿路抽样的理论平均为 {along:.2f} 株/㎡，'
            f'与全地 {target:.2f} 株/㎡ 相比{direction}。G、H 行之外的格子从未获得入样机会。'
            + ('这一块恰好均值相同。换块草地还能保证吗？' if direction == '相同' else
               '即使把路边 16 格全部数完，估计也只会等于路边均值。'))
    counter = next((i for i, (x, y) in enumerate(zip(d.full, d.near), 1) if abs(x) > abs(y)), None)
    if counter:
        st.caption(f'找反例　用相同样地和样方数重试编号 {counter}。为什么这次沿路更近，也不能说明沿路一定更好？')
    else:
        st.caption('换到丙地，看看“全域随机每一轮都更准”能否成立。')
    st.caption('三块模拟样地用同一组计数改变朝向，独立于下方模型和教材材料。真实调查往往不知道全地总数，也不能由这块草地推断其他生境。')


def _choose(key):
    st.markdown('**布点　·　用有限的样方估计整块草地的车前草密度**')
    st.caption('模拟样地共 64 ㎡，每格 1 ㎡。颜色深浅粗略提示疏密，草叶图标不代表株数。步行小路紧邻 H 行。')
    left, right = st.columns([1, 1])
    with right:
        site = st.radio('模拟样地', list(FIELDS), horizontal=True, key=key+'site')
        n = st.radio('每组样方数', SIZES, index=1, horizontal=True, key=key+'n')
        trial = st.number_input('抽样编号', 1, ROUNDS, 1, key=key+'trial',
                                help='同一编号保留随机顺序。扩大样本时，新样方追加在原有样方之后。')
        method = st.radio('我的布点方式', METHODS, horizontal=True, key=key+'mode')
        cells = ()
        if method == METHODS[1]:
            cells = draw(n, trial)
            st.caption('你将使用全域随机组的样方。沿路组从 G、H 行独立抽取相同数量。')
        elif method == METHODS[2]:
            cells = tuple(NAMES.index(name) for name in st.multiselect(
                '输入样方编号，例如 A2', NAMES, max_selections=n, key=f'{key}list{site}{n}'))
        else:
            st.caption(f'在图中点选 {n} 格。想比较疏密不同的位置，还是只选最方便到达的一带？')
    with left:
        cells = _map(f'{key}map{site}{n}{method}', site, n, cells, manual=method == METHODS[0])
    if st.button('锁定样方，查看计数', type='primary', key=key+'lock'):
        if not valid(cells, n):
            st.warning(f'请先选满 {n} 格。')
        else:
            st.session_state[key+'plan'] = Plan(site, n, trial, method, cells)
            st.rerun()


def _reset(key):
    state = st.session_state
    for suffix in ('plan', 'answer'):
        state.pop(key+suffix, None)


def _predict(key, plan):
    left, right = st.columns(2)
    with left:
        _map(key+'sample', plan.site, plan.n, plan.cells, count=True)
    with right:
        st.markdown('**先计算，再预测**')
        st.write('　'.join(f'{NAMES[i]} · {plan.pop[i]} 株' for i in plan.cells))
        with st.form(key+'forecast'):
            estimate = st.number_input('根据这组样方估计密度（株/㎡）', 0.0, 999.0, None, 0.1,
                                       placeholder='保留至少一位小数', key=key+'estimate')
            prediction = st.radio('若只在 G、H 行反复随机取样，长期平均估计与全地密度相比会怎样？',
                                  PREDICTIONS, index=None, horizontal=True, key=key+'bias')
            if st.form_submit_button('揭晓全地，比较两种抽法', type='primary'):
                if estimate is None or prediction is None:
                    st.warning('请先填写估算值并作出预测。')
                else:
                    st.session_state[key+'answer'] = (estimate, prediction)
                    st.rerun()


def _reveal(key, plan, estimate, prediction):
    pop, n = plan.pop, plan.n
    left, right = st.columns(2)
    with right:
        count = total(pop, plan.cells)
        truth = sum(pop) / len(pop)
        st.markdown(f'**你的估算为 {estimate:.2f} 株/㎡**')
        st.write(f'所选样方共 {count} 株 ÷ {n} ㎡ = {count/n:.2f} 株/㎡。')
        if abs(estimate - count/n) > .0500001:
            st.warning('再核对一次。分母是这些样方的总面积，零株样方的面积也要算进去。')
        st.markdown(f'**全地普查　{sum(pop)} 株 ÷ 64 ㎡ = {truth:.2f} 株/㎡**')
        rows = []
        for name, cells in plan.groups.items():
            value = total(pop, cells) / n
            rows.append(f'| {name} | {total(pop, cells)} | {value:.2f} | {value-truth:+.2f} |')
        st.markdown('| 本轮 | 株数 | 密度 | 误差 |\n|:---|---:|---:|---:|\n'+'\n'.join(rows))
        st.caption('单位为株/㎡。误差等于估计密度减全地密度，正数表示高估，负数表示低估。')
        layer = st.radio('高亮哪一组样方？', list(plan.groups), horizontal=True, key=key+'layer')
        st.caption(_labels(plan.groups[layer]))
    with left:
        _map(key+'census', plan.site, n, plan.groups[layer], reveal=True)
    _repeat(plan, prediction)
    if st.button('将抽样比较记入观察', type='primary', key=key+'save'):
        return record(plan, estimate, prediction)
    return None


def render(k: str) -> str | None:
    """Return a report entry only for the explicit save action."""
    key = k + '_field_'
    panel = st.expander('进阶挑战　只沿小路取样，会把密度估高还是估低？', key=key+'open', on_change='rerun')
    if not panel.open:
        return None
    with panel:
        plan = st.session_state.get(key+'plan')
        if not plan:
            _choose(key)
            return None
        st.caption(f'模拟样地 {plan.site}　/　编号 {plan.trial}　/　{plan.method}　/　每组 {plan.n} 格')
        answer = st.session_state.get(key+'answer')
        result = None
        if answer:
            result = _reveal(key, plan, *answer)
        else:
            _predict(key, plan)
        st.button('重新布点', key=key+'reset', on_click=_reset, args=(key,))
        return result
