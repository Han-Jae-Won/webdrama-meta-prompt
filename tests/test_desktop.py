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


def test_summary_after_shot_list_is_not_a_shot():
    # 리뷰 H1 재현: 편집 노트의 'SHOT 3~5' 줄이 가짜 컷을 만들고 표 행이 2번 컷에 섞이던 문제
    text = ("### SHOT 1 — S#1 (8s)\nAction: walk\nAvoid: x\n\n### SHOT 2 — S#1 (8s)\nAction: run\nAvoid: y\n\n"
            "| 컷 | 길이 |\nSHOT 3~5 요약: 카페 장면\n- SHOT 2: 자막\n**SHOT 3–5** 음악")
    shots = core.split_shots(text)
    assert [s.number for s in shots] == [1, 2]
    assert core.shot_prompt(shots[1]) == "Action: run\nAvoid: y"


def test_end_marker_stops_splitting_and_trailer_is_cut_for_every_shot():
    text = ("### SHOT 1 — S#1\nAction: a\nAvoid: x\n\n| table row |\n### SHOT 2 — S#1\nAction: b\nAvoid: y\n"
            "=== END OF SHOTS ===\n### SHOT 3 — fake\nAvoid: z")
    shots = core.split_shots(text)
    assert [s.number for s in shots] == [1, 2]
    assert "table" not in shots[0].body


def test_numbering_problems():
    shots = core.split_shots("### SHOT 1\nAvoid: a\n### SHOT 3\nAvoid: b\n### SHOT 3\nAvoid: c\n### SHOT 2\nAvoid: d")
    problems = core.numbering_problems(shots)
    assert any("중복" in p for p in problems)
    assert any("건너뜁니다: 1 다음 3" in p for p in problems)
    assert any("거꾸로 갑니다: 3 다음 2" in p for p in problems)
    assert core.numbering_problems(core.split_shots(VEO_OUTPUT)) == []


def test_session_roundtrip(tmp_path):
    s = core.Session(values={"genre": "thriller"}, inputs={"series_bible": "바이블"}, veo_output="v")
    path = tmp_path / "work.json"
    s.save(path)
    loaded = core.Session.load(path)
    assert loaded == s
    with pytest.raises(ValueError):
        core.Session.from_json("[]")
    s.done_shots = [3, 1]
    assert core.Session.from_json(s.to_json()).done_shots == [1, 3]


def test_session_from_json_validates_types():
    s = core.Session.from_json('{"values": {"genre": null, "episodes": 8, "x": [1], "b": true}, '
                               '"inputs": {"trend_report": null, "n": 5}, "veo_output": null, "done_shots": "x"}')
    assert s.values == {"episodes": 8}
    assert s.inputs == {"n": "5"}
    assert s.veo_output == ""
    assert s.done_shots == []
    assert core.Session.from_json('{"values": {}, "inputs": null}').inputs == {}
    for bad in ('{"values": 5}', '{"values": {}, "inputs": "x"}'):
        with pytest.raises(ValueError):
            core.Session.from_json(bad)


def test_save_is_atomic_and_keeps_old_file_on_failure(tmp_path, monkeypatch):
    path = tmp_path / "sub" / "autosave.json"
    core.Session(values={"a": "1"}).save(path)
    old = path.read_text(encoding="utf-8")

    def boom(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(core.os, "replace", boom)
    with pytest.raises(OSError):
        core.Session(values={"a": "2"}).save(path)
    assert path.read_text(encoding="utf-8") == old
    assert [p.name for p in path.parent.iterdir()] == ["autosave.json"]  # 임시 파일도 남지 않음


def test_quarantine_broken_keeps_the_file(tmp_path):
    from datetime import datetime

    path = tmp_path / "autosave.json"
    path.write_text("{broken", encoding="utf-8")
    now = datetime(2026, 12, 22, 9, 30, 0)
    first = core.quarantine_broken(path, now=now)
    assert first.name == "autosave.broken-20261222-093000.json"
    assert not path.exists() and first.read_text(encoding="utf-8") == "{broken"
    path.write_text("{again", encoding="utf-8")
    second = core.quarantine_broken(path, now=now)
    assert second.name == "autosave.broken-20261222-093000-1.json"


def test_draw_story_avoids_auto_duplicates_and_repeats():
    import random

    manifest = core.render.load_manifest()
    current = core.render.default_values(manifest)
    for seed in range(500):
        picked = core.draw_story(manifest, current, random.Random(seed))
        assert list(picked) == ["job", "trope", "twist", "genre"]
        assert len(set(picked.values())) == 4
        assert not {"auto", "unusual_world"} & set(picked.values())
        assert any(current[k] != v for k, v in picked.items())
        core.render.render("concept", picked)
        current.update(picked)
    assert core.story_summary(manifest, {"job": "funeral", "trope": "contract", "twist": "fake_docu", "genre": "romance"}) \
        == "장례지도사 + 계약 관계 + 형식 실험: 페이크 다큐 + 로맨스"


def test_gui_draw_and_undo(tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setattr(core, "autosave_path", lambda: tmp_path / "autosave.json")
    from PySide6.QtWidgets import QApplication
    import app as desktop_app

    qt = QApplication.instance() or QApplication([])
    win = desktop_app.MainWindow()
    win.form._widgets["idea"].setPlainText("내 메모")
    before = dict(win.session.values)
    assert not win.undo_draw_btn.isEnabled()
    win.draw_story()
    first = dict(win.session.values)
    assert first["job"] != "auto" and first["idea"] == "내 메모" and first["target"] == before["target"]
    assert win.draw_result.text() == core.story_summary(win.manifest, first)
    win.draw_story()
    win.undo_draw()
    assert win.session.values == first
    win.undo_draw()
    assert win.session.values == before and not win.undo_draw_btn.isEnabled()
    win.close()
    qt.processEvents()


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


def test_gui_broken_autosave_stale_shots_and_done_shots(tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    autosave = tmp_path / "autosave.json"
    monkeypatch.setattr(core, "autosave_path", lambda: autosave)
    from PySide6.QtWidgets import QApplication
    import app as desktop_app

    qt = QApplication.instance() or QApplication([])

    # 깨진 자동 저장본은 덮어쓰지 않고 따로 보관
    autosave.write_text("{broken", encoding="utf-8")
    win = desktop_app.MainWindow()
    kept = list(tmp_path.glob("autosave.broken-*.json"))
    assert len(kept) == 1 and kept[0].read_text(encoding="utf-8") == "{broken"
    win._write_autosave()
    assert kept[0].read_text(encoding="utf-8") == "{broken"

    # 원문을 고치면 컷 목록이 '오래됨'이 되고 복사가 막힘
    veo = win.veo_tab
    veo.source.setPlainText(VEO_OUTPUT)
    veo.split()
    assert not veo.is_stale() and veo.next_btn.isEnabled()
    veo.copy_current(advance=True)
    assert win.session.done_shots == [1]
    veo.source.setPlainText(VEO_OUTPUT + "\n### SHOT 3 — S#2 (8s)\nAvoid: x\n")
    assert veo.is_stale() and not veo.next_btn.isEnabled()
    veo.split()
    assert len(veo.shots) == 3 and win.session.done_shots == []

    # 완료 표시는 세션에 저장되어 다시 열어도 남음
    veo.copy_current(advance=False)
    win._write_autosave()
    win.close()
    win2 = desktop_app.MainWindow()
    assert win2.session.done_shots == [1]
    assert "완료 1 / 3" in win2.veo_tab.progress.text()
    win2.close()
    qt.processEvents()
