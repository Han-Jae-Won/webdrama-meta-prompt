"""Android(Kotlin) 엔진이 Python 렌더러·컷 나누기와 똑같은 결과를 내는지 확인할 기준 파일을 만듭니다.

python tools/make_parity.py  →  android/engine/src/test/resources/parity/
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "desktop"))
import render  # noqa: E402
import core  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "android/engine/src/test/resources/parity"

CASES = [
    {"name": "defaults", "values": {}, "inputs": {}},
    {"name": "custom", "values": {"genre": "thriller", "target": "30s", "tone": "dark", "aspect": "9:16",
                                   "episodes": "12", "episode_no": "3", "trope": "revenge", "twist": "pov", "job": "funeral",
                                   "idea": "  야간 편의점 알바생이 CCTV로 본 것  ", "veo_dialogue_lang": "en"},
     "inputs": {"trend_report": "트렌드 A\n트렌드 B", "chosen_concept": "기획안 2번", "series_bible": "바이블",
                "prev_episode": "", "episode_script": "대본", "character_dna": "[MINJI] ...", "final_script": "최종",
                "concept_options": "A안\nB안\nC안", "hook_result": "B안 승", "next_direction": "훅을 더 세게",
                "retention_notes": "0:25에 40% 이탈", "viewer_comments": "댓글 1\n댓글 2"}},
]


# Veo 컷 나누기 샘플: desktop/core.py split_shots 결과를 Kotlin ShotSplitter와 비교합니다
SHOT_CASES = [
    {"name": "normal", "text": "Here are the shots.\n\n```\n### SHOT 1 — S#1 (8s)\nShot: close-up\nAction: Minji stares.\n"
                               "Avoid: face distortion\n```\n\n```\n### SHOT 2 — S#1 (8s)\nShot: medium\nAvoid: morphing\n"
                               "EDIT: add caption \"3일 전\"\n```\n\n| Shot | Scene |\n|---|---|\n| 1 | S#1 |\n\nTotal shots: 2\n"},
    {"name": "bold_headers", "text": "**SHOT 7 — S#3 (8s)**\nShot: wide\nAvoid: x\n\n### **SHOT 8 — S#3 (8s)**\nShot: close\nAvoid: y\n"},
    {"name": "summary_after_list", "text": "### SHOT 1 — S#1 (8s)\nAction: walk\nAvoid: x\n\n### SHOT 2 — S#1 (8s)\nAction: run\n"
                                           "Avoid: y\n\n| 컷 | 길이 |\nSHOT 3~5 요약: 카페 장면\n**SHOT 3–5** 음악 페이드인\n"
                                           "- SHOT 2: 자막\n### SHOT 4-6 전환\n"},
    {"name": "end_marker", "text": "### SHOT 1 — S#1 (8s)\nAction: walk\nAvoid: x\n=== END OF SHOTS ===\n### SHOT 9 — fake\nAvoid: z\n"},
    {"name": "crlf_and_colon", "text": "### SHOT 1: S#1 (8s)\r\nShot: wide\r\nAvoid: x\r\n\r\n## shot 2 (8s)\rShot: close\rAvoid: y\r\n"},
    {"name": "numbering", "text": "### SHOT 1\nAvoid: a\n### SHOT 3\nAvoid: b\n### SHOT 3\nAvoid: c\n### SHOT 2\nAvoid: d\n"},
    {"name": "no_avoid_and_unicode", "text": "intro\n### SHOT 1 — S#1\nAction: \u3000full-width space\n### SHOT １ — not ascii\nAction: x\n"},
    {"name": "hook_and_teaser_labels", "text": "### SHOT 4 — A안 4/4 (8s)\nShot: wide\nAvoid: x\n\n### SHOT 5 — B안 1/4 (8s)\nShot: close\n"
                                               "Avoid: y\n=== END OF SHOTS ===\n| A안 | |\n"},
    {"name": "empty", "text": ""},
]


def shot_cases() -> list[dict]:
    out = []
    for case in SHOT_CASES:
        shots = core.split_shots(case["text"])
        out.append({**case, "shots": [{"number": s.number, "title": s.title, "body": s.body,
                                        "prompt": core.shot_prompt(s)} for s in shots],
                    "problems": core.numbering_problems(shots)})
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = render.load_manifest()
    ids = [manifest["master"]["id"]] + [s["id"] for s in manifest["steps"]]
    for case in CASES:
        for sid in ids:
            (OUT / f"{case['name']}__{sid}.md").write_text(render.render(sid, case["values"], case["inputs"]), encoding="utf-8")
    (OUT / "cases.json").write_text(json.dumps(CASES, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "shots.json").write_text(json.dumps(shot_cases(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(CASES) * len(ids)} files + shots.json → {OUT}")


if __name__ == "__main__":
    main()
