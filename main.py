import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from file import ROOT
from pages import Window
from settings import APP_TITLE


def main(argv):
    app = QApplication(argv)
    app.setApplicationName(APP_TITLE)
    app.setWindowIcon(QIcon(str(ROOT / "logo.png")))
    window = Window()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
