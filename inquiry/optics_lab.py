"""J01. An ideal circular field with a calibrated overlay, in image coordinates.

All specimen-plane distances are in µm. The controls move the *field centre*
as seen in the image. They do not model the direction of motion of a slide.
"""
from dataclasses import dataclass
from math import hypot

import streamlit as st


@dataclass(frozen=True)
class Plate:
    name: str
    x: int
    y: int
    diameter: int


PLATES = (Plate("A", 450, 300, 200), Plate("B", -450, 150, 150), Plate("C", -300, -400, 250))
PREDICTIONS = ("增至原来的 4 倍", "保持不变", "缩至原来的四分之一", "暂时无法判断")
LENSES = (10, 40)
TICK = 25
RADIUS = 144  # In SVG viewBox units, independent of browser width.


def field(obj):
    if obj not in LENSES:
        raise ValueError("本挑战使用 10× 和 40× 物镜。")
    return 18_000 / obj  # Field number 18 mm, unit intermediate magnification.


def visibility(plate, obj, x, y):
    distance = hypot(plate.x - x, plate.y - y)
    radius = field(obj) / 2
    if distance == 0:
        return "已居中"
    if distance >= radius + plate.diameter / 2:
        return "圆片在视野外"
    if distance > radius - plate.diameter / 2:
        return "圆片被截断"
    return "圆片偏离中心"


def project(plate, obj, x, y):
    """Map the world and the reference bar through precisely the same scale."""
    scale = 2 * RADIUS / field(obj)
    return ((plate.x - x) * scale, (y - plate.y) * scale,
            plate.diameter * scale / 2, 100 * scale)


def scene(plate, obj, x, y):
    dx, dy, r, bar = project(plate, obj, x, y)
    tag = f"opt{plate.name}m{obj}"
    status = visibility(plate, obj, x, y)
    # Draw a single graduated diameter, then rotate a copy. Grid spacing and
    # the scale bar are calibrated in sample units at the selected objective.
    grid, ticks = [], []
    n = int((field(obj) / 2) // TICK)
    for i in range(-n, n + 1):
        u = i * bar / 4
        long = i % 4 == 0
        if long and i:
            grid.append(f"M{u:g} -144V144")
        h = 8 if long else 4
        if i:
            ticks.append(f"M{u:g} -{h}V{h}")
    mesh = f'<path d="{"".join(grid)}" fill="none" stroke="#6b9d94" opacity=".38"/>'
    axis = (f'<path d="M-144 0H144{"".join(ticks)}" stroke="#174847" '
            'fill="none" stroke-width="1.4"/>')
    ring = ''.join(f'<path d="M0 -151V-{158 if a % 30 == 0 else 154}" '
                   f'transform="rotate({a})"/>' for a in range(0, 360, 6))
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 394" width="100%" '
        'style="display:block;max-width:440px;margin:auto" role="img" '
        f'aria-label="模拟标尺片 {plate.name}，{obj} 倍物镜，{status}，长刻度间隔 100 微米">'
        f'<defs><clipPath id="{tag}clip"><circle r="{RADIUS}"/></clipPath>'
        f'<radialGradient id="{tag}glass"><stop stop-color="#fcfff2"/>'
        '<stop offset=".85" stop-color="#e2f3e5"/><stop offset="1" stop-color="#bddcd7"/>'
        f'</radialGradient><radialGradient id="{tag}disc" cx=".38" cy=".35" r=".7">'
        '<stop stop-color="#ffe999"/><stop offset=".82" stop-color="#ffb243"/>'
        '<stop offset="1" stop-color="#de721d"/></radialGradient></defs>'
        '<rect width="400" height="394" rx="20" fill="#0f343b"/>'
        '<g font-family="system-ui,sans-serif" font-size="17" font-weight="600">'
        f'<text x="17" y="28" fill="#c6f6dd">{plate.name}  /  {obj}×</text>'
        f'<text x="383" y="28" fill="#c6f6dd" text-anchor="end">总放大 {obj * 10}×</text>'
        '<g transform="translate(200 185)">'
        '<circle r="164" fill="#08282f" stroke="#2e5960"/>'
        f'<g stroke="#86baae" stroke-width="1.2">{ring}</g>'
        f'<g clip-path="url(#{tag}clip)">'
        f'<circle r="{RADIUS}" fill="url(#{tag}glass)"/>'
        f'<g transform="translate({dx:g} {dy:g})">'
        f'<circle r="{r:g}" fill="url(#{tag}disc)"/>'
        f'<circle r="{r * .82:g}" fill="none" stroke="#ad5817" stroke-opacity=".57"/>'
        '<circle r="3" fill="#873616"/></g>'
        f'{mesh}<g transform="rotate(90)">{mesh}</g>'
        f'{axis}<g transform="rotate(90)">{axis}</g>'
        '<circle r="3.4" fill="none" stroke="#fff" stroke-width="1.2"/></g>'
        f'<path d="M{-bar/2:g} 175v10m0 -5h{bar:g}m0 -5v10" stroke="#b5efd4" stroke-width="3"/>'
        '<text x="0" y="201" text-anchor="middle" fill="#eff8f6" font-size="16">100 µm</text>'
        '</g></g></svg>'
    )


def feedback(plate, low, high):
    """Suggest one check, based only on the two estimates, never a grade."""
    tolerance = TICK / 2
    d = plate.diameter
    if max(abs(low - d), abs(high - d)) <= tolerance:
        return "两次估测与标定值都相差不超过半个小格。请用视野直径解释，为什么高倍图里的圆片看起来更大？"
    if any(abs(v - d / 2) <= tolerance for v in (low, high)):
        return "有一次估测接近半径。再沿直径数一遍，从左边缘一直量到右边缘。"
    if 3.8 <= max(low, high) / min(low, high) <= 4.2:
        return "两次读数接近四倍关系。看看下方的 100 µm 线段，它的图上长度也变化了吗？"
    if low == high:
        return "两次读数一致。再核对刻度间隔，两个相邻长刻度之间有四个小格。"
    return "回看两图，分别数出圆片直径跨过多少小格。把格数乘以 25 µm，再与估测值比较。"


def observation(plate, prediction, low, high):
    if plate not in PLATES or prediction not in PREDICTIONS or any(
            type(v) is not int or not 1 <= v <= 9999 for v in (low, high)):
        raise ValueError("需先完成预测和两次有效估测。")
    return (
        f"模拟汇总 · 标尺片 {plate.name} 同一圆片居中，目镜 10×，视场数 18 mm。"
        f"物镜 10× 换至 40×，预测实际直径{prediction}。"
        f"两次估测分别为 {low}、{high} µm。"
        f"视野直径从 {field(10):g} 缩至 {field(40):g} µm，"
        f"相当于从 18 变为 4.5 大格。圆片直径均占 {plate.diameter / 100:g} 大格，"
        f"每大格 100 µm，标定值 {plate.diameter} µm。"
    )


def _readout(plate, prediction, low, high, key):
    st.markdown(f"**对照两幅同宽视野**　｜　你的预测是实际直径{prediction}")
    for col, obj, estimate in zip(st.columns(2), LENSES, (low, high)):
        d = field(obj)
        with col:
            st.markdown(scene(plate, obj, plate.x, plate.y), unsafe_allow_html=True)
            st.markdown(f"**物镜 {obj}×**　·　你的估测 {estimate} µm")
            st.write(f"视野直径 {d:g} µm，约 {d/100:g} 大格。圆片直径占视野直径的 {plate.diameter/d:.1%}。")
    st.markdown(f"两图的圆片直径都跨 **{plate.diameter // TICK} 小格 × 25 µm = {plate.diameter} µm**。"
                "同一目镜下，物镜倍数变为 4 倍，视野直径缩至四分之一。圆片和标尺的像一起放大，圆片实际大小不变。")
    st.info(feedback(plate, low, high))
    st.caption("视场数设为 18 mm。理想模型的视野直径等于视场数除以物镜倍数。屏幕缩放不会改变标尺的读数。")
    if st.button("将两次估测记入观察", type="primary", key=key+"save"):
        return observation(plate, prediction, low, high)
    return None


def render(k: str) -> str | None:
    """Return one source-labelled observation only on a deliberate save click."""
    state = st.session_state.setdefault(k+"_optics", {"round": 0})
    plate = PLATES[state["round"] % len(PLATES)]
    key = f"{k}_opt{state['round']}_"
    if "high" in state:
        record = _readout(plate, state["prediction"], state["low"], state["high"], key)
        if st.button("换一张标尺片再试", key=key+"again",
                     help="只保留已记入观察的对照。新标尺片的圆片位置和直径会改变。"):
            st.session_state[k+"_optics"] = {"round": state["round"] + 1}
            st.rerun()
        return record

    view, controls = st.columns([1, 1.1], vertical_alignment="center")
    x = y = 0
    obj = 10
    with controls:
        if "prediction" not in state:
            st.markdown("**先预测，再用两种物镜测量同一个橙色圆片。**")
            prediction = st.radio("固定 10× 目镜，把物镜从 10× 换到 40×，圆片的实际直径会怎样？",
                                  PREDICTIONS, index=None, key=key+"prediction")
            st.button("保留预测，开始测量", key=key+"start", type="primary",
                      disabled=prediction is None, on_click=state.update, kwargs={"prediction": prediction})
            st.caption("虚构标尺片 · 本次挑战完成后，点击“将两次估测记入观察”才能保存到报告。")
        else:
            goal = 40 if "low" in state else 10
            st.caption(f"你的预测 · 实际直径{state['prediction']}" +
                       (f"　｜　10× 估测 {state['low']} µm" if goal == 40 else ""))
            obj = st.radio("物镜", LENSES, index=LENSES.index(goal), format_func=lambda v: f"{v}×",
                           horizontal=True, key=key+f"lens{goal}")
            st.markdown("**移动视野中心，让十字对准圆心。**")
            x = st.slider("横向位置（向右为正，µm）", -600, 600, 0, 50, key=key+"x")
            y = st.slider("纵向位置（向上为正，µm）", -600, 600, 0, 50, key=key+"y")
            status = visibility(plate, obj, x, y)
            if status != "已居中":
                st.caption(status + ("。先切回 10× 搜寻。" if obj == 40 else "。请向圆片所在方向移动视野。"))
                if st.checkbox("需要定位提示", key=key+"hint"):
                    st.write(f"在这张片上，试着把横向调到 {plate.x}，纵向调到 {plate.y}。")
            elif obj != goal:
                st.info(f"已居中。请切到 {goal}× 物镜进行本次估测。")
            else:
                estimate = st.number_input(f"已居中 · 用 {obj}× 物镜估测圆片实际直径（µm）",
                                           min_value=1, max_value=9999, value=None, step=1,
                                           placeholder="请填整数", key=key+f"read{obj}")
                if st.button("保留估测，换至 40×" if obj == 10 else "保留估测，核对两图",
                             key=key+f"accept{obj}", type="primary", disabled=estimate is None):
                    state["low" if obj == 10 else "high"] = estimate
                    st.rerun()
    with view:
        st.markdown(scene(plate, obj, x, y), unsafe_allow_html=True)
        st.caption("十字刻度随物镜校准。相邻长刻度间隔 100 µm，每小格 25 µm。")
    return None
