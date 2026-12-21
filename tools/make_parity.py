"""Android(Kotlin) 엔진이 Python 렌더러와 똑같은 결과를 내는지 확인할 기준 파일을 만듭니다.

python tools/make_parity.py  →  android/engine/src/test/resources/parity/
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "android/engine/src/test/resources/parity"

CASES = [
    {"name": "defaults", "values": {}, "inputs": {}},
    {"name": "custom", "values": {"genre": "thriller", "target": "30s", "tone": "dark", "aspect": "9:16",
                                   "episodes": "12", "episode_no": "3", "trope": "revenge", "twist": "pov",
                                   "idea": "  야간 편의점 알바생이 CCTV로 본 것  ", "veo_dialogue_lang": "en"},
     "inputs": {"trend_report": "트렌드 A\n트렌드 B", "chosen_concept": "기획안 2번", "series_bible": "바이블",
                "prev_episode": "", "episode_script": "대본", "character_dna": "[MINJI] ...", "final_script": "최종"}},
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = render.load_manifest()
    ids = [manifest["master"]["id"]] + [s["id"] for s in manifest["steps"]]
    for case in CASES:
        for sid in ids:
            (OUT / f"{case['name']}__{sid}.md").write_text(render.render(sid, case["values"], case["inputs"]), encoding="utf-8")
    (OUT / "cases.json").write_text(json.dumps(CASES, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(CASES) * len(ids)} files → {OUT}")


if __name__ == "__main__":
    main()
