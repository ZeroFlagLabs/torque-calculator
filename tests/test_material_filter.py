import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from main import *
HERE=Path(__file__).resolve().parents[1]/"docs/private/consolidated-checks"
HERE.mkdir(exist_ok=True)
from PySide6.QtTest import QTest
app=make_app();w=Window();w.show();QTest.qWait(100)
def options(c):return [c.itemText(i) for i in range(c.count())]
def expected_grades(d):return [MANUAL]+[g for g in RULES if yield_for(g,d) is not None]
def check(p):
    vals=[c.currentText() for c in p.combos];grade=p.material.currentText()
    compatible=[r for r in ROWS if all(not v or str(r[k])==v for v,k in zip(vals,KEYS))]
    assert compatible
    assert options(p.material)==[MANUAL]+[g for g in RULES if any(yield_for(g,r["nominal_diameter"]) is not None for r in compatible)]
    for i,c in enumerate(p.combos):
        candidate=[r for r in ROWS if (grade==MANUAL or yield_for(grade,r["nominal_diameter"]) is not None) and all(j==i or not v or str(r[k])==v for j,(v,k) in enumerate(zip(vals,KEYS)))]
        assert options(c)==sorted_values(candidate,KEYS[i]),(p.mode,grade,vals,i)
    if grade!=MANUAL:
        assert grade in options(p.material)
        assert not p.fields["yield"].isEnabled()
        assert p.fields["yield"].number()==(yield_for(grade,DIAMETERS.get(vals[0])) or 0)
    else:assert p.fields["yield"].isEnabled()
assert all(yield_for(g,4.25) is None for g in RULES)
for i,p in enumerate(w.pages):
    w.set_mode(i);QTest.qWait(150)
    p.reset()
    all_sizes=options(p.combos[0])
    for nominal in all_sizes:
        p.reset();p.combos[0].setCurrentText(nominal)
        assert p.combos[0].currentText()==nominal
        assert options(p.material)==expected_grades(DIAMETERS[nominal]),(nominal,options(p.material))
        check(p)
    for grade in RULES:
        p.reset();p.material.setCurrentText(grade)
        assert options(p.combos[0])==[n for n in all_sizes if yield_for(grade,DIAMETERS[n]) is not None]
        assert p.fields["yield"].number()==0
        check(p)
        p.clear_thread()
        assert p.material.currentText()==grade
        check(p)
        # Exercise size boundaries in material-first order.
        for nominal in ('1"','2-1/2"','2-5/8"','3"','4"','4-1/4"'):
            p.clear_thread()
            if yield_for(grade,DIAMETERS[nominal]) is None:
                assert p.combos[0].findText(nominal)==-1
            else:
                p.combos[0].setCurrentText(nominal)
                assert p.combos[0].currentText()==nominal
                check(p)
                value=p.fields["yield"].number()
                p.material.setCurrentText(MANUAL)
                assert p.fields["yield"].isEnabled() and p.fields["yield"].number()==value
                check(p)
                p.material.setCurrentText(grade)
                check(p)
        p.clear_thread();p.material.setCurrentText(MANUAL)
        assert options(p.combos[0])==all_sizes
    # Exercise partial selections: smart filter must not allow incompatible
    # TPI/series/class choices after a grade is selected.
    for j in (1,2,3):
        for v in ('4','UNC','2A')[j-1:j]:
            p.reset();p.combos[j].setCurrentText(v);check(p)
            for g in list(options(p.material))[1:]:
                p.reset();p.combos[j].setCurrentText(v);p.material.setCurrentText(g);check(p)
    # User's concrete example, keyboard and mouse popup data model.
    p.reset();p.combos[0].setCurrentText('3"')
    assert p.material.findText("ASTM A320 L7")==-1
    assert p.material.findText("ASTM A320 L7M")==-1
    assert p.material.findText("ASTM A193 B7")>=0
    if i==0:
        p.material.showPopup();QTest.qWait(220)
        assert p.material.view().isVisible()
        assert p.material.view().model().rowCount()==5
        assert p.material.view().window().grab().save(str(HERE/"three-inch-material-popup.png"))
        p.material.hidePopup();QTest.qWait(100)
    p.reset();p.material.setCurrentText("ASTM A320 L7")
    assert '3"' not in options(p.combos[0])
    if i==0:
        p.combos[0].showPopup();QTest.qWait(220)
        assert p.combos[0].view().isVisible()
        assert p.combos[0].view().window().grab().save(str(HERE/"l7-diameter-popup.png"))
        p.combos[0].hidePopup()
    p.reset()
    assert options(p.combos[0])==all_sizes and options(p.material)==[MANUAL,*RULES]
    print(p.mode,"68 diameter-first cases; six grade-first cases; boundary, partial, clear and manual transitions passed",flush=True)
w.close();print("Bidirectional filtering PASS",flush=True)
