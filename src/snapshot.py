"""White print-friendly report using the immutable calculation record."""
from datetime import datetime
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QColor,QFont,QFontMetrics,QPainter,QPen,QPixmap
from calculation_data import TITLE,VERSION
W=790
INK,MUTED,BLUE,RULE="#243D58","#657A91","#164F8A","#D8E1EA"

def render_snapshot(data,timestamp=None):
    if data is None:raise ValueError("A valid calculation is required.")
    timestamp=timestamp or datetime.now()
    thread=list(zip(("Diameter","Threads per inch","Series","Thread class"),data.thread))
    thread.append(("Fastener type",data.fasteners))
    entries=list(data.entered)
    basis=[data.basis,"One friction coefficient used throughout."]
    basis.append("Basic pitch diameter: "+f"{data.trace['E']:.6f} in")
    if data.mode!="Flange":
        basis.append("Design minimum root diameter: "+f"{data.trace['Dm']:.6f} in")
        basis.append("Equal fastener load sharing assumed.")
    if data.mode=="Cap screw":basis.append("Engagement based on relative yield strengths.")
    basis_right=data.mode=='Flange'
    basis_height=12+25+len(basis)*20
    left_height=30+len(thread)*24+(0 if basis_right else basis_height)
    right_height=30+len(entries)*24+(basis_height if basis_right else 0)
    result_y=99+max(left_height,right_height)+12
    end=result_y+32+len(data.results)*36
    H=end+24+(26 if not data.feasible else 0)
    image=QPixmap(W*2,H*2);image.fill(QColor("white"))
    p=QPainter(image);p.scale(2,2)
    p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    def text(x,y,w,h,value,*,size=12,bold=False,colour=INK,align="left"):
        f=QFont("Segoe UI");f.setPixelSize(size)
        f.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
        value=str(value)
        while QFontMetrics(f).horizontalAdvance(value)>w and f.pixelSize()>9:f.setPixelSize(f.pixelSize()-1)
        if QFontMetrics(f).horizontalAdvance(value)>w:raise ValueError("Report text too wide: "+value)
        p.setFont(f);p.setPen(QColor(colour))
        flags=(Qt.AlignmentFlag.AlignLeft if align=="left" else Qt.AlignmentFlag.AlignRight)|Qt.AlignmentFlag.AlignVCenter
        p.drawText(QRectF(x,y,w,h),int(flags),value)
    def line(y,x1=24,x2=W-24):
        p.setPen(QPen(QColor(RULE),.9));p.drawLine(QRectF(x1,y,x2-x1,0).topLeft(),QRectF(x1,y,x2-x1,0).topRight())
    def heading(x,y,w,value):text(x,y,w,24,value,size=14,bold=True,colour=BLUE)
    def pair(x,y,w,label,value,lw):
        text(x,y,lw,24,label,colour=MUTED)
        text(x+lw+5,y,w-lw-5,24,value,bold=True,align="right")
    try:
        p.setPen(QPen(QColor("#9FBBD5"),1));p.drawRect(QRectF(5,5,W-11,H-11))
        text(24,12,440,37,TITLE,size=23,bold=True,colour=BLUE)
        text(470,15,296,30,timestamp.strftime("%d %b %Y  %H:%M")+"  |  v"+VERSION,size=11,colour=MUTED,align="right")
        text(24,48,742,26,data.application,size=16,bold=True,colour=BLUE)
        line(82)
        heading(24,99,350,"THREAD SELECTION")
        for i,(name,value) in enumerate(thread):pair(24,129+24*i,350,name,value,130)
        bx=406 if basis_right else 24
        bw=360 if basis_right else 350
        y=129+24*(len(entries) if basis_right else len(thread))+12
        heading(bx,y,bw,"CALCULATION BASIS")
        for i,value in enumerate(basis):text(bx,y+25+i*20,bw,20,value)
        heading(406,99,360,"CALCULATION INPUTS")
        for i,(name,value) in enumerate(entries):pair(406,129+i*24,360,name,value,162)
        line(result_y-8)
        heading(24,result_y,742,"RESULTS")
        for i,(name,value) in enumerate(data.results):
            y=result_y+32+i*36
            text(24,y,350,34,name,size=14,bold=True)
            text(380,y,386,34,value,size=16,bold=True,colour=BLUE,align="right")
            line(y+34)
        y=end+6
        if not data.feasible:
            text(24,y,742,20,"REVIEW: Minimum exceeds maximum; no feasible torque range.",size=12,bold=True,colour="#B42318");y+=22
    finally:p.end()
    return image
