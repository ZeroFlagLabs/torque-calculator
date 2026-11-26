"""Pressure vessel inspector. Qt rich text format adapted from the ZFL O-ring inspector."""
from html import escape
from dataclasses import dataclass
import math
from pathlib import Path
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile,QIODevice
from PySide6.QtWidgets import QTextBrowser,QComboBox,QPushButton,QLabel,QTabWidget,QStyle,QStyledItemDelegate
from PySide6.QtGui import QFont,QColor,QPainter
from PySide6.QtCore import Qt,QPoint,QSize

def _math(text):
    """Escaped, readable equation text; fractions use Qt's HTML table engine."""
    return escape(text).replace('  ', '&nbsp;&nbsp;')


def _math_equation(expression, fraction):
    """Use 10 pt for equations and fractions, matching the dimension inputs."""
    if fraction is None:
        return ('<p style="margin:3px 0 3px 14px;font-size:10pt;color:#233a50;">'
                + _math(expression) + '</p>')
    lhs, numer, denom, suffix = fraction
    return ('<table cellspacing="0" cellpadding="0" style="margin-left:13px;">'
            '<tr><td rowspan="3" valign="middle" style="font-size:10pt;">'
            + _math(lhs) + '&nbsp;=&nbsp;</td>'
            '<td align="center" style="font-size:10pt;padding:0 5px;">'
            + _math(numer) + '</td>'
            '<td rowspan="3" valign="middle" style="font-size:10pt;">'
            + '&nbsp;' + _math(suffix) + '</td></tr>'
            '<tr><td><hr style="height:1px;color:#385a78;"/></td></tr>'
            '<tr><td align="center" style="font-size:10pt;padding:0 5px;">'
            + _math(denom) + '</td></tr></table>')


def _section_rule():
    """An understated divider separating the three Inspector sections."""
    return '<hr style="color:#D8E1EA;background-color:#D8E1EA;height:1px;"/>'



@dataclass
class Step:
    title:str
    symbolic:str
    numeric:str
    result:float
    unit:str=""
    symbol_fraction:tuple|None=None
    numeric_fraction:tuple|None=None
    note:str=""

