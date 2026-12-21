"""Compact menu labels. The complete official title stays on the lesson."""
from html import escape

# The order is the registry's stable identifier, not search or sort order.
_J="""显微镜下看细胞 池塘里的小生物 动植物细胞 细胞结构模型 根尖细胞分裂 人体和植物组织 草履虫的活动 植物家族 动物家族 菌落资料评议 酵母菌与霉菌 小动物住哪里 植被与温湿度 生物之间的关系 环境变化 校园绿化设计
种子里面有什么 根尖的结构 拆开一朵花 叶片的结构 种子怎样发芽 植物的一生 无土栽培 光合作用 食物怎样保存 淀粉的消化 食物的能量 设计一日食谱 血细胞 尾鳍里的血流 心脏的结构 急救情境评议 呼出的气体 肺怎样呼吸 肾脏的结构 肾脏切片 身体的反射 骨骼与关节 酒精与水蚤 传染病调查 科普海报 鸡卵的结构 性别决定模型 显性与隐性 果实的差异 保护色的秘密 眼球怎样成像 吸烟危害评议 生态瓶 植物生长环境 扦插与成活 蚕的一生 水族箱设计 酵母资料评议 酸奶资料评议 泡菜资料评议 蒸腾与水分 茎怎样运水 种子呼吸 草兔狐食物链 果实与种子 反应时间 传粉与果实 气孔与环境""".split()
_H="""营养物质 生物膜模型 叶绿体与胞质 高倍镜下的细胞 细胞三维模型 膜的通透性 质壁分离 酶的活性 叶绿体色素 光合强度 酵母呼吸评议 有丝分裂 DNA双螺旋 减数分裂装片 染色体推演 孟德尔的豌豆 遗传病调查 自然选择 选择现象评议 血液分层 pH稳定性 扦插枝条生根 水果成熟 草地样方调查 酵母种群资料 土壤动物 能量流动 分解作用评议 封闭生态瓶 环境保护 人工生态系统 酵母证据评议 土壤计数评议 乳酸发酵资料 果酒果醋资料 植物组培资料 DNA鉴定资料 DNA片段证据 细胞相对表面积 细胞周期 自由组合 标记重捕 向光性 基因频率 物种丰富度 光合与呼吸""".split()
SHORT={f'{prefix}{i:02}':name for prefix,seq in [('J',_J),('H',_H)] for i,name in enumerate(seq,1)}


def tile(lab):
    from .present import illustration
    return (f'<div class="ix-lesson"><div class="ix-plate ix-{escape(lab.kind)}"><div>'
            f'<span>{lab.id}　·　{escape(lab.kind)}</span>'
            f'<b title="{escape(lab.title)}">{escape(SHORT.get(lab.id,lab.title))}</b></div>'
            f'{illustration(lab)}</div></div>')


def contrast(lab,selected):
    import streamlit as st
    x,y=selected
    if not lab.values:
        return
    a,b=lab.values[x],lab.values[y]
    unit=escape(lab.unit)
    diff=f'{abs(b-a):.5g}'
    if '%' in unit or '％' in unit:diff+=' 个百分点'
    top=max(abs(a),abs(b),.000001)
    def bar(i,v):
        return (f'<div class="lt-bar"><span>#{i+1}</span><i><b style="width:{100*abs(v)/top:.3f}%"></b></i>'
                f'<strong>{v}</strong></div>')
    st.markdown(f'<div class="lt-plot"><div>{unit}<strong>相差 {diff}</strong></div>'
                +bar(x,a)+bar(y,b)+'</div>',unsafe_allow_html=True)
