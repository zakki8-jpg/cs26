"""CleanStock - Laundry Shop Inventory and Stock Transaction System.

Run with:  python cleanstock.py
Optional:  python cleanstock.py --db path/to/other.db
"""
import argparse
import sys
import traceback
from pathlib import Path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="CleanStock laundry inventory system")
    parser.add_argument("--db", type=Path, default=None,
                        help="path of the SQLite database file (default: cleanstock.db next to this script)")
    args = parser.parse_args(argv)

    try:
        from PyQt6.QtWidgets import QApplication, QMessageBox
    except ModuleNotFoundError:
        print("PyQt6 is not installed for this Python.\n"
              "Run:  python -m pip install -r requirements.txt", file=sys.stderr)
        return 1

    from app.ui.main_window import MainWindow
    from app.ui.theme import apply_theme

    app = QApplication(sys.argv[:1])
    app.setApplicationName("CleanStock")
    apply_theme(app)

    def show_unexpected_error(exc_type, exc, tb):
        """Never crash silently: log to the console and tell the user."""
        traceback.print_exception(exc_type, exc, tb)
        box = QMessageBox()
        box.setIcon(QMessageBox.Icon.Critical)
        box.setWindowTitle("Unexpected error")
        box.setText(f"Something went wrong:\n\n{exc}\n\nYour saved data is safe. Details were printed to the console.")
        box.exec()

    sys.excepthook = show_unexpected_error

    try:
        window = MainWindow(args.db)
    except Exception as exc:  # database could not be opened/created
        QMessageBox.critical(None, "CleanStock cannot start", f"The database could not be opened:\n{exc}")
        return 1
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
