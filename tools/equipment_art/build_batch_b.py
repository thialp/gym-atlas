#!/usr/bin/env python3
"""Batch B: 22 plate-loaded and 5 cable drawings. Run: python3 tools/build_batch_b.py
Writes only the batch B ids to svg/. Shared parts come from parts.py (frozen); the
helpers below are used by this batch only. `--sheet` also renders png/ and
contact-batch-b.png for these ids only."""
import sys
from parts import *

# ---- batch-only helpers -------------------------------------------------
def feet(x1, x2):
    """Cross feet at both ends of a base rail (depth cue)."""
    return g(F,14,p(f'M{x1-18},442L{x1+18},422M{x2-18},442L{x2+18},422'))
def pivot(x, y): return dot(x, y, 10, FD)
def holes(d): return g(L,4,p(d),' stroke-dasharray="1 13"')
def footplate(d, w=18): return g(A,w,p(d))
def handle(d, w=10): return g(A,w,p(d))
def ctower(x, s, cy, top=64):
    """Adjustable cable tower built like the crossover sample's, but with the carriage
    height (cy) free and the pulley arm on side s (+1 right, -1 left)."""
    side=x+s*22
    t=f'<rect x="{x-22}" y="{top}" width="44" height="{432-top}" rx="8" fill="{F}"/>\n'
    t+=f'<rect x="{x-14}" y="292" width="28" height="126" rx="3" fill="{W}"/>\n'
    t+=g(L,2,p(''.join(f'M{x-11},{y}H{x+11}' for y in range(306,416,14))),' opacity=".75"')
    t+=holes(f'M{x},{top+22}V270')
    t+=g(A,7,p(f'M{x-s*20},327H{x-s*2}'))
    t+=f'<rect x="{min(side,side+s*14)-2}" y="{cy-15}" width="18" height="30" rx="4" fill="{A}"/>\n'
    px=side+s*22
    t+=g(FD,4,p(f'M{px},{cy+7}L{px+s*40},{cy+87}'))
    t+=pulley(px,cy,12)
    hx=px+s*40
    t+=g(A,5,p(f'M{hx},{cy+85}L{hx-17},{cy+113}M{hx},{cy+85}L{hx+17},{cy+113}'))
    t+=g(A,10,p(f'M{hx-19},{cy+115}H{hx+19}'))
    return t

D={}
def add(k, title, rx, body): D[k]=(title, head(title, rx)+body)

# ---- plate-loaded -------------------------------------------------------
add('eqt_leg_press_45_degree','45 degree leg press',215,
   feet(68,432)
 + g(FD,12,p('M246,406L456,176'))
 + g(F,16,p('M68,432H432V190L222,420'))
 + g(F,12,p('M108,362V432M172,402V432'))
 + g(FD,26,p('M298,336L340,290'))
 + pad('M170,392L78,330','M176,383L84,321',28)
 + pad('M184,404L210,390','M181,395L205,382',20)
 + plate_on_horn(336,288,2,44,64)
 + handle('M152,416H124',9)
 + footplate('M304,320L242,262',20))

add('eqt_squat_hack','Hack squat machine',205,
   feet(68,440)
 + g(FD,12,p('M196,408L444,110'))
 + g(F,16,p('M68,432H440M420,432V124L170,424'))
 + g(FD,22,p('M244,336L306,261'))
 + plate_on_horn(318,292,2,44,62)
 + pad('M206,342L290,240','M197,336L281,234',26)
 + pad('M298,222L266,196','M303,212L273,188',22)
 + handle('M312,216L330,196',9)
 + footplate('M88,360L164,422'))

add('eqt_squat_lever','Lever squat machine',205,
   feet(68,440)
 + g(FD,12,p('M438,156L176,176'))
 + g(F,16,p('M68,432H440M414,432V150'))
 + g(F,12,p('M414,330L356,432'))
 + g(F,14,p('M414,170L150,190'))
 + g(F,10,p('M162,190V208'))
 + pivot(414,170)
 + plate_on_horn(262,181,2,46,60)
 + roller(128,214,56,24)
 + handle('M146,188L114,176')
 + footplate('M84,422H236',12))

add('eqt_squat_pendulum','Pendulum squat machine',205,
   feet(68,440)
 + g(FD,12,p('M356,84L270,300'))
 + g(F,16,p('M68,432H440M404,432V84H292'))
 + g(F,12,p('M404,300L350,432M104,396L92,432'))
 + g(F,14,p('M300,84L238,290'))
 + g(FD,14,p('M238,294H276V336'))
 + pivot(300,84)+pivot(356,84)
 + plate_on_horn(276,336,2,42,60)
 + pad('M204,350L250,232','M194,346L240,228',26)
 + pad('M254,216L220,200','M258,206L226,191',22)
 + handle('M266,208L286,192',9)
 + footplate('M84,372L150,424'))

add('eqt_squat_belt','Belt squat machine',205,
   feet(68,440)
 + g(FD,10,p('M110,342H280'))
 + g(F,16,p('M68,432H440M404,432V190'))
 + g(F,14,p('M404,344L152,398'))
 + g(FD,4,p('M166,394V268'))
 + g(F,12,p('M100,362V432M240,362V432'))
 + pivot(404,344)
 + plate_on_horn(300,366,2,38,60)
 + g(P,12,p('M126,262Q166,242 206,262Q166,286 126,262Z'))
 + g(PL,5,p('M136,256Q166,244 196,256'))
 + handle('M404,208H352')
 + footplate('M86,356H256',12))

add('eqt_hip_thrust','Hip thrust machine',215,
   feet(68,450)
 + g(F,16,p('M68,432H450M424,432V322'))
 + g(F,14,p('M424,330L258,336M378,388V432'))
 + g(F,12,p('M340,332V290M118,310V432M158,328V432'))      # two-leg support under the back pad
 + pivot(424,330)
 + plate_on_horn(340,288,2,38,58)
 + pad('M104,294L170,322','M111,283L173,309',34)           # deep upper-back pad, tilted toward the user
 + pad('M184,414H246','M188,407H242',18)                   # low seat resting on the base rail
 + roller(214,338,44,24)
 + handle('M284,330V300',9)
 + footplate('M330,426L378,386',16))

add('eqt_calf_raise_seated','Seated calf raise machine',195,
   feet(80,440)
 + g(F,16,p('M80,432H440M400,432V262'))
 + g(F,14,p('M138,332V432M400,270L226,256'))
 + g(F,12,p('M244,410V432'))
 + g(F,10,p('M232,256V282'))
 + pivot(400,270)
 + plate_on_horn(300,263,2,46,60)
 + pad('M96,320H180','M100,310H176',24)
 + roller(198,290,54,26)
 + dot(138,384)
 + handle('M250,252L264,222',9)
 + footplate('M214,404H272',12))

add('eqt_row_t_bar','T-bar row machine',215,
   feet(68,450)
 + g(F,16,p('M68,432H450'))
 + g(F,14,p('M232,262L276,432M436,412L206,372'))
 + g(F,12,p('M436,412V432'))
 + g(F,10,p('M206,372L198,342'))
 + pivot(436,412)
 + plate_on_horn(352,392,2,38,56,-1)
 + pad('M196,302L262,222','M187,295L253,215',28)
 + handle('M178,338H216')
 + footplate('M76,396L150,424'))

add('eqt_smith_machine','Smith machine',215,
   g(F,14,p('M70,446L130,414M382,446L442,414'))
 + g(FD,10,p('M106,64L130,50H430L406,64'))
 + g(FD,5,p('M138,72V424M374,72V424'))
 + g(F,16,p('M106,432V64H406V432'))
 + holes('M106,90V404M406,90V404')
 + plate_on_horn(106,236,2,44,56,-1) + plate_on_horn(406,236,2,44,56)
 + f'<rect x="126" y="220" width="24" height="32" rx="5" fill="{FD}"/><rect x="362" y="220" width="24" height="32" rx="5" fill="{FD}"/>\n'
 + handle('M150,236H362',9))

add('eqt_hip_abduction_standing','Standing hip abductor',190,
   feet(98,430)
 + g(F,16,p('M98,432H430M390,432V120'))
 + g(F,12,p('M390,170H330'))
 + g(F,14,p('M390,256H252'))
 + g(F,14,p('M252,256L222,338'))
 + pivot(252,256)
 + plate_on_horn(398,256,2,42,60)
 + pad('M212,324V368','M203,326V366',26)                   # upright flat pad for the outside of the leg
 + handle('M330,170H280',11)
 + footplate('M160,422H250',12))

add('eqt_leg_curl_kneeling','Kneeling leg curl',205,
   feet(68,440)
 + g(F,16,p('M68,432H440M350,432V244'))
 + g(F,14,p('M214,356V432'))
 + g(F,12,p('M182,332L98,400'))
 + pivot(182,332)
 + plate_on_horn(152,354,1,32,42,-1)
 + pad('M178,352L250,340','M178,342L248,331',24)
 + pad('M260,244L344,230','M260,234L342,221',24)
 + roller(62,402,36,24)
 + handle('M356,216L376,200',9))

add('eqt_chest_press_lying','Lying chest press machine',205,
   feet(68,440)
 + g(FD,12,p('M414,198L222,242'))
 + g(F,16,p('M68,432H440M390,432V200'))
 + g(F,14,p('M120,350V432M250,350V432M390,212L196,250'))
 + g(F,12,p('M300,230V198'))
 + g(F,10,p('M196,250V262'))
 + pivot(390,212)
 + plate_on_horn(300,196,2,42,58)
 + pad('M84,336H286','M88,325H282',26)
 + handle('M174,266H218',11))

add('eqt_chest_press_row_combo','Chest press and row machine',185,
   feet(120,440)
 + g(F,16,p('M120,432H440M350,432V110H310'))
 + g(F,14,p('M270,356V432'))
 + g(F,12,p('M176,300V432'))
 + g(F,10,p('M350,230H334M350,296H334'))
 + plate_on_horn(358,150,2,44,62)
 + pad('M326,200V316','M316,204V312',22)
 + pad('M226,344H306','M230,335H302',22)
 + pad('M176,232V296','M167,236V292',20)
 + dot(270,394)+dot(176,366)
 + g(F,14,p('M310,110L236,134V236'))
 + pivot(310,110)
 + handle('M236,212V262M236,236H214',11))

add('eqt_row_high','High row machine',195,
   feet(80,440)
 + g(FD,12,p('M396,90L246,66'))
 + g(F,16,p('M80,432H440M372,432V104'))
 + g(F,14,p('M158,364V432M372,104L214,82'))
 + g(F,12,p('M244,332L262,432'))
 + pivot(372,104)
 + plate_on_horn(380,104,2,44,64)
 + pad('M120,352H196','M124,343H192',22)
 + pad('M236,262V330','M227,266V326',22)
 + dot(158,396)
 + handle('M214,92V124M198,128H230'))

add('eqt_shrug','Shrug machine',205,
   feet(68,440)
 + g(FD,12,p('M432,270L190,286'))
 + g(F,16,p('M68,432H440M408,432V262'))
 + g(F,14,p('M408,284L166,300'))
 + g(F,10,p('M178,298V276'))
 + pivot(408,284)
 + plate_on_horn(286,292,2,44,58)
 + handle('M156,272H200')
 + footplate('M92,422H250',12))

add('eqt_deadlift_lever','Lever deadlift machine',205,
   feet(68,440)
 + g(FD,12,p('M438,370L194,386'))
 + g(F,16,p('M68,432H440M414,432V372'))
 + g(F,14,p('M414,384L170,400'))
 + g(F,10,p('M180,398V372'))
 + pivot(414,384)
 + plate_on_horn(290,390,2,40,58)
 + handle('M158,368H204')
 + footplate('M84,424H250',10))

add('eqt_neck_4_way','4-way neck machine',180,
   feet(118,430)
 + g(F,16,p('M118,432H430M350,432V200'))
 + g(F,14,p('M188,356V432'))
 + g(F,12,p('M350,240H316V190H258M350,300H300'))
 + pivot(316,240)
 + plate_on_horn(358,240,2,38,60)
 + pad('M150,344H226','M154,335H222',22)
 + pad('M246,166V214','M237,170V210',22)
 + dot(188,394)
 + handle('M300,300H262'))

add('eqt_tibialis_raise','Tibialis raise machine',195,
   feet(86,430)
 + g(F,16,p('M86,432H430'))
 + g(F,14,p('M110,300V432M176,300V432'))
 + g(F,12,p('M262,400L372,386M262,400V432'))
 + g(F,10,p('M314,372V390'))
 + pivot(262,400)
 + plate_on_horn(372,386,1,40,52)
 + pad('M84,286H196','M88,275H192',26)
 + roller(292,362,44,24)
 + footplate('M222,416H256',12))

add('eqt_nordic_curl','Nordic hamstring curl machine',200,
   feet(68,440)
 + g(F,16,p('M68,432H440'))
 + g(F,14,p('M110,372V432M196,396V432M244,396V432M332,352V432M332,352L346,268'))
 + g(F,12,p('M332,352L304,392'))                           # counter-arm on the far side of the pivot from the chest pad
 + pivot(332,352)
 + plate_on_horn(304,392,1,32,30,-1)
 + pad('M170,384H258','M174,375H254',24)
 + roller(92,358,36,24)
 + pad('M336,196L348,262','M326,198L338,262',24)
 + handle('M352,194L372,184',9)
 + footplate('M66,380V418',12))

add('eqt_reverse_hyper','Reverse hyperextension machine',200,
   feet(100,440)
 + g(F,16,p('M100,432H440M250,432V224M400,432V224'))
 + g(F,14,p('M196,224H400'))
 + g(F,12,p('M204,228L176,394M400,254H414'))
 + pivot(204,228)
 + plate_on_horn(180,396,2,32,56)
 + pad('M190,204H370','M194,193H366',28)
 + roller(118,394,46,24)
 + handle('M414,254H444'))

add('eqt_glute_ham_reverse_hyper_combo','Glute ham and reverse hyper machine',215,
   feet(68,450)
 + g(F,16,p('M68,432H450M236,432V236M432,432V300'))
 + g(F,14,p('M156,236H300M300,300H444M300,236V300'))
 + g(F,12,p('M162,240L140,394M400,300V196M400,236H424'))
 + holes('M316,300H386')
 + pivot(162,240)
 + plate_on_horn(144,398,2,30,56)
 + pad('M150,214H272','M156,202H266',32)
 + roller(84,394,40,24)
 + roller(352,206,40,22) + roller(352,264,40,22)
 + dot(330,300)
 + footplate('M426,184V288',14))

add('eqt_grip','Grip machine',180,
   feet(118,430)
 + g(F,16,p('M118,432H430M300,432V280M392,432V290'))
 + g(F,14,p('M148,362V432'))
 + g(F,10,p('M300,264L318,256'))
 + g(F,12,p('M344,258L392,296'))
 + pivot(392,296)
 + plate_on_horn(400,296,1,38,48)
 + pad('M110,350H186','M114,341H182',22)
 + pad('M216,268L300,256','M216,258L298,247',24)
 + handle('M318,232V278',9) + handle('M344,232V278',9))

# ---- cable --------------------------------------------------------------
add('eqt_row_seated_cable','Seated cable row',215,
   feet(68,450)
 + stack(388,140,264)
 + g(F,16,p('M68,432H450M366,432V140H458'))
 + g(F,14,p('M110,362V432M196,362V432'))
 + g(F,12,p('M270,398V432M366,318H350'))
 + g(FD,4,p('M346,318H252M252,318L232,302M252,318L232,334'))
 + pulley(346,318,12)
 + pad('M84,350H216','M88,340H212',24)
 + handle('M230,300V336')
 + footplate('M258,400L282,342',16))

add('eqt_lat_pulldown_low_row_combo','Lat pulldown and low row station',190,
   feet(114,426)
 + stack(352,64,264)
 + g(F,16,p('M114,432H426M330,432V84Q330,64 310,64H170M330,64H410'))
 + g(F,14,p('M194,346V432'))
 + g(F,10,p('M330,288H242'))
 + g(FD,4,p('M176,84V172M306,372H256'))
 + pulley(176,72) + pulley(316,72,10) + pulley(312,372,10)
 + roller(210,290)
 + pad('M158,338H230','M162,329H226',22)
 + dot(306,288,7)
 + handle('M84,198L114,176H238L268,198')
 + handle('M256,358V386',9)
 + footplate('M272,426L290,390',14))

add('eqt_dual_adjustable_pulley','Dual adjustable pulley',200,
   g(F,14,p('M132,446L192,414M320,446L380,414'))
 + g(FD,12,p('M188,96H324M188,404H324'))
 + ctower(166,-1,127)+ctower(346,1,226)
 + handle('M188,66H324'))

add('eqt_single_cable_column','Single cable column',150,
   feet(214,376)
 + g(F,16,p('M214,432H376'))
 + ctower(296,-1,190))

add('eqt_triceps_pushdown','Triceps pushdown station',180,
   feet(150,426)
 + stack(352,64,264)
 + g(F,16,p('M150,432H426M330,432V84Q330,64 310,64H190M330,64H410'))
 + g(FD,4,p('M196,84V204'))
 + pulley(196,72) + pulley(316,72,10)
 + handle('M164,224L196,204L228,224'))

IDS=sorted(D)
if __name__=='__main__':
    write(D)
    if '--sheet' in sys.argv:
        import subprocess, io, os
        from PIL import Image, ImageDraw
        root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
        def r(k,s,bg,save=True):
            f=os.path.join(root,'svg',k+'.svg')
            b=subprocess.run(['rsvg-convert','-w',str(s),'-h',str(s),'-b',bg,f],capture_output=True,check=True).stdout
            if save:
                with open(os.path.join(root,'png',f"{k}_{s}_{'light' if bg=='#ffffff' else 'dark'}.png"),'wb') as o: o.write(b)
            return Image.open(io.BytesIO(b)).convert('RGB')
        for k in IDS:
            for bg in ('#ffffff','#1a1a1a'): r(k,512,bg)
        cw,ch=256+120+24,256+30; cols=4; rows=-(-len(IDS)//cols)
        sheet=Image.new('RGB',(cw*cols,ch*rows*2),'#ffffff'); d=ImageDraw.Draw(sheet)
        for mi,(bg,fg) in enumerate((('#ffffff','#333333'),('#1a1a1a','#dddddd'))):
            y0=mi*ch*rows; d.rectangle([0,y0,sheet.width,y0+ch*rows],fill=bg)
            for i,k in enumerate(IDS):
                x=(i%cols)*cw+8; y=y0+(i//cols)*ch+4
                sheet.paste(r(k,256,bg,False),(x,y)); sheet.paste(r(k,120,bg),(x+256+8,y+136))
                d.text((x+4,y+260),k,fill=fg)
        sheet.save(os.path.join(root,'contact-batch-b.png'))
