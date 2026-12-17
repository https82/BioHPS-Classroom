"""Check J01's geometric calibration, staged estimates and one-click evidence."""
from xml.etree import ElementTree as ET

import pytest
from streamlit.testing.v1 import AppTest

from inquiry import optics_lab as optics
from inquiry import records as db


@pytest.mark.parametrize("plate", optics.PLATES)
def test_all_targets_are_reachable_and_the_scale_changes_with_the_image(plate):
    assert all(abs(v) <= 600 and v % 50 == 0 for v in (plate.x, plate.y))
    assert optics.visibility(plate, 10, 0, 0) == "圆片偏离中心"
    assert optics.visibility(plate, 40, 0, 0) == "圆片在视野外"
    assert optics.visibility(plate, 40, plate.x - 200, plate.y) == "圆片被截断"
    assert optics.visibility(plate, 40, plate.x + 350, plate.y) == "圆片在视野外"
    low = optics.project(plate, 10, 0, 0)
    high = optics.project(plate, 40, 0, 0)
    assert high == pytest.approx(tuple(v * 4 for v in low))
    assert low[0] * plate.x > 0 and low[1] * plate.y < 0
    for lens in optics.LENSES:
        assert optics.visibility(plate, lens, plate.x, plate.y) == "已居中"
        x, y, r, bar = optics.project(plate, lens, plate.x, plate.y)
        assert (x, y) == (0, 0)
        assert (2 * r / bar) * 100 == pytest.approx(plate.diameter)
        assert (2 * optics.RADIUS / bar) * 100 == pytest.approx(18000 / lens)
        svg = ET.fromstring(optics.scene(plate, lens, plate.x, plate.y))
        assert svg.get("role") == "img" and "已居中" in svg.get("aria-label")
        assert svg.find(".//{*}clipPath/{*}circle").get("r") == str(optics.RADIUS)
        assert len([n for n in svg.iter() if n.get("id")]) == 3


def test_feedback_refers_to_the_students_measurements_and_does_not_mark_a_grade():
    a = optics.PLATES[0]
    assert "半径" in optics.feedback(a, 100, 200)
    assert "四倍" in optics.feedback(a, 200, 800)
    assert "一致" in optics.feedback(a, 300, 300)
    assert "半个小格" in optics.feedback(a, 188, 212)
    assert "半个小格" not in optics.feedback(a, 187, 212)
    with pytest.raises(ValueError):
        optics.field(0)
    for values in [("自填", 200, 200), ("保持不变", None, 4), ("保持不变", 7, False),
                   ("保持不变", -1, 3), ("保持不变", 5, 10000)]:
        with pytest.raises(ValueError):
            optics.observation(a, *values)


def test_prediction_centering_lens_switch_save_and_replay(monkeypatch, tmp_path):
    monkeypatch.setenv("BIOHPS_DEMO_DB", str(tmp_path / "optics.sqlite"))
    db.initialize()
    ref = db.predict("s1", "J01", 2, "")
    app = AppTest.from_string("""
import streamlit as st
from inquiry.optics_lab import render
record = render("report")
if record:
    st.text(record)
""", default_timeout=15)

    def run():
        app.run()
        assert not app.exception

    run()
    assert app.radio[0].value is None and app.button[0].disabled
    app.radio[0].set_value(optics.PREDICTIONS[0])
    run()
    app.button[0].click()
    run()
    assert len(app.slider) == 2 and not app.number_input
    app.radio[0].set_value(40)
    run()
    assert "视野外" in app.caption[-1].value and not app.number_input
    app.slider[0].set_value(450)
    app.slider[1].set_value(300)
    run()
    assert not app.number_input and "10×" in app.info[0].value
    app.radio[0].set_value(10)
    run()
    assert app.number_input[0].value is None and app.button[0].disabled
    for obj, value in [(10, 200), (40, 800)]:
        assert app.radio[0].value == obj and not app.text
        app.number_input[0].set_value(value)
        run()
        app.button[0].click()
        run()
    assert not app.text and "四倍" in app.info[0].value
    app.button[0].click()
    run()
    record = app.text[0].value
    assert record.startswith("模拟汇总 · ") and len(record) <= 650
    assert optics.PREDICTIONS[0] in record and "200、800 µm" in record
    assert db.observe("s1", ref, record)
    assert not db.observe("s1", ref, record)
    assert db.pool(db.reports("s1", "J01")[0])[3] == record
    run()
    assert not app.text
    app.button[1].click()
    run()
    assert not app.text and app.radio[0].value is None and app.button[0].disabled
    assert "标尺片 B" in app.markdown[0].value


if __name__ == "__main__":
    import streamlit as st
    st.set_page_config(layout="wide")
    with st.expander("J01", expanded=True):
        if optics.render("review"):
            st.success("OK")
