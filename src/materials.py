"""Adopted API 6A Table 16 diameter/yield screening ranges, not complete material qualification."""
from decimal import Decimal
MANUAL = "Manual entry"
RULES = {
    "ASTM A193 B7": (("2.5",105000),("4.0",95000)),
    "ASTM A320 L7": (("2.5",105000),),
    "ASTM A320 L43": (("4.0",105000),),
    "ASTM A193 B7M": (("4.0",80000),),
    "ASTM A320 L7M": (("2.5",80000),),
    "ASTM A453 660D": (("2.5",105000),("4.0",95000)),
}
def yield_for(grade,diameter):
    if grade not in RULES or diameter is None:return None
    d=Decimal(str(diameter))
    if not d.is_finite() or d<=0:return None
    for limit,value in RULES[grade]:
        if limit is None or d<=Decimal(limit):return value
    return None
