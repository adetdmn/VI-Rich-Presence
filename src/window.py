from __future__ import annotations

import time
from datetime import datetime

from PySide6.QtCore import QObject, QThread, QTimer, Qt, Signal, Slot
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QLabel,
    QMainWindow,
    QPushButton,
    QPlainTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
)

from game_state_reader import GameStateReader, pursuit_minutes
from i18n import LANGUAGES, tr
from vodka_telemetry import VodkaTelemetryReader


APP_TITLE = "Grand Theft Auto VI"


class PresenceWorker(QObject):
    log_message = Signal(str)
    presence_state = Signal(bool, str, float)
    showing_state = Signal(str, str, str, float, int, str)
    wanted_state = Signal(int, float)
    finished = Signal()

    def __init__(
        self,
        detector,
        presence,
        config: dict,
        poll_seconds: int = 3,
        game_state_reader: GameStateReader | None = None,
    ) -> None:
        super().__init__()
        self.detector = detector
        self.presence = presence
        self.game_state_reader = game_state_reader or GameStateReader()
        self.telemetry_reader = VodkaTelemetryReader(config.get("launcher_log", ""))
        self.config = config
        self.poll_seconds = max(2, int(poll_seconds))
        self.timer: QTimer | None = None
        self.session_key: tuple[int, float] | None = None
        self.session_started_at = 0.0
        self.last_version: str | None = None
        self.last_profile: str | None = None
        self.last_character_state: str | None = None
        self.last_performance_text: str | None = None
        self.last_bank_balance: int | None = None
        self.last_presence_bank_balance: int | None = None
        self.last_character_name: str | None = None
        self.last_presence_character_name: str | None = None
        self.last_wanted_level: int | None = None
        self.last_wanted_points: int | None = None
        self.last_wanted_key: int | None = None
        self.pursuit_started_at = 0.0
        self.last_game_read_error: str | None = None
        self.last_error: str | None = None
        self.last_game_paused: bool | None = None
        self.was_active = False
        self._logged_missing_id = False

    @Slot()
    def start(self) -> None:
        self.log_message.emit(tr(self.config.get("language"), "monitor_started"))
        self.timer = QTimer(self)
        self.timer.setInterval(self.poll_seconds * 1000)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.tick()

    @Slot()
    def tick(self) -> None:
        session = self.detector.detect()
        if session is None:
            if self.was_active:
                self._clear_presence(tr(self.config.get("language"), "session_closed"))
            self.game_state_reader.clear_cache()
            self.session_key = None
            self.last_version = None
            self.last_profile = None
            self.last_character_state = None
            self.last_performance_text = None
            self.last_bank_balance = None
            self.last_presence_bank_balance = None
            self.last_character_name = None
            self.last_presence_character_name = None
            self._reset_wanted_state()
            self.last_game_paused = None
            self.was_active = False
            self.presence_state.emit(
                False, tr(self.config.get("language"), "vodka_not_detected"), 0.0
            )
            self.showing_state.emit("", "in_game", "", 0.0, -1, "")
            self.wanted_state.emit(-1, 0.0)
            return

        key = (session.pid, session.started_at)
        if key != self.session_key:
            self.session_key = key
            self.session_started_at = session.started_at or time.time()
            self.log_message.emit(
                tr(self.config.get("language"), "vodka_detected", pid=session.pid, root=session.root)
            )
            self.last_version = None
            self.last_profile = None
            self.last_character_state = None
            self.last_performance_text = None
            self.last_bank_balance = None
            self.last_presence_bank_balance = None
            self.last_character_name = None
            self.last_presence_character_name = None
            self.game_state_reader.clear_cache(session.pid)
            self._reset_wanted_state()
            self.last_game_paused = None

        self._read_wanted_state(session.pid)
        self.wanted_state.emit(
            self.last_wanted_level if self.last_wanted_level is not None else -1,
            self.pursuit_started_at,
        )

        elapsed_start = self.session_started_at
        console_profile = (
            session.console_profile if self.config.get("show_console_profile", False) else ""
        )
        language = self.config.get("language")
        character_state_key = "paused" if self.last_game_paused else "in_game"
        character_state = tr(language, character_state_key)
        performance = self.telemetry_reader.read(session.root, session.started_at)
        performance_text = performance.display_text if performance else ""
        self.showing_state.emit(
            session.version, character_state_key, performance_text, elapsed_start,
            self.last_bank_balance if self.last_bank_balance is not None else -1,
            self.last_character_name or "",
        )
        if not self.presence.configured:
            if not self._logged_missing_id:
                self.log_message.emit(tr(language, "discord_pending"))
                self._logged_missing_id = True
            self.was_active = False
            self.presence_state.emit(
                False, tr(language, "configure_discord"), elapsed_start
            )
            return

        try:
            if not self.presence.connected:
                self.presence.connect()
                self.log_message.emit(tr(language, "discord_connected"))
            wanted_key = self.last_wanted_level
            if (
                session.version != self.last_version
                or console_profile != self.last_profile
                or character_state != self.last_character_state
                or performance_text != self.last_performance_text
                or self.last_bank_balance != self.last_presence_bank_balance
                or self.last_character_name != self.last_presence_character_name
                or wanted_key != self.last_wanted_key
            ):
                image_updated = self.presence.update(
                    session.version,
                    self.config,
                    console_profile,
                    wanted_level=self.last_wanted_level,
                    session_started_at=int(self.session_started_at),
                    character_state=character_state,
                    performance_text=performance_text,
                    character_name=self.last_character_name,
                    bank_balance=self.last_bank_balance,
                )
                self.last_version = session.version
                self.last_profile = console_profile
                self.last_character_state = character_state
                self.last_performance_text = performance_text
                self.last_presence_bank_balance = self.last_bank_balance
                self.last_presence_character_name = self.last_character_name
                self.last_wanted_key = wanted_key
                stars = (
                    tr(language, "stars_count", level=self.last_wanted_level)
                    if self.last_wanted_level is not None
                    else ""
                )
                performance_log = f" · {performance_text}" if performance_text else ""
                self.log_message.emit(
                    tr(
                        language,
                        "presence_updated",
                        character=character_state,
                        performance=performance_log,
                        stars=stars,
                    )
                )
                if not image_updated:
                    self.log_message.emit(
                        tr(language, "discord_logo_rejected")
                    )
            self.was_active = True
            self.last_error = None
            self.presence_state.emit(True, tr(language, "discord_active"), elapsed_start)
        except Exception as exc:
            self.presence.close()
            self.was_active = False
            self.presence_state.emit(
                False, tr(language, "discord_disconnected"), elapsed_start
            )
            error_text = str(exc)
            if error_text != self.last_error:
                self.log_message.emit(
                    tr(
                        language,
                        "discord_unavailable",
                        error_type=type(exc).__name__,
                        error=error_text,
                    )
                )
                self.last_error = error_text

    def _read_wanted_state(self, pid: int) -> None:
        try:
            state = self.game_state_reader.read_game_state(pid)
        except Exception as exc:
            self.last_bank_balance = None
            self.last_character_name = None
            error_text = f"{type(exc).__name__}: {exc}"
            if error_text != self.last_game_read_error:
                self.log_message.emit(tr(self.config.get("language"), "wanted_unavailable", error=error_text))
                self.last_game_read_error = error_text
            return

        if state is None:
            self.last_bank_balance = None
            self.last_character_name = None
            error_text = tr(self.config.get("language"), "game_image_unavailable")
            if error_text != self.last_game_read_error:
                self.log_message.emit(tr(self.config.get("language"), "wanted_pending", error=error_text))
                self.last_game_read_error = error_text
            return

        level, points, paused, bank_balance, character_name = state
        previous_bank_balance = self.last_bank_balance
        self.last_bank_balance = bank_balance
        self.last_character_name = character_name
        if bank_balance is not None and bank_balance != previous_bank_balance:
            self.log_message.emit(
                tr(self.config.get("language"), "bank_updated", balance=f"${bank_balance:,}")
            )
        if self.last_game_paused is not None and paused != self.last_game_paused:
            self.log_message.emit(
                tr(self.config.get("language"), "pause_detected" if paused else "gameplay_resumed")
            )
        self.last_game_paused = paused
        previous_level = self.last_wanted_level
        if level > 0 and (previous_level is None or previous_level == 0):
            self.pursuit_started_at = time.time()
            self.log_message.emit(tr(self.config.get("language"), "pursuit_started"))
        elif level == 0 and previous_level is not None and previous_level > 0:
            self.pursuit_started_at = 0.0
            self.log_message.emit(tr(self.config.get("language"), "pursuit_reset"))

        if level != previous_level:
            self.log_message.emit(tr(self.config.get("language"), "wanted_updated", level=level))
        self.last_wanted_level = level
        self.last_wanted_points = points
        self.last_game_read_error = None

    def _reset_wanted_state(self) -> None:
        self.last_wanted_level = None
        self.last_wanted_points = None
        self.last_wanted_key = None
        self.pursuit_started_at = 0.0
        self.last_game_read_error = None

    def _clear_presence(self, message: str) -> None:
        try:
            self.presence.clear()
        except Exception as exc:
            self.log_message.emit(tr(self.config.get("language"), "rejected_presence", error=exc))
        self.log_message.emit(message)

    @Slot()
    def retry_presence(self) -> None:
        self.log_message.emit(tr(self.config.get("language"), "retry_requested"))
        self.presence.close()
        self.was_active = False
        self.last_version = None
        self.last_profile = None
        self.last_wanted_key = None
        self.last_error = None
        self._logged_missing_id = False
        self.tick()

    @Slot()
    def stop(self) -> None:
        if self.timer is not None:
            self.timer.stop()
        self._clear_presence(tr(self.config.get("language"), "presence_cleared_closing"))
        self.finished.emit()


class MainWindow(QMainWindow):
    terminate_requested = Signal()
    retry_requested = Signal()

    def __init__(self, logo_path, config: dict, save_config_callback=None) -> None:
        super().__init__()
        self.config = config
        self.save_config_callback = save_config_callback
        self.language = self.config.get("language", "en")
        self.started_at = 0.0
        self.pursuit_started_at = 0.0
        self.current_wanted_level = -1
        self.active_detail_key = "waiting_vodka"
        self._shutdown_requested = False
        self.setWindowTitle(tr(self.language, "window_title"))
        self.setMinimumSize(570, 680)
        self.resize(650, 760)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #07060D; color: #E8E6F3; }
            QLabel#muted { color: #B7AED0; }
            QLabel#accent { color: #9B7AFF; }
            QWidget#card { background: #100D1C; border: 1px solid #211B31; border-radius: 10px; }
            QPlainTextEdit { background: #08070E; color: #C9C4D8; border: 1px solid #211B31;
                             border-radius: 8px; selection-background-color: #4F46E5; }
            QPushButton { background: #58283F; color: white; border: 1px solid #8B3B62;
                          border-radius: 7px; padding: 9px 18px; font-weight: 700; }
            QPushButton:hover { background: #713454; }
            QPushButton:disabled { color: #8A8298; background: #211B31; border-color: #211B31; }
            QPushButton#retryButton { background: #38285E; border-color: #60469A;
                                      padding: 6px 12px; }
            QPushButton#retryButton:hover { background: #493478; }
            QComboBox { background: #100D1C; color: #E8E6F3; border: 1px solid #38285E;
                        border-radius: 6px; padding: 5px 8px; }
            QComboBox QAbstractItemView { background: #100D1C; color: #E8E6F3;
                                          selection-background-color: #493478; }
        """)

        root = QWidget(self)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(14)

        header = QHBoxLayout()
        logo = QLabel()
        pixmap = QPixmap(str(logo_path))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaled(54, 54, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        logo.setFixedSize(58, 58)
        header.addWidget(logo)
        titles = QVBoxLayout()
        title = QLabel(tr(self.language, "app_heading"))
        title.setFont(QFont("Segoe UI", 17, QFont.Bold))
        subtitle = QLabel("POWERSQUAD  /  VODKA")
        subtitle.setObjectName("accent")
        subtitle.setFont(QFont("Segoe UI", 9, QFont.Bold))
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch(1)
        self.language_label = QLabel()
        self.language_label.setObjectName("muted")
        header.addWidget(self.language_label)
        self.language_selector = QComboBox()
        for language_code, language_name in LANGUAGES:
            self.language_selector.addItem(language_name, language_code)
        selected_language = self.language_selector.findData(self.language)
        self.language_selector.setCurrentIndex(max(0, selected_language))
        self.language_selector.currentIndexChanged.connect(self._language_selected)
        header.addWidget(self.language_selector)
        layout.addLayout(header)

        active_card = QWidget()
        active_card.setObjectName("card")
        active_layout = QHBoxLayout(active_card)
        active_layout.setContentsMargins(16, 12, 16, 12)
        self.active_label = QLabel()
        self.active_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.active_dot = QLabel("●")
        self.active_dot.setStyleSheet("color: #EF4444; font-size: 19px;")
        self.active_text = QLabel("OFF")
        self.active_text.setFont(QFont("Segoe UI", 11, QFont.Bold))
        self.active_detail = QLabel(tr(self.language, "waiting_vodka"))
        self.active_detail.setObjectName("muted")
        active_layout.addWidget(self.active_label)
        active_layout.addWidget(self.active_dot)
        active_layout.addWidget(self.active_text)
        active_layout.addSpacing(8)
        active_layout.addWidget(self.active_detail, 1)
        self.retry_button = QPushButton()
        self.retry_button.setObjectName("retryButton")
        self.retry_button.clicked.connect(self.retry_requested.emit)
        active_layout.addWidget(self.retry_button)
        layout.addWidget(active_card)

        showing_card = QWidget()
        showing_card.setObjectName("card")
        showing_layout = QVBoxLayout(showing_card)
        showing_layout.setContentsMargins(16, 12, 16, 14)
        self.showing_label = QLabel()
        self.showing_label.setObjectName("accent")
        self.showing_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.game_name = QLabel(APP_TITLE)
        self.game_name.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.character_label = QLabel()
        self.character_label.setObjectName("muted")
        self.player_money_label = QLabel()
        self.player_money_label.setObjectName("muted")
        self.version_label = QLabel()
        self.version_label.setObjectName("muted")
        self.wanted_label = QLabel()
        self.wanted_label.setObjectName("muted")
        self.pursuit_elapsed_label = QLabel("")
        self.pursuit_elapsed_label.setObjectName("muted")
        wanted_row = QHBoxLayout()
        wanted_row.addWidget(self.wanted_label)
        wanted_row.addStretch(1)
        wanted_row.addWidget(self.pursuit_elapsed_label, 0, Qt.AlignRight)
        showing_layout.addWidget(self.showing_label)
        showing_layout.addWidget(self.game_name)
        showing_layout.addWidget(self.character_label)
        showing_layout.addWidget(self.player_money_label)
        showing_layout.addLayout(wanted_row)
        showing_layout.addSpacing(6)
        showing_layout.addWidget(self.version_label)
        layout.addWidget(showing_card)

        self.console_title = QLabel()
        self.console_title.setObjectName("accent")
        self.console_title.setFont(QFont("Segoe UI", 9, QFont.Bold))
        layout.addWidget(self.console_title)
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setMaximumBlockCount(250)
        self.console.setFont(QFont("Consolas", 9))
        layout.addWidget(self.console, 1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        self.terminate_button = QPushButton()
        self.terminate_button.clicked.connect(self.request_terminate)
        footer.addWidget(self.terminate_button, 0, Qt.AlignRight)
        layout.addLayout(footer)

        self.elapsed_timer = QTimer(self)
        self.elapsed_timer.setInterval(1000)
        self.elapsed_timer.timeout.connect(self._refresh_elapsed)
        self.elapsed_timer.start()
        self.setCentralWidget(root)
        self._apply_language()

    def attach_worker(self, worker: PresenceWorker) -> None:
        self.worker_thread = QThread(self)
        self.worker = worker
        worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(worker.start)
        self.terminate_requested.connect(worker.stop)
        self.retry_requested.connect(worker.retry_presence)
        worker.log_message.connect(self.append_log)
        worker.presence_state.connect(self.set_active)
        worker.showing_state.connect(self.set_showing)
        worker.wanted_state.connect(self.set_wanted_state)
        worker.finished.connect(self.worker_thread.quit)
        worker.finished.connect(self.worker.deleteLater)
        self.worker_thread.finished.connect(self._finish_close)
        self.worker_thread.start()

    @Slot(int)
    def _language_selected(self, index: int) -> None:
        language = self.language_selector.itemData(index)
        if not language or language == self.language:
            return
        self.language = language
        self.config["language"] = language
        if self.save_config_callback is not None:
            self.save_config_callback(self.config)
        self._apply_language()

    def _apply_language(self) -> None:
        self.setWindowTitle(tr(self.language, "window_title"))
        self.language_label.setText(tr(self.language, "language"))
        self.active_label.setText(tr(self.language, "active"))
        self.active_detail.setText(tr(self.language, self.active_detail_key))
        self.retry_button.setText(tr(self.language, "retry"))
        self.retry_button.setToolTip(tr(self.language, "retry_tooltip"))
        self.showing_label.setText(tr(self.language, "showing"))
        self.character_label.setText(tr(self.language, "in_game"))
        self.set_bank_balance(None)
        self.version_label.setText(tr(self.language, "version_fps_missing", version="—"))
        self.console_title.setText(tr(self.language, "cmd_output"))
        self.console.setPlaceholderText(tr(self.language, "console_placeholder"))
        if not self._shutdown_requested:
            self.terminate_button.setText(tr(self.language, "terminate"))
        self.set_wanted_state(self.current_wanted_level, self.pursuit_started_at)

    @Slot(str)
    def append_log(self, message: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        self.console.appendPlainText(f"[{stamp}] {message}")

    @Slot(bool, str, float)
    def set_active(self, active: bool, detail: str, started_at: float) -> None:
        self.active_dot.setStyleSheet(
            f"color: {'#22C55E' if active else '#EF4444'}; font-size: 19px;"
        )
        self.active_text.setText("ON" if active else "OFF")
        self.active_text.setStyleSheet(f"color: {'#22C55E' if active else '#EF4444'};")
        if active:
            self.active_detail_key = "discord_active"
        else:
            self.active_detail_key = next(
                (
                    key
                    for key in (
                        "waiting_vodka",
                        "vodka_not_detected",
                        "configure_discord",
                        "discord_disconnected",
                    )
                    if tr(self.language, key) == detail
                ),
                "waiting_vodka",
            )
        self.active_detail.setText(detail)
        if started_at and started_at != self.started_at:
            self.started_at = started_at

    @Slot(str, str, str, float, int, str)
    def set_showing(
        self,
        version: str,
        character_state_key: str,
        performance_text: str,
        started_at: float,
        bank_balance: int,
        character_name: str,
    ) -> None:
        self.game_name.setText(APP_TITLE)
        self.character_label.setText(tr(self.language, character_state_key))
        self.set_bank_balance(
            bank_balance if bank_balance >= 0 else None,
            character_name or None,
        )
        if performance_text:
            version_text = tr(
                self.language,
                "version_fps",
                version=version,
                performance=performance_text,
            )
        else:
            version_text = tr(self.language, "version_fps_missing", version=version or "—")
        self.version_label.setText(version_text)
        if started_at and started_at != self.started_at:
            self.started_at = started_at

    def set_bank_balance(self, balance: int | None, character_name: str | None = None) -> None:
        money_text = f"${int(balance):,}" if balance is not None else "$---"
        self.player_money_label.setText(
            tr(
                self.language,
                "player_money",
                character=character_name or tr(self.language, "unknown_character"),
                money=money_text,
            )
        )

    @Slot(int, float)
    def set_wanted_state(self, level: int, pursuit_started_at: float) -> None:
        self.current_wanted_level = level
        self.pursuit_started_at = pursuit_started_at if level > 0 else 0.0
        if level < 0:
            self.wanted_label.setText(tr(self.language, "stars_pending"))
            self.pursuit_started_at = 0.0
            self.pursuit_elapsed_label.setText("")
            return

        level = max(0, min(6, level))
        filled = "★" * level
        empty = "☆" * (6 - level)
        self.wanted_label.setText(
            tr(self.language, "stars") + " "
            f"<span style='color:#FFFFFF'>{filled}</span>"
            f"<span style='color:#77727F'>{empty}</span>"
        )
        if not self.pursuit_started_at:
            self.pursuit_elapsed_label.setText("")
        self._refresh_elapsed()

    @Slot()
    def _refresh_elapsed(self) -> None:
        if self.pursuit_started_at:
            self.pursuit_elapsed_label.setText(
                tr(
                    self.language,
                    "elapsed_minutes",
                    minutes=pursuit_minutes(self.pursuit_started_at),
                )
            )

    @Slot()
    def request_terminate(self) -> None:
        if self._shutdown_requested:
            return
        self._shutdown_requested = True
        self.terminate_button.setEnabled(False)
        self.terminate_button.setText(tr(self.language, "closing"))
        self.append_log(tr(self.language, "terminate_requested"))
        self.terminate_requested.emit()

    @Slot()
    def _finish_close(self) -> None:
        self.worker_thread.wait(2000)
        QApplication.quit()

    def closeEvent(self, event) -> None:
        if not self._shutdown_requested:
            event.ignore()
            self.request_terminate()
            return
        event.accept()
