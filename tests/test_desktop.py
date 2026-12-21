import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "desktop"))

import core  # noqa: E402

VEO_OUTPUT = """Here are the shots.

```
### SHOT 1 — S#1 (8s)
Shot: close-up, eye level
Characters: [MINJI] Korean woman, 27 years old
Action: Minji stares at her phone.
Camera: slow push-in
Dialogue: MINJI says, "이게 무슨 소리야?"
Avoid: face distortion, on-screen text
```

```
### SHOT 2 — S#1 (8s)
Shot: medium shot
Action: She stands up.
Avoid: morphing
EDIT: add caption "3일 전"
```

| Shot | Scene |
|---|---|
| 1 | S#1 |

Total shots: 2
"""


def test_split_shots_parses_headers_and_cuts_trailer():
    shots = core.split_shots(VEO_OUTPUT)
    assert [s.number for s in shots] == [1, 2]
    assert shots[0].title.startswith("SHOT 1")
    assert "```" not in shots[0].body
    assert shots[0].body.endswith("Avoid: face distortion, on-screen text")
    assert "Total shots" not in shots[1].body
    assert "EDIT:" in shots[1].body
    assert "EDIT:" not in core.shot_prompt(shots[1])


def test_split_shots_handles_bold_headers_and_empty():
    assert core.split_shots("") == []
    shots = core.split_shots("**SHOT 7 — S#3 (8s)**\nShot: wide\nAvoid: x")
    assert shots[0].number == 7


def test_session_roundtrip(tmp_path):
    s = core.Session(values={"genre": "thriller"}, inputs={"series_bible": "바이블"}, veo_output="v")
    path = tmp_path / "work.json"
    s.save(path)
    loaded = core.Session.load(path)
    assert loaded == s
    with pytest.raises(ValueError):
        core.Session.from_json("[]")


def test_gui_smoke(tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setattr(core, "autosave_path", lambda: tmp_path / "autosave.json")
    from PySide6.QtWidgets import QApplication
    import app as desktop_app

    qt = QApplication.instance() or QApplication([])
    win = desktop_app.MainWindow()
    tab = win.prompt_tab
    assert "제작팀" in tab.preview.toPlainText()  # master prompt first

    # 기획 단계로 이동해 입력을 넣으면 미리보기에 반영
    tab.steps.setCurrentRow(2)
    assert tab.current_step()["id"] == "concept"
    tab._input_edits["trend_report"].setPlainText("트렌드 메모 ABC")
    assert "트렌드 메모 ABC" in tab.preview.toPlainText()

    # 조건 변경이 반영
    combo = win.form._widgets["genre"]
    combo.setCurrentIndex(combo.findData("horror"))
    assert "- 장르: 호러" in tab.preview.toPlainText()

    # 같은 입력 아이디는 단계끼리 공유되지 않는 별개 칸이지만 세션에 저장됨
    win._write_autosave()
    assert "트렌드 메모 ABC" in (tmp_path / "autosave.json").read_text(encoding="utf-8")

    # Veo 도우미
    win.tabs.setCurrentIndex(1)
    win.veo_tab.source.setPlainText(VEO_OUTPUT)
    win.veo_tab.split()
    assert win.veo_tab.list.count() == 2
    win.veo_tab.copy_current(advance=True)
    assert win.veo_tab.list.currentRow() == 1
    assert "완료 1 / 2" in win.veo_tab.progress.text()
    win.close()
    qt.processEvents()
