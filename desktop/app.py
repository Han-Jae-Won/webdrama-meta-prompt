"""웹드라마 메타 프롬프트 생성기 - 데스크톱 앱 (PySide6).

실행: python desktop/app.py
API 키 없이 프롬프트만 만들고, 사용자가 복사해서 Claude와 Veo에 붙여넣습니다.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QFont, QGuiApplication, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QSpinBox, QSplitter, QTabWidget, QVBoxLayout, QWidget,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))

import core  # noqa: E402
from core import Session, render, shot_prompt, split_shots  # noqa: E402

APP_TITLE = "웹드라마 메타 프롬프트 생성기"
TARGET_LABEL = {"claude": "Claude에 붙여넣기", "veo": "Veo에 붙여넣기"}


class ConditionForm(QWidget):
    """manifest.json의 variables로 자동 생성되는 작품 조건 입력 폼."""

    def __init__(self, manifest: dict, on_change):
        super().__init__()
        self._on_change = on_change
        self._widgets: dict[str, QWidget] = {}
        self._vars = {v["id"]: v for v in manifest["variables"]}
        layout = QFormLayout(self)
        layout.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        for var in manifest["variables"]:
            widget = self._make_widget(var)
            self._widgets[var["id"]] = widget
            layout.addRow(var["label"], widget)

    def _make_widget(self, var: dict) -> QWidget:
        if var["type"] == "select":
            box = QComboBox()
            for opt in var["options"]:
                box.addItem(opt["label"], opt["value"])
                box.setItemData(box.count() - 1, opt["prompt"], Qt.ToolTipRole)
            box.currentIndexChanged.connect(self._on_change)
            return box
        if var["type"] == "number":
            spin = QSpinBox()
            spin.setRange(var.get("min", 0), var.get("max", 999))
            spin.valueChanged.connect(self._on_change)
            return spin
        edit = QPlainTextEdit()
        edit.setPlaceholderText("비워 두면 Claude가 알아서 정합니다.")
        edit.setFixedHeight(90)
        edit.textChanged.connect(self._on_change)
        return edit

    def values(self) -> dict:
        out = {}
        for vid, w in self._widgets.items():
            if isinstance(w, QComboBox):
                out[vid] = w.currentData()
            elif isinstance(w, QSpinBox):
                out[vid] = w.value()
            else:
                out[vid] = w.toPlainText()
        return out

    def set_values(self, values: dict) -> None:
        for vid, w in self._widgets.items():
            var = self._vars[vid]
            value = values.get(vid, var.get("default", ""))
            w.blockSignals(True)
            if isinstance(w, QComboBox):
                idx = w.findData(value)
                w.setCurrentIndex(idx if idx >= 0 else 0)
            elif isinstance(w, QSpinBox):
                try:
                    w.setValue(int(value))
                except (TypeError, ValueError):
                    w.setValue(int(var.get("default", 1)))
            else:
                w.setPlainText(str(value or ""))
            w.blockSignals(False)


class PromptTab(QWidget):
    """단계를 고르고, 이전 결과를 붙여넣고, 완성된 프롬프트를 복사하는 탭."""

    def __init__(self, window: "MainWindow"):
        super().__init__()
        self.win = window
        manifest = window.manifest
        self.step_list: list[dict] = [manifest["master"]] + sorted(manifest["steps"], key=lambda s: s["order"])
        self._input_edits: dict[str, QPlainTextEdit] = {}

        self.steps = QListWidget()
        self.steps.setFixedWidth(240)
        for step in self.step_list:
            item = QListWidgetItem(step["title"])
            item.setToolTip(step["description"])
            self.steps.addItem(item)
        self.steps.currentRowChanged.connect(self._on_step_changed)

        self.desc = QLabel()
        self.desc.setWordWrap(True)
        self.desc.setStyleSheet("color: #555; padding: 4px 0;")

        self.inputs_box = QGroupBox("이전 단계 결과 붙여넣기")
        self.inputs_layout = QVBoxLayout(self.inputs_box)

        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setMinimumHeight(200)
        self.preview.setFont(QFont("Consolas, Malgun Gothic, monospace", 10))

        self.count = QLabel()
        self.count.setWordWrap(True)
        self.copy_btn = QPushButton("프롬프트 복사")
        self.copy_btn.setDefault(True)
        self.copy_btn.clicked.connect(self.copy_prompt)
        save_btn = QPushButton("파일로 저장…")
        save_btn.clicked.connect(self.save_prompt)
        self.next_btn = QPushButton("다음 단계 →")
        self.next_btn.clicked.connect(lambda: self.steps.setCurrentRow(self.steps.currentRow() + 1))

        buttons = QHBoxLayout()
        buttons.addWidget(self.count, 1)
        buttons.addWidget(save_btn)
        buttons.addWidget(self.copy_btn)
        buttons.addWidget(self.next_btn)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.addWidget(self.desc)
        rl.addWidget(self.inputs_box)
        rl.addWidget(QLabel("완성된 프롬프트"))
        rl.addWidget(self.preview, 1)
        rl.addLayout(buttons)

        layout = QHBoxLayout(self)
        layout.addWidget(self.steps)
        layout.addWidget(right, 1)
        self.steps.setCurrentRow(0)

    def current_step(self) -> dict:
        return self.step_list[max(self.steps.currentRow(), 0)]

    def _on_step_changed(self, row: int) -> None:
        if row < 0:
            return
        step = self.step_list[row]
        target = TARGET_LABEL.get(step.get("target", "claude"), "")
        self.desc.setText(f"<b>{step['title']}</b> · {target}<br>{step['description']}")
        self.next_btn.setEnabled(row < len(self.step_list) - 1)
        self._rebuild_inputs(step)
        self.refresh()

    def _rebuild_inputs(self, step: dict) -> None:
        while self.inputs_layout.count():
            w = self.inputs_layout.takeAt(0).widget()
            if w:
                w.hide()
                w.deleteLater()
        self._input_edits.clear()
        specs = step.get("inputs", [])
        self.inputs_box.setVisible(bool(specs))
        for spec in specs:
            label = spec["label"] + (" (선택)" if spec.get("optional") else "")
            self.inputs_layout.addWidget(QLabel(label))
            edit = QPlainTextEdit()
            edit.setPlaceholderText(spec.get("hint") or "Claude가 준 답을 여기에 붙여넣으세요.")
            edit.setMinimumHeight(50)
            edit.setPlainText(self.win.session.inputs.get(spec["id"], ""))
            edit.textChanged.connect(lambda sid=spec["id"], e=edit: self._on_input(sid, e))
            self._input_edits[spec["id"]] = edit
            self.inputs_layout.addWidget(edit)

    def _on_input(self, input_id: str, edit: QPlainTextEdit) -> None:
        self.win.session.inputs[input_id] = edit.toPlainText()
        self.win.mark_dirty()
        self.refresh()

    def reload_inputs(self) -> None:
        self._rebuild_inputs(self.current_step())
        self.refresh()

    def refresh(self) -> None:
        step = self.current_step()
        try:
            text = render.render(step["id"], self.win.session.values, self.win.session.inputs,
                                 templates_dir=core.TEMPLATES_DIR)
        except (render.RenderError, OSError, ValueError) as exc:
            self.preview.setPlainText(f"프롬프트를 만들 수 없습니다.\n\n{exc}")
            self.copy_btn.setEnabled(False)
            self.count.setText("")
            return
        self.preview.setPlainText(text)
        self.copy_btn.setEnabled(True)
        missing = [s["label"] for s in step.get("inputs", [])
                   if not s.get("optional") and not self.win.session.inputs.get(s["id"], "").strip()]
        note = f" · 아직 비어 있음: {', '.join(missing)}" if missing else ""
        self.count.setText(f"{len(text):,}자{note}")

    def copy_prompt(self) -> None:
        QGuiApplication.clipboard().setText(self.preview.toPlainText())
        self.win.statusBar().showMessage("복사했습니다. Claude 대화창에 붙여넣으세요.", 4000)

    def save_prompt(self) -> None:
        step = self.current_step()
        path, _ = QFileDialog.getSaveFileName(self, "프롬프트 저장", f"{step['id']}.md",
                                              "Markdown (*.md);;텍스트 (*.txt)")
        if path:
            try:
                core.atomic_write_text(Path(path), self.preview.toPlainText())
            except OSError as exc:
                QMessageBox.warning(self, APP_TITLE, f"프롬프트를 저장하지 못했습니다.\n{path}\n{exc}")
                return
            self.win.statusBar().showMessage(f"저장했습니다: {path}", 4000)


class VeoTab(QWidget):
    """Claude가 만든 Veo 컷 목록을 컷별로 나눠 하나씩 복사하는 탭."""

    def __init__(self, window: "MainWindow"):
        super().__init__()
        self.win = window
        self.shots: list[core.Shot] = []
        self._split_text = ""  # 지금 컷 목록을 만든 원문 (원문이 바뀌면 컷 목록은 '오래됨')

        self.source = QPlainTextEdit()
        self.source.setPlaceholderText(
            "2단계(훅 비교), 6단계(본편), 7단계(예고 쇼츠)에서 Claude가 준 답 전체를 여기에 붙여넣고 [컷 나누기]를 누르세요.")
        self.source.textChanged.connect(self._on_source)
        split_btn = QPushButton("컷 나누기")
        split_btn.clicked.connect(self.split)

        self.stale = QLabel("원문이 바뀌었습니다. [컷 나누기]를 다시 눌러야 새 컷을 복사할 수 있습니다.")
        self.stale.setStyleSheet("color: #b00020;")
        self.stale.setWordWrap(True)
        self.stale.hide()
        self.warning = QLabel()
        self.warning.setStyleSheet("color: #a15c00;")
        self.warning.setWordWrap(True)
        self.warning.hide()

        self.list = QListWidget()
        self.list.currentRowChanged.connect(self._show)
        self.list.itemChanged.connect(self._on_check)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.progress = QLabel()
        self.copy_btn = copy_btn = QPushButton("이 컷 복사")
        copy_btn.clicked.connect(lambda: self.copy_current(advance=False))
        self.next_btn = next_btn = QPushButton("복사하고 다음 컷으로")
        next_btn.setDefault(True)
        next_btn.clicked.connect(lambda: self.copy_current(advance=True))

        top = QWidget()
        tl = QVBoxLayout(top)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.addWidget(QLabel("Claude가 준 Veo 컷 목록"))
        tl.addWidget(self.source, 1)
        row = QHBoxLayout()
        row.addWidget(self.stale, 1)
        row.addWidget(split_btn)
        tl.addLayout(row)
        tl.addWidget(self.warning)

        bottom = QWidget()
        bl = QHBoxLayout(bottom)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.addWidget(self.list, 1)
        right = QVBoxLayout()
        right.addWidget(self.detail, 1)
        btns = QHBoxLayout()
        btns.addWidget(self.progress)
        btns.addStretch()
        btns.addWidget(copy_btn)
        btns.addWidget(next_btn)
        right.addLayout(btns)
        bl.addLayout(right, 3)

        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(top)
        splitter.addWidget(bottom)
        splitter.setSizes([250, 400])
        layout = QVBoxLayout(self)
        layout.addWidget(splitter)

    def _on_source(self) -> None:
        self.win.session.veo_output = self.source.toPlainText()
        self.win.mark_dirty()
        self._update_stale()

    def is_stale(self) -> bool:
        return bool(self.shots) and self.source.toPlainText() != self._split_text

    def _update_stale(self) -> None:
        stale = self.is_stale()
        self.stale.setVisible(stale)
        self.copy_btn.setEnabled(bool(self.shots) and not stale)
        self.next_btn.setEnabled(bool(self.shots) and not stale)

    def load_from_session(self) -> None:
        self.source.blockSignals(True)
        self.source.setPlainText(self.win.session.veo_output)
        self.source.blockSignals(False)
        self._split_text = self.win.session.veo_output
        self.split(quiet=True)

    def split(self, quiet: bool = False) -> None:
        text = self.source.toPlainText()
        if text != self._split_text:
            # 다른 원문으로 새로 나누면 예전 완료 표시는 지웁니다
            self.win.session.done_shots = []
            self.win.mark_dirty()
        self._split_text = text
        self.shots = split_shots(text)
        done = set(self.win.session.done_shots)
        self.list.blockSignals(True)
        self.list.clear()
        for shot in self.shots:
            item = QListWidgetItem(shot.title)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if shot.number in done else Qt.Unchecked)
            self.list.addItem(item)
        self.list.blockSignals(False)
        problems = core.numbering_problems(self.shots)
        self.warning.setText("확인해 주세요: " + " · ".join(problems[:3]) if problems else "")
        self.warning.setVisible(bool(problems))
        if self.shots:
            self.list.setCurrentRow(0)
        else:
            self.detail.clear()
            if not quiet and text.strip():
                QMessageBox.information(self, APP_TITLE,
                                        "'### SHOT 1' 같은 컷 머리줄을 찾지 못했습니다. Claude의 답을 그대로 붙여넣었는지 확인해 주세요.")
        self._update_progress()
        self._update_stale()

    def _on_check(self, _item: QListWidgetItem) -> None:
        self.win.session.done_shots = sorted({
            self.shots[i].number for i in range(self.list.count())
            if i < len(self.shots) and self.list.item(i).checkState() == Qt.Checked})
        self.win.mark_dirty()
        self._update_progress()

    def _show(self, row: int) -> None:
        if 0 <= row < len(self.shots):
            self.detail.setPlainText(self.shots[row].body)

    def _update_progress(self) -> None:
        done = sum(self.list.item(i).checkState() == Qt.Checked for i in range(self.list.count()))
        self.progress.setText(f"완료 {done} / {len(self.shots)}컷" if self.shots else "")

    def copy_current(self, advance: bool) -> None:
        row = self.list.currentRow()
        if not (0 <= row < len(self.shots)):
            return
        if self.is_stale():
            self.win.statusBar().showMessage("원문이 바뀌었습니다. [컷 나누기]를 다시 눌러 주세요.", 4000)
            return
        QGuiApplication.clipboard().setText(shot_prompt(self.shots[row]))
        self.list.item(row).setCheckState(Qt.Checked)  # itemChanged → 세션에 완료 컷 저장
        self.win.statusBar().showMessage(f"{self.shots[row].title} 복사했습니다. Veo에 붙여넣으세요.", 4000)
        if advance and row + 1 < len(self.shots):
            self.list.setCurrentRow(row + 1)


class MainWindow(QMainWindow):
    def __init__(self, session_path: Path | None = None):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1280, 820)
        self.manifest = render.load_manifest(core.TEMPLATES_DIR)
        self.session = Session(values=render.default_values(self.manifest))
        self.current_file: Path | None = None
        self._autosave = QTimer(self, singleShot=True, interval=1500, timeout=self._write_autosave)
        self._autosave_failed = False

        self.form = ConditionForm(self.manifest, self._on_values)
        form_scroll = QScrollArea()
        form_scroll.setWidgetResizable(True)
        form_box = QGroupBox("작품 조건")
        form_layout = QVBoxLayout(form_box)
        self.draw_btn = QPushButton("🎲 이야기 뽑기")
        self.draw_btn.setToolTip("낯선 직업, 트로프, 비트는 방식, 장르를 무작위로 섞습니다. 나머지 조건은 그대로 둡니다.")
        self.draw_btn.clicked.connect(self.draw_story)
        self.undo_draw_btn = QPushButton("이전으로")
        self.undo_draw_btn.setToolTip("뽑기 전 조합으로 되돌립니다.")
        self.undo_draw_btn.clicked.connect(self.undo_draw)
        draw_row = QHBoxLayout()
        draw_row.addWidget(self.draw_btn, 1)
        draw_row.addWidget(self.undo_draw_btn)
        self.draw_result = QLabel()
        self.draw_result.setWordWrap(True)
        self._draw_history: list[dict] = []
        form_layout.addLayout(draw_row)
        form_layout.addWidget(self.draw_result)
        form_layout.addWidget(self.form)
        form_layout.addStretch()
        form_scroll.setWidget(form_box)
        form_scroll.setMinimumWidth(320)

        self.tabs = QTabWidget()
        self.prompt_tab = PromptTab(self)
        self.veo_tab = VeoTab(self)
        self.tabs.addTab(self.prompt_tab, "프롬프트 만들기")
        self.tabs.addTab(self.veo_tab, "Veo 컷 도우미")

        splitter = QSplitter()
        splitter.addWidget(form_scroll)
        splitter.addWidget(self.tabs)
        splitter.setStretchFactor(1, 1)
        self.setCentralWidget(splitter)
        self._build_menu()

        self.statusBar().showMessage("조건을 고르고 단계를 선택한 뒤 [프롬프트 복사]를 누르세요.")
        if session_path:
            self.open_session(session_path, startup=True)
        elif core.autosave_path().exists():
            self._load_autosave()
        else:
            self._apply_session()

    def _notify(self, text: str) -> None:
        """창을 막지 않는 경고 상자 (시작 중에도 띄울 수 있음)."""
        box = QMessageBox(QMessageBox.Warning, APP_TITLE, text, QMessageBox.Ok, self)
        box.setAttribute(Qt.WA_DeleteOnClose)
        box.open()

    def _load_autosave(self) -> None:
        path = core.autosave_path()
        try:
            self.session = Session.load(path)
        except (OSError, ValueError, TypeError) as exc:
            # 깨진 자동 저장본을 그대로 두면 다음 저장이 덮어써 복구할 수 없게 되므로 따로 보관
            self.session = Session(values=render.default_values(self.manifest))
            try:
                kept = core.quarantine_broken(path)
            except OSError:
                self._notify(f"자동 저장본을 읽지 못했습니다.\n{path}\n{exc}\n\n"
                             "새 작업으로 시작합니다. 자동 저장이 이 파일을 덮어쓸 수 있으니 필요하면 먼저 복사해 두세요.")
            else:
                self._notify(f"자동 저장본을 읽지 못해 따로 보관했습니다.\n{kept}\n\n새 작업으로 시작합니다.")
        self._apply_session()

    def _build_menu(self) -> None:
        menu = self.menuBar().addMenu("파일")
        for text, shortcut, slot in [
            ("새 작업", QKeySequence.New, self.new_session),
            ("작업 열기…", QKeySequence.Open, lambda: self.open_session()),
            ("작업 저장", QKeySequence.Save, self.save_session),
            ("다른 이름으로 저장…", QKeySequence.SaveAs, lambda: self.save_session(ask=True)),
        ]:
            act = QAction(text, self)
            act.setShortcut(shortcut)
            act.triggered.connect(slot)
            menu.addAction(act)

    def draw_story(self) -> None:
        values = self.form.values()
        self._draw_history.append({k: values[k] for k in self.manifest.get("draw", [])})
        self._set_drawn(core.draw_story(self.manifest, values))

    def undo_draw(self) -> None:
        if self._draw_history:
            self._set_drawn(self._draw_history.pop())

    def _set_drawn(self, picked: dict) -> None:
        self.form.set_values({**self.form.values(), **picked})
        self._on_values()
        self._show_drawn(core.story_summary(self.manifest, picked))

    def _show_drawn(self, text: str) -> None:
        self.draw_result.setText(text)
        self.draw_result.setVisible(bool(text))
        self.undo_draw_btn.setEnabled(bool(self._draw_history))

    def _apply_session(self) -> None:
        self._draw_history.clear()
        self._show_drawn("")
        self.form.set_values(self.session.values)
        self.session.values = self.form.values()
        self.prompt_tab.reload_inputs()
        self.veo_tab.load_from_session()

    def _on_values(self) -> None:
        self._show_drawn("")  # 직접 고친 뒤에는 예전 뽑기 결과를 보여 주지 않음 (되돌리기는 가능)
        self.session.values = self.form.values()
        self.mark_dirty()
        self.prompt_tab.refresh()

    def mark_dirty(self) -> None:
        self._autosave.start()

    def _write_autosave(self) -> None:
        try:
            self.session.save(core.autosave_path())
        except OSError as exc:
            if not self._autosave_failed:  # 한 번만 알림
                self.statusBar().showMessage(f"자동 저장에 실패했습니다: {exc}")
            self._autosave_failed = True
        else:
            if self._autosave_failed:
                self.statusBar().showMessage("자동 저장이 다시 정상입니다.", 4000)
            self._autosave_failed = False

    def new_session(self) -> None:
        if QMessageBox.question(self, APP_TITLE, "지금 내용을 지우고 새로 시작할까요? (자동 저장본도 새 작업으로 바뀝니다)") \
                != QMessageBox.Yes:
            return
        self.session = Session(values=render.default_values(self.manifest))
        self.current_file = None
        self._apply_session()
        self.mark_dirty()

    def open_session(self, path: Path | None = None, startup: bool = False) -> None:
        if path is None:
            name, _ = QFileDialog.getOpenFileName(self, "작업 열기", "", "작업 파일 (*.json)")
            if not name:
                return
            path = Path(name)
        try:
            session = Session.load(path)
        except (OSError, ValueError, TypeError) as exc:
            msg = f"작업 파일을 열 수 없습니다.\n{path}\n{exc}"
            if startup:
                # 시작할 때 연 파일이 깨졌으면 새 작업으로 시작 (그 파일은 건드리지 않음)
                self._notify(msg)
                self._apply_session()
            else:
                # 지금 작업은 그대로 둡니다 (저장하면 이전 파일이 기본값으로 덮어써지지 않도록)
                QMessageBox.warning(self, APP_TITLE, msg)
            return
        self.session = session
        if path != core.autosave_path():
            self.current_file = path
        self._apply_session()

    def save_session(self, ask: bool = False) -> None:
        if ask or self.current_file is None:
            name, _ = QFileDialog.getSaveFileName(self, "작업 저장", "webdrama-project.json", "작업 파일 (*.json)")
            if not name:
                return
            self.current_file = Path(name)
        try:
            self.session.save(self.current_file)
        except OSError as exc:
            QMessageBox.warning(self, APP_TITLE, f"작업을 저장하지 못했습니다.\n{self.current_file}\n{exc}")
            return
        self.statusBar().showMessage(f"저장했습니다: {self.current_file}", 4000)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt 이름 규칙)
        self._write_autosave()
        super().closeEvent(event)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)
    win = MainWindow(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
