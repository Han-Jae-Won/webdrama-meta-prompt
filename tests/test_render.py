import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import render  # noqa: E402

MANIFEST = render.load_manifest()
ALL_IDS = [MANIFEST["master"]["id"]] + [s["id"] for s in MANIFEST["steps"]]


@pytest.mark.parametrize("step_id", ALL_IDS)
def test_every_step_renders_without_leftover_placeholders(step_id):
    text = render.render(step_id)
    assert "{{" not in text and "}}" not in text


@pytest.mark.parametrize("step_id", ALL_IDS)
def test_every_select_option_renders(step_id):
    for var in MANIFEST["variables"]:
        for opt in var.get("options", []):
            render.render(step_id, {var["id"]: opt["value"]})


def test_template_files_and_placeholders_match_manifest():
    var_ids = {v["id"] for v in MANIFEST["variables"]}
    for step in MANIFEST["steps"] + [MANIFEST["master"]]:
        text = (render.TEMPLATES_DIR / step["file"]).read_text(encoding="utf-8")
        input_ids = {i["id"] for i in step.get("inputs", [])}
        used_inputs = set(re.findall(r"\{\{input:([^}]+)\}\}", text))
        assert used_inputs == input_ids, step["id"]
        for name in re.findall(r"\{\{([a-z_]+)\}\}", text):
            assert name in var_ids, (step["id"], name)


def test_values_and_inputs_are_inserted():
    text = render.render("concept", {"genre": "thriller", "idea": "야간 편의점 알바생"},
                         {"trend_report": "트렌드 리포트 본문"})
    assert "스릴러·범죄" in text
    assert "야간 편의점 알바생" in text
    assert "트렌드 리포트 본문" in text


def test_empty_optional_input_uses_empty_prompt_and_required_shows_hint():
    assert "트렌드 리포트는 없습니다" in render.render("concept")
    assert "[여기에 '1단계에서 고른 기획안' 내용을 붙여넣으세요]" in render.render("bible")


def test_new_steps_carry_their_rules():
    for step in ("concept", "master"):
        assert "[뻔한 답 금지]" in render.render(step)
    for step in ("hook", "veo", "publish"):  # 앱이 컷을 나눌 수 있는 형식과 끝 표시
        text = render.render(step)
        assert "### SHOT {number}" in text and "\n=== END OF SHOTS ===\n" in text
    assert "장례지도사" in render.render("concept", {"job": "funeral"})
    assert "지시서 본문" in render.render("script", inputs={"next_direction": "지시서 본문"})


def test_invalid_values_raise():
    with pytest.raises(render.RenderError):
        render.render("concept", {"genre": "nope"})
    with pytest.raises(render.RenderError):
        render.render("script", {"episodes": 3, "episode_no": 5})


def test_cli_reports_bad_input_without_traceback(tmp_path, capsys):
    assert render.main(["concept", "--set", "episodes=abc"]) == 1
    assert render.main(["concept", "--set", "episode_no=x"]) == 1
    assert render.main(["concept", "--input", f"trend_report={tmp_path / 'missing.txt'}"]) == 1
    err = capsys.readouterr().err
    assert "Traceback" not in err and err.count("오류:") == 3


def test_include_outside_templates_is_rejected(tmp_path):
    (tmp_path / "templates").mkdir()
    (tmp_path / "secret.md").write_text("secret", encoding="utf-8")
    with pytest.raises(render.RenderError):
        render._template_file(tmp_path / "templates", "../secret.md")
    assert render._template_file(render.TEMPLATES_DIR, "partials/veo_rules.md").exists()
