"""GUI와 분리된 로직: 작업 세션 저장/불러오기, Veo 컷 나누기."""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path


def _base_dir() -> Path:
    # PyInstaller로 묶었을 때는 실행 파일 옆의 임시 폴더(_MEIPASS)에 templates가 있음
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


BASE_DIR = _base_dir()
sys.path.insert(0, str(BASE_DIR / "tools"))

import render  # noqa: E402

TEMPLATES_DIR = BASE_DIR / "templates"
SESSION_VERSION = 1


@dataclass
class Session:
    """사용자가 고른 조건과 붙여넣은 이전 단계 결과.

    inputs는 입력 아이디로 공유되므로, 같은 아이디를 쓰는 단계끼리 내용이 이어집니다.
    """

    values: dict = field(default_factory=dict)
    inputs: dict = field(default_factory=dict)
    veo_output: str = ""

    def to_json(self) -> str:
        return json.dumps({"version": SESSION_VERSION, "values": self.values,
                           "inputs": self.inputs, "veo_output": self.veo_output},
                          ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, text: str) -> "Session":
        data = json.loads(text)
        if not isinstance(data, dict) or "values" not in data:
            raise ValueError("작업 파일 형식이 올바르지 않습니다.")
        return cls(values=dict(data.get("values", {})), inputs=dict(data.get("inputs", {})),
                   veo_output=str(data.get("veo_output", "")))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_json(), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Session":
        return cls.from_json(path.read_text(encoding="utf-8"))


def autosave_path() -> Path:
    return Path.home() / ".webdrama_meta_prompt" / "autosave.json"


SHOT_HEADER = re.compile(r"^\s*#{0,4}\s*\**\s*SHOT\s*(\d+)\b.*$", re.IGNORECASE | re.MULTILINE)


@dataclass
class Shot:
    number: int
    title: str
    body: str


def split_shots(text: str) -> list[Shot]:
    """Claude가 만든 Veo 컷 목록을 '### SHOT n' 머리줄 기준으로 나눕니다.

    각 컷 본문에서 코드 블록 표시(```)는 빼고, 마지막 컷 뒤에 붙은 표·요약은 잘라냅니다.
    """
    matches = list(SHOT_HEADER.finditer(text))
    shots: list[Shot] = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        chunk = text[m.end():end]
        lines = []
        for line in chunk.splitlines():
            if line.strip().startswith("```"):
                continue
            lines.append(line)
        body = "\n".join(lines).strip()
        if i + 1 == len(matches):
            body = _cut_trailer(body)
        title = m.group(0).strip().lstrip("#* ").rstrip("* ")
        shots.append(Shot(number=int(m.group(1)), title=title, body=body))
    return shots


def _cut_trailer(body: str) -> str:
    """마지막 컷 뒤의 요약 표나 편집 노트를 잘라냅니다 (Avoid 줄 다음의 빈 줄 이후)."""
    lines = body.splitlines()
    for idx, line in enumerate(lines):
        if line.strip().lower().startswith("avoid:"):
            keep = lines[: idx + 1]
            # Avoid 다음에 바로 이어지는 EDIT 메모는 컷에 포함
            for extra in lines[idx + 1:]:
                if extra.strip().upper().startswith("EDIT:"):
                    keep.append(extra)
                elif extra.strip():
                    break
            return "\n".join(keep).strip()
    return body


def shot_prompt(shot: Shot) -> str:
    """Veo에 붙여넣을 본문 (머리줄 없이 필드만)."""
    return "\n".join(l for l in shot.body.splitlines() if not l.strip().upper().startswith("EDIT:")).strip()
