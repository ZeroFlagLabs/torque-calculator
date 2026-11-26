"""Immutable calculation snapshot shared by inspector and report."""
from dataclasses import dataclass
from types import MappingProxyType
from decimal import Decimal
from typing import Mapping

TITLE="Torque Calculator"
from app_info import APP_VERSION as VERSION
APPLICATIONS={"Flange":"API 6A Flange","Bonnet":"Valve Bonnet","Cap screw":"Control Line Block"}
def torque(v):return (f"{v:.1f}" if v<10 else f"{round(v):,}")+" ft\u00b7lbf"

def number_text(text,unit):
    d=Decimal(text)
    places=max(3 if unit=="in" else 0,-d.normalize().as_tuple().exponent)
    return f"{d:.{places}f}"+(" "+unit if unit else "")

@dataclass(frozen=True)
class Calculation:
    mode:str
    application:str
    material:str
    thread:tuple
    row:Mapping
    inputs:Mapping
    entered:tuple
    trace:Mapping
    output:tuple
    results:tuple
    @property
    def feasible(self):return self.mode=="Flange" or self.output[0]<=self.output[2]
    @property
    def fasteners(self):return "Cap screws" if self.mode=="Cap screw" else "Studs and nuts"
    @property
    def basis(self):return "Target stud stress = 0.50 × yield" if self.mode=="Flange" else "Maximum fastener stress = 0.83 × yield"
    @classmethod
    def capture(cls,page,row,inputs,trace,output):
        entered=[]
        for _,keys in page.input_sections:
            for key in keys:
                f=page.fields[key];unit=f.unit.text().strip()
                if key=="yield":entered.append(("Screw material" if page.mode=="Cap screw" else "Stud material",page.material.currentText()))
                entered.append((f.accessibleName(),number_text(f.text(),unit)))
        results=tuple((name,f"{value:.3f} in" if i==3 else torque(value)) for i,(name,value) in enumerate(zip(page.results,output)))
        return cls(page.mode,APPLICATIONS[page.mode],page.material.currentText(),tuple(c.currentText() for c in page.combos),MappingProxyType(dict(row)),MappingProxyType(dict(inputs)),tuple(entered),MappingProxyType(dict(trace)),tuple(output),results)
