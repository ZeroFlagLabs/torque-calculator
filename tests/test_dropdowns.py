import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from main import *
HERE=Path(__file__).resolve().parents[1]/"docs/private/consolidated-checks"
HERE.mkdir(exist_ok=True)
from PySide6.QtTest import QTest
from PySide6.QtGui import QWheelEvent
from PySide6.QtCore import QPointF,QElapsedTimer
from PySide6.QtWidgets import QStyleOptionComboBox,QStyle
app=make_app();w=Window();w.show();w.activateWindow();QTest.qWait(150)
def wheel(widget,delta):
    pos=widget.rect().center()
    event=QWheelEvent(QPointF(pos),QPointF(widget.mapToGlobal(pos)),QPoint(0,0),QPoint(0,delta),Qt.MouseButton.NoButton,Qt.KeyboardModifier.NoModifier,Qt.ScrollPhase.NoScrollPhase,False)
    QApplication.sendEvent(widget,event)
def clearance(c):
    o=QStyleOptionComboBox();c.initStyleOption(o)
    r=c.style().subControlRect(QStyle.ComplexControl.CC_ComboBox,o,QStyle.SubControl.SC_ComboBoxEditField,c)
    return r.width()-max(c.fontMetrics().horizontalAdvance(c.itemText(i)) for i in range(c.count()))
for i,p in enumerate(w.pages):
    w.set_mode(i);QTest.qWait(150)
    for j in range(5):
        p.reset()
        c=(p.combos+[p.material])[j]
        c.setFocus();QTest.qWait(30)
        assert c.count()>1
        start_value=('#1','4','UN','1A',MANUAL)[j]
        def setup():
            p.reset();c.setCurrentText(start_value);c.setFocus()
        setup()
        assert clearance(c)>=0,(p.mode,j,clearance(c))
        assert c.currentIndex()+1<c.count()
        expected=c.itemText(c.currentIndex()+1)
        QTest.keyClick(c,Qt.Key.Key_Down);assert c.currentText()==expected,(p.mode,j,c.currentText(),expected)
        setup()
        if c.currentIndex()>0:
            expected=c.itemText(c.currentIndex()-1)
            QTest.keyClick(c,Qt.Key.Key_Up);assert c.currentText()==expected
        else:
            QTest.keyClick(c,Qt.Key.Key_Up);assert c.currentText()==start_value
        setup()
        expected=c.itemText(c.currentIndex()+1)
        wheel(c,-120);assert c.currentText()==expected,(p.mode,j,c.currentText(),expected)
        setup()
        if c.currentIndex()>0:
            expected=c.itemText(c.currentIndex()-1)
            wheel(c,120);assert c.currentText()==expected
        else:
            wheel(c,120);assert c.currentText()==start_value
        setup()
        old=c.currentText()
        QTest.mousePress(c,Qt.MouseButton.LeftButton,pos=QPoint(c.width()-9,c.height()//2))
        QTest.qWait(100)
        QTest.mouseRelease(c,Qt.MouseButton.LeftButton,pos=QPoint(c.width()-9,c.height()//2))
        QTest.qWait(160)
        assert c.view().isVisible(),(p.mode,j)
        assert c.view().model().rowCount()==c.count()
        QTest.keyClick(c.view(),Qt.Key.Key_Escape);QTest.qWait(60)
        assert not c.view().isVisible() and c.currentText()==old
    p.sample();p.material.setCurrentText("ASTM A453 660D")
    p.material.setFocus();QTest.qWait(40)
    print(p.mode,"material clearance, focused:",clearance(p.material),flush=True)
    assert clearance(p.material)>=2
    w.setFocus();QTest.qWait(40)
    assert clearance(p.material)>=2
    for f in p.fields.values():
        old=f.text();wheel(f,-120);wheel(f,120);assert f.text()==old
        if f.isEnabled():
            f.setFocus();old=f.text();wheel(f,-120);assert f.text()==old
    p.material.setFocus();QTest.qWait(40)
    if i==0:assert w.grab().save(str(HERE/"longest-material.png"))
    print(p.mode,"five dropdowns: keyboard, wheel, open/Escape; numeric wheel blocked",flush=True)
w.close()
print("PASS",flush=True)
