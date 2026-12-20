#!/usr/bin/env python3
"""Batch C drawings: cardio, benches, bodyweight stations (26 types).
Run: python3 tools/build_batch_c.py            writes svg/<id>.svg for batch C only
     python3 tools/build_batch_c.py --render   also renders png/<id>_{512,120}_{light,dark}.png
     python3 tools/build_batch_c.py --contact  also writes contact-batch-c.png (+ part sheets)
Batch-only helpers live here; parts.py is frozen and only imported."""
import sys, os, io, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import *

# ---------- batch C helpers ----------
def fill(d, c): return f'<path d="{d}" fill="{c}"/>\n'
def feet(x1, x2, y=432):
    """Cross feet at both ends of a base rail from x1 to x2."""
    return g(F,14,p(f'M{x1-18},{y+10}L{x1+18},{y-10}M{x2-18},{y+10}L{x2+18},{y-10}'))
def base(x1, x2, y=432):
    return feet(x1, x2, y), g(F,16,p(f'M{x1},{y}H{x2}'))
def crank(x, y, r, near, far, pl=18):
    """Pedal crank: frame-shade disc with light centre, a far pedal (drawn first) and a near
    pedal on a crank arm. near and far are the pedal centres."""
    nx,ny=near; fx,fy=far
    return (g(A,8,p(f'M{fx-pl+2},{fy}H{fx+pl-2}'))
            + f'<circle cx="{x}" cy="{y}" r="{r}" fill="{FD}"/>\n'
            + g(W,8,p(f'M{x},{y}L{nx},{ny}'))
            + f'<circle cx="{x}" cy="{y}" r="{r*0.3:.0f}" fill="{L}"/>\n'
            + g(A,10,p(f'M{nx-pl},{ny}H{nx+pl}')))
def saddle(x, y):
    """Bike saddle with its nose to the right, top at about y."""
    return pad(f'M{x},{y}L{x+56},{y+4}', f'M{x+2},{y-7}L{x+54},{y-3}', 18)
def holes(d): return g(L,4,p(d),' stroke-dasharray="1 13"')

D={}

# ================= cardio =================
def _curved():
    import math
    # near edge of the dipped belt: quadratic from (56,362) via (216,444) to (384,350)
    def N(t): return ((1-t)**2*56+2*t*(1-t)*216+t*t*384, (1-t)**2*362+2*t*(1-t)*444+t*t*350)
    slats=''.join(f'M{N(t)[0]+9:.0f},{N(t)[1]-6:.0f}L{N(t)[0]+35:.0f},{N(t)[1]-24:.0f}' for t in (i/12 for i in range(1,12)))
    return (head('Curved treadmill',215)
     + g(FD,14,p('M448,330L430,170'))
     + g(A,10,p('M432,206L326,220'))
     + fill('M56,362Q216,444 384,350L420,326Q258,414 100,332Z', P)
     + g(PL,3,p(slats))
     + fill('M46,358Q46,350 56,356Q216,440 384,346Q396,340 396,352V424Q396,434 386,434H56Q46,434 46,424Z', F)
     + g(FD,8,p('M70,438H100M340,438H370'))
     + fill('M396,350L442,318V398L396,430Z', FD)
     + g(F,18,p('M406,372L378,180'))
     + console(346,196,0.6)
     + g(A,13,p('M384,236L262,252')))
D['eqt_treadmill_curved']=('Curved treadmill', _curved())

b=base(70,440)
D['eqt_elliptical']=('Elliptical', head('Elliptical',215)
 + b[0]
 + g(FD,10,p('M176,380L398,332M412,236L426,332'))      # far pedal bar and far swing arm
 + g(FD,10,p('M412,236L444,150'))
 + g(A,8,p('M436,172L452,128'))
 + g(A,12,p('M204,360L272,346'))                         # far pedal
 + b[1]
 + fill('M324,432V348Q324,286 386,286Q448,286 448,348V432Z', F)
 + flywheel(386,352,44)
 + g(F,16,p('M406,300L392,116'))
 + console(340,116,0.6)
 + g(F,12,p('M128,410L372,374M398,238L352,376M398,238L338,150'))
 + dot(128,412,10,FD) + dot(398,238,9,FD)
 + g(A,16,p('M166,392L244,380'))                         # near pedal
 + g(A,10,p('M350,168L322,126')))

D['eqt_rower']=('Rowing machine', head('Rowing machine',215)
 + g(F,14,p('M54,442L90,422M368,442L404,422'))
 + g(F,12,p('M72,372V432M386,380V432'))
 + g(F,16,p('M60,372H326L372,352'))
 + g(FD,8,p('M392,270L356,206'))
 + flywheel(396,326,64,True)
 + console(322,214,0.5)
 + g(FD,4,p('M262,300L352,318'))
 + pad('M118,352H178','M121,345H175',18)
 + g(FD,8,p('M134,364H162'))
 + g(F,10,p('M300,372L330,324'))
 + pedal(288,366,34,-48,12)
 + g(A,11,p('M248,310L278,292')))

b=base(170,440)
D['eqt_ski_erg']=('Ski erg', head('Ski erg',170)
 + b[0]
 + g(A,9,p('M306,150V200'))                               # far handle
 + g(FD,4,p('M306,62V150M274,70V182'))
 + fill('M176,424L214,398H366V424Z', FD)
 + b[1]
 + g(F,18,p('M398,432V150'))
 + g(F,10,p('M398,70H274'))
 + flywheel(398,108,60,True)
 + pulley(274,66,11)
 + console(338,290,0.45)
 + g(A,12,p('M274,182V240')))

D['eqt_stair_climber']=('Stair climber', head('Stair climber',195)
 + g(F,14,p('M96,442L132,422M408,442L444,422'))
 + g(FD,10,p('M394,150L244,216'))
 + fill('M132,424V380H186V334H236V288H286V242H352V424Z', P)
 + g(PL,4,p('M140,400H178M194,354H228M244,308H278M294,262H328'))
 + g(A,10,p('M138,380H182M192,334H232M242,288H282M292,242H334'))
 + g(F,24,p('M118,420H424'))
 + fill('M340,432V150Q340,136 354,136H404Q418,136 418,150V432Z', F)
 + fill('M340,150Q340,136 354,136H372V408H340Z', FD)
 + console(306,128,0.7)
 + g(F,10,p('M172,268V408'))
 + g(A,11,p('M350,172L172,260')))

b=base(150,410)
D['eqt_vertical_climber']=('Vertical climber', head('Vertical climber',170)
 + b[0]
 + g(A,10,p('M312,214L354,190'))                          # far handle
 + g(A,12,p('M330,330L376,303'))                          # far pedal
 + g(F,12,p('M396,432L318,268'))
 + b[1]
 + g(F,22,p('M340,428L290,56'))
 + holes('M334,400L296,110')
 + g(FD,28,p('M296,124L299,146M308,208L311,230M323,320L326,342M331,384L334,404'))
 + console(240,96,0.5)
 + g(A,12,p('M298,136L246,166'))                          # near handle
 + g(A,15,p('M333,394L276,426')))                         # near pedal

b=base(120,410)
D['eqt_bike_upright']=('Upright bike', head('Upright bike',180)
 + b[0] + b[1]
 + g(F,14,p('M240,330L216,222M352,300L374,150'))
 + fill('M188,424Q178,330 250,306L340,282Q386,290 390,350L384,424Z', F)
 + crank(288,366,30,(258,402),(318,330))
 + saddle(186,208)
 + dot(228,270)
 + console(332,146,0.55)
 + g(A,10,p('M368,190L318,182L306,160')))

b=base(70,440)
D['eqt_bike_recumbent']=('Recumbent bike', head('Recumbent bike',215)
 + b[0] + b[1]
 + g(F,14,p('M146,360V432M100,340H190M400,300L390,178'))
 + holes('M120,412H260')
 + fill('M296,432V336Q296,282 350,282H404Q436,282 436,322V432Z', F)
 + crank(344,344,28,(312,372),(374,312),14)
 + console(342,170,0.6)
 + pad('M112,338H186','M116,328H182',24)
 + pad('M96,312L74,200','M86,312L66,206',24)
 + dot(146,396)
 + g(A,10,p('M180,322V282')))

b=base(130,420)
D['eqt_bike_indoor_cycle']=('Indoor cycle', head('Indoor cycle',185)
 + b[0] + b[1]
 + g(F,16,p('M148,428L250,376L350,250M250,376L218,236M362,352L344,186'))
 + flywheel(362,350,68)
 + g(F,12,p('M362,350L352,262'))
 + crank(250,376,20,(232,408),(270,344),16)
 + saddle(184,220)
 + dot(228,280) + dot(347,216)
 + g(A,11,p('M300,196L344,184L376,164')))

b=base(110,430)
D['eqt_bike_air']=('Air bike', head('Air bike',195)
 + b[0] + b[1]
 + g(F,16,p('M150,428L240,392L350,330M240,392L208,236'))
 + g(FD,10,p('M360,372L376,160'))
 + g(A,10,p('M376,160L336,140'))                           # far arm handle
 + flywheel(350,330,84,True)
 + crank(240,392,18,(224,416),(258,362),16)
 + saddle(176,222)
 + dot(218,286)
 + g(F,13,p('M318,388L296,190'))
 + dot(318,388,9,FD)
 + g(A,12,p('M296,190L250,168')))

b=base(70,440)
D['eqt_recumbent_stepper']=('Recumbent stepper', head('Recumbent stepper',215)
 + b[0]
 + g(FD,10,p('M330,372L296,340M350,344L306,206'))        # far pedal lever and far arm lever
 + g(A,12,p('M292,366L302,314'))                          # far foot plate
 + g(A,8,p('M306,206L298,174'))
 + b[1]
 + g(F,14,p('M150,336V432M104,318H194M404,334L394,196'))
 + holes('M120,412H250')
 + fill('M300,432V356Q300,332 324,332H412Q436,332 436,356V432Z', F)
 + console(346,188,0.6)
 + pad('M114,316H190','M118,306H186',24)
 + pad('M98,290L78,180','M88,290L70,186',24)
 + dot(150,392)
 + g(F,10,p('M312,392L262,376M324,356L240,246'))
 + dot(324,356,9,FD)
 + g(A,15,p('M254,404L266,344'))                          # near foot plate
 + g(A,10,p('M240,246L228,212')))

b=base(90,430)
D['eqt_arm_ergometer']=('Arm ergometer', head('Arm ergometer',195)
 + b[0] + b[1]
 + g(F,14,p('M166,346V432'))
 + g(A,12,p('M400,240L434,220'))                          # far hand pedal
 + g(FD,10,p('M352,196L400,240'))
 + g(FD,8,p('M364,150L376,116'))
 + fill('M326,432V230H386V432Z', F)
 + flywheel(352,196,58)
 + console(340,122,0.5)
 + g(W,10,p('M352,196L304,152'))
 + pad('M128,330H204','M132,321H200',22)
 + dot(166,390)
 + g(A,14,p('M304,152L266,174')))                         # near hand pedal

b=base(100,430)
D['eqt_rope_trainer']=('Rope trainer', head('Rope trainer',190)
 + b[0] + b[1]
 + g(F,14,p('M160,346V432'))
 + g(A,8,p('M322,96V348'))                                # far strand of the rope loop
 + f'<rect x="340" y="62" width="76" height="370" rx="10" fill="{F}"/>\n'
 + f'<rect x="340" y="62" width="26" height="370" rx="10" fill="{FD}"/>\n'
 + g(F,12,p('M352,96H300M352,348H300'))
 + pulley(304,92,15) + pulley(304,352,15)
 + f'<rect x="376" y="150" width="30" height="44" rx="4" fill="{L}"/>\n'
 + pad('M122,330H198','M126,321H194',22)
 + dot(160,390)
 + g(A,11,p('M290,98V346'))                               # near strand
 + g(L,3,p('M290,106V340'),' stroke-dasharray="2 14" opacity=".7"'))

b=base(160,420)
D['eqt_stepper_pedal']=('Pedal stepper', head('Pedal stepper',175)
 + b[0]
 + g(FD,10,p('M356,372L228,330'))                         # far pedal lever, raised
 + g(A,10,p('M212,318L286,340'))
 + g(FD,12,p('M412,300L398,150'))
 + g(A,9,p('M404,176L300,190'))                           # far handrail
 + b[1]
 + fill('M300,432V346Q300,312 334,312H398Q428,312 428,346V432Z', F)
 + g(F,16,p('M386,314L366,130'))
 + console(318,136,0.6)
 + g(F,12,p('M334,402L192,412'))
 + dot(334,402,9,FD)
 + g(A,13,p('M182,400L258,394'))                          # near pedal, down
 + g(A,11,p('M374,204L254,220V262')))

# ================= benches =================
D['eqt_bench_flat']=('Flat bench', head('Flat bench',200)
 + g(F,14,p('M108,446L164,416M348,446L404,416'))
 + g(F,16,p('M136,430V330M376,430V330M136,330H376'))
 + g(F,12,p('M136,392H376'))
 + pad('M96,300H416','M100,289H412',30))

b=base(96,430)
D['eqt_bench_decline']=('Decline bench', head('Decline bench',205)
 + b[0] + b[1]
 + g(F,14,p('M150,432V372M300,432V300'))
 + g(F,14,p('M410,432V300L372,206'))
 + holes('M410,414V316')
 + g(FD,10,p('M372,206H352M410,292H388'))
 + pad('M320,284L96,378','M316,272L92,366',30)
 + roller(346,206,34,28) + roller(382,292,34,28)
 + dot(410,352))

D['eqt_bench_utility']=('Upright utility bench', head('Upright utility bench',165)
 + g(F,14,p('M152,444L208,414M318,444L374,414'))
 + g(F,16,p('M180,430H346M346,430V330L360,150M204,430V352'))
 + g(F,12,p('M204,352H346'))
 + pad('M330,300L350,96','M318,298L338,100',30)
 + pad('M172,334H296','M176,323H292',28))

b=base(110,410)
D['eqt_preacher_curl_bench']=('Preacher curl bench', head('Preacher curl bench',185)
 + b[0] + b[1]
 + g(F,14,p('M150,346V432M280,300V432M380,432V306'))
 + g(F,10,p('M150,400H280'))
 + g(FD,14,p('M324,318L340,309M416,264L432,255'))        # bar sleeves
 + g(A,9,p('M340,309L416,264'))                           # curl bar resting in the rack
 + g(F,10,p('M364,318L380,306L380,284'))
 + pad('M112,330H190','M116,321H186',22)
 + pad('M214,206L304,312','M226,198L314,302',32)
 + dot(150,392))

# ================= bodyweight stations =================
def station(col, top, title, rx=180, pull=False, dips=False, knee=True, step=True):
    """Tall single-column station, user on the left. knee = back pad and forearm rests,
    dips = dip handles on the outside (right) of the column, pull = pull-up bar on top."""
    s=head(title,rx)+g(F,14,p('M146,442L182,422M412,442L448,422'))
    c=col
    if knee:
        s+=g(FD,10,p(f'M{c+24},246H{c-82}'))                # far forearm rest
        s+=g(P,16,p(f'M{c-92},240H{c-22}'))
        s+=g(A,9,p(f'M{c-100},246V212'))                    # far grip
    if dips:
        s+=g(FD,10,p(f'M{c+24},206H{c+52}'))
        s+=g(A,9,p(f'M{c+52},206H{c+112}'))                 # far dip handle
    s+=g(F,16,p(f'M164,432H430M{c},432V{top}'))
    if pull:
        s+=g(F,12,p(f'M{c},{top}H{c-96}'))
        s+=g(A,10,p(f'M{c-96},{top}H{c-150}L{c-172},{top+22}'))
    if knee:
        s+=g(F,12,p(f'M{c},266H{c-110}'))
        s+=pad(f'M{c-28},{top+56 if not pull else 112}V224', f'M{c-38},{top+60 if not pull else 116}V220', 24)
        s+=pad(f'M{c-118},258H{c-44}', f'M{c-114},250H{c-48}', 18)
        s+=g(A,11,p(f'M{c-128},266V226'))                   # near grip
    if dips:
        s+=g(F,12,p(f'M{c},228H{c+30}'))
        s+=g(A,11,p(f'M{c+30},228H{c+96}'))                 # near dip handle
    if step:
        s+=g(F,12,p(f'M{c},404H{c-34}'))
        s+=g(A,9,p(f'M{c-34},404H{c-66}'))
    return s
D['eqt_knee_raise_station']=('Vertical knee raise station', station(366,100,'Vertical knee raise station'))
D['eqt_knee_raise_dip_combo']=('Knee raise and dip station', station(326,100,'Knee raise and dip station',dips=True))
D['eqt_power_tower']=('Power tower', station(330,56,'Power tower',pull=True,dips=True))

D['eqt_dip_station']=('Dip station', head('Dip station',180)
 + g(F,14,p('M166,442L202,422M402,442L438,422'))
 + g(FD,12,p('M392,410V150'))
 + g(A,9,p('M392,150H262'))                               # far handle
 + g(F,14,p('M356,432L392,412'))
 + g(F,16,p('M184,432H420M356,432V184'))
 + g(F,12,p('M356,300L300,432'))
 + g(A,12,p('M356,184H216')))                             # near handle

D['eqt_pull_up_bar']=('Pull-up bar', head('Pull-up bar',205)
 + g(F,14,p('M72,448L132,416M380,448L440,416'))
 + g(FD,10,p('M102,84L126,70M410,84L434,70'))
 + g(F,16,p('M102,432V84M410,432V84'))
 + g(F,10,p('M102,150L150,84M410,150L362,84'))
 + g(A,12,p('M84,84H428')))

b=base(120,430)
D['eqt_back_extension_bench']=('Back extension bench', head('Back extension bench',195)
 + b[0] + b[1]
 + g(F,14,p('M214,280L184,432'))
 + g(F,16,p('M412,420L226,250'))
 + holes('M390,400L270,290')
 + g(FD,10,p('M365,377L380,354'))
 + g(A,9,p('M252,326L214,346'))                           # side handle
 + pad('M212,210L249,244','M222,203L256,234',30)           # short hip pad at the top of the spine
 + roller(374,352,12,28)                                    # ankle roller, low, on the upper side of the spine
 + dot(351,365)
 + g(A,13,p('M372,424L424,372')))                         # foot plate

b=base(90,440)
D['eqt_glute_ham_developer']=('Glute ham developer', head('Glute ham developer',205)
 + b[0] + b[1]
 + g(F,16,p('M186,432V300M392,432V214'))
 + g(F,12,p('M186,384H392'))
 + holes('M214,384H366')
 + g(FD,10,p('M392,238H330M392,306H330'))
 + fill('M112,300Q112,222 186,222Q260,222 260,300Q260,308 252,308H120Q112,308 112,300Z', P)
 + g(PL,5,p('M126,276Q134,240 182,236'))
 + roller(300,238,34,26) + roller(300,306,34,26)
 + dot(290,384)
 + g(A,9,p('M200,340H236'))                               # handle
 + g(A,13,p('M374,196V348')))                             # foot plate

b=base(90,430)
D['eqt_stretch_trainer']=('Stretch trainer', head('Stretch trainer',195)
 + b[0] + b[1]
 + g(F,14,p('M170,346V432'))
 + g(A,9,p('M404,296H444M392,214H432'))                   # far-side grips
 + g(F,16,p('M400,432V300Q400,190 336,110'))
 + g(F,10,p('M400,392H300'))
 + pad('M130,330H212','M134,321H208',22)
 + pad('M262,388H318','M266,380H314',18)
 + dot(170,390)
 + g(A,10,p('M398,300H348M384,220H334M336,110H290L272,128'))
 + g(A,13,p('M222,426L262,400')))                         # heel plate

BATCH=sorted(D)
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
def render():
    for k in BATCH:
        for s in (512,120):
            for bg,n in (('#ffffff','light'),('#1a1a1a','dark')):
                subprocess.run(['rsvg-convert','-w',str(s),'-h',str(s),'-b',bg,f'{ROOT}/svg/{k}.svg','-o',f'{ROOT}/png/{k}_{s}_{n}.png'],check=True)
def contact(ids, out, cols=4):
    from PIL import Image, ImageDraw
    def r(k,s,bg):
        return Image.open(io.BytesIO(subprocess.run(['rsvg-convert','-w',str(s),'-h',str(s),'-b',bg,f'{ROOT}/svg/{k}.svg'],capture_output=True,check=True).stdout)).convert('RGB')
    cw,ch=256+120+24,256+30; rows=-(-len(ids)//cols)
    sheet=Image.new('RGB',(cw*cols,ch*rows*2),'#ffffff'); d=ImageDraw.Draw(sheet)
    for mi,(bg,fg) in enumerate((('#ffffff','#333333'),('#1a1a1a','#dddddd'))):
        y0=mi*ch*rows; d.rectangle([0,y0,sheet.width,y0+ch*rows],fill=bg)
        for i,k in enumerate(ids):
            x=(i%cols)*cw+8; y=y0+(i//cols)*ch+4
            sheet.paste(r(k,256,bg),(x,y)); sheet.paste(r(k,120,bg),(x+256+8,y+136))
            d.text((x+4,y+260),k,fill=fg)
    sheet.save(os.path.join(ROOT,out))

if __name__=='__main__':
    write(D)
    if '--render' in sys.argv or '--contact' in sys.argv: render()
    if '--contact' in sys.argv:
        contact(BATCH,'contact-batch-c.png')
        for i in range(0,len(BATCH),8): contact(BATCH[i:i+8], f'png/contact-c-part{i//8+1}.png')
