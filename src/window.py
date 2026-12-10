from __future__ import annotations

import time
from datetime import datetime

from PySide6.QtCore import QObject, QThread, QTimer, Qt, Signal, Slot
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QPushButton,
    QPlainTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
)

from game_state_reader import GameStateReader, pursuit_minutes
from vodka_telemetry import VodkaTelemetryReader


APP_TITLE = "Grand Theft Auto VI"


class PresenceWorker(QObject):
    log_message = Signal(str)
    presence_state = Signal(bool, str, float)
    showing_state = Signal(str, float)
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
        self.last_wanted_level: int | None = None
        self.last_wanted_points: int | None = None
        self.last_wanted_key: tuple[int | None, int, int] | None = None
        self.pursuit_started_at = 0.0
        self.last_game_read_error: str | None = None
        self.last_error: str | None = None
        self.last_game_paused: bool | None = None
        self.was_active = False
        self._logged_missing_id = False

    @Slot()
    def start(self) -> None:
        self.log_message.emit("Monitor iniciado. Buscando la sesión de Vodka...")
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
                self._clear_presence("Sesión de Vodka cerrada; presencia retirada.")
            self.game_state_reader.clear_cache()
            self.session_key = None
            self.last_version = None
            self.last_profile = None
            self.last_character_state = None
            self.last_performance_text = None
            self._reset_wanted_state()
            self.last_game_paused = None
            self.was_active = False
            self.presence_state.emit(False, "Vodka no detectado", 0.0)
            self.showing_state.emit("", 0.0)
            self.wanted_state.emit(-1, 0.0)
            return

        key = (session.pid, session.started_at)
        if key != self.session_key:
            self.session_key = key
            self.session_started_at = session.started_at or time.time()
            self.log_message.emit(f"Vodka detectado (PID {session.pid}) en {session.root}")
            self.last_version = None
            self.last_profile = None
            self.last_character_state = None
            self.last_performance_text = None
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
        character_state = "Juego en pausa" if self.last_game_paused else "En juego"
        performance = self.telemetry_reader.read(session.root, session.started_at)
        performance_text = performance.display_text if performance else ""
        version_line = f"VODKA {session.version}"
        if performance_text:
            version_line = f"{version_line} · {performance_text}"
        else:
            version_line = f"{version_line} · FPS —"
        showing_text = f"{APP_TITLE}\n{character_state}\n{version_line}"
        if not self.presence.configured:
            if not self._logged_missing_id:
                self.log_message.emit("Discord pendiente: configura client_id en config.example.json.")
                self._logged_missing_id = True
            self.was_active = False
            self.presence_state.emit(False, "Configura Discord", elapsed_start)
            self.showing_state.emit(showing_text, elapsed_start)
            return

        try:
            if not self.presence.connected:
                self.presence.connect()
                self.log_message.emit("Discord conectado.")
            wanted_key = (
                self.last_wanted_level,
                int(self.pursuit_started_at) if self.pursuit_started_at else 0,
                (
                    pursuit_minutes(self.pursuit_started_at)
                    if self.pursuit_started_at
                    else 0
                ),
            )
            if (
                session.version != self.last_version
                or console_profile != self.last_profile
                or character_state != self.last_character_state
                or performance_text != self.last_performance_text
                or wanted_key != self.last_wanted_key
            ):
                image_updated = self.presence.update(
                    session.version,
                    self.config,
                    console_profile,
                    wanted_level=self.last_wanted_level,
                    pursuit_started_at=(
                        int(self.pursuit_started_at) if self.pursuit_started_at else None
                    ),
                    session_started_at=int(self.session_started_at),
                    character_state=character_state,
                    performance_text=performance_text,
                )
                self.last_version = session.version
                self.last_profile = console_profile
                self.last_character_state = character_state
                self.last_performance_text = performance_text
                self.last_wanted_key = wanted_key
                stars = (
                    f" · {self.last_wanted_level}/6 estrellas"
                    if self.last_wanted_level is not None
                    else ""
                )
                performance_log = f" · {performance_text}" if performance_text else ""
                self.log_message.emit(
                    f"Presencia actualizada: {character_state}{performance_log}{stars}."
                )
                if not image_updated:
                    self.log_message.emit(
                        "Discord rechazó el logo; presencia publicada sin imagen."
                    )
            self.was_active = True
            self.last_error = None
            self.presence_state.emit(True, "Discord conectado · Vodka activo", elapsed_start)
            self.showing_state.emit(showing_text, elapsed_start)
        except Exception as exc:
            self.presence.close()
            self.was_active = False
            self.presence_state.emit(False, "Discord desconectado", elapsed_start)
            self.showing_state.emit(showing_text, elapsed_start)
            error_text = str(exc)
            if error_text != self.last_error:
                self.log_message.emit(
                    f"Discord no disponible ({type(exc).__name__}): {error_text}"
                )
                self.last_error = error_text

    def _read_wanted_state(self, pid: int) -> None:
        try:
            state = self.game_state_reader.read_game_state(pid)
        except Exception as exc:
            error_text = f"{type(exc).__name__}: {exc}"
            if error_text != self.last_game_read_error:
                self.log_message.emit(f"Wanted no disponible: {error_text}")
                self.last_game_read_error = error_text
            return

        if state is None:
            error_text = "imagen de game_scarlett_master o jugador todavía no disponible"
            if error_text != self.last_game_read_error:
                self.log_message.emit(f"Wanted pendiente: {error_text}.")
                self.last_game_read_error = error_text
            return

        level, points, paused = state
        if self.last_game_paused is not None and paused != self.last_game_paused:
            self.log_message.emit(
                "Pausa detectada." if paused else "Gameplay reanudado."
            )
        self.last_game_paused = paused
        previous_level = self.last_wanted_level
        if level > 0 and (previous_level is None or previous_level == 0):
            self.pursuit_started_at = time.time()
            self.log_message.emit("Persecución detectada; temporizador iniciado.")
        elif level == 0 and previous_level is not None and previous_level > 0:
            self.pursuit_started_at = 0.0
            self.log_message.emit("Wanted a cero; temporizador de persecución reiniciado.")

        if level != previous_level:
            self.log_message.emit(f"Wanted actualizado: {level}/6 estrellas.")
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
            self.log_message.emit(f"No se pudo limpiar la presencia: {exc}")
        self.log_message.emit(message)

    @Slot()
    def retry_presence(self) -> None:
        self.log_message.emit("Reintento solicitado desde Active.")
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
        self._clear_presence("Presencia retirada. Cerrando aplicación.")
        self.finished.emit()


class MainWindow(QMainWindow):
    terminate_requested = Signal()
    retry_requested = Signal()

    def __init__(self, logo_path, config: dict) -> None:
        super().__init__()
        self.config = config
        self.started_at = 0.0
        self.pursuit_started_at = 0.0
        self._shutdown_requested = False
        self.setWindowTitle("PowerSquad / GTA VI Rich Presence v1.0")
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
        title = QLabel("GTA VI Rich Presence")
        title.setFont(QFont("Segoe UI", 17, QFont.Bold))
        subtitle = QLabel("POWERSQUAD  /  VODKA")
        subtitle.setObjectName("accent")
        subtitle.setFont(QFont("Segoe UI", 9, QFont.Bold))
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch(1)
        layout.addLayout(header)

        active_card = QWidget()
        active_card.setObjectName("card")
        active_layout = QHBoxLayout(active_card)
        active_layout.setContentsMargins(16, 12, 16, 12)
        active_label = QLabel("Active:")
        active_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.active_dot = QLabel("●")
        self.active_dot.setStyleSheet("color: #EF4444; font-size: 19px;")
        self.active_text = QLabel("OFF")
        self.active_text.setFont(QFont("Segoe UI", 11, QFont.Bold))
        self.active_detail = QLabel("Esperando Vodka")
        self.active_detail.setObjectName("muted")
        active_layout.addWidget(active_label)
        active_layout.addWidget(self.active_dot)
        active_layout.addWidget(self.active_text)
        active_layout.addSpacing(8)
        active_layout.addWidget(self.active_detail, 1)
        self.retry_button = QPushButton("Retry")
        self.retry_button.setObjectName("retryButton")
        self.retry_button.setToolTip("Reintentar la conexión con Discord y actualizar la presencia")
        self.retry_button.clicked.connect(self.retry_requested.emit)
        active_layout.addWidget(self.retry_button)
        layout.addWidget(active_card)

        showing_card = QWidget()
        showing_card.setObjectName("card")
        showing_layout = QVBoxLayout(showing_card)
        showing_layout.setContentsMargins(16, 12, 16, 14)
        showing_label = QLabel("Showing:")
        showing_label.setObjectName("accent")
        showing_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.game_name = QLabel(APP_TITLE)
        self.game_name.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.character_label = QLabel("En juego")
        self.character_label.setObjectName("muted")
        self.version_label = QLabel("VODKA — · FPS — (— FG)")
        self.version_label.setObjectName("muted")
        self.wanted_label = QLabel("Stars: —")
        self.wanted_label.setObjectName("muted")
        self.pursuit_elapsed_label = QLabel("")
        self.pursuit_elapsed_label.setObjectName("muted")
        wanted_row = QHBoxLayout()
        wanted_row.addWidget(self.wanted_label)
        wanted_row.addStretch(1)
        wanted_row.addWidget(self.pursuit_elapsed_label, 0, Qt.AlignRight)
        showing_layout.addWidget(showing_label)
        showing_layout.addWidget(self.game_name)
        showing_layout.addWidget(self.character_label)
        showing_layout.addLayout(wanted_row)
        showing_layout.addSpacing(6)
        showing_layout.addWidget(self.version_label)
        layout.addWidget(showing_card)

        console_title = QLabel("CMD  /  SCRIPT OUTPUT")
        console_title.setObjectName("accent")
        console_title.setFont(QFont("Segoe UI", 9, QFont.Bold))
        layout.addWidget(console_title)
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setMaximumBlockCount(250)
        self.console.setFont(QFont("Consolas", 9))
        self.console.setPlaceholderText("El registro del script aparecerá aquí...")
        layout.addWidget(self.console, 1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        self.terminate_button = QPushButton("Terminate")
        self.terminate_button.clicked.connect(self.request_terminate)
        footer.addWidget(self.terminate_button, 0, Qt.AlignRight)
        layout.addLayout(footer)

        self.elapsed_timer = QTimer(self)
        self.elapsed_timer.setInterval(1000)
        self.elapsed_timer.timeout.connect(self._refresh_elapsed)
        self.elapsed_timer.start()
        self.setCentralWidget(root)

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
        self.active_detail.setText(detail)
        if started_at and started_at != self.started_at:
            self.started_at = started_at

    @Slot(str, float)
    def set_showing(self, text: str, started_at: float) -> None:
        lines = text.splitlines()
        self.game_name.setText(lines[0] if lines else APP_TITLE)
        self.character_label.setText(lines[1] if len(lines) > 1 else "En juego")
        self.version_label.setText(lines[2] if len(lines) > 2 else "VODKA — · FPS — (— FG)")

    @Slot(int, float)
    def set_wanted_state(self, level: int, pursuit_started_at: float) -> None:
        if level < 0:
            self.wanted_label.setText("Stars: —")
            self.pursuit_started_at = 0.0
            self.pursuit_elapsed_label.setText("")
            return

        level = max(0, min(6, level))
        filled = "★" * level
        empty = "☆" * (6 - level)
        self.wanted_label.setText(
            "Stars: "
            f"<span style='color:#FFFFFF'>{filled}</span>"
            f"<span style='color:#77727F'>{empty}</span>"
        )
        self.pursuit_started_at = pursuit_started_at if level > 0 else 0.0
        if not self.pursuit_started_at:
            self.pursuit_elapsed_label.setText("")
        self._refresh_elapsed()

    @Slot()
    def _refresh_elapsed(self) -> None:
        if self.pursuit_started_at:
            self.pursuit_elapsed_label.setText(
                f"~{pursuit_minutes(self.pursuit_started_at)} min"
            )

    @Slot()
    def request_terminate(self) -> None:
        if self._shutdown_requested:
            return
        self._shutdown_requested = True
        self.terminate_button.setEnabled(False)
        self.terminate_button.setText("Closing...")
        self.append_log("Terminate solicitado; Vodka y GTA VI seguirán abiertos.")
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
