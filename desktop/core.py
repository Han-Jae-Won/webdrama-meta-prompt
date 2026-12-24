"""GUI와 분리된 로직: 작업 세션 저장/불러오기, Veo 컷 나누기."""
from __future__ import annotations

import json
import os
import random
import re
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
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


def _clean_map(raw, key: str, keep_numbers: bool) -> dict:
    """작업 파일의 values/inputs를 검사합니다. 없거나 null이면 빈 dict, dict가 아니면 오류.

    값이 null이거나 목록·객체면 빼고, 숫자는 inputs에서는 문자열로 바꿉니다.
    """
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError(f"작업 파일의 '{key}' 형식이 올바르지 않습니다.")
    out = {}
    for k, v in raw.items():
        if isinstance(v, str):
            out[str(k)] = v
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[str(k)] = v if keep_numbers else str(v)
    return out


def draw_story(manifest: dict, current: dict | None = None, rng=random) -> dict:
    """이야기 뽑기: manifest의 "draw"에 적힌 조건들을 무작위로 골라 {변수: 옵션값}으로 돌려줍니다.

    - "draw": false인 옵션(자동 추천 등)은 나오지 않습니다.
    - 장르 복수극 + 트로프 복수처럼 같은 값이 두 번 나오지 않습니다.
    - current와 완전히 같은 조합은 나오지 않습니다.
    Android(Story.kt)도 같은 규칙을 따릅니다.
    """
    variables = {v["id"]: v for v in manifest["variables"]}
    ids = manifest.get("draw", [])
    current = current or {}
    while True:
        picked: dict = {}
        for vid in ids:
            pool = [o["value"] for o in variables[vid]["options"]
                    if o.get("draw", True) and o["value"] not in picked.values()]
            picked[vid] = rng.choice(pool)
        if not ids or any(current.get(k) != v for k, v in picked.items()):
            return picked


def story_summary(manifest: dict, values: dict) -> str:
    """뽑은 조합을 '장례지도사 + 계약 관계 + 형식 실험: 페이크 다큐 + 로맨스'처럼 한 줄로 보여 줍니다."""
    variables = {v["id"]: v for v in manifest["variables"]}
    return " + ".join(o["label"] for vid in manifest.get("draw", [])
                      for o in variables[vid]["options"] if o["value"] == values.get(vid))


@dataclass
class Session:
    """사용자가 고른 조건과 붙여넣은 이전 단계 결과.

    inputs는 입력 아이디로 공유되므로, 같은 아이디를 쓰는 단계끼리 내용이 이어집니다.
    done_shots는 Veo 컷 도우미에서 완료로 표시한 컷 번호입니다.
    """

    values: dict = field(default_factory=dict)
    inputs: dict = field(default_factory=dict)
    veo_output: str = ""
    done_shots: list = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps({"version": SESSION_VERSION, "values": self.values,
                           "inputs": self.inputs, "veo_output": self.veo_output,
                           "done_shots": sorted(set(self.done_shots))},
                          ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, text: str) -> "Session":
        data = json.loads(text)
        if not isinstance(data, dict) or "values" not in data:
            raise ValueError("작업 파일 형식이 올바르지 않습니다.")
        veo = data.get("veo_output")
        done = data.get("done_shots")
        return cls(values=_clean_map(data.get("values"), "values", keep_numbers=True),
                   inputs=_clean_map(data.get("inputs"), "inputs", keep_numbers=False),
                   veo_output=veo if isinstance(veo, str) else "",
                   done_shots=sorted({n for n in done if isinstance(n, int) and not isinstance(n, bool)})
                   if isinstance(done, list) else [])

    def save(self, path: Path) -> None:
        atomic_write_text(path, self.to_json())

    @classmethod
    def load(cls, path: Path) -> "Session":
        return cls.from_json(path.read_text(encoding="utf-8"))


def atomic_write_text(path: Path, text: str) -> None:
    """같은 폴더의 임시 파일에 다 쓴 뒤 한 번에 바꿔 끼웁니다.

    쓰는 도중 앱이 죽거나 디스크가 차도 원래 파일은 그대로 남습니다.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def autosave_path() -> Path:
    return Path.home() / ".webdrama_meta_prompt" / "autosave.json"


def quarantine_broken(path: Path, now: datetime | None = None) -> Path:
    """읽지 못한 작업 파일을 'autosave.broken-YYYYMMDD-HHMMSS.json'처럼 이름을 바꿔 보관합니다.

    다음 저장이 깨진 파일을 덮어써서 복구할 기회가 사라지는 것을 막습니다. 보관한 경로를 돌려줍니다.
    """
    path = Path(path)
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    target = path.with_name(f"{path.stem}.broken-{stamp}{path.suffix}")
    n = 1
    while target.exists():
        target = path.with_name(f"{path.stem}.broken-{stamp}-{n}{path.suffix}")
        n += 1
    os.replace(path, target)
    return target


# ---------------- Veo 컷 나누기 ----------------
# Android(android/engine/.../Shots.kt)도 같은 규칙을 따릅니다. 바꾸면 양쪽을 같이 고치고
# tools/make_parity.py로 기준 파일을 다시 만드세요.

# 머리줄: '### SHOT 3 — S#2 (8s)' 또는 '**SHOT 3 — S#2 (8s)**'.
# 줄 맨 앞에 # 또는 ** 가 있어야 하고, 숫자 뒤에는 줄 끝, 대시(—–-), 괄호만 올 수 있습니다.
# 그래서 편집 노트의 'SHOT 3~5 요약', '- SHOT 3: 음악' 같은 줄은 컷으로 읽지 않습니다.
# 정규식은 ASCII 기준(Kotlin과 같게)입니다.
SHOT_HEADER = re.compile(r"[ \t]*(#{1,4}[ \t]*\**|\*\*)[ \t]*SHOT[ \t]*([0-9]{1,6})[ \t]*\**[ \t]*(.*)",
                         re.IGNORECASE | re.ASCII | re.DOTALL)
_DASHES = "—–-"
END_MARKER = "END OF SHOTS"


@dataclass
class Shot:
    number: int
    title: str
    body: str


def _lines(text: str) -> list[str]:
    # 줄바꿈 해석을 Kotlin과 맞추려고 \r\n, \r을 \n으로 통일한 뒤 \n으로만 나눕니다
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def _header(line: str) -> re.Match | None:
    m = SHOT_HEADER.fullmatch(line)
    if not m:
        return None
    rest = m.group(3)
    if rest == "" or rest.startswith("("):
        return m
    if rest[0] in _DASHES:
        # 'SHOT 3–5' 같은 범위 표기는 머리줄이 아님
        return None if _starts_with_digit(rest[1:]) else m
    if rest[0] == ":" and m.group(1).startswith("#"):
        # '### SHOT 3: S#2' 처럼 제목(#)으로 쓴 경우만 콜론 허용
        return None if _starts_with_digit(rest[1:]) else m
    return None


def _starts_with_digit(s: str) -> bool:
    s = s.lstrip(" \t")
    return s[:1] != "" and s[0] in "0123456789"


def _is_end_marker(line: str) -> bool:
    return line.strip().strip("=").strip().upper() == END_MARKER


def split_shots(text: str) -> list[Shot]:
    """Claude가 만든 Veo 컷 목록을 '### SHOT n' 머리줄 기준으로 나눕니다.

    - '=== END OF SHOTS ===' 줄이 있으면 그 뒤(표·요약·편집 노트)는 보지 않습니다.
    - 각 컷 본문에서 코드 블록 표시(```)는 빼고, 'Avoid:' 줄과 이어지는 'EDIT:' 메모 뒤에
      붙은 내용(표, 요약 등)은 모든 컷에서 잘라냅니다.
    """
    lines = _lines(text)
    for idx, line in enumerate(lines):
        if _is_end_marker(line):
            lines = lines[:idx]
            break
    shots: list[Shot] = []
    current: tuple[int, str] | None = None
    body: list[str] = []

    def finish() -> None:
        if current is None:
            return
        kept = [l for l in body if not l.strip().startswith("```")]
        shots.append(Shot(number=current[0], title=current[1], body=_cut_trailer("\n".join(kept).strip())))

    for line in lines:
        m = _header(line)
        if m:
            finish()
            title = line.strip().lstrip("#* ").rstrip("* ")
            current = (int(m.group(2)), title)
            body = []
        elif current is not None:
            body.append(line)
    finish()
    return shots


def _cut_trailer(body: str) -> str:
    """컷 뒤에 붙은 요약 표나 편집 노트를 잘라냅니다 (Avoid 줄과 이어지는 EDIT 메모 다음부터)."""
    lines = body.split("\n")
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


def numbering_problems(shots: list[Shot]) -> list[str]:
    """컷 번호가 중복되거나 건너뛰거나 거꾸로 가면 알려 줄 문장을 돌려줍니다."""
    problems: list[str] = []
    seen: set[int] = set()
    dup: list[int] = []
    for s in shots:
        if s.number in seen and s.number not in dup:
            dup.append(s.number)
        seen.add(s.number)
    if dup:
        problems.append("컷 번호가 중복됩니다: " + ", ".join(map(str, dup)))
    for a, b in zip(shots, shots[1:]):
        if b.number <= a.number:
            if b.number != a.number:
                problems.append(f"컷 번호가 거꾸로 갑니다: {a.number} 다음 {b.number}")
        elif b.number > a.number + 1:
            problems.append(f"컷 번호가 건너뜁니다: {a.number} 다음 {b.number}")
    return problems


def shot_prompt(shot: Shot) -> str:
    """Veo에 붙여넣을 본문 (머리줄 없이 필드만)."""
    return "\n".join(l for l in shot.body.split("\n") if not l.strip().upper().startswith("EDIT:")).strip()
