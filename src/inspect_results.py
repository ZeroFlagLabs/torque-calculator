"""PV-style inspector displaying captured, full-precision engine intermediates."""
from html import escape
from dialog_theme import apply_dialog_theme, return_focus_after_selection
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QFrame,QTabWidget,QWidget,QComboBox,QTextBrowser,QPushButton
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt
from trace_format import Step,_math_equation,_section_rule
from calculation_data import TITLE
from math import pi,cos

DIALOG_STYLE="""
QDialog {background:#f0f0f0;color:#242424;}
QPushButton {background:#eaf3fc;color:#144b83;border:1px solid #9ebfe2;border-radius:5px;min-height:24px;padding:2px 8px;font-weight:600;}
QPushButton:hover {background:#d9ecff;}
QPushButton:disabled {color:#8795a5;background:#eff2f5;}
QFrame#heading_rule {color:#858585;}
QTabWidget::pane {background:white;border:1px solid #e7e7e7;border-radius:4px;}
QTabBar::tab {background:#f1f1f1;border:1px solid #e5e5e5;border-top-left-radius:5px;border-top-right-radius:4px;padding:4px 11px;color:#344556;}
QTabBar::tab:selected {background:white;color:#1b3452;border-bottom-color:white;}
QTextBrowser {background:white;border:1px solid #e7e7e7;border-radius:4px;color:#242424;}
QComboBox {background:white;border:1px solid #b9cce1;border-radius:4px;min-height:22px;max-height:22px;padding:1px 4px;color:#243d58;}
QComboBox:focus {border:2px solid #258aca;padding:0px 3px;}
"""
def header(layout,title,subtitle):
    l=QLabel(title);l.setStyleSheet("font-size:17px;font-weight:700;color:#164f8a;");layout.addWidget(l)
    rule=QFrame(objectName="heading_rule");rule.setFrameShape(QFrame.Shape.HLine);layout.addWidget(rule)
    l=QLabel(subtitle);l.setStyleSheet("color:#71849a;font-size:11px;");layout.addWidget(l)

def case_steps(data,key="torque",places=3):
    t=data.trace;x=data.inputs;n=lambda v:f"{v:.{places}f}"
    steps=[]
    def add(title,sym,num,k,unit="",note=""):
        steps.append(Step(title,sym,num,t[k],unit,note=note))
    def frac(title,lhs,num,den,nnum,nden,k,unit="",note=""):
        steps.append(Step(title,"","",t[k],unit,(lhs,num,den,""),(lhs,nnum,nden,""),note))
    def f(k):return n(t[k])
    if key=="engagement":
        frac("Fundamental thread height","Hₜ","0.866025","n","0.866025",f("n"),"H_thread","in",note="Reference geometry; not a separate input to the engagement equation.")
        add("Tensile stress area","Aₜ = π/4 × (D − 0.9743 × P)²",f"Aₜ = π/4 × ({f('D')} − 0.9743 × {f('P')})²","At","in²")
        add("External thread shear term","bₛ = 1/(2n) + 0.57735 × (Eₛ,min − Kₙ,max)",f"bₛ = 1/(2 × {f('n')}) + 0.57735 × ({f('Esmin')} − {f('Knmax')})","term_s","in")
        add("Internal thread shear term","bₙ = 1/(2n) + 0.57735 × (Dₛ,min − Eₙ,max)",f"bₙ = 1/(2 × {f('n')}) + 0.57735 × ({f('Dsmin')} − {f('Enmax')})","term_n","in")
        frac("Base engagement length","Lₑ","2 × Aₜ","π × n × Kₙ,max × bₛ",f"2 × {f('At')}",f"π × {f('n')} × {f('Knmax')} × {f('term_s')}","Le","in")
        add("External thread shear area","Aτ,s = π × n × Lₑ × Kₙ,max × bₛ",f"Aτ,s = π × {f('n')} × {f('Le')} × {f('Knmax')} × {f('term_s')}","A_tau_s","in²")
        add("Internal thread shear area","Aτ,n = π × n × Lₑ × Dₛ,min × bₙ",f"Aτ,n = π × {f('n')} × {f('Le')} × {f('Dsmin')} × {f('term_n')}","A_tau_n","in²")
        frac("Relative thread strength factor","J","At,s × Sy,ext","At,n × Sy,int",f"{f('A_tau_s')} × {n(x['yield'])}",f"{f('A_tau_n')} × {n(x['internal'])}","J")
        add("Required engagement","Q = Lₑ × max(1, J)",f"Q = {f('Le')} × max(1, {f('J')})","Q","in",note="Internal thread strength governs (unrounded J > 1)." if t["J"]>1 else "Base engagement governs (unrounded J \u2264 1).")
        return steps
    frac("Thread pitch","P","1","n","1",n(float(data.row["tpi"])),"P","in")
    add("Basic pitch diameter","E = D − 0.6495 × P",f"E = {f('D')} − 0.6495 × {f('P')}","E","in")
    if data.mode!="Flange":
        add("Design minimum external minor diameter","Dₘ = E_min − 0.64951905 × P",f"Dₘ = {n(float(data.row['ext_pitch_min']))} − 0.64951905 × {f('P')}","Dm","in",note="ASME B1.1-2024, 8.3.1(f)(1); assumes the thread root governs.")
    if data.mode!="Cap screw":
        add("Nut hex size","H = 1.5 × D + 0.125",f"H = 1.5 × {f('D')} + 0.125","H","in")
    else:
        add("Effective bearing diameter","Dₑ = (H + Dₕ)/2",f"Dₑ = ({n(x['head'])} + {n(x['hole'])})/2","De","in")
    if data.mode=="Flange":
        add("Tensile stress area","Aₛ = π/4 × (D − 0.9743 × P)²",f"Aₛ = π/4 × ({f('D')} − 0.9743 × {f('P')})²","As","in²")
        add("Target stud stress","S = Sᵧ × 0.50",f"S = {n(x['yield'])} × 0.50","S","psi")
        add("Force per stud","F = S × Aₛ",f"F = {f('S')} × {f('As')}","F","lbf")
        loads=[("Torque","F","T","T_ft","T")]
    else:
        add("Total minimum cross-sectional area","A_total = π × Dₘ²/4 × N",f"A_total = π × {f('Dm')}²/4 × {int(x['quantity'])}","As_total","in²")
        frac("Area per fastener","A_single","A_total","N",f("As_total"),str(int(x["quantity"])),"As_single","in²")
        add("Pressure separation load","W = Pₜ × π × G²/4",f"W = {n(x['pressure'])} × π × {n(x['gasket'])}²/4","Wmt","lbf")
        frac("Minimum fastener stress","σ_min","W","A_total",f("Wmt"),f("As_total"),"sigma_min","psi")
        add("Maximum fastener stress","σ_max = Sᵧ × 0.83",f"σ_max = {n(x['yield'])} × 0.83","sigma_max","psi")
        add("Minimum force per fastener","F_min = σ_min × A_single",f"F_min = {f('sigma_min')} × {f('As_single')}","F_min","lbf")
        add("Maximum force per fastener","F_max = σ_max × A_single",f"F_max = {f('sigma_max')} × {f('As_single')}","F_max","lbf")
        loads=[("Minimum torque","F_min","T_min","T_min_ft","T_min"),("Maximum torque","F_max","T_max","T_max_ft","T_max")]
    mu=n(x["friction"])
    for title,force,k,kft,lhs in loads:
        if data.mode=="Cap screw":
            add(title+" (in·lbf)",f"{lhs} = ({force}/2) × [P/π + f × E/cos(30°) + Dₑ × f]",f"{lhs} = ({f(force)}/2) × [{f('P')}/π + {mu} × {f('E')}/cos(30°) + {f('De')} × {mu}]",k,"in·lbf")
        else:
            frac(title+" (in·lbf)",lhs,f"{force} × E × [P + π × f × E/cos(30°)]","2 × [π × E − P × f/cos(30°)]",f"{f(force)} × {f('E')} × [{f('P')} + π × {mu} × {f('E')}/cos(30°)]",f"2 × [π × {f('E')} − {f('P')} × {mu}/cos(30°)]",k,"in·lbf",note="Add the bearing term "+f"{force} × f × (H + D + K)/4 (included in total shown).")
            # Include bearing addend on both symbolic and numeric fraction rows.
            st=steps[-1]
            st.symbol_fraction=(*st.symbol_fraction[:3],f"+ {force} × f × (H + D + K)/4")
            st.numeric_fraction=(*st.numeric_fraction[:3],f"+ {f(force)} × {mu} × ({f('H')} + {f('D')} + {f('K')})/4")
            st.note=""
        frac(title+" (ft·lbf)",lhs+",ft",lhs,"12",f(k),"12",kft,"ft·lbf")
    if data.mode!="Flange":
        frac("Mean torque","T_mean","T_min,ft + T_max,ft","2",f"{f('T_min_ft')} + {f('T_max_ft')}","2","T_mean_ft","ft·lbf",note="Arithmetic midpoint; a feasible range requires minimum \u2264 maximum.")
    return steps

def html_breakdown(data,key,places):
    n=lambda v:f"{v:.{places}f}"
    t=data.trace
    if key=="engagement":
        rows=[("Required engagement",data.results[-1][1])]
        dims=[("Nominal diameter",n(t["D"])+" in"),("Threads per inch",data.thread[1]),("Thread pitch",n(t["P"])+" in"),("External major diameter, min",n(t["Dsmin"])+" in"),("External pitch diameter, min",n(t["Esmin"])+" in"),("Internal pitch diameter, max",n(t["Enmax"])+" in"),("Internal minor diameter, max",n(t["Knmax"])+" in"),("Screw material",data.material),("Screw yield",n(data.inputs["yield"])+" psi"),("Tapped hole yield",n(data.inputs["internal"])+" psi")]
    else:
        rows=data.results if data.mode!="Cap screw" else data.results[:3]
        dims=list(zip(("Diameter","Threads per inch","Series","Thread class"),data.thread))+list(data.entered)
        dims.append(("Nominal diameter",n(t["D"])+" in"))
        if data.mode!="Flange":dims.append(("External pitch diameter, min",n(float(data.row["ext_pitch_min"]))+" in"))
        if data.mode!="Cap screw":dims.append(("Bearing allowance K","0.125 in"))
        dims.append(("Stress factor","0.50" if data.mode=="Flange" else "0.83"))
    lines=['<html><body style="font-family:Segoe UI,Arial,sans-serif;color:#242424;font-size:10pt;">']
    for name,value in rows:lines.append('<p style="font-size:12pt;color:#164f8a;margin:3px 0 4px 0;"><b>'+escape(name+": "+value)+'</b></p>')
    if key=="torque" and not data.feasible:
        lines.append('<p style="color:#b42318;font-weight:600;">REVIEW: Minimum exceeds maximum; no feasible torque range.</p>')
    lines.extend([_section_rule(),'<p style="font-size:10pt;margin:13px 0 18px 0;color:#164f8a;"><b>Input Values</b></p>','<p style="font-size:1pt;margin:0 0 12px 0;">&nbsp;</p>','<table cellspacing="0" cellpadding="3" width="100%" style="font-size:10pt;">'])
    for name,value in dims:lines.append('<tr><td>'+escape(name)+'</td><td align="right">'+escape(value)+'</td></tr>')
    lines.extend(['</table>','<p style="font-size:1pt;margin:0 0 12px 0;">&nbsp;</p>',_section_rule(),'<p style="font-size:10pt;margin:13px 0 13px 0;color:#164f8a;"><b>Calculation Breakdown</b></p>'])
    for i,s in enumerate(case_steps(data,key,places),1):
        lines.extend(['<p style="font-size:10pt;margin:18px 0 7px 0;color:#164f8a;"><b>'+str(i)+'. '+escape(s.title)+'</b></p>',_math_equation(s.symbolic,s.symbol_fraction),'<p style="font-size:9pt;color:#667c94;margin:6px 0 4px 13px;">Substitution</p>',_math_equation(s.numeric,s.numeric_fraction),'<p style="font-size:10pt;margin:7px 0 3px 13px;color:#164f8a;"><b>Result: '+n(s.result)+(' '+escape(s.unit) if s.unit else '')+'</b></p>'])
        if s.note:lines.append('<p style="font-size:9pt;margin:5px 0 12px 13px;color:#667c94;">'+escape(s.note)+'</p>')
    return '\n'.join(lines+['</body></html>'])

def build_inspector(data,parent):
    d=QDialog(parent);d.setWindowTitle("Inspect Results | "+TITLE);d.setWindowIcon(parent.windowIcon());d.setFont(QFont("Segoe UI",9));d.setStyleSheet(DIALOG_STYLE);d.resize(700,600)
    layout=QVBoxLayout(d);layout.setSpacing(8)
    header(layout,"Inspect Results",TITLE+" | "+data.application)
    tabs=QTabWidget();layout.addWidget(tabs,1);controls={}
    keys=[("torque","Torque")] + ([("engagement","Thread engagement")] if data.mode=="Cap screw" else [])
    for key,title in keys:
        page=QWidget();v=QVBoxLayout(page)
        top=QHBoxLayout();top.addStretch();pv=QVBoxLayout();pv.setSpacing(4);pv.addWidget(QLabel("Precision"))
        c=QComboBox();c.setFixedSize(210,26);c.addItems([f"{i} DP" for i in range(7)]);c.setMaxVisibleItems(7);c.setCurrentIndex(3);pv.addWidget(c);top.addLayout(pv);v.addLayout(top)
        browser=QTextBrowser();browser.setObjectName(key+"_text");v.addWidget(browser,1)
        note=QLabel("Full calculation precision is retained; the breakdown is rounded to the selected precision.");note.setStyleSheet("color:#667c94;font-size:10px;");v.addWidget(note)
        tabs.addTab(page,title);controls[key]=(c,browser)
    if len(keys)==1:tabs.tabBar().hide()
    def redraw(places):
        for key,(c,browser) in controls.items():
            old=c.blockSignals(True);c.setCurrentIndex(places);c.blockSignals(old)
            pos=browser.verticalScrollBar().value();browser.setHtml(html_breakdown(data,key,places));browser.verticalScrollBar().setValue(pos)
    for combo, browser in controls.values():
        combo.currentIndexChanged.connect(redraw)
        return_focus_after_selection(combo, browser)
    foot=QHBoxLayout();foot.addStretch();close=QPushButton("Close");close.setFixedSize(106,30);close.clicked.connect(d.accept);foot.addWidget(close);layout.addLayout(foot)
    d.controls=controls;d.tabs=tabs;redraw(3)
    apply_dialog_theme(d)
    return d
