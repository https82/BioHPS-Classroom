"""Standalone teacher preview. No database, no learner records, no network."""
from functools import lru_cache
import json
from pathlib import Path

from .probe_cases import PROBES
from .probe_paper import paper_html, guide_html
from .workbook import LESSONS

EXAMPLE = {
    'B': '只有三块地，30 除以 6 得到每平方米 5 株。重复算甲会多算低密度的位置，算成 3.8。复核可以检查计数，其他地方有多少株还不知道。',
    'A': '一共查了五次，4 加 8 加三个 12 得到 48，除以 10 得每平方米 4.8 株。两人都数过了，我觉得这个数可以代表整块草地。',
}

TARGETS = {
    'H24':'两次复核，增加了几块样方？',
    'J01':'没看见的物点去了哪里？',
    'J34':'没有气流，能断定气道关闭吗？',
    'J24':'提高一个条件，效果总是一样吗？',
    'H07':'一侧重新贴壁，能判断完全复原吗？',
    'H16':'三个后代表型相同，能锁定亲本吗？',
}


@lru_cache(maxsize=1)
def kit():
    folder = Path(__file__).parent
    data = {c:dict(title=LESSONS[c], target=TARGETS[c], cases=PROBES[c],
                   pages={f:paper_html(c, f) for f in 'AB'}, guide=guide_html(c)) for c in TARGETS}
    payload = json.dumps(dict(materials=data, sample=EXAMPLE), ensure_ascii=False,
                         separators=(',', ':')).replace('<', r'\u003c')
    template = (folder/'probe_kit.html').read_text(encoding='utf-8')
    return template.replace('__KIT__',payload).encode('utf-8')


if __name__ == '__main__':
    Path('BioHPS_Teacher.html').write_bytes(kit())
