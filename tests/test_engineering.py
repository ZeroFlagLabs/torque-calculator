import math,random,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from calculator import calculate_flange_torque,calculate_bonnet_torque,calculate_capscrew_torque
rows=json.loads((Path(__file__).resolve().parents[1]/"src/resources/data/un_threads.json").read_text())
def close(x,y):
    assert math.isclose(x,y,rel_tol=1e-12,abs_tol=1e-12),(x,y)
def stud(F,D,E,P,f):
    a=P/(math.pi*E);b=f/math.cos(math.pi/6)
    return F*(E/2*(a+b)/(1-a*b)+f*(2.5*D+.25)/4)/12
rng=random.Random(370)
branches=set();count=0
for r in rows:
    D=float(r["nominal_diameter"]);n=float(r["tpi"]);P=1/n
    E=D-.6495/n;Dm=float(r["ext_pitch_min"])-.64951905/n
    assert 0<Dm<float(r["ext_pitch_min"])<D
    A=math.pi*Dm**2/4;At=math.pi*(D-.9743/n)**2/4
    cs=math.pi*n*float(r["int_minor_max"])*(1/(2*n)+.57735*(float(r["ext_pitch_min"])-float(r["int_minor_max"])))
    cn=math.pi*n*float(r["ext_major_min"])*(1/(2*n)+.57735*(float(r["ext_major_min"])-float(r["int_pitch_max"])))
    assert cs>0 and cn>0
    sy=rng.uniform(50000,120000);pt=rng.uniform(1000,20000);g=rng.uniform(.5,8);q=rng.randint(4,16)
    Fmin=pt*math.pi*g*g/(4*q);Fmax=.83*sy*A
    H=1.5*D;hole=1.1*D
    for f in (.0001,.13,.999):
        assert math.pi*E>P*f/math.cos(math.pi/6)
        close(calculate_flange_torque(r,sy,f,.5),stud(.5*sy*At,D,E,P,f))
        lo,hi=stud(Fmin,D,E,P,f),stud(Fmax,D,E,P,f)
        for a,b in zip(calculate_bonnet_torque(r,pt,sy,g,q,f),(lo,(lo+hi)/2,hi)):close(a,b)
        factor=(P/math.pi+f*E/math.cos(math.pi/6)+f*(H+hole)/2)/24
        for si in (.25*sy,2*sy):
            external=2*At/cs;internal=2*At*sy/(cn*si);Q=max(external,internal)
            branches.add(internal>external)
            actual=calculate_capscrew_torque(r,pt,si,sy,g,q,f,H,hole)
            for a,b in zip(actual,(Fmin*factor,(Fmin+Fmax)/2*factor,Fmax*factor,Q)):close(a,b)
            count+=1
assert branches=={True,False}
print(f"Independent catalogue validation: {len(rows)*3*4} calculations, {count} cap screw cases, both engagement branches passed.")
