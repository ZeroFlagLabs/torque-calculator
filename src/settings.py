"""O-ring Designer form adapted for torque, with real update controls."""
from pathlib import Path
from PySide6.QtCore import QFile,QIODevice,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialogButtonBox,QTabWidget
from PySide6.QtUiTools import QUiLoader
from app_info import APP_TITLE,APP_VERSION,GITHUB_URL
from dialog_theme import apply_dialog_theme, set_settings_identity

def build_settings(parent):
    f=QFile(str(Path(__file__).parent/'ui/settings_dialog.ui'))
    if not f.open(QIODevice.OpenModeFlag.ReadOnly):raise RuntimeError("Settings form missing")
    try:d=QUiLoader().load(f,parent)
    finally:f.close()
    d.setWindowIcon(parent.windowIcon());d.resize(526,500)
    d.buttons.button(QDialogButtonBox.StandardButton.Close).setFixedSize(106,30)
    d.buttons.rejected.connect(d.reject)
    set_settings_identity(d, APP_TITLE, APP_VERSION, 'Analytical tightening torque and required thread engagement estimates for threaded fasteners.')
    d.github_link.setText(f'<a href="{GITHUB_URL}">Project on GitHub</a>');d.github_link.setOpenExternalLinks(True)
    checker=parent.update_checker
    d.check_on_launch.setChecked(checker.enabled());d.check_on_launch.toggled.connect(checker.set_enabled)
    d.check_now_button.clicked.connect(checker.check)
    def refresh():
        d.update_status.setText(checker.status)
        d.check_now_button.setEnabled(checker._reply is None)
        d.open_release_button.setEnabled(checker.release_url is not None)
    def open_release():
        if checker.release_url:QDesktopServices.openUrl(QUrl(checker.release_url))
    def disconnect(*_):
        try:checker.state_changed.disconnect(refresh)
        except (RuntimeError,TypeError):pass
    d.open_release_button.clicked.connect(open_release)
    checker.state_changed.connect(refresh);d.finished.connect(disconnect);refresh()
    d.tabs=d.findChild(QTabWidget,'settings_tabs')
    apply_dialog_theme(d)
    return d
