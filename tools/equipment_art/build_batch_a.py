#!/usr/bin/env python3
"""Batch A: the 29 selectorized (weight stack) machines. Run: python3 tools/build_batch_a.py
Imports the frozen shared parts; helpers below are used by this batch only.
All shapes are generic and drawn from the type description, not from any product."""
import math
from parts import *

# ---- batch-only helpers -------------------------------------------------
def feet(x1, x2):
    """Cross feet centred on x1 and x2."""
    return g(F,14,p(f'M{x1-18},442L{x1+18},422M{x2-18},442L{x2+18},422'))
def lowstack(x=392, top=150, ptop=264):
    """Free-standing low stack with a cap bar, as on the seated leg press sample."""
    return stack(x,top,ptop)+g(F,10,p(f'M{x-8},{top}H{x+72}'))
def padl(x1, y1, x2, y2, w=24):
    """Pad from (x1,y1) to (x2,y2) with the highlight stripe on its upper or left edge."""
    dx,dy=x2-x1,y2-y1; n=math.hypot(dx,dy); ux,uy=dx/n,dy/n
    nx,ny=uy,-ux
    if ny>0.2 or (abs(ny)<=0.2 and nx>0): nx,ny=-nx,-ny
    o=w*0.5-3.5
    a=(round(x1+ux*3+nx*o),round(y1+uy*3+ny*o)); b=(round(x2-ux*3+nx*o),round(y2-uy*3+ny*o))
    return pad(f'M{x1},{y1}L{x2},{y2}', f'M{a[0]},{a[1]}L{b[0]},{b[1]}', w)
def ghost(x1, y1, x2, y2, w=24):
    """Second position of a pad on a combo machine: frame shade, no highlight."""
    return g(FD,w,p(f'M{x1},{y1}L{x2},{y2}'))
def holes(d): return g(L,4,p(d),' stroke-dasharray="1 13"')
def hub(x, y, r=12): return pulley(x,y,r)
def sidepad(px, py, tx, ty, side, off=21, l=44):
    """End points of a knee pad lying along the arm from (px,py) to (tx,ty), set off to one
    side of it: side=+1 below the arm on the canvas, -1 above."""
    dx,dy=tx-px,ty-py; n=math.hypot(dx,dy); ux,uy=dx/n,dy/n
    nx,ny=-uy,ux
    if ny<0: nx,ny=-nx,-ny
    nx,ny=nx*side,ny*side
    cx,cy=tx-ux*l*0.35+nx*off, ty-uy*l*0.35+ny*off
    return (round(cx-ux*l/2),round(cy-uy*l/2),round(cx+ux*l/2),round(cy+uy*l/2))

D={}
def add(key, title, rx, *parts): D[key]=(title, head(title,rx)+''.join(parts))

# ---- shared stations ----------------------------------------------------
TOWER=stack(378,100,264)
COL='M158,432H438M340,432V100H436'                       # base rail, column, top beam
COLARM='M158,432H438M340,432V120Q340,100 320,100H290M340,100H436'   # same with a top arm stub
def chair(sy=342, top=204):
    """Seat and upright back pad of a user facing left (as on the chest press sample)."""
    return (g(F,14,p(f'M270,{sy+10}V432'))+g(F,10,p(f'M340,{top+26}H322M340,{sy-42}H322')),
            padl(318,top,318,sy-22,22)+padl(234,sy,304,sy,22)+dot(270,392,7))

# ---- leg machines with a low stack --------------------------------------
LEGBASE=feet(110,438)+lowstack()+g(F,16,p('M110,432H438'))+g(F,12,p('M224,352H372V432M250,352V432M372,352L358,236'))
LEGPADS=padl(332,318,350,214)+padl(228,328,316,328)
LEGGRIP=g(A,9,p('M284,312V284'))

add('eqt_leg_extension','Leg extension',200,
    LEGBASE, g(F,12,p('M216,354L198,408')), hub(216,354), LEGPADS,
    roller(164,410,30,28), dot(207,381,7), LEGGRIP)

add('eqt_leg_curl_seated','Seated leg curl',200,
    LEGBASE, g(FD,10,p('M246,334L212,280')), g(F,12,p('M216,354L132,326')), hub(216,354), LEGPADS,
    roller(92,322,30,28), roller(180,276,34,26), dot(172,340,7), LEGGRIP)

add('eqt_leg_extension_curl_combo','Leg extension and leg curl machine',200,
    LEGBASE, g(FD,10,p('M246,334L212,280M216,354L132,326')), ghost(92,322,122,322,28),
    g(F,12,p('M216,354L198,408')), LEGPADS,
    roller(164,410,30,28), roller(180,276,34,26),
    holes('M184,346Q190,376 206,392'), f'<circle cx="216" cy="354" r="15" fill="{FD}"/>\n', dot(216,354,8), LEGGRIP)

add('eqt_leg_curl_lying','Lying leg curl',205,
    feet(74,438), lowstack(), g(F,16,p('M74,432H438')),
    g(F,12,p('M100,358H282M124,432V358M250,432V358M96,358V378')),
    g(F,12,p('M286,356L344,296')), hub(286,356),
    pad('M82,328L186,306L276,332','M84,317L186,295L274,321',26),
    roller(318,286,30,28), dot(318,322,7), g(A,9,p('M80,382H112')))

add('eqt_leg_curl_standing','Standing leg curl',185,
    feet(158,438), TOWER, g(F,16,p(COL)),
    g(F,10,p('M340,250H304M340,340H300')), g(F,12,p('M340,170H300')),
    g(F,12,p('M300,340L262,392')), hub(300,340),
    padl(308,220,290,316,22), roller(224,392,30,28),
    g(A,10,p('M300,170H264M196,419H288')), dot(281,366,7))

add('eqt_multi_hip','Multi hip machine',185,
    feet(158,438), stack(378,64,264), g(F,16,p('M158,432H438M340,432V64H436')),
    g(F,12,p('M340,146H292')), g(F,12,p('M312,244L260,362')),
    f'<circle cx="312" cy="244" r="26" fill="{FD}"/>\n', holes('M294,232Q290,250 300,262'), dot(312,244,8),
    roller(226,366,32,28),
    g(A,10,p('M292,146H252M186,419H296')))

add('eqt_glute_kickback','Glute kickback machine',185,
    feet(158,438), TOWER, g(F,16,p(COL)),
    g(F,10,p('M340,236H310M340,318H298M340,276H318')),
    g(F,12,p('M298,318L216,380')), hub(298,318),
    padl(256,262,324,220,24),
    g(A,9,p('M318,262V296')), g(A,16,p('M198,356L230,402')), g(A,10,p('M246,419H312')))

add('eqt_calf_raise_standing','Standing calf raise machine',180,
    feet(164,430), stack(382,60,250), g(F,16,p('M164,432H430M360,432V60H444')),
    g(F,14,p('M360,140H226')), g(F,10,p('M250,140V166')),
    holes('M360,84V124'), dot(360,140,10,FD),
    ghost(232,160,290,160,26), roller(200,178,60,28),
    g(A,10,p('M226,140H190')), g(F,10,p('M210,424H262')), g(A,14,p('M194,412H278')), dot(360,196,7))

add('eqt_calf_raise_horizontal','Horizontal calf press',215,
    feet(68,450), lowstack(), g(F,16,p('M68,432H450M372,432V352L336,340')),
    g(F,12,p('M100,402H372M124,402V432M214,402V432M88,402L58,326')),
    holes('M240,402H330'),
    padl(138,378,216,370,24), padl(118,366,58,250,24),
    g(A,9,p('M192,356V326')), dot(232,402,7),
    g(A,16,p('M316,300L330,372')), g(A,9,p('M330,376L304,380')))

# ---- hip machines: two leg arms opening in a V from a pivot under the seat front ----
# (fix wave 2026-12-20: flat slab knee pads on the outer or inner faces, accent foot rests)
HIPBASE=feet(214,438)+lowstack()+g(F,16,p('M214,432H438'))+g(F,12,p('M262,366H372V432M300,366V432M372,366L364,240M268,366V380'))
HIPPADS=padl(350,330,360,218)+padl(262,342,334,342)
def slab(x1, y1, x2, y2, w=16, c=P, hl=True):
    """Flat slab pad from (x1,y1) to (x2,y2): square ends with small corners, so it reads as
    a board-shaped knee pad and not as a roller. hl adds the highlight stripe on the upper
    or left edge."""
    dx,dy=x2-x1,y2-y1; n=math.hypot(dx,dy); ux,uy=dx/n,dy/n; nx,ny=uy,-ux; h=w/2; r=4
    c4=[(x1+nx*h,y1+ny*h),(x2+nx*h,y2+ny*h),(x2-nx*h,y2-ny*h),(x1-nx*h,y1-ny*h)]
    d=''
    for i in range(4):
        px,py=c4[i-1]; qx,qy=c4[i]; sx,sy=c4[(i+1)%4]
        e1=math.hypot(qx-px,qy-py); e2=math.hypot(sx-qx,sy-qy)
        ax,ay=qx-(qx-px)/e1*r,qy-(qy-py)/e1*r; bx,by=qx+(sx-qx)/e2*r,qy+(sy-qy)/e2*r
        d+=f"{'M' if i==0 else 'L'}{ax:.0f},{ay:.0f}Q{qx:.0f},{qy:.0f} {bx:.0f},{by:.0f}"
    out=f'<path d="{d}Z" fill="{c}"/>\n'
    if hl:
        if ny>0.2 or (abs(ny)<=0.2 and nx>0): nx,ny=-nx,-ny
        o=h-3.5
        out+=g(PL,5,p(f'M{x1+ux*5+nx*o:.0f},{y1+uy*5+ny*o:.0f}L{x2-ux*5+nx*o:.0f},{y2-uy*5+ny*o:.0f}'))
    return out
def hip(key, title, ang, L, modes, w=22):
    """Two leg arms from the pivot (268,380), the near one falling and the far one rising by
    ang degrees, each L long, with slab pads w thick. modes: list of (face, ghost) slab pad sets; face 'out' puts the
    pad on the outer face of each arm (abduction), 'in' on the inner face (adduction)."""
    X,Y=268,380; ca,sa=math.cos(math.radians(ang)),math.sin(math.radians(ang))
    def arm(sgn):                       # sgn -1 far arm (rising), +1 near arm (falling)
        ux,uy=-ca,sgn*sa; ox,oy=-uy*sgn,ux*sgn         # ox,oy: unit normal on the outer face
        if oy*sgn<0: ox,oy=-ox,-oy
        tip=(round(X+ux*L),round(Y+uy*L)); pads=''
        for face,gh in modes:
            k=(7+w/2) if face=='out' else -(7+w/2); t0=0.42 if face=='out' else 0.57
            a=(X+ux*L*t0+ox*k, Y+uy*L*t0+oy*k); b=(X+ux*L*0.93+ox*k, Y+uy*L*0.93+oy*k)
            pads+=slab(*a,*b,w,FD,False) if gh else slab(*a,*b,w)
        rest=g(A,10 if sgn>0 else 8,p(f'M{tip[0]+ox*15:.0f},{tip[1]+oy*15:.0f}L{tip[0]-ox*15:.0f},{tip[1]-oy*15:.0f}'))
        return tip,pads,rest
    ft,fp,fr=arm(-1); nt,np_,nr=arm(1)
    combo=len(modes)>1
    add(key,title,200, HIPBASE, g(FD,12,p(f'M{X},{Y}L{ft[0]},{ft[1]}')), fp,
        g(F,12,p(f'M{X},{Y}L{nt[0]},{nt[1]}')), np_,
        HIPPADS, f'<circle cx="{X}" cy="{Y}" r="15" fill="{FD}"/>\n', dot(X,Y,8 if combo else 7),
        fr, nr, g(A,9,p('M300,326V298')))
hip('eqt_hip_abduction','Hip abduction machine',10,150,[('out',False)])
hip('eqt_hip_adduction','Hip adduction machine',22,140,[('in',False)],20)
hip('eqt_hip_adduction_abduction_combo','Hip adduction and abduction machine',17,145,[('out',True),('in',False)],18)

# ---- presses (user faces left) ------------------------------------------
c1,c2=chair()
add('eqt_chest_press_incline','Incline chest press machine',195,
    feet(140,438), TOWER, g(FD,12,p('M308,88L204,104V150')),
    g(F,16,p('M140,432H438M340,432V120Q340,100 320,100H290M340,100H436')),
    g(F,14,p('M244,356V432')), g(F,10,p('M340,236H330M340,316H306')),
    padl(336,196,298,322,22), padl(206,346,278,346,22), dot(244,394,7),
    g(F,14,p('M290,100L176,118V160')), dot(290,100,10,FD),
    g(A,11,p('M176,140V196M176,166H154')))

add('eqt_chest_press_decline','Decline chest press machine',185,
    feet(158,438), TOWER, g(FD,12,p('M308,88L232,106V180')),
    g(F,16,p(COLARM)), g(F,14,p('M270,340V432')), g(F,10,p('M340,216H312M340,290H322')),
    padl(304,190,318,308,22), padl(234,330,304,330,22), dot(270,386,7),
    g(F,14,p('M290,100L232,116L206,290')), dot(290,100,10,FD),
    g(A,11,p('M208,276L200,330M204,304L182,300')))

add('eqt_chest_shoulder_press_combo','Chest and shoulder press machine',185,
    feet(158,438), TOWER,
    g(FD,12,p('M290,100L268,130V170')), g(FD,12,p('M268,166V208M268,202H226')),   # second (shoulder) handle, frame shade
    g(F,16,p(COLARM)), c1, c2,
    g(F,14,p('M290,100L200,128V250')), holes('M262,96Q268,120 286,132'),
    f'<circle cx="290" cy="100" r="15" fill="{FD}"/>\n', dot(290,100,8),
    g(A,11,p('M200,226V276M200,250H178')))

c1,c2=chair(356,216)
add('eqt_shoulder_press','Shoulder press machine',185,
    feet(158,438), TOWER, g(FD,12,p('M364,112L286,130V170')),
    g(F,16,p(COL)), c1, c2,
    g(F,14,p('M340,126L262,146V176')), dot(340,126,10,FD),
    g(A,11,p('M262,170V206M262,202H230')))

c1,c2=chair()
add('eqt_dip_seated','Seated dip machine',185,
    feet(158,438), TOWER, g(FD,12,p('M364,160L326,220')),
    g(F,16,p(COL)), c1, c2,
    g(F,14,p('M340,174L285,260V298')), dot(340,174,10,FD),
    g(A,11,p('M260,300H308')))

add('eqt_pullover','Pullover machine',185,
    feet(158,438), TOWER, g(F,16,p(COL)), c1[0:c1.index('</g>')+5], g(F,10,p('M340,300H322')),
    padl(318,236,318,320,22)+padl(234,342,304,342,22)+dot(270,392,7),
    g(F,14,p('M330,194L282,106H236')), g(F,10,p('M262,106V128')),
    flywheel(330,194,30),
    roller(246,136,32,24),
    g(A,10,p('M236,106H200')))

add('eqt_abdominal_crunch','Abdominal crunch machine',185,
    feet(158,438), TOWER, g(F,16,p(COL)), g(F,14,p('M270,352V432')), g(F,10,p('M340,300H322M270,404H206')),
    g(F,14,p('M334,262V188Q334,158 304,158H276')), hub(334,262),
    padl(318,250,318,320,22)+padl(234,342,304,342,22),
    roller(176,402,30,26),
    g(A,10,p('M276,158V214')), dot(240,404,7))

add('eqt_back_extension_seated','Back extension machine',185,
    feet(158,438), TOWER, g(F,16,p(COL)), g(F,14,p('M270,352V432')), g(F,10,p('M340,340H322M270,410H196')),
    g(F,12,p('M324,340L306,238')), hub(324,340),
    padl(234,342,300,342,22), roller(276,226,36,30),
    g(A,9,p('M252,330V300')), g(A,16,p('M178,366L194,422')), dot(315,290,7))

add('eqt_abdominal_back_combo','Abdominal and back extension machine',185,
    feet(158,438), TOWER, g(F,16,p(COL)), g(F,14,p('M270,352V432')), g(F,10,p('M340,340H322M270,410H196')),
    g(FD,12,p('M324,340L266,252')), ghost(240,240,268,240,28),
    g(F,12,p('M324,340L306,238')),
    padl(234,342,300,342,22), roller(276,226,36,30),
    holes('M296,322Q300,300 312,290'), f'<circle cx="324" cy="340" r="15" fill="{FD}"/>\n', dot(324,340,8),
    g(A,16,p('M178,366L194,422')))

add('eqt_torso_rotation','Torso rotation machine',185,
    feet(158,438), TOWER, g(F,16,p(COL)), g(F,16,p('M236,388V432')),
    f'<ellipse cx="236" cy="386" rx="70" ry="15" fill="{FD}"/>\n', holes('M178,388Q236,406 294,388'),
    g(F,12,p('M236,380V352M236,372H176V340')),
    g(F,14,p('M340,136H236V196')),
    padl(204,352,268,352,22), roller(160,330,30,26), padl(206,214,266,214,26),
    g(A,10,p('M186,196V238M286,196V238')), dot(236,136,8))

# ---- stations drawn face-on, arms spread across the canvas --------------
add('eqt_pec_fly_rear_delt','Pec fly and rear delt machine',200,
    feet(114,438), stack(378,84,264), g(F,16,p('M114,432H438M340,432V84H436')),
    g(F,14,p('M340,84H110M206,358V432')), g(F,10,p('M340,262H226')),
    g(F,12,p('M110,84V232M296,84V232')),
    padl(206,214,206,300,40), padl(174,348,238,348,22), dot(206,394,7),
    f'<circle cx="110" cy="84" r="15" fill="{FD}"/><circle cx="296" cy="84" r="15" fill="{FD}"/>\n',
    dot(110,84,7), dot(296,84,7),
    g(A,11,p('M110,196V272M296,196V272')))

add('eqt_lateral_raise','Lateral raise machine',200,
    feet(114,438), TOWER, g(F,16,p('M114,432H438M340,432V100H436')),
    g(F,12,p('M340,196H170')), g(F,14,p('M206,358V432')),
    g(F,12,p('M170,196L118,272M242,196L294,272')),
    padl(206,230,206,304,36), padl(174,348,238,348,22), dot(206,394,7),
    hub(170,196), hub(242,196),
    roller(100,280,30,28), roller(282,280,30,28),
    g(A,9,p('M114,302V332M298,302V332')))

# ---- pulls and arm machines (user faces right) --------------------------
add('eqt_row_seated','Seated row machine',195,
    feet(138,438), TOWER, g(FD,12,p('M316,90V200')),
    g(F,16,p('M138,432H438M340,432V120Q340,100 320,100H296M340,100H436')),
    g(F,14,p('M186,356V432')), g(F,12,p('M250,432V300')), g(F,10,p('M283,432V410')),
    padl(250,212,250,312,22), padl(150,346,222,346,22), dot(186,394,7), dot(250,350,7),
    g(F,14,p('M296,100V232')), dot(296,100,10,FD),
    g(A,11,p('M296,212V262M296,236H274')), g(A,9,p('M266,410H300')))

ARMBASE=feet(100,438)+TOWER+g(F,16,p('M100,432H438M340,432V100H436'))+g(F,14,p('M146,360V432'))
ARMSEAT=padl(110,350,182,350,22)+dot(146,396,7)
add('eqt_biceps_curl','Biceps curl machine',205,
    ARMBASE, g(F,14,p('M230,432V292')), g(F,12,p('M268,308L306,330')),
    padl(196,254,262,300,28), ARMSEAT, hub(268,308),
    g(A,10,p('M306,310V352')))

add('eqt_triceps_extension','Triceps extension machine',205,
    ARMBASE, g(F,14,p('M230,432V292')), g(F,12,p('M270,256L238,204')),
    padl(196,302,262,258,28), ARMSEAT, hub(270,256),
    g(A,10,p('M220,214L256,192')))

add('eqt_biceps_triceps_combo','Biceps and triceps machine',205,
    ARMBASE, g(F,14,p('M230,432V292')), g(FD,12,p('M268,290L252,214M236,222L268,206')),
    g(F,12,p('M268,290L310,316')),
    padl(190,276,262,280,28), ARMSEAT,
    f'<circle cx="268" cy="290" r="15" fill="{FD}"/>\n', dot(268,290,8),
    g(A,10,p('M310,296V338')))

add('eqt_lat_pulldown_high_row_combo','Lat pulldown and high row machine',195,
    g(F,14,p('M96,442L132,422M408,442L444,422')), stack(352,64,264),
    g(F,16,p('M114,432H426M330,432V84Q330,64 310,64H92M330,64H410')),
    g(F,14,p('M214,346V432')), g(F,10,p('M330,288H262')),
    g(FD,4,p('M222,84V176M96,84V132')),
    pulley(222,72), pulley(96,72), pulley(316,72,10),
    roller(230,290), pad('M178,338H250','M182,329H246',22), dot(306,288,7),
    g(A,10,p('M148,198L174,176H270L296,198')),
    g(A,5,p('M96,132L80,158M96,132L112,158')), g(A,10,p('M78,160H114')))

BATCH_A=['eqt_leg_extension','eqt_leg_curl_seated','eqt_leg_curl_lying','eqt_leg_curl_standing','eqt_hip_abduction',
 'eqt_hip_adduction','eqt_hip_adduction_abduction_combo','eqt_multi_hip','eqt_glute_kickback','eqt_calf_raise_standing',
 'eqt_chest_press_incline','eqt_chest_press_decline','eqt_pec_fly_rear_delt','eqt_shoulder_press','eqt_lateral_raise',
 'eqt_row_seated','eqt_pullover','eqt_biceps_curl','eqt_triceps_extension','eqt_dip_seated','eqt_abdominal_crunch',
 'eqt_torso_rotation','eqt_back_extension_seated','eqt_leg_extension_curl_combo','eqt_calf_raise_horizontal',
 'eqt_chest_shoulder_press_combo','eqt_biceps_triceps_combo','eqt_abdominal_back_combo','eqt_lat_pulldown_high_row_combo']
assert sorted(D)==sorted(BATCH_A) and len(BATCH_A)==29, sorted(set(BATCH_A)^set(D))

if __name__=='__main__':
    write(D)
