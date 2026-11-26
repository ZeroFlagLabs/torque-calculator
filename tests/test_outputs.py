import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from main import *
HERE=Path(__file__).resolve().parents[1]/"docs/private/consolidated-checks"
HERE.mkdir(exist_ok=True)
from PySide6.QtTest import QTest
from PySide6.QtGui import QImage
from PySide6.QtCore import QTimer
from datetime import datetime
from unittest.mock import patch
from tempfile import TemporaryDirectory
from inspect_results import case_steps
from dialog_position import center_dialog
from pathlib import Path
import importlib.util,random,math
app=make_app();w=Window();w.show();QTest.qWait(100)
actions=(w.inspect_button,w.copy_button,w.save_button)
assert all(not a.isEnabled() for a in actions)
assert w.make_inspector() is None
w.sample()
stamp=datetime(2026,11,26,12,0)
for i,p in enumerate(w.pages):
    w.set_mode(i);QTest.qWait(180)
    data=w.active_calculation()
    assert data.output==p.output and all(a.isEnabled() for a in actions)
    assert data.results==tuple((k,v.text()) for k,v in p.results.items())
    d=w.make_inspector();d.show();QTest.qWait(100);center_dialog(d,w)
    assert d.size().toTuple()==(700,600)
    assert set(d.controls)==({"torque","engagement"} if i==2 else {"torque"})
    for j,(key,(precision,browser)) in enumerate(d.controls.items()):
        d.tabs.setCurrentIndex(j);QTest.qWait(60)
        assert precision.size().toTuple()==(210,26)
        assert precision.currentIndex()==3
        assert "Input Values" in browser.toPlainText() and "Calculation Breakdown" in browser.toPlainText()
        if key=="engagement":
            assert ("Base engagement governs (unrounded J \u2264 1)." if data.trace["J"]<=1 else "Internal thread strength governs (unrounded J > 1).") in browser.toPlainText()
        elif i!=0:assert "a feasible range requires minimum \u2264 maximum." in browser.toPlainText()
        assert d.grab().save(str(HERE/f"inspect-{i}-{key}.png"))
        for dp in range(7):
            precision.setCurrentIndex(dp);QTest.qWait(10)
            assert all(c.currentIndex()==dp for c,b in d.controls.values())
            assert browser.horizontalScrollBar().maximum()==0,(i,key,dp,browser.horizontalScrollBar().maximum())
            steps=case_steps(data,key,dp)
            assert all(math.isfinite(s.result) for s in steps)
            assert "Substitution" in browser.toPlainText()
        precision.setCurrentIndex(3)
        browser.verticalScrollBar().setValue(browser.verticalScrollBar().maximum());QTest.qWait(30)
        assert d.grab().save(str(HERE/f"inspect-{i}-{key}-end.png"))
    d.close();d.deleteLater()
    image=w.snapshot(stamp)
    assert image.size().toTuple()==(1580,[804,1124,1236][i]),image.size()
    assert image.save(str(HERE/f"report-{i}.png"),"PNG")
    with TemporaryDirectory() as folder:
        dest=str(Path(folder)/"test")
        with patch.object(w,"snapshot",return_value=image):
            w.copy_button.click()
            assert app.clipboard().image()==image.toImage()
            with patch("main.QFileDialog.getSaveFileName",return_value=(dest,"PNG (*.png)")):
                w.save_button.click()
            assert QImage(dest+".png")==image.toImage()
            with patch("main.QFileDialog.getSaveFileName",return_value=("","")):
                w.save_button.click()
        print(p.mode,"inspector precision, PNG/clipboard exact pixels",image.size().toTuple(),flush=True)
    p.fields["friction"].setText("0")
    assert p.calculation is None and p.output is None and all(not a.isEnabled() for a in actions)
    p.sample()
w.set_mode(1);p=w.pages[1];p.fields["pressure"].setText("999999")
assert not w.active_calculation().feasible
d=w.make_inspector();assert "no feasible torque range" in d.controls["torque"][1].toPlainText();d.deleteLater()
assert w.snapshot(stamp).save(str(HERE/"report-review.png"))
p.sample()
d=w.make_settings();d.show();QTest.qWait(80);center_dialog(d,w)
assert [d.tabs.tabText(i) for i in range(d.tabs.count())]==["Assumptions","References","Updates","About"]
for i in range(4):
    d.tabs.setCurrentIndex(i);QTest.qWait(60)
    assert d.grab().save(str(HERE/f"settings-{i}.png"))
d.close();w.close()
print("Output checks PASS",flush=True)
