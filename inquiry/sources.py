"""Primary sources with separately authored questions; no implied historic quotations."""
from dataclasses import dataclass
from .catalog import option_order


@dataclass(frozen=True)
class Source:
    title: str
    cite: str
    url: str
    finding: str
    question: str
    alternatives: tuple[str, str]
    reason: str
    debate: str

    def evidence(self):
        return f'史料转述 · {self.cite} ｜ {self.finding}'

SOURCES = {
    'J01': Source(
        '一立方英寸的小室，胡克逐个数过吗？',
        '1665 · 胡克《显微图谱》观察十八',
        'https://www.gutenberg.org/cache/epub/15491/pg15491-images.html#:~:text=I%20told%20several%20lines',
        '胡克在软木上数了几排小室。在约 1/18 英寸长的一段里，通常排着约 60 个。他由此估算一立方英寸中有多少个小室。',
        '原书中的哪一个数字更接近直接观察？',
        ('短短一排里约有 60 个小室', '一立方英寸里大约有 12.6 亿个小室'),
        '沿一个方向计数，每英寸约有 60 × 18 个。再把 1080 连乘三次，才得到约 12.6 亿。这个估算还假设三个方向的排列密度相近。',
        '另一组同学只拿到放大后的插图。为了让他们能检查你的估算，还应在图上保留什么？'),
    'H16': Source(
        '同有两类，为什么长茎占了近四分之三？',
        '1865 年报告 · 孟德尔《植物杂交试验》英译本，茎长试验 7',
        'https://cs.brown.edu/people/rblumber/MendelWeb/archive/Mendel.Experiments.html#:~:text=Out%20of%201064%20plants',
        '孟德尔记录了杂种自交后代的茎长。共 1,064 株，其中长茎 787 株、短茎 277 株。',
        '在本课完全显性的模型中，哪个预期与这次记录更接近？',
        ('Aa × Aa，长茎占 3/4', 'Aa × aa，长茎占 1/2'),
        '787 ÷ 1064 约为 73.97%，离 75% 约 1.03 个百分点，离 50% 约 23.97 个百分点。接近程度提供比较依据，比例本身无法唯一还原亲本。',
        '如果另一组只公开“有两类”，省去了亲本和各类数量，你还会同意把两组的记录合并吗？'),
    'H24': Source(
        '为什么隔年还要找回同一块地？',
        '1905 · 克莱门茨《生态学研究方法》第 211、212 节',
        'https://www.gutenberg.org/files/73420/73420-h/73420-h.htm#:~:text=The%20Permanent%20Quadrat',
        '克莱门茨介绍了固定样方。研究者在不同季节或年份回到相同地点，把每次记录的图和日期联系起来，追踪当地变化。',
        '连续几年只复查路边同一小块地，能更直接地回答哪个问题？',
        ('这块地的植被这几年怎样变化', '整片草地今年的平均密度是多少'),
        '固定位置便于比较同一地点随时间的变化。只在路边反复测量，仍然缺少草地内部的信息。',
        '另一班打算复查这块地。仅给出每年的平均数，能让他们找到相同位置、核对变化吗？'),
}


def render(code, report, k):
    import streamlit as st
    src = SOURCES[code]
    with st.expander('科学史档案　' + src.title):
        st.caption(f'史料转述　·　[{src.cite}]({src.url})')
        st.write(src.finding)
        st.caption('以下问题由课程编写。保存后，史料可在本轮报告中引用。')
        saved = report['data'].get('source_check')
        if saved:
            st.write('你的判断　' + saved['selected'])
            (st.success if saved['supported'] else st.info)(saved['reason'])
            st.markdown('**给同伴的复核问题**')
            st.write(saved['debate'])
        else:
            with st.form(k + 'source_form'):
                answer = st.radio(src.question, option_order(2, k + st.session_state.ix_nonce + 'history'),
                                  format_func=lambda i: src.alternatives[i], index=None, key=k+'historian')
                if st.form_submit_button('保存判断并收录史料'):
                    if answer is None:
                        st.warning('请先选择一项。')
                    else:
                        return answer
    return None
