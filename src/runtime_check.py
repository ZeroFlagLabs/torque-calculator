"""Frozen/local release candidate acceptance checks."""
import sys,json,traceback,math
from app_info import APP_VERSION
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime
from unittest.mock import patch
from PySide6.QtCore import QSize,QSettings,Qt,QPoint,QPointF,QEventLoop,QTimer
from PySide6.QtGui import QImage,QWheelEvent
from PySide6.QtWidgets import QPushButton,QDialogButtonBox,QApplication
from PySide6.QtTest import QTest
from inspect_results import case_steps
def run(app,w):
    out=Path(sys.argv[sys.argv.index("--self-test-output")+1]) if "--self-test-output" in sys.argv else None
    report={}
    try:
        QTest.qWait(120)
        assert w.windowTitle()=="Torque Calculator"
        assert w.stack.currentIndex()==0 and all(p.output is None for p in w.pages)
        assert all(f.text()==f.startup_text for p in w.pages for f in p.fields.values())
        assert all(not b.isEnabled() for b in (w.inspect_button,w.copy_button,w.save_button))
        assert w.statusBar().height()==21 and not w.statusBar().isSizeGripEnabled()
        assert not w.windowIcon().pixmap(16,16).isNull()
        assert not w.findChild(QPushButton,"gear").icon().pixmap(18,18).isNull()
        # User-facing preview sample action must not be in the final executable.
        assert not hasattr(w,"sample_shortcut")
        # Untouched, unit-bearing startup field: click the suffix and test
        # the numeric caret boundary, then Delete, Backspace and insertion.
        field=w.pages[0].fields["yield"]
        editor=field.lineEdit()
        QTest.mouseClick(editor,Qt.MouseButton.LeftButton,pos=field.unit.geometry().center())
        assert editor.cursorPosition()==len(editor.text())
        QTest.keyClick(editor,Qt.Key.Key_Delete);assert editor.text()=="0"
        QTest.keyClick(editor,Qt.Key.Key_Backspace);assert editor.text()==""
        QTest.keyClicks(editor,"8");assert editor.text()=="8"
        w.reset()
        report["neutral_startup"]="passed"
        w.sample()
        expected=[(473.87694283612547,),(179.15943444788635,235.94693754230747,292.7344406367286),(16.13497420409991,46.78293364564579,77.43089308719168,0.3643358271067554)]
        stamp=datetime(2026,11,26,12,0)
        for i,page in enumerate(w.pages):
            w.set_mode(i);QTest.qWait(160)
            assert w.size()==QSize(476,[429,615,758][i]),w.size()
            assert page.output is not None and len(page.output)==len(expected[i])
            assert all(math.isclose(a,b,rel_tol=1e-12) for a,b in zip(page.output,expected[i]))
            assert all(b.isEnabled() for b in (w.inspect_button,w.copy_button,w.save_button))
            data=w.active_calculation();assert data.feasible
            assert not page.clear_thread_button.icon().pixmap(18,18).isNull()
            for name,field in page.fields.items():
                assert field.size()==QSize(118,30)
                if field.isEnabled() and field.unit.text():
                    assert field.unit.geometry().right()<field.width()
            d=w.make_inspector();d.show();QTest.qWait(50)
            for j,(key,(precision,browser)) in enumerate(d.controls.items()):
                d.tabs.setCurrentIndex(j);QTest.qWait(30)
                for dp in range(7):
                    precision.setCurrentIndex(dp);QTest.qWait(15)
                    assert all(c.currentIndex()==dp for c,_ in d.controls.values())
                    assert browser.horizontalScrollBar().maximum()==0,(i,key,dp)
                if key=="engagement":assert "unrounded J \u2264 1" in browser.toPlainText()
                if key=="torque" and i!=0:assert "minimum \u2264 maximum" in browser.toPlainText()
            d.close();d.deleteLater()
            pix=w.snapshot(stamp);assert pix.size()==QSize(1580,[804,1124,1236][i])
            with TemporaryDirectory() as folder:
                dest=str(Path(folder)/"test.png")
                assert pix.save(dest) and QImage(dest)==pix.toImage()
                QApplication.clipboard().setPixmap(pix)
                assert QApplication.clipboard().image()==pix.toImage()
            page.fields["friction"].setText("0")
            assert page.output is None and all(not b.isEnabled() for b in (w.inspect_button,w.copy_button,w.save_button))
            page.sample()
        report["three_modes_inspector_export_invalid"]="passed"
        # Forward/reverse native Qt focus traversal, including disabled
        # automatic yield, and both wheel directions in all three modes.
        def wheel(widget,delta):
            pos=widget.rect().center()
            event=QWheelEvent(QPointF(pos),QPointF(widget.mapToGlobal(pos)),QPoint(0,0),QPoint(0,delta),Qt.MouseButton.NoButton,Qt.KeyboardModifier.NoModifier,Qt.ScrollPhase.NoScrollPhase,False)
            QApplication.sendEvent(widget,event)
        for i,page in enumerate(w.pages):
            w.set_mode(i);page.sample();QTest.qWait(100)
            for manual in (False,True):
                page.material.setCurrentText("Manual entry" if manual else "ASTM A193 B7")
                seq=[w.buttons.button(i),*page.combos]
                for _,keys in page.input_sections:
                    for key in keys:
                        if key=="yield":seq.append(page.material)
                        if page.fields[key].isEnabled():seq.append(page.fields[key])
                w.activateWindow();seq[0].setFocus();QTest.qWait(30)
                for direction in (1,-1):
                    for j in range(len(seq)):
                        expected=seq[(j*direction)%len(seq)]
                        focus=app.focusWidget()
                        assert focus is expected or expected.isAncestorOf(focus),(page.mode,manual,j,expected.accessibleName(),focus.accessibleName())
                        QTest.keyClick(focus,Qt.Key.Key_Tab if direction==1 else Qt.Key.Key_Backtab)
                for field in page.fields.values():
                    old=field.text()
                    for delta in (-120,120):wheel(field,delta);assert field.text()==old
                    if field.isEnabled():
                        field.setFocus()
                        for delta in (-120,120):wheel(field.lineEdit(),delta);assert field.text()==old
            for j,combo in enumerate([*page.combos,page.material]):
                start=("#1","4","UN","1A","Manual entry")[j]
                for use_wheel in (False,True):
                    page.reset();combo.setCurrentText(start);combo.setFocus()
                    expected=combo.itemText(combo.currentIndex()+1)
                    if use_wheel:wheel(combo,-120)
                    else:QTest.keyClick(combo,Qt.Key.Key_Down)
                    assert combo.currentText()==expected
                    page.reset();combo.setCurrentText(start);combo.setFocus()
                    if combo.currentIndex()>0:
                        expected=combo.itemText(combo.currentIndex()-1)
                        if use_wheel:wheel(combo,120)
                        else:QTest.keyClick(combo,Qt.Key.Key_Up)
                        assert combo.currentText()==expected
            page.sample()
        report["navigation_and_wheel"]="passed"

        # Both material selection orders and edited numeric field.
        w.set_mode(2);page=w.pages[2]
        page.material.setCurrentText("Manual entry")
        editor=page.fields["yield"].lineEdit();editor.setFocus();QTest.qWait(20)
        QTest.keyClick(editor,Qt.Key.Key_A,Qt.KeyboardModifier.ControlModifier)
        QTest.keyClicks(editor,"80000");QTest.keyClick(editor,Qt.Key.Key_Tab)
        assert page.fields["yield"].number()==80000 and page.output is not None
        report["editable_manual_yield"]="passed"
        w.set_mode(1);page=w.pages[1];page.fields["pressure"].setText("999999")
        assert not w.active_calculation().feasible
        d=w.make_inspector();assert "no feasible torque range" in d.controls["torque"][1].toPlainText();d.deleteLater()
        w.reset();assert page.output is None and all(f.text()==f.startup_text for f in page.fields.values())
        report["infeasible_and_reset"]="passed"
        with TemporaryDirectory() as folder:
            w.update_checker.prefs=QSettings(str(Path(folder)/"prefs.ini"),QSettings.Format.IniFormat)
            d=w.make_settings();d.show();app.processEvents()
            assert d.tabs.count()==4 and d.current_version.text()=="Current version: v"+APP_VERSION
            assert d.github_link.openExternalLinks()
            d.check_on_launch.setChecked(False);assert not w.update_checker.enabled()
            d.reject()
            assert not w.update_checker.enabled()
            if "--live-update-test" in sys.argv:
                loop=QEventLoop()
                w.update_checker.state_changed.connect(lambda:loop.quit() if w.update_checker._reply is None else None)
                w.update_checker.check();QTimer.singleShot(15000,loop.quit)
                if w.update_checker._reply is not None:loop.exec()
                report["live_update"]=w.update_checker.status
                assert w.update_checker.status=="Up to date.",w.update_checker.status
        report["settings"]="passed"
        report["result"]="passed";return 0
    except Exception:
        report["result"]="failed";report["traceback"]=traceback.format_exc();return 1
    finally:
        if out:out.write_text(json.dumps(report,indent=2),encoding="utf8")
        print(json.dumps(report),flush=True);w.close()
