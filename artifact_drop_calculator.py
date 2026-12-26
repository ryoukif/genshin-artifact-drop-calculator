"""PyQt5 front end for the max-level artifact domain model."""
import sys
from pathlib import Path

from PyQt5 import QtCore, QtGui, QtWidgets

from drop_model import (
    DEFAULT_DAILY_RESIN, MAIN_STATS, PIECE_CHANCE, RESIN_PER_RUN,
    SECOND_DROP_CHANCE, SET_CHANCES, START_CHANCES, SUBSTAT_WEIGHTS,
    farm_plan, per_drop, substat_chance,
)

REFERENCE = Path(__file__).parent / "docs" / "TECHNICAL_REFERENCE.md"


def percentage(chance, digits=6):
    """Do not show a rounded tiny chance as zero or a near certainty as 100%."""
    value = f"{100 * float(chance):.{digits}f}".rstrip("0").rstrip(".")
    if chance > 0 and value == "0":
        return f"<{10 ** -digits:.{digits}f}%"
    if value == "100" and chance < 1:
        return f">{100 - 10 ** -digits:.{digits}f}%"
    return value + "%"


def days(value):
    return "<0.01 days" if 0 < value < 0.005 else f"{value:,.2f} days"


class ArtifactDropCalculator(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Genshin Artifact Drop Calculator")
        icon = Path(__file__).with_name("icon.ico")
        if icon.exists():
            self.setWindowIcon(QtGui.QIcon(str(icon)))
        self.resize(930, 708)
        self._init_ui()
        self.toggle_dark_mode(False)
        self._update_main_stats(self.piece_combo.currentText())

    @staticmethod
    def _value_row(form, title):
        value = QtWidgets.QLabel()
        value.setProperty("role", "value")
        value.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        value.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        form.addRow(title, value)
        return value

    @staticmethod
    def _group(column, title):
        panel = QtWidgets.QGroupBox(title)
        form = QtWidgets.QFormLayout(panel)
        form.setFieldGrowthPolicy(QtWidgets.QFormLayout.AllNonFixedFieldsGrow)
        form.setLabelAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        form.setSpacing(10)
        column.addWidget(panel)
        return form

    def _init_ui(self):
        # Keep the controls reachable on small screens or with enlarged text.
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        page = QtWidgets.QWidget()
        page.setObjectName("page")
        scroll.setWidget(page)
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        grid = QtWidgets.QGridLayout(page)
        grid.setContentsMargins(20, 16, 20, 16)
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        heading = QtWidgets.QLabel("Artifact Drop Calculator")
        heading.setObjectName("heading")
        grid.addWidget(heading, 0, 0)
        self.darkmode_checkbox = QtWidgets.QCheckBox("Dark mode")
        self.darkmode_checkbox.toggled.connect(self.toggle_dark_mode)
        tools = QtWidgets.QHBoxLayout()
        tools.addStretch()
        self.sources_button = QtWidgets.QPushButton("Model && sources")
        self.sources_button.clicked.connect(self._show_reference)
        tools.addWidget(self.sources_button)
        tools.addSpacing(10)
        tools.addWidget(self.darkmode_checkbox)
        grid.addLayout(tools, 0, 1)

        left, right = QtWidgets.QVBoxLayout(), QtWidgets.QVBoxLayout()
        grid.addLayout(left, 1, 0)
        grid.addLayout(right, 1, 1)
        target = self._group(left, "Target artifact  ·  5★ at +0")
        self.set_combo = QtWidgets.QComboBox()
        self.set_combo.addItems(SET_CHANCES.keys())
        target.addRow("Set", self.set_combo)
        self.piece_combo = QtWidgets.QComboBox()
        self.piece_combo.addItems(MAIN_STATS.keys())
        target.addRow("Piece", self.piece_combo)
        self.main_stat_combo = QtWidgets.QComboBox()
        target.addRow("Main stat", self.main_stat_combo)
        self.subcount_combo = QtWidgets.QComboBox()
        self.subcount_combo.addItem("Any", None)
        for n, chance in START_CHANCES.items():
            self.subcount_combo.addItem(f"{n} Substats ({percentage(chance)})", n)
        target.addRow("Starting substats", self.subcount_combo)

        panel = QtWidgets.QGroupBox("Required substats")
        substats = QtWidgets.QVBoxLayout(panel)
        self.sub_hint = QtWidgets.QLabel()
        self.sub_hint.setWordWrap(True)
        substats.addWidget(self.sub_hint)
        self.sub_list = QtWidgets.QListWidget()
        self.sub_list.setSelectionMode(QtWidgets.QAbstractItemView.MultiSelection)
        self.sub_list.addItems(SUBSTAT_WEIGHTS.keys())
        self.sub_list.setMinimumHeight(165)
        substats.addWidget(self.sub_list)
        self.clear_button = QtWidgets.QPushButton("Clear selection")
        self.clear_button.clicked.connect(self.sub_list.clearSelection)
        substats.addWidget(self.clear_button)
        left.addWidget(panel, 1)

        odds = self._group(right, "Match chances")
        self.drop_label = self._value_row(odds, "Per 5★ artifact")
        self.run_label = self._value_row(odds, f"Per run ({RESIN_PER_RUN} Resin)")
        self.breakdown = QtWidgets.QLabel()
        self.breakdown.setProperty("role", "note")
        self.breakdown.setWordWrap(True)
        odds.addRow(self.breakdown)

        averages = self._group(right, "Average until the first match")
        self.artifacts_label = self._value_row(averages, "5★ artifacts")
        self.expected_runs_label = self._value_row(averages, "Runs")
        self.expected_resin_label = self._value_row(averages, "Original Resin")
        self.expected_days_label = self._value_row(averages, "Farming time")

        plan = self._group(right, "Your farming plan")
        self.runs_spin = QtWidgets.QSpinBox()
        self.runs_spin.setRange(0, 999_999_999)
        self.runs_spin.setValue(100)
        plan.addRow("Planned runs", self.runs_spin)
        self.daily_resin_spin = QtWidgets.QSpinBox()
        self.daily_resin_spin.setRange(1, 9999)
        self.daily_resin_spin.setValue(DEFAULT_DAILY_RESIN)
        plan.addRow("Resin per day", self.daily_resin_spin)
        self.cost_label = self._value_row(plan, "Plan cost")
        self.time_label = self._value_row(plan, "Farming time")
        self.result_label = self._value_row(plan, "At least one match")
        self.result_label.setObjectName("success")
        right.addStretch(1)

        note = QtWidgets.QLabel(
            f"Max-level artifact domain  ·  {RESIN_PER_RUN} Resin per run  ·  "
            f"One guaranteed 5★ artifact plus a {percentage(SECOND_DROP_CHANCE)} chance of a second."
        )
        note.setWordWrap(True)
        note.setProperty("role", "note")
        grid.addWidget(note, 2, 0, 1, 2)

        self.piece_combo.currentTextChanged.connect(self._update_main_stats)
        self.main_stat_combo.currentTextChanged.connect(self._update_sublist_state)
        self.subcount_combo.currentIndexChanged.connect(self._update_sublist_state)
        self.sub_list.itemSelectionChanged.connect(self._update_sublist_state)
        self.set_combo.currentTextChanged.connect(self.calculate)
        self.runs_spin.valueChanged.connect(self.calculate)
        self.daily_resin_spin.valueChanged.connect(self.calculate)

    def _show_reference(self):
        dialog = QtWidgets.QDialog(self)
        dialog.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        dialog.setWindowTitle("Model and sources")
        dialog.resize(780, 620)
        layout = QtWidgets.QVBoxLayout(dialog)
        browser = QtWidgets.QTextBrowser()
        browser.setOpenExternalLinks(True)
        try:
            browser.setMarkdown(REFERENCE.read_text(encoding="utf-8"))
        except OSError as error:
            browser.setPlainText(f"Could not load the technical reference.\n{error}")
        layout.addWidget(browser)
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec_()

    def _update_main_stats(self, piece_name):
        with QtCore.QSignalBlocker(self.main_stat_combo):
            self.main_stat_combo.clear()
            self.main_stat_combo.addItems(MAIN_STATS[piece_name].keys())
        self._update_sublist_state()

    def _update_sublist_state(self):
        main = self.main_stat_combo.currentText()
        limit = self.subcount_combo.currentData() or 4
        with QtCore.QSignalBlocker(self.sub_list):
            for item in self.sub_list.selectedItems():
                if item.text() == main:
                    item.setSelected(False)
            selected = len(self.sub_list.selectedItems())
            for i in range(self.sub_list.count()):
                item = self.sub_list.item(i)
                conflict = item.text() == main
                full = selected >= limit and not item.isSelected()
                flags = QtCore.Qt.ItemIsSelectable | QtCore.Qt.ItemIsEnabled
                item.setFlags(QtCore.Qt.NoItemFlags if conflict or full else flags)
                item.setToolTip("Already the main stat" if conflict else
                                "Deselect another stat first" if full else "")
        self.clear_button.setEnabled(selected > 0)
        if selected > limit:
            self.sub_hint.setText(f"Choose at most {limit} stats or change the starting count.")
        else:
            self.sub_hint.setText(f"All selected stats must be present at +0.   {selected} / {limit}")
        self.calculate()

    def calculate(self):
        piece = self.piece_combo.currentText()
        main = self.main_stat_combo.currentText()
        count = self.subcount_combo.currentData()
        required = [item.text() for item in self.sub_list.selectedItems()]
        set_name = self.set_combo.currentText()
        p = per_drop(piece, main, count, required, set_name)
        runs = self.runs_spin.value()
        plan = farm_plan(p, runs, self.daily_resin_spin.value())
        self.drop_label.setText(percentage(p))
        self.run_label.setText(percentage(plan.run_chance))
        self.breakdown.setText(
            f"Set {percentage(SET_CHANCES[set_name])}  ×  piece {percentage(PIECE_CHANCE)}  ×  "
            f"main {percentage(MAIN_STATS[piece][main] / 10000)}\n"
            f"×  starting count and substats {percentage(substat_chance(main, count, required))}"
        )
        self.artifacts_label.setText(f"{plan.expected_artifacts:,.2f}" if p else "—")
        self.expected_runs_label.setText(f"{plan.expected_runs:,.2f}" if p else "—")
        self.expected_resin_label.setText(f"{plan.expected_resin:,.2f}" if p else "—")
        self.expected_days_label.setText(days(plan.expected_days) if p else "—")
        self.cost_label.setText(f"{plan.planned_resin:,} Resin")
        self.time_label.setText(days(plan.planned_days))
        # Rounding or floating-point saturation must never imply a guarantee.
        success = percentage(plan.success_chance, 6)
        if success == "100%" and plan.run_chance < 1:
            success = ">99.999999%"
        self.result_label.setText(success)

    def toggle_dark_mode(self, dark):
        background, panel, text, muted, border, accent, hover = (
            ("#151d2b", "#202b3d", "#f0f4fc", "#adbad0", "#43536d", "#71d7c6", "#2b3b50")
            if dark else
            ("#eff3f8", "#ffffff", "#192940", "#495e79", "#c5d0df", "#086c61", "#e7f2f6")
        )
        # Qt's Markdown renderer takes link colors from the application palette.
        palette = QtWidgets.QApplication.palette()
        for role, color in (
            (QtGui.QPalette.Link, accent), (QtGui.QPalette.Text, text),
            (QtGui.QPalette.ButtonText, text), (QtGui.QPalette.Button, panel),
            (QtGui.QPalette.Base, panel), (QtGui.QPalette.Window, background),
            (QtGui.QPalette.WindowText, text),
        ):
            palette.setColor(role, QtGui.QColor(color))
        QtWidgets.QApplication.setPalette(palette)
        self.setStyleSheet(f"""
            QWidget {{ font-size: 10pt; color: {text}; }}
            #page, QDialog {{ background: {background}; }}
            #heading {{ font-size: 17pt; font-weight: bold; }}
            QGroupBox {{ background: {panel}; border: 1px solid {border}; border-radius: 8px;
                         margin-top: 6px; padding: 32px 12px 10px; font-weight: bold; }}
            QGroupBox::title {{ subcontrol-origin: margin; left: 13px; top: 16px; }}
            QComboBox, QSpinBox {{ min-height: 26px; }}
            QListWidget, QPushButton, QTextBrowser {{
                background: {panel}; border: 1px solid {border}; border-radius: 4px; padding: 4px;
            }}
            QTextBrowser {{ padding: 14px; }}
            QComboBox QAbstractItemView {{ background: {panel}; color: {text}; }}
            QListWidget::item {{ padding: 1px 6px; }}
            QListWidget::item:hover:enabled, QPushButton:hover:enabled {{ background: {hover}; }}
            QListWidget::item:selected, QListWidget::item:selected:hover,
            QComboBox QAbstractItemView::item:selected {{ background: #136c73; color: white; }}
            QListWidget::item:disabled, QPushButton:disabled {{ color: {muted}; background: {background}; }}
            QListWidget:focus, QPushButton:focus {{ border-color: {accent}; }}
            QLabel[role="value"] {{ font-weight: bold; }}
            QLabel[role="note"] {{ color: {muted}; font-size: 9pt; }}
            #success {{ color: {accent}; font-size: 15pt; font-weight: bold; }}
        """)


if __name__ == "__main__":
    check = "--self-test" in sys.argv
    app = QtWidgets.QApplication([sys.argv[0], "-platform", "offscreen"] if check else sys.argv)
    app.setStyle("Fusion")
    win = ArtifactDropCalculator()
    win.show()
    if check:
        # Also works inside the one-file build, where resources are unpacked at runtime.
        win.piece_combo.setCurrentText("Goblet of Eonothem")
        win.main_stat_combo.setCurrentText("Elemental Mastery")
        app.processEvents()
        ok = (win.result_label.text() == "23.399328%" and REFERENCE.is_file()
              and "keqingmains.com" in REFERENCE.read_text(encoding="utf-8"))
        win.close()
        sys.exit(0 if ok else 1)
    sys.exit(app.exec_())
