import sys
import os
import traceback


def main():
    if os.name == 'nt' and os.environ.get('EXTREME_DEPENDENCIES_READY') != '1':
        import subprocess
        from pathlib import Path
        result = subprocess.run([sys.executable, '-s', '-B', '-m', 'app.backend.dependencies'], cwd=Path(__file__).resolve().parent)
        if result.returncode:
            return result.returncode
    if os.name == 'nt':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('ExTREME_TOOLBOX.Desktop')
    from PySide6.QtCore import QTimer, QLocale, Qt
    from PySide6.QtGui import QIcon, QCursor
    from PySide6.QtWidgets import QApplication, QMessageBox
    from app.config import NAME,VERSION,LOGOS
    from app.backend.database import initialize_database
    from app.backend.threads import configure_threads
    from app.backend.shortcut import ensure_desktop_shortcut
    from app.backend.console import hide_launcher_console
    from app.ui.styles import application_stylesheet
    from app.ui.main_window import MainWindow
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    app=QApplication(sys.argv)
    app.setOverrideCursor(QCursor(Qt.CursorShape.ArrowCursor))
    app.setApplicationName(NAME); app.setApplicationVersion(VERSION)
    app.setWindowIcon(QIcon(str(LOGOS/'Logo_2.ico'))); app.setStyle('Fusion'); app.setStyleSheet(application_stylesheet())
    QLocale.setDefault(QLocale(QLocale.Language.German,QLocale.Country.Austria))
    configure_threads()
    try:
        initialize_database()
        ensure_desktop_shortcut()
        window=MainWindow()
    except Exception as exc:
        traceback.print_exc()
        QMessageBox.critical(None,NAME,'Initialisierung fehlgeschlagen: '+str(exc))
        return 1
    window.show()
    # Wait until the first event-loop cycle, so failed startup keeps the console visible.
    QTimer.singleShot(0,hide_launcher_console)
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
