import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from main import *
HERE=Path(__file__).resolve().parents[1]/"docs/private/consolidated-checks"
HERE.mkdir(exist_ok=True)
from PySide6.QtTest import QTest
from PySide6.QtCore import QPoint,QObject,QEvent
app=make_app();w=Window();w.show();QTest.qWait(60)
assert w.stack.currentIndex()==0 and all(p.output is None for p in w.pages)
assert w.statusBar().height()==21
assert all(f.text()==f.startup_text for p in w.pages for f in p.fields.values())
assert all(p.material.currentText()==MANUAL and p.fields["yield"].isEnabled() for p in w.pages)
assert all(f.startup_text==("0.000" if f.unit.text().strip()=="in" else "0" if f.unit.text().strip()=="psi" else "") for p in w.pages for f in p.fields.values())
bounds=app.primaryScreen().availableGeometry()
frame=w.frameGeometry()
assert abs(frame.center().x()-bounds.center().x())<=1
assert abs(frame.center().y()-bounds.center().y())<=1
print("Neutral startup frame",frame,"work area",bounds,flush=True)
sample_window=Window();sample_window.sample();sample_window.show();QTest.qWait(60)
frame=sample_window.frameGeometry()
assert abs(frame.center().x()-bounds.center().x())<=1
assert abs(frame.center().y()-bounds.center().y())<=1
print("Sample startup frame",frame,flush=True)
sample_window.close();w.activateWindow();QTest.qWait(40)
w.move(80,80);QTest.qWait(40)
position=w.pos();w.sample()
anchor=None;heights=[];thread_anchor=None;relative=None
for i,p in enumerate(w.pages):
    w.set_mode(i);QTest.qWait(160)
    assert p.output is not None,(p.mode,p.status)
    print(OPTION,p.mode,w.size().toTuple(),p.output,flush=True)
    assert w.grab().save(str(HERE/(p.mode.replace(' ','-').lower()+'.png')))
    frame=w.result_frame
    rect=(*frame.mapTo(w,QPoint()).toTuple(),*frame.size().toTuple())
    if anchor is None:anchor=(rect[0],rect[2])
    assert (rect[0],rect[2])==anchor,(rect,anchor)
    assert rect[3]==58+26*(len(p.results)-1)
    assert w.width()==476
    assert w.mode_track.mapTo(w,QPoint()).y()==46
    assert w.height()==[429,615,758][i]
    assert w.pos()==position,(w.pos(),position)
    assert w.stack.height()==p.layout().sizeHint().height()
    heights.append(w.height())
    thread_rect=(*p.thread.mapTo(w,QPoint()).toTuple(),*p.thread.size().toTuple())
    if thread_anchor is None:thread_anchor=thread_rect
    assert thread_rect==thread_anchor,(thread_rect,thread_anchor)
    assert len({c.mapTo(w,QPoint()).y() for c in p.combos+[p.clear_thread_button]})==1
    assert [c.width() for c in p.combos]==[89,89,89,89]
    assert all(c.height()==26 for c in p.combos)
    assert p.clear_thread_button.height()==26
    assert all(caption.fontMetrics().horizontalAdvance(caption.text())<=caption.width() for caption in p.thread_labels)
    for c,k in zip(p.combos,KEYS):
        widest=max(c.fontMetrics().horizontalAdvance(str(r[k])) for r in ROWS)
        assert widest+30<=c.width(),(k,widest,c.width())
    assert p.clear_thread_button.text()==""
    assert not p.clear_thread_button.icon().pixmap(18,18).isNull()
    assert all(btn.text()==MODE_CAPTIONS[j] and btn.height()==28 for j,btn in enumerate([w.buttons.button(k) for k in range(3)]))
    for btn in w.buttons.buttons():
        assert max(btn.fontMetrics().horizontalAdvance(line) for line in btn.text().splitlines())+14<=btn.width()
        assert btn.fontMetrics().height()+4<=btn.height()
    assert not w.windowIcon().pixmap(16,16).isNull()
    assert not w.windowIcon().pixmap(256,256).isNull()
    bottom=w.height()-rect[1]-rect[3]
    if relative is None:relative=bottom
    assert bottom==relative,(bottom,relative)
    assert p.input_frame.mapTo(w,QPoint()).y()+p.input_frame.height()<=rect[1]
    buttons=(w.inspect_button,w.reset_button,w.copy_button,w.save_button)
    assert all(v.size()==QSize(106,30) for v in buttons)
    assert all(v.mapTo(w,QPoint()).y()==buttons[0].mapTo(w,QPoint()).y() for v in buttons)
    x=lambda v:v.mapTo(w,QPoint()).x()
    assert [x(buttons[j+1])-x(buttons[j])-106 for j in range(3)]==[8,8,8]
    assert x(buttons[0])==rect[0] and x(buttons[3])+106==rect[0]+rect[2]
    assert all(v.isEnabled() for v in (w.inspect_button,w.copy_button,w.save_button))
    assert w.reset_button.isEnabled()
    assert not w.findChild(QPushButton,"gear").icon().pixmap(18,18).isNull()
    shown=[v.text() for v in frame.values if v.isVisible() and v.text() not in ("","N/A")]
    assert shown==[v.text() for v in p.results.values()],(shown,p.mode)
    assert all(v.fontMetrics().horizontalAdvance(v.text())<=v.width() for v in frame.values if v.isVisible())
    for cap,val in zip(frame.captions,frame.values):
        if not val.isVisible():continue
        assert cap.fontMetrics().horizontalAdvance(cap.text())<=cap.width()
        assert cap.mapTo(w,QPoint()).x()+cap.width()<=val.mapTo(w,QPoint()).x()
        assert abs(cap.mapTo(w,QPoint()).y()+cap.height()/2-val.mapTo(w,QPoint()).y()-val.height()/2)<=1,(cap.geometry(),val.geometry())
        assert val.height()>=val.fontMetrics().height(),(val.geometry(),val.fontMetrics().height())

    active=[(c,v) for c,v in zip(frame.captions,frame.values) if v.isVisible()]
    assert len({c.mapTo(w,QPoint()).x() for c,v in active})==1
    assert len({v.mapTo(w,QPoint()).x()+v.width() for c,v in active})==1
    assert all(active[j][1].mapTo(w,QPoint()).y()<active[j+1][1].mapTo(w,QPoint()).y() for j in range(len(active)-1))
    fields=[p.fields[k] for _,keys in p.input_sections for k in keys]
    assert len({f.mapTo(w,QPoint()).x()+f.width() for f in fields})==1
    assert all(f.size()==QSize(INPUT_WIDTH,30) for f in fields)
    assert p.material.size()==QSize(INPUT_WIDTH,30)
    assert all(f.mapTo(w,QPoint()).x()==p.material.mapTo(w,QPoint()).x() for f in fields)
    assert p.material.currentText()=="ASTM A193 B7" and not p.fields["yield"].isEnabled()
    if i:
        rules=p.input_frame.findChildren(QWidget,"rule")
        assert len(rules)==len(p.input_sections)
        previous_bottom=p.input_frame.contentsRect().top()
        for rule,(_,keys) in zip(rules,p.input_sections):
            line_top=rule.mapTo(p.input_frame,QPoint()).y()
            first=p.material if keys[0]=="yield" else p.fields[keys[0]]
            next_top=first.mapTo(p.input_frame,QPoint()).y()
            above=line_top-previous_bottom
            below=next_top-line_top-rule.height()
            assert abs(above-below)<=1 and above>=9,(p.mode,above,below)
            last=p.fields[keys[-1]]
            previous_bottom=last.mapTo(p.input_frame,QPoint()).y()+last.height()
        print(p.mode,"equal rule spacing: 10 px above and below",flush=True)
    assert all(v.font().pixelSize()==18 for _,v in active)
    assert sum(bool(pair.property("primary")) for pair in frame.pairs if pair.isVisible())==(0 if i==0 else 1)
    assert all(fields[j].mapTo(w,QPoint()).y()<fields[j+1].mapTo(w,QPoint()).y() for j in range(len(fields)-1))
    assert frame.mapTo(w,QPoint()).y()+frame.height()<w.statusBar().mapTo(w,QPoint()).y()
    print("Anchored results",rect,flush=True)
    row=p.matching([c.currentText() for c in p.combos])[0]
    x={k:f.number() for k,f in p.fields.items()}
    if i==0:expected=(calculate_flange_torque(row,x['yield'],x['friction'],.5),)
    elif i==1:expected=calculate_bonnet_torque(row,x['pressure'],x['yield'],x['gasket'],int(x['quantity']),x['friction'])
    else:expected=calculate_capscrew_torque(row,x['pressure'],x['internal'],x['yield'],x['gasket'],int(x['quantity']),x['friction'],x['head'],x['hole'])
    assert p.output==expected
assert heights[0]<heights[1]<heights[2],heights
class NativeEvents(QObject):
    def __init__(self):
        super().__init__();self.events=[]
    def eventFilter(self,obj,event):
        if event.type() in (QEvent.Type.Show,QEvent.Type.Hide,QEvent.Type.Move,QEvent.Type.Resize):
            self.events.append(event.type())
        return False
watch=NativeEvents();w.installEventFilter(watch)
for i in (0,2,1,0,2):
    w.buttons.button(i).click();QTest.qWait(30)
    assert w.height()==heights[i] and w.pos()==position
    assert w.stack.currentIndex()==i
    assert all(p.output is not None for p in w.pages)
    QTest.qWait(150)
    assert w.mode_track.thumb.geometry()==w.buttons.button(i).geometry()
assert all(e==QEvent.Type.Resize for e in watch.events),watch.events
assert len(watch.events)==5,watch.events
w.removeEventFilter(watch)
print("Mode heights and stable window position",heights,position.toTuple(),"single native resize per switch",flush=True)
cap=w.pages[2]
assert cap.fields['head'].number()==HEAD[cap.combos[0].currentText()]
assert cap.fields['hole'].number()==HOLE[cap.combos[0].currentText()]
cap.fields['hole'].setText('5');assert cap.output is None
assert not any(pair.property("primary") for pair in w.result_frame.pairs if pair.isVisible())
cap.sample();assert cap.output is not None
assert w.result_frame.pairs[1].property("primary")
cap.clear_thread_button.click();assert cap.output is None and cap.fields['head'].text()=='0.000' and cap.fields['hole'].text()=='0.000'
# Every attribute may be selected first, with candidates narrowed using actual table rows.
for i in range(4):
    cap.clear_thread();cap.combos[i].setCurrentIndex(0)
    vals=[c.currentText() for c in cap.combos]
    assert cap.matching(vals)
    for j,c in enumerate(cap.combos):
        assert set(c.itemText(k) for k in range(c.count()))==set(sorted_values(cap.matching(vals,j),KEYS[j]))
# Reset is local to the active calculation, including its thread selection.
def state(p):
    return (p.material.currentText(),[c.currentText() for c in p.combos],{k:f.text() for k,f in p.fields.items()},p.output)
for i in (2,1,0):
    w.sample();w.set_mode(i);QTest.qWait(30)
    before=[state(p) for p in w.pages]
    if i==1:
        w.activateWindow();w.setFocus();QTest.qWait(100);QTest.keyClick(w,Qt.Key.Key_R,Qt.KeyboardModifier.ControlModifier)
    else:w.reset_button.click()
    QTest.qWait(30)
    assert w.stack.currentIndex()==i and w.buttons.button(i).isChecked()
    assert w.height()==heights[i] and w.pos()==position
    p=w.pages[i]
    assert p.output is None and all(f.text()==f.startup_text for f in p.fields.values()),(i,p.output,[(k,f.text(),f.startup_text) for k,f in p.fields.items()])
    assert all(c.currentIndex()==-1 for c in p.combos)
    assert p.material.currentText()==MANUAL and p.fields["yield"].isEnabled()
    assert all(v.text() in ("-","","N/A") for v in w.result_frame.values if v.isVisible())
    assert not any(pair.property("primary") for pair in w.result_frame.pairs if pair.isVisible())
    assert all(state(p)==before[j] for j,p in enumerate(w.pages) if j!=i)
print("Active-mode reset and inactive mode preservation verified",flush=True)
QTest.qWait(160)
assert w.mode_track.thumb.geometry()==w.buttons.button(0).geometry()
assert w.grab().save(str(HERE/'startup.png'))
w.set_mode(2);w.reset();QTest.qWait(160)
assert w.grab().save(str(HERE/'cap-screw-neutral.png'))
w.set_mode(0);QTest.qWait(160)
# Exercise actual popup opening and keyboard cancellation with neutral selectors.
p=w.pages[0];c=p.combos[0]
w.activateWindow();c.setFocus();QTest.qWait(100)
QTest.mousePress(c,Qt.MouseButton.LeftButton,pos=QPoint(c.width()-10,c.height()//2));QTest.qWait(100)
QTest.mouseRelease(c,Qt.MouseButton.LeftButton,pos=QPoint(c.width()-10,c.height()//2));QTest.qWait(100)
assert c.view().isVisible()
assert c.view().model().rowCount()==c.count()
assert c.maxVisibleItems()==12
assert c.view().window().height()<=370
assert c.view().verticalScrollBar().maximum()>0
print("Popup",c.count(),c.view().size().toTuple(),c.view().window().size().toTuple(),flush=True)
assert c.view().window().grab().save(str(HERE/'diameter-popup.png'))
QTest.keyClick(c.view(),Qt.Key.Key_Escape);QTest.qWait(40);assert not c.view().isVisible()
assert c.currentIndex()==-1
# All six information buttons show original multiline guidance non-modally.
for i,p in enumerate(w.pages):
    w.set_mode(i);QTest.qWait(180)
    assert set(p.help_buttons)=={"friction"}
    original=(w.pos(),w.size(),state(p))
    for kind,button in p.help_buttons.items():
        assert button.size()==QSize(15,15) and button.iconSize()==QSize(13,13)
        assert not button.icon().isNull()
        name="Coefficient of friction" if kind=="friction" else ("Screw yield" if i==2 else "Stud yield")
        caption=next(v for v in p.input_frame.findChildren(QLabel) if v.text()==name)
        offset=button.mapTo(w,QPoint()).y()+button.height()/2-caption.mapTo(w,QPoint()).y()-caption.height()/2
        assert offset==1.0,(p.mode,kind,offset)
        assert button.parentWidget() is caption and button.y()==2
        assert button.x()==caption.fontMetrics().horizontalAdvance(caption.text())+4
        print(p.mode,kind,"icon centre offset",offset,flush=True)
        QTest.mouseClick(button,Qt.MouseButton.LeftButton);QTest.qWait(100)
        assert w.guidance.isVisible(),(p.mode,kind)
        assert w.guidance.content.text()==GUIDANCE[kind]
        assert app.activeModalWidget() is None
        assert (w.pos(),w.size(),state(p))==original
        if i==0:
            assert w.guidance.grab().save(str(HERE/(kind+"-tooltip.png")))
        QTest.mouseClick(p.fields["yield"].lineEdit(),Qt.MouseButton.LeftButton);QTest.qWait(40)
        assert not w.guidance.isVisible()
    print(p.mode,"guidance verified",flush=True)
# Every grade and diameter, with explicit independent legacy-rule expectations.
for d in sorted(set(float(v) for v in DIAMETERS.values())):
    expected=(105000 if d<=2.5 else 95000 if d<=4 else None,105000 if d<=2.5 else None,105000 if d<=4 else None,80000 if d<=4 else None,80000 if d<=2.5 else None,105000 if d<=2.5 else 95000 if d<=4 else None)
    assert tuple(yield_for(g,d) for g in RULES)==expected
for i,p in enumerate(w.pages):
    w.set_mode(i);p.reset()
    p.material.setCurrentText("ASTM A193 B7")
    assert not p.fields["yield"].isEnabled() and p.fields["yield"].number()==0 and p.output is None
    for nominal in ('2-1/2"','2-5/8"','4"','4-1/4"'):
        p.reset();p.combos[0].setCurrentText(nominal)
        for grade in RULES:
            expected=yield_for(grade,DIAMETERS[nominal])
            if expected is None:
                assert p.material.findText(grade)==-1
                continue
            p.material.setCurrentText(grade)
            assert p.fields["yield"].number()==expected
            assert not p.fields["yield"].isEnabled() and not p.material_issue
    p.clear_thread();assert p.fields["yield"].number()==0
    p.material.setCurrentText(MANUAL)
    assert p.fields["yield"].isEnabled() and p.fields["yield"].number()==0
    p.fields["yield"].setText("123456");p.combos[0].setCurrentText('1"')
    assert p.fields["yield"].number()==123456
    p.sample();assert p.output is not None
    p.material.setCurrentText("ASTM A193 B7M")
    assert p.fields["yield"].number()==80000 and p.output is not None
    p.material.setCurrentText(MANUAL)
    assert p.fields["yield"].isEnabled() and p.fields["yield"].number()==80000 and p.output is not None
    p.fields["yield"].setText("81000")
    assert p.fields["yield"].number()==81000 and p.output is not None
    p.reset();assert p.material.currentText()==MANUAL and p.fields["yield"].number()==0
print("Material rules and UI transitions verified in all three modes",flush=True)
w.close();print(OPTION,'PASS',flush=True)
