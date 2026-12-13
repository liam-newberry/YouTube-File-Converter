APP_TITLE = "YouTube Ripper"

STYLE = """
QWidget { background: #12151d; color: #f5f6fb; font-size: 15px; }
QLabel#brand { font-size: 24px; font-weight: bold; }
QLabel#title { font-size: 18px; font-weight: bold; }
QLabel#note { color: #b4bfd3; }
QLabel#error { color: #ff9eac; }
QLabel#success { color: #73e1bb; }
QPushButton, QLineEdit, QComboBox {
    border: 1px solid #41495c; border-radius: 9px; padding: 11px 14px;
    background: #222836; min-height: 20px;
}
QLineEdit { background: #0d1017; selection-background-color: #495f95; }
QPushButton:hover, QComboBox:hover { background: #31394b; }
QPushButton#primary { background: #bf2442; border-color: #e0405c; font-weight: bold; }
QPushButton#primary:hover { background: #d12a49; }
QPushButton:disabled, QPushButton#primary:disabled { background: #292e3a; color: #adb6c6; border-color: #393f4d; }
QPushButton:focus, QPushButton#primary:focus, QLineEdit:focus, QComboBox:focus { border-color: #99baff; }
QProgressBar { background: #30394b; border: none; border-radius: 4px; max-height: 8px; }
QProgressBar::chunk { background: #ff536f; border-radius: 4px; }
"""
