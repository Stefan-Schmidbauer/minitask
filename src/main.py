import logging
import os
import subprocess
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from src.services.caldav_client import CalDAVService
from src.services.config_manager import ConfigManager, read_settings_file
from src.utils.single_instance import SingleInstance
from src.utils.ui_scaling import UI_SCALING_DEFAULT, clamp_ui_scaling, qt_scale_factor
from src.views.main_window import MainWindow
from src.views.settings_dialog import SettingsDialog

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)


def _restart() -> None:
    """Start MiniTask again with the same command line, e.g. to apply a new UI scale."""
    sys.stdout.flush()
    sys.stderr.flush()
    if os.name == "nt":
        # os.execv doesn't replace the process on Windows and breaks paths with spaces
        subprocess.Popen([sys.executable, *sys.orig_argv[1:]])
        sys.exit(0)
    os.execv(sys.executable, sys.orig_argv)


def main():
    ui_scaling = clamp_ui_scaling(
        read_settings_file().get("ui_scaling", UI_SCALING_DEFAULT)
    )
    with qt_scale_factor(ui_scaling):
        app = QApplication(sys.argv)
    app.setApplicationName("MiniTask")
    app.setStyle("Fusion")

    single_instance = SingleInstance(app)
    if single_instance.notify_running_instance():
        sys.exit(0)
    single_instance.listen()

    try:
        config_manager = ConfigManager()
    except RuntimeError as e:
        QMessageBox.critical(None, "Keyring Error", str(e))
        sys.exit(1)
    service = CalDAVService()

    config = config_manager.load() if config_manager.exists() else {}

    if not config or not config.get("server_url") or not config.get("password"):
        dialog = SettingsDialog(config)
        if dialog.exec() != SettingsDialog.DialogCode.Accepted:
            sys.exit(0)
        new_config = dialog.get_config()
        if new_config:
            # Keep UI preferences (scaling, undo, window geometry)
            config = {**config, **new_config}
            config_manager.save(config)

    if config:
        try:
            service.connect(config["server_url"], config["username"], config["password"])
            service.set_current_calendar(config["calendar_url"])
        except Exception as e:
            QMessageBox.critical(None, "Connection Error", str(e))
            dialog = SettingsDialog(config)
            if dialog.exec() != SettingsDialog.DialogCode.Accepted:
                sys.exit(1)
            new_config = dialog.get_config()
            if new_config:
                config = {**config, **new_config}
                config_manager.save(config)
                service.connect(
                    config["server_url"], config["username"], config["password"]
                )
                service.set_current_calendar(config["calendar_url"])

    window = MainWindow(service, config_manager, ui_scaling)
    single_instance.activation_requested.connect(window.bring_to_front)
    window.show()
    exit_code = app.exec()

    if window.restart_requested:
        window.wait_for_worker()
        single_instance.close()
        _restart()
    sys.exit(exit_code)
