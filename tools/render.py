"""템플릿 렌더러.

Python GUI와 Android 앱이 똑같이 따를 렌더링 규칙의 기준 구현입니다.

규칙
- {{include:경로}}  : templates/ 기준 경로의 파일 내용으로 바꿉니다 (중첩 가능).
- {{input:아이디}}  : 사용자가 붙여넣은 이전 단계 결과. 비어 있으면 manifest의 empty_prompt.
- {{변수아이디}}    : select는 고른 옵션의 prompt, number는 숫자, text는 값(비면 empty_prompt).

사용 예
    python tools/render.py concept --set genre=thriller --input trend_report=report.txt
    python tools/render.py --all --out examples/
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
PLACEHOLDER = re.compile(r"\{\{\s*([a-zA-Z_]+:)?([^{}\s]+)\s*\}\}")


class RenderError(ValueError):
    pass


def load_manifest(templates_dir: Path = TEMPLATES_DIR) -> dict:
    return json.loads((templates_dir / "manifest.json").read_text(encoding="utf-8"))


def default_values(manifest: dict) -> dict:
    return {v["id"]: v.get("default", "") for v in manifest["variables"]}


def _variable_text(var: dict, value) -> str:
    kind = var["type"]
    if kind == "select":
        for opt in var["options"]:
            if str(opt["value"]) == str(value):
                return opt["prompt"]
        raise RenderError(f"'{var['id']}'에 없는 옵션입니다: {value}")
    if kind == "number":
        num = _to_int(value, var["id"])
        lo, hi = var.get("min"), var.get("max")
        if (lo is not None and num < lo) or (hi is not None and num > hi):
            raise RenderError(f"'{var['id']}' 값은 {lo}~{hi} 사이여야 합니다: {num}")
        return str(num)
    text = str(value or "").strip()
    return text if text else var.get("empty_prompt", "")


def _to_int(value, name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        raise RenderError(f"'{name}' 값이 숫자가 아닙니다: {value}") from None


def _template_file(templates_dir: Path, key: str) -> Path:
    """include 경로가 templates 폴더 밖을 가리키지 않는지 확인합니다."""
    base = templates_dir.resolve()
    path = (templates_dir / key).resolve()
    if path != base and base not in path.parents:
        raise RenderError(f"templates 폴더 밖의 파일은 include할 수 없습니다: {key}")
    return path


def find_step(manifest: dict, step_id: str) -> dict:
    if step_id == manifest["master"]["id"]:
        return manifest["master"]
    for step in manifest["steps"]:
        if step["id"] == step_id:
            return step
    raise RenderError(f"없는 단계입니다: {step_id}")


def render(step_id: str, values: dict | None = None, inputs: dict | None = None,
           templates_dir: Path = TEMPLATES_DIR) -> str:
    manifest = load_manifest(templates_dir)
    step = find_step(manifest, step_id)
    merged = default_values(manifest)
    merged.update(values or {})
    inputs = inputs or {}
    variables = {v["id"]: v for v in manifest["variables"]}
    step_inputs = {i["id"]: i for i in step.get("inputs", [])}

    if "episode_no" in merged and "episodes" in merged and \
            _to_int(merged["episode_no"], "episode_no") > _to_int(merged["episodes"], "episodes"):
        raise RenderError("이번 회차가 총 회차 수보다 큽니다.")

    def replace(match: re.Match, depth: int) -> str:
        kind, key = (match.group(1) or "").rstrip(":"), match.group(2)
        if kind == "include":
            if depth > 5:
                raise RenderError("include가 너무 깊게 중첩되었습니다.")
            text = _template_file(templates_dir, key).read_text(encoding="utf-8").strip()
            return PLACEHOLDER.sub(lambda m: replace(m, depth + 1), text)
        if kind == "input":
            spec = step_inputs.get(key)
            if spec is None:
                raise RenderError(f"manifest에 정의되지 않은 입력입니다: {key}")
            text = str(inputs.get(key, "") or "").strip()
            if text:
                return text
            if spec.get("optional"):
                return spec.get("empty_prompt", "(없음)")
            return f"[여기에 '{spec['label']}' 내용을 붙여넣으세요]"
        if kind:
            raise RenderError(f"알 수 없는 자리표시자 종류입니다: {kind}")
        if key not in variables:
            raise RenderError(f"manifest에 정의되지 않은 변수입니다: {key}")
        return _variable_text(variables[key], merged.get(key))

    template = (templates_dir / step["file"]).read_text(encoding="utf-8")
    return PLACEHOLDER.sub(lambda m: replace(m, 0), template).strip() + "\n"


def _parse_pairs(pairs: list[str]) -> dict:
    out = {}
    for pair in pairs:
        if "=" not in pair:
            raise RenderError(f"'키=값' 형식이어야 합니다: {pair}")
        k, v = pair.split("=", 1)
        out[k] = v
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="웹드라마 메타 프롬프트 렌더러")
    parser.add_argument("step", nargs="?", help="단계 아이디 (master, trend, concept, bible, script, review, veo)")
    parser.add_argument("--set", action="append", default=[], metavar="변수=값")
    parser.add_argument("--input", action="append", default=[], metavar="입력=파일경로")
    parser.add_argument("--all", action="store_true", help="모든 단계를 기본값으로 렌더링")
    parser.add_argument("--out", type=Path, help="--all과 함께: 결과를 저장할 폴더")
    args = parser.parse_args(argv)

    try:
        values = _parse_pairs(args.set)
        inputs = {k: Path(p).read_text(encoding="utf-8") for k, p in _parse_pairs(args.input).items()}
        if args.all:
            manifest = load_manifest()
            ids = [manifest["master"]["id"]] + [s["id"] for s in manifest["steps"]]
            for sid in ids:
                text = render(sid, values, inputs)
                if args.out:
                    args.out.mkdir(parents=True, exist_ok=True)
                    (args.out / f"{sid}.md").write_text(text, encoding="utf-8")
                else:
                    print(f"===== {sid} =====\n{text}")
            return 0
        if not args.step:
            parser.error("단계 아이디를 주거나 --all을 쓰세요.")
        sys.stdout.write(render(args.step, values, inputs))
        return 0
    except (RenderError, OSError) as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
