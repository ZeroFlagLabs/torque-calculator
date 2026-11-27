"""Torque Calculator: desktop interface and calculation integration."""
from pathlib import Path
import json,sys,math
from PySide6.QtCore import Qt,QSize,QSignalBlocker,QRegularExpression,QPoint,QTimer,QEvent,QPropertyAnimation,QEasingCurve,QRect
from PySide6.QtGui import QIcon,QRegularExpressionValidator,QShortcut,QKeySequence,QPainter
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QGroupBox,QHBoxLayout,QVBoxLayout,QGridLayout,QLabel,QPushButton,QComboBox,QTabWidget,QStackedWidget,QButtonGroup,QRadioButton,QDialog,QTextBrowser,QMessageBox,QSizePolicy,QStyleFactory,QToolTip,QStyleOption,QStyle,QFrame,QFileDialog)
from controls import NumericSpin,STYLE,label,group
from calculator import calculate_flange_torque,calculate_bonnet_torque,calculate_capscrew_torque
from status_bar import CenteredStatusBar
from materials import MANUAL,RULES,yield_for
from dialog_position import exec_centered
from dialog_theme import apply_dialog_theme, ensure_light_scheme
HERE=Path(__file__).resolve().parent
from app_info import APP_TITLE as TITLE, APP_VERSION
OPTION=APP_VERSION
INPUT_WIDTH=118
MODES=("Flange","Bonnet","Cap screw")
MODE_CAPTIONS=("API 6A Flange","Valve Bonnet","Control Line Block")
MODE_TOOLTIPS=("Studs and nuts","Studs and nuts","Cap screws")
GUIDANCE={'yield': 'Typical Yield Strength (psi):\n\nASTM A193 B7:\n\u2022 \u2264 2.5" \u2192 105,000\n\u2022 > 2.5" \u2192 95,000\n\nASTM A320 L7:\n\u2022 \u2264 2.5" \u2192 105,000\n\nASTM A320 L43:\n\u2022 \u2264 4.0" \u2192 105,000\n\nASTM A193 B7M:\n\u2022 \u2264 4.0" \u2192 80,000\n\nASTM A320 L7M:\n\u2022 \u2264 2.5" \u2192 80,000\n\nASTM A453 660D:\n\u2022 \u2264 2.5" \u2192 105,000\n\u2022 > 2.5" \u2192 95,000\n\nNote: Values are indicative only.', 'friction': 'Typical Coefficient of Friction (CoF):\n\n\u2022 PTFE coated fasteners (dry) on stainless steel bearing surface: 0.07\n\u2022 PTFE coated fasteners (dry) on oiled steel bearing surface: 0.09\n\u2022 Zn-Ni plated fasteners (Jet-Lube Kopr-Kote lubricated) on oiled steel bearing surface: 0.131\n\nNote: Values are indicative only.'}
KEYS=("nominal","tpi","series","external_class")
NAMES=("Diameter","TPI","Series","Thread class")
ROWS=json.loads((HERE/"resources/data/un_threads.json").read_text(encoding="utf8"))
DIAMETERS={r["nominal"]:r["nominal_diameter"] for r in ROWS}
HEAD={r["nominal_screw_size"]:r["max_head_diameter"] for r in json.loads((HERE/"resources/data/cap_screw_heads.json").read_text())}
HOLE={r["nominal_screw_size"]:r["hole_diameter"] for r in json.loads((HERE/"resources/data/cap_screw_holes.json").read_text())}
STYLE += """
QComboBox { background: white; border: 1px solid #b9cce1;
                       border-radius: 4px; min-height: 22px; max-height: 22px; padding: 1px 4px; color: #243d58; }
QComboBox:focus { border: 2px solid #258aca; padding: 0px 3px; }
QComboBox#materialSelector { min-height:26px; max-height:26px; }
QWidget#modeTrack {background:#eaf1f8;border:1px solid #c4d5e7;border-radius:6px;}
QWidget#modeThumb {background:#dcecfb;border:1px solid #83afd9;border-radius:4px;}
QPushButton#mode {min-height:0;max-height:28px;text-align:center;padding:0px 6px;background:transparent;border:1px solid transparent;border-radius:4px;color:#4a6582;font-weight:500;}
QPushButton#mode:hover {color:#123b6c;}
QPushButton#mode:focus {border:1px solid #258aca;}
QPushButton#mode:checked {color:#123b6c;font-weight:700;}
QPushButton:disabled {color:#8190a1;background:#e3e8ee;border-color:#c4cdd8;}
QPushButton#clearThread {background:transparent;border:1px solid transparent;padding:0;min-height:0;}
QPushButton#clearThread:hover {background:#e5f1fc;border-color:#bfd4e9;color:#176bc0;}
QPushButton#tiny {background:transparent;border:1px solid transparent;border-radius:4px;min-height:0px;max-height:13px;min-width:0px;max-width:13px;padding:0px;} QPushButton#tiny:hover {background:#e5f1fc;border-color:#bfd4e9;}
QLabel#heading {font-weight:600;color:#164f8a;}
QLabel#value {font-size:18px;font-weight:700;color:#123b6c;}
QLabel#primary {font-size:18px;font-weight:700;color:#123b6c;}
QLabel#section {font-size:11px;font-weight:600;color:#164f8a;}
QWidget#resultPair {background:transparent;border-radius:3px;}
QWidget#resultPair[primary="true"] {background:#edf5fd;}
QWidget#rule {background:#d8e4f0;}
""".replace("@ICON@",(HERE/"resources/icons/spin-chevron-down.png").as_posix())
class Combo(QComboBox):
    def __init__(self):
        super().__init__()
        # Inherit the actual application-native Windows style, as O-ring does.
        self.setMaxVisibleItems(12)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(8)
from calculation_data import torque
def sorted_values(rows,key):
    values={str(r[key]) for r in rows}
    if key=="nominal":
        return sorted(values,key=lambda v: min(float(r["nominal_diameter"]) for r in rows if r[key]==v))
    return sorted(values,key=float) if key=="tpi" else sorted(values)
class GuidancePanel(QWidget):
    def __init__(self,parent):
        super().__init__(parent,Qt.WindowType.ToolTip|Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating,True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground,True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents,True)
        self.radius=6
        layout=QVBoxLayout(self);layout.setContentsMargins(12,12,12,12)
        self.content=QLabel(self);self.content.setTextFormat(Qt.TextFormat.PlainText)
        self.content.setStyleSheet("QLabel {background:transparent;color:#174675;font-family:'Segoe UI';font-size:12px;font-weight:normal;}")
        layout.addWidget(self.content)
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.hide)
        self.anchor=None
        QApplication.instance().installEventFilter(self)
    def eventFilter(self,obj,event):
        if self.isVisible():
            if event.type() in (QEvent.Type.MouseButtonPress,QEvent.Type.KeyPress,QEvent.Type.Wheel,QEvent.Type.ApplicationDeactivate):
                self.hide()
            elif obj is self.parentWidget() and event.type() in (QEvent.Type.Move,QEvent.Type.Resize,QEvent.Type.Hide,QEvent.Type.Close):
                self.hide()
        return False
    def show_guidance(self,button,text):
        self.hide();self.anchor=button;self.content.setText(text)
        self.ensurePolished();self.content.adjustSize();self.adjustSize()
        pos=button.mapToGlobal(QPoint(0,button.height()+2))
        screen=button.screen();area=screen.availableGeometry()
        x=max(area.left(),min(pos.x(),area.right()+1-self.width()))
        y=pos.y()
        if y+self.height()>area.bottom()+1:
            y=button.mapToGlobal(QPoint(0,0)).y()-self.height()-2
        y=max(area.top(),min(y,area.bottom()+1-self.height()))
        self.move(x,y);self.show();self.timer.start(30000)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        from PySide6.QtGui import QColor,QPen
        from PySide6.QtCore import QRectF
        painter.setPen(QPen(QColor("#b9cce1"),1));painter.setBrush(QColor("#ffffff"))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(.5,.5,-.5,-.5),self.radius,self.radius)
class Page(QWidget):
    def __init__(self,mode,changed):
        super().__init__();self.mode=mode;self.changed=changed;self.busy=True;self.last_nominal="";self.fields={};self.results={};self.output=None;self.calculation=None;self.status="Select a thread and enter calculation inputs."
        self.combos=[Combo() for _ in KEYS]
        for c,n,width in zip(self.combos,NAMES,(89,89,89,89)):
            c.setFixedSize(width,26);c.setAccessibleName("Threads per inch" if n=="TPI" else n);c.setToolTip("Threads per inch" if n=="TPI" else n);c.currentIndexChanged.connect(self.filter)
        thread,tl=group("Thread selection")
        self.thread=thread
        # Single compact row with legacy clear-thread symbol.
        grid=QGridLayout();grid.setHorizontalSpacing(8);grid.setVerticalSpacing(4)
        self.thread_labels=[]
        for i,(n,c) in enumerate(zip(NAMES,self.combos)):
            caption=label(n);self.thread_labels.append(caption)
            grid.addWidget(caption,0,i)
            grid.addWidget(c,1,i)
        reset=QPushButton(objectName="clearThread")
        reset.setIcon(QIcon(str(HERE/"resources/icons/clear-thread.png")))
        reset.setIconSize(QSize(18,18))
        reset.setFixedSize(28,26);reset.setAccessibleName("Clear thread selection")
        reset.setToolTip("Clear thread selection")
        reset.setCursor(Qt.CursorShape.PointingHandCursor)
        reset.setFocusPolicy(Qt.FocusPolicy.NoFocus);reset.clicked.connect(self.clear_thread)
        self.clear_thread_button=reset
        grid.addWidget(reset,1,4,Qt.AlignmentFlag.AlignRight)
        tl.addLayout(grid)
        self.thread_hint=label("Select any thread attribute to filter the others.","muted");self.thread_hint.setWordWrap(True);self.thread_hint.hide()
        def field(key,name,unit="",step=1,integer=False):
            w=NumericSpin(unit,step);w.setFixedSize(INPUT_WIDTH,30);w.setAccessibleName(name)
            w.startup_text="0.000" if unit=="in" else "0" if unit=="psi" else ""
            w.setText(w.startup_text)
            if integer:
                w.setFixedSize(INPUT_WIDTH,30);w.lineEdit().setValidator(QRegularExpressionValidator(QRegularExpression("[0-9]{0,7}"),w))
            if key=="friction":w.setFixedSize(INPUT_WIDTH,30);w.maximum=1
            w.textChanged.connect(self.calculate);self.fields[key]=w
            return (name,w)
        items=[]
        if mode!="Flange":
            items.extend([field("pressure","Test pressure","psi",1000),field("gasket","Gasket seal diameter","in",.001)])
        if mode=="Cap screw":
            items.append(field("internal","Tapped hole yield","psi",1000))
        items.append(field("yield","Screw yield" if mode=="Cap screw" else "Stud yield","psi",1000))
        if mode!="Flange":items.append(field("quantity","Number of screws" if mode=="Cap screw" else "Number of studs",integer=True))
        items.append(field("friction","Coefficient of friction",step=.01))
        self.material=Combo()
        self.material.setObjectName("materialSelector")
        self.material.setFixedSize(INPUT_WIDTH,30)
        self.material.addItems([MANUAL,*RULES])
        material_label="Screw material" if mode=="Cap screw" else "Stud material"
        self.material.setAccessibleName(material_label)
        self.material.setToolTip("Select a grade to use its indicative yield strength, or Manual entry to enter your own value.")
        self.material.currentIndexChanged.connect(self.material_changed)
        self.material_issue=""
        inp,il=group("Calculation inputs")
        self.input_frame=inp
        self.help_buttons={}
        def help_button(kind):
            b=QPushButton(objectName="tiny");b.setFixedSize(15,15);b.setIcon(QIcon(str(HERE/"resources/icons/info-guide.png")));b.setIconSize(QSize(13,13));b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setAccessibleName("Typical yield strength guidance" if kind=="yield" else "Typical coefficient of friction guidance")
            self.help_buttons[kind]=b
            b.clicked.connect(lambda:self.help(kind,b))
            return b
        def input_row(name,w):
            row=QHBoxLayout();row.setSpacing(5)
            kind="friction" if name=="Coefficient of friction" else None
            if kind:
                # Match the O-ring reference exactly: a 17 px label with
                # a 15 px child button at y=2 and x=text advance+4.
                caption=label(name);caption.setFixedHeight(17)
                caption.setContentsMargins(0,0,19,0)
                button=help_button(kind);button.setParent(caption)
                button.move(caption.fontMetrics().horizontalAdvance(name)+4,2)
                row.addWidget(caption,0,Qt.AlignmentFlag.AlignVCenter)
            else:
                row.addWidget(label(name))
            row.addStretch();row.addWidget(w);return row
        geometry=[]
        if mode=="Cap screw":
            for k,n in (("head","Head diameter (max)"),("hole","Clearance hole (min)")):
                name,w=field(k,n,"in",.001);geometry.append((name,w))
                w.setToolTip("Automatically populated from nominal size; editable.")
        def fill_grid(layout,entries,columns=2,above=False):
            grid=QGridLayout();grid.setHorizontalSpacing(12);grid.setVerticalSpacing(3)
            for i,(name,w) in enumerate(entries):
                if above:
                    cell=QVBoxLayout();cell.setSpacing(3)
                    row=QHBoxLayout();row.setSpacing(3);row.addWidget(label(name))
                    if "yield" in name.lower() and "Tapped" not in name:row.addWidget(help_button("yield"))
                    if name=="Coefficient of friction":row.addWidget(help_button("friction"))
                    row.addStretch();cell.addLayout(row);cell.addWidget(w)
                    grid.addLayout(cell,i//columns,i%columns)
                else:grid.addLayout(input_row(name,w),i//columns,i%columns)
            layout.addLayout(grid)
        names=["Torque"] if mode=="Flange" else ["Minimum torque","Mean torque","Maximum torque"]
        if mode=="Cap screw":names.append("Required engagement")
        for n in names:
            v=label("-");v.setParent(self);v.hide();self.results[n]=v
        lay=QVBoxLayout(self);lay.setContentsMargins(4,2,4,2);lay.setSpacing(5)
        lookup={w:(name,w) for name,w in items+geometry}
        if mode=="Flange":
            inp.setTitle("Fastener properties")
            sections=[("",("yield","friction"))]
        elif mode=="Bonnet":
            sections=[("Loading",("pressure","gasket","quantity")),("Fastener properties",("yield","friction"))]
        else:
            sections=[("Loading",("pressure","gasket","quantity")),("Fastener properties",("internal","yield","friction")),("Bearing geometry",("head","hole"))]
        self.input_sections=sections
        il.setSpacing(3)
        if mode!="Flange":il.setContentsMargins(8,3,8,4)
        for i,(heading,keys) in enumerate(sections):
            if heading:
                line=QHBoxLayout();line.setSpacing(8)
                line.addWidget(label(heading,"section"))
                rule=QWidget(objectName="rule");rule.setFixedHeight(1);line.addWidget(rule,1)
                il.addLayout(line)
            for key in keys:
                if key=="yield":il.addLayout(input_row(material_label,self.material))
                name,w=lookup[self.fields[key]]
                il.addLayout(input_row(name,w))
        lay.addWidget(thread);lay.addWidget(inp);lay.addStretch()
        self.busy=False;self.clear_thread()
    def help(self,kind,button):
        # Match the original click-to-show tooltip; no modal dialog, no resize.
        self.window().guidance.show_guidance(button,GUIDANCE[kind])
    def matching(self,values,skip=None,*,ignore_material=False):
        grade=MANUAL if ignore_material else self.material.currentText()
        return [r for r in ROWS
                if (grade==MANUAL or yield_for(grade,r["nominal_diameter"]) is not None)
                and all(i==skip or not v or str(r[k])==v for i,(k,v) in enumerate(zip(KEYS,values)))]
    def filter_material(self,values):
        # Use thread-only candidates so the current grade cannot hide other
        # compatible grades. Manual remains an unrestricted alternative.
        diameters={r["nominal_diameter"] for r in self.matching(values,ignore_material=True)}
        options=[MANUAL]+[grade for grade in RULES if any(yield_for(grade,d) is not None for d in diameters)]
        current=self.material.currentText()
        if [self.material.itemText(i) for i in range(self.material.count())]!=options:
            with QSignalBlocker(self.material):
                self.material.clear();self.material.addItems(options)
                self.material.setCurrentText(current if current in options else MANUAL)

    def filter(self,*_):
        if self.busy:return
        self.busy=True
        try:
            vals=[c.currentText() for c in self.combos]
            # Resolve uniquely implied choices without discarding any selection.
            for _ in range(4):
                nextvals=vals[:]
                for i,(c,k) in enumerate(zip(self.combos,KEYS)):
                    options=sorted_values(self.matching(vals,i),k)
                    old=vals[i]
                    blocker=QSignalBlocker(c)
                    if [c.itemText(j) for j in range(c.count())]!=options:
                        c.clear();c.addItems(options)
                    if old in options:c.setCurrentText(old)
                    elif len(options)==1:c.setCurrentIndex(0)
                    else:c.setCurrentIndex(-1)
                    nextvals[i]=c.currentText();del blocker
                if nextvals==vals:break
                vals=nextvals
            nominal=self.combos[0].currentText()
            if self.mode=="Cap screw" and nominal!=self.last_nominal:
                for key,table in (("head",HEAD),("hole",HOLE)):
                    self.fields[key].setText(f"{table[nominal]:.3f}" if nominal in table else self.fields[key].startup_text)
            self.last_nominal=nominal
            self.filter_material([c.currentText() for c in self.combos])
            self.sync_material()
            count=len(self.matching([c.currentText() for c in self.combos]))
            self.thread_hint.setText(f"{count} matching thread combination"+("s" if count!=1 else ""));self.thread.setToolTip(self.thread_hint.text())
        finally:self.busy=False
        self.calculate()
    def sync_material(self):
        grade=self.material.currentText()
        field=self.fields["yield"]
        automatic=grade!=MANUAL
        field.setEnabled(not automatic)
        field.unit.setStyleSheet("color:"+("#8190a1" if automatic else "#243d58")+";background:transparent;border:0;padding:0;")
        self.material_issue=""
        if automatic:
            diameter=DIAMETERS.get(self.combos[0].currentText())
            value=yield_for(grade,diameter)
            field.setText(str(value or 0))
            if diameter is None:self.material_issue="Select a thread diameter for the material yield."
            elif value is None:self.material_issue="No listed yield for this grade and diameter. Select Manual entry or another grade."
            field.setToolTip(self.material_issue or "Yield strength populated from the selected grade and nominal diameter (indicative). Select Manual entry to override.")
        else:field.setToolTip("")
    def material_changed(self,*_):
        if self.busy:return
        self.filter()
    def clear_thread(self):
        self.busy=True
        for c in self.combos:c.clear()
        if self.mode=="Cap screw":
            self.fields["head"].setText(self.fields["head"].startup_text);self.fields["hole"].setText(self.fields["hole"].startup_text)
        self.last_nominal="";self.busy=False;self.filter()
    def reset(self):
        self.busy=True
        self.material.setCurrentIndex(0)
        for w in self.fields.values():w.setText(w.startup_text)
        self.busy=False;self.clear_thread()
    def calculate(self,*_):
        if self.busy:return
        self.output=None;self.calculation=None
        for v in self.results.values():v.setText("-")
        try:
            vals=[c.currentText() for c in self.combos]
            if not all(vals):raise ValueError("Complete thread selection.")
            rows=self.matching(vals)
            if len(rows)!=1:raise ValueError("Select a unique thread.")
            if self.material_issue:raise ValueError(self.material_issue)
            row=rows[0];x={k:f.number() for k,f in self.fields.items()}
            if any(v is None for v in x.values()):raise ValueError("Complete calculation inputs.")
            if any(v<=0 for v in x.values()):raise ValueError("All calculation inputs must be positive.")
            if not 0<x["friction"]<1:raise ValueError("Coefficient of friction must be between 0 and 1.")
            trace={}
            if self.mode=="Flange":out=(calculate_flange_torque(row,x["yield"],x["friction"],.5,trace=trace),)
            elif self.mode=="Bonnet":out=calculate_bonnet_torque(row,x["pressure"],x["yield"],x["gasket"],int(x["quantity"]),x["friction"],trace=trace)
            else:
                if not float(row["nominal_diameter"])<x["hole"]<x["head"]:raise ValueError("Thread diameter < clearance hole < head diameter required.")
                out=calculate_capscrew_torque(row,x["pressure"],x["internal"],x["yield"],x["gasket"],int(x["quantity"]),x["friction"],x["head"],x["hole"],trace=trace)
            if not all(math.isfinite(v) and v>=0 for v in out):raise ValueError("Invalid calculation result.")
            from calculation_data import Calculation
            self.calculation=Calculation.capture(self,row,x,trace,out)
            self.output=out
            for i,(v,value) in enumerate(zip(self.results.values(),out)):v.setText(f"{value:.3f} in" if i==3 else torque(value))
            self.status="Calculation complete."
            if len(out)>1 and out[0]>out[2]:self.status="Minimum exceeds maximum; no feasible torque range."
        except (ValueError,ArithmeticError,TypeError,KeyError) as e:self.status=str(e) or "Enter valid inputs."
        self.changed(self)
    def sample(self):
        selection={'Flange':('1"',8,'UNC','2A'),'Bonnet':('3/4"',10,'UNC','2A'),'Cap screw':('1/2"',13,'UNC','2A')}[self.mode]
        self.reset()
        for c,v in zip(self.combos,selection):
            c.setCurrentText(str(v))
        values={"pressure":"10000" if self.mode=="Bonnet" else "5000","gasket":"4.000" if self.mode=="Bonnet" else "1.500","yield":"105000","internal":"75000","quantity":"8" if self.mode=="Bonnet" else "4","friction":"0.13"}
        for k,v in values.items():
            if k in self.fields:self.fields[k].setText(v)
        self.material.setCurrentText("ASTM A193 B7")
        self.calculate()
class ResultsPane(QGroupBox):
    """Shared horizontal label/value panel, sized to applicable outputs."""
    def __init__(self):
        super().__init__("Results")
        self.setObjectName("persistentResults")
        self.grid=QGridLayout(self);self.grid.setContentsMargins(0,3,0,3)
        self.grid.setHorizontalSpacing(14);self.grid.setVerticalSpacing(2)
        self.captions=[];self.values=[];self.pairs=[]
        self.current_mode=None
        for i in range(4):
            pair=QWidget(self,objectName="resultPair");row=QHBoxLayout(pair)
            row.setContentsMargins(8,0,8,0);row.setSpacing(8)
            cap=label("");val=label("-","value")
            cap.setAlignment(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
            val.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
            val.setMinimumHeight(24)
            row.addWidget(cap);row.addStretch();row.addWidget(val)
            self.captions.append(cap);self.values.append(val);self.pairs.append(pair)
            pair.hide()
        self.grid.setColumnStretch(0,1);self.grid.setColumnStretch(1,1)
        self.setFixedHeight(58)
    def update_page(self,page):
        pairs=[(name,value.text()) for name,value in page.results.items()]
        if page.mode!=self.current_mode:
            self.current_mode=page.mode
            for pair in self.pairs:
                self.grid.removeWidget(pair);pair.hide()
            for i in range(len(pairs)):
                self.grid.addWidget(self.pairs[i],i,0,1,2)
            self.setFixedHeight(58+26*(len(pairs)-1))
            for i in range(len(pairs)):
                self.pairs[i].show()
        for i,(name,value) in enumerate(pairs):
            cap,val=self.captions[i],self.values[i]
            cap.setText(name);val.setText(value)
            primary=name=="Mean torque" and page.output is not None and value!="-"
            val.setObjectName("primary" if primary else "value")
            pair=self.pairs[i];pair.setProperty("primary",primary)
            pair.style().unpolish(pair);pair.style().polish(pair)
            val.style().unpolish(val);val.style().polish(val)
        self.setToolTip("")

class ModeTrack(QWidget):
    def __init__(self,group):
        super().__init__(objectName="modeTrack")
        self.group=group;self.setFixedHeight(34)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True)
        self.thumb=QWidget(self,objectName="modeThumb")
        self.thumb.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True)
        self.thumb.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.anim=QPropertyAnimation(self.thumb,b"geometry",self)
        self.anim.setDuration(120);self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.row=QHBoxLayout(self);self.row.setContentsMargins(3,3,3,3);self.row.setSpacing(0)
        for i,caption in enumerate(MODE_CAPTIONS):
            btn=QPushButton(caption,objectName="mode")
            btn.setCheckable(True);btn.setFixedHeight(28);btn.setToolTip(MODE_TOOLTIPS[i])
            self.group.addButton(btn,i);self.row.addWidget(btn,1)
        self.thumb.lower()
        self.group.button(0).setChecked(True)
    def sync(self,animate=False):
        btn=self.group.checkedButton()
        if btn is None:return
        self.anim.stop();self.row.activate()
        target=btn.geometry()
        if animate and self.isVisible() and self.thumb.geometry().isValid():
            self.anim.setStartValue(self.thumb.geometry());self.anim.setEndValue(target);self.anim.start()
        else:self.thumb.setGeometry(target)
        self.thumb.lower()
    def resizeEvent(self,event):
        super().resizeEvent(event);self.sync()
    def showEvent(self,event):
        super().showEvent(event);self.sync()
class Window(QMainWindow):
    def __init__(self):
        ensure_light_scheme()
        super().__init__();self.setWindowTitle(TITLE);self.setWindowIcon(QIcon(str(HERE/"resources/icons/icon.ico")));self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,False)
        self.setStatusBar(CenteredStatusBar(self));self.pages=[];self.ready=False;self._first_show=True
        surface=QWidget(objectName="surface");surface.setStyleSheet(STYLE);self.setCentralWidget(surface)
        outer=QVBoxLayout(surface);outer.setContentsMargins(10,8,10,5);outer.setSpacing(6)
        header=QHBoxLayout();header.addWidget(label(TITLE,"title"));header.addStretch();header.addWidget(label("v"+APP_VERSION,"version"))
        gear=QPushButton(objectName="gear");gear.setFixedSize(28,28);gear.setIcon(QIcon(str(HERE/"resources/icons/settings-gear.png")));gear.setIconSize(QSize(18,18));gear.setFocusPolicy(Qt.FocusPolicy.NoFocus);gear.clicked.connect(self.settings);header.addWidget(gear);outer.addLayout(header)
        for mode in MODES:self.pages.append(Page(mode,self.changed))
        self.stack=QStackedWidget()
        for page in self.pages:self.stack.addWidget(page)
        self.buttons=QButtonGroup(self);self.buttons.setExclusive(True)
        self.mode_track=ModeTrack(self.buttons)
        nav=QHBoxLayout();nav.setContentsMargins(4,0,4,0);nav.addWidget(self.mode_track)
        outer.addSpacing(6)
        outer.addLayout(nav);outer.addWidget(self.stack)
        self.buttons.idClicked.connect(self.set_mode)
        self.guidance=GuidancePanel(self)
        self.result_frame=ResultsPane()
        result_row=QHBoxLayout();result_row.setContentsMargins(4,0,4,0);result_row.addWidget(self.result_frame);outer.addLayout(result_row)
        foot=QHBoxLayout();foot.setContentsMargins(4,0,4,0);foot.setSpacing(8)
        self.inspect_button=QPushButton("Inspect results")
        self.reset_button=QPushButton("Reset")
        self.copy_button=QPushButton("Copy snapshot")
        self.save_button=QPushButton("Save PNG...")
        for btn in (self.inspect_button,self.reset_button,self.copy_button,self.save_button):
            btn.setFixedSize(106,30);btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        for btn in (self.inspect_button,self.copy_button,self.save_button):
            btn.setEnabled(False)
        self.reset_button.clicked.connect(self.reset)
        self.inspect_button.clicked.connect(self.inspect)
        self.copy_button.clicked.connect(self.copy)
        self.save_button.clicked.connect(self.save)
        foot.addWidget(self.inspect_button);foot.addWidget(self.reset_button);foot.addWidget(self.copy_button);foot.addWidget(self.save_button);outer.addLayout(foot)
        self.reset_shortcut=QShortcut(QKeySequence("Ctrl+R"),self);self.reset_shortcut.activated.connect(self.reset)
        self.action_shortcuts=[]
        for key,action in (("Ctrl+I",self.inspect),("Ctrl+C",self.copy),("Ctrl+Shift+S",self.save)):
            # Ctrl+C is intentionally not bound globally: numeric copy must
            # remain a normal editor action. Snapshot has its own shortcut.
            if key=="Ctrl+C":key="Ctrl+Shift+C"
            sc=QShortcut(QKeySequence(key),self);sc.activated.connect(action);self.action_shortcuts.append(sc)
        from update_checker import UpdateChecker
        self.update_checker=UpdateChecker(self)
        self.ready=True
        self.ensurePolished()
        for page in self.pages:
            page.ensurePolished();page.layout().activate()
        self.setFixedWidth(max(476,self.sizeHint().width()))
        self.mode_changed(0);self.setFocus()
    def changed(self,p):
        if self.ready and self.pages[self.stack.currentIndex()] is p:
            self.statusBar().showMessage(p.status);self.result_frame.update_page(p)
            for button in (self.inspect_button,self.copy_button,self.save_button):
                button.setEnabled(p.calculation is not None)
    def mode_changed(self,i):
        if not self.ready:return
        page=self.pages[i]
        self.changed(page)
        page.layout().activate()
        page_height=page.layout().sizeHint().height()
        self.stack.setFixedHeight(page_height)
        layout=self.centralWidget().layout()
        layout.invalidate();layout.activate()
        height=layout.sizeHint().height()+self.statusBar().height()
        if self.height()!=height:self.setFixedHeight(height)
    def set_mode(self,i):
        self.guidance.hide()
        old=self.stack.currentIndex()
        if old==i:
            self.buttons.button(i).setChecked(True)
            self.mode_track.sync()
            return
        # Batch page visibility, result reflow and sizing into a single paint.
        # No redundant native move(), hide()/show(), or processEvents().
        self.setUpdatesEnabled(False)
        try:
            self.stack.setCurrentIndex(i)
            self.buttons.button(i).setChecked(True)
            self.mode_changed(i)
        finally:
            self.setUpdatesEnabled(True)
        self.mode_track.sync(animate=True)
        self.update()
    def sample(self):
        for p in self.pages:p.sample()
        self.set_mode(2)
    def reset(self):
        self.guidance.hide()
        self.pages[self.stack.currentIndex()].reset()
        self.setFocus()
    def showEvent(self,event):
        super().showEvent(event)
        if self._first_show:
            self._first_show=False
            self._center_startup()
            QTimer.singleShot(0,self,self._center_startup)
    def _center_startup(self):
        # Centre the complete native frame, on the primary screen's work area.
        # Only used during first show, never in mode_changed or Reset.
        if not self.isVisible():return
        bounds=QApplication.primaryScreen().availableGeometry()
        frame=self.frameGeometry()
        x=max(bounds.left(),bounds.x()+(bounds.width()-frame.width())//2)
        y=max(bounds.top(),bounds.y()+(bounds.height()-frame.height())//2)
        self.move(self.pos()+QPoint(x-frame.x(),y-frame.y()))
    def active_calculation(self):
        return self.pages[self.stack.currentIndex()].calculation
    def make_inspector(self):
        from inspect_results import build_inspector
        data=self.active_calculation()
        return build_inspector(data,self) if data else None
    def inspect(self):
        self.guidance.hide()
        d=self.make_inspector()
        if d is not None:
            try:exec_centered(d,self)
            finally:d.deleteLater()
    def snapshot(self,timestamp=None):
        from snapshot import render_snapshot
        return render_snapshot(self.active_calculation(),timestamp)
    def copy(self):
        if not self.active_calculation():return
        try:QApplication.clipboard().setPixmap(self.snapshot())
        except (ValueError,OSError,RuntimeError) as exc:
            QMessageBox.warning(self,"Copy snapshot",str(exc));return
        self.statusBar().showMessage("Calculation snapshot copied to clipboard.",5000)
    def save(self):
        data=self.active_calculation()
        if not data:return
        path,_=QFileDialog.getSaveFileName(self,"Save snapshot",TITLE+" - "+data.application+".png","PNG (*.png)")
        if not path:return
        if not path.lower().endswith(".png"):path+=".png"
        try:
            if not self.snapshot().save(path,"PNG"):raise OSError("Unable to save image.")
        except (ValueError,OSError,RuntimeError) as exc:
            QMessageBox.warning(self,"Save PNG",str(exc));return
        self.statusBar().showMessage("Snapshot saved: "+path,5000)
    def make_settings(self):
        from settings import build_settings
        return build_settings(self)
    def settings(self):
        self.guidance.hide()
        d=self.make_settings()
        try:exec_centered(d,self)
        finally:d.deleteLater()
def make_app():
    global NATIVE_COMBO_STYLE
    app=QApplication(sys.argv);NATIVE_COMBO_STYLE=app.style().objectName();app.setStyleSheet("QToolTip { background-color:#ffffff; color:#174675; border:1px solid #b9cce1; padding:6px; font-family:Segoe UI; font-size:12px; }");app.setWindowIcon(QIcon(str(HERE/"resources/icons/icon.ico")));return app
if __name__=="__main__":
    app=make_app()
    if "--dialogue-test" in sys.argv:
        from dialogue_acceptance import prepare_scheme
        prepare_scheme(app)
    w=Window()
    w.show()
    if "--dialogue-test" in sys.argv:
        from dialogue_acceptance import run_for_window
        sys.exit(run_for_window(app,w))
    if "--self-test" in sys.argv:
        from runtime_check import run
        sys.exit(run(app,w))
    QTimer.singleShot(0,w.update_checker.check_on_launch)
    sys.exit(app.exec())
