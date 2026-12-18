STYLESHEET = """
QWidget { color: #e5e0e0; font-family: 'Segoe UI', sans-serif; font-size: 12px; }
QWidget#mainFrame, QDialog#settingsDialog { background: #080606; border: 1px solid #522323; }
QWidget#homeBody { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #090707,stop:0.65 #100606,stop:1 #2A0101); }
QWidget#toolTile { background: #171313; border: 1px solid #342525; }
QWidget#toolTile QLabel { border: none; }
QScrollArea { background: #080606; border: none; }
QScrollBar:vertical { width: 10px; background: #160909; }
QScrollBar::handle:vertical { background: #684343; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QToolTip { color: #f1e7e7; background: #2A0101; border: 1px solid #754343; }
"""
STYLESHEET += """
QComboBox, QTableWidget, QGroupBox { background: #171111; border: 1px solid #553030; }
QComboBox { padding: 6px; }
QComboBox QAbstractItemView { background: #171111; selection-background-color: #5b1616; }
QGroupBox { margin-top: 12px; padding-top: 12px; }
QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 3px; }
QHeaderView::section { background: #2A0101; color: #eee; padding: 5px; border: 1px solid #553030; }
QTableWidget { gridline-color: #493030; selection-background-color: #5b1616; }
QProgressBar { border: 1px solid #553030; text-align: center; background: #171111; }
QProgressBar::chunk { background: #752020; }
"""
STYLESHEET += """
QFrame#imageCard { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #302525,stop:0.36 #171212,stop:1 #210707); border: 1px solid #553030; }
QFrame#imageCard[selected="true"] { border: 1px solid #be4646; }
QLabel#imagePreview { background: #0c0909; border: 1px solid #493030; color: #bfb0b0; }
QLabel#imageFormat { background: #2A0101; border: 1px solid #804040; padding: 3px 6px; font-weight: bold; }
QLabel#imageName { font-weight: bold; color: #fff1f1; }
QLabel#imageStatus { color: #e6baba; }
QFrame#imageCard QCheckBox::indicator { width: 15px; height: 15px; border: 1px solid #906060; background: #140909; }
QFrame#imageCard QCheckBox::indicator:checked { background: #ae3030; border: 2px solid #f1d0d0; }
QFrame#imageCard QCheckBox::indicator:disabled { background: #454040; border-color: #686060; }
"""
STYLESHEET += """
QDialog#settingsDialog QLineEdit, QDialog#settingsDialog QListWidget { background: #171111; color: #f1e7e7; border: 1px solid #754343; padding: 5px; }
QDialog#settingsDialog QListWidget::item:selected { background: #752020; }
QSlider::groove:horizontal { height: 6px; background: #493030; }
QSlider::handle:horizontal { background: #ae3030; width: 14px; margin: -5px 0; border: 1px solid #f1d0d0; }
QSplitter::handle { background: #553030; }
"""


# Shared design contract for native tool pages and their Qt dialogs.
NATIVE_TOOL_STYLESHEET = """
QWidget#nativeTool { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #090707,stop:0.65 #100606,stop:1 #2A0101); }
QWidget#nativeHeader, QLabel#nativeStatus, QGroupBox { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #302525,stop:0.46 #171212,stop:0.49 #100909,stop:1 #210707); border: 1px solid #553030; }
QLabel#nativeTitle { color: #fff1f1; font-size: 19px; font-weight: bold; }
QLabel#nativeSubtitle { color: #d3aaaa; font-size: 12px; }
QLabel#nativeStatus { color: #f1d0d0; padding: 8px; font-weight: bold; }
QLineEdit, QPlainTextEdit, QTreeWidget, QTreeView, QListView, QTableView, QSpinBox, QComboBox { background: #171111; color: #f1e7e7; border: 1px solid #754343; selection-background-color: #752020; padding: 5px; }
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #ef6666; }
QPlainTextEdit[readOnly="true"] { background: #100909; color: #f1d0d0; }
QTreeView, QListView, QTableView { alternate-background-color: #211515; selection-background-color: #752020; gridline-color: #493030; padding: 0px; }
QTreeWidget::item { min-height: 28px; padding: 2px; }
QTreeView::item:hover, QListView::item:hover, QTableView::item:hover { background: #402020; }
QHeaderView::section { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #383333,stop:0.47 #161414,stop:1 #2A0101); color: #fff1f1; padding: 8px; border: 1px solid #553030; font-weight: bold; }
QGroupBox { margin-top: 18px; padding: 12px 8px 8px; font-weight: bold; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: #f1d0d0; }
QSplitter::handle { background: #553030; }
QSplitter::handle:horizontal { width: 5px; }
QSplitter::handle:vertical { height: 5px; }
QDialog, QMessageBox, QMenu, QFileDialog { background: #100909; color: #f1e7e7; }
QMenu::item { padding: 7px 22px; } QMenu::item:selected { background: #752020; }
QScrollBar:horizontal { height: 10px; background: #160909; }
QScrollBar::handle:horizontal { background: #684343; min-width: 24px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; }
QToolButton, QPushButton { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #353030,stop:0.46 #1d1414,stop:0.49 #0c0909,stop:1 #2A0101); border: 1px solid #754343; padding: 8px; color: #f1e7e7; }
QToolButton:hover, QPushButton:hover { border-color: #ef6666; } QToolButton:pressed, QPushButton:pressed { background: #530707; }
"""


def application_stylesheet():
    """Use an installed Windows font only; otherwise preserve the original QSS."""
    import sys
    if sys.platform != "win32":
        return STYLESHEET
    from PySide6.QtGui import QFontDatabase
    if any(family.casefold() == "montserrat" for family in QFontDatabase.families()):
        return STYLESHEET.replace("font-family: 'Segoe UI', sans-serif;",
                                  "font-family: 'Montserrat';", 1)
    return STYLESHEET
