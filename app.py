from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from core.settings_service import SettingsService
from main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Bảng Điều Khiển Vận Hành Zalo")

    settings_service = SettingsService(
        storage_path=Path(__file__).resolve().parent / "desktop_manager_settings.json",
        default_project_dir=Path(__file__).resolve().parent,
    )
    window = MainWindow(settings_service)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
