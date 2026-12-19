"""Build the same eighteen tasks offline from the teaching tables. No accounts."""
from functools import lru_cache
from pathlib import Path
import json
from . import studio


def groups():
    from .studio_eco import CASES as ecology
    from .studio_plants import CASES as plants
    from .studio_structure import CASES as structure
    return {'植物与环境':plants,'结构与功能':structure,'生态与演化':ecology}


@lru_cache(maxsize=144)
def diagram(code,n):
    from . import studio_plants_svg, studio_eco_svg, studio_structure_svg
    studio.bits(n)
    drawer=dict(zip(groups(),[studio_plants_svg,studio_structure_svg,studio_eco_svg]))
    for name,bank in groups().items():
        if code in bank:
            return drawer[name].diagram(code,n)
    raise ValueError('请核对课号。')


@lru_cache(maxsize=1)
def book():
    bank={}
    for name,cases in groups().items():
        for code,c in cases.items():
            studio.validate_case(c)
            bank[code]=dict(c,theme=name,images=[diagram(code,n) for n in range(8)],
                            averages=[float(studio.mean(c,n)) for n in range(8)])
    payload=json.dumps(dict(bank=bank,pred=studio.PREDICTIONS,start=studio.START,
                            verdict=studio.VERDICTS,limit=studio.MAX_TESTS),
                       ensure_ascii=False,separators=(',',':')).replace('<', r'\u003c')
    return Path(__file__).with_name('studio_book.html').read_text(encoding='utf-8').replace(
        '__LABS__',payload).encode('utf-8')


if __name__=='__main__':
    Path('BioHPS_Studio.html').write_bytes(book())
