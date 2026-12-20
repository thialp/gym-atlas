#!/usr/bin/env python3
"""The eight sample drawings. Run: python3 tools/build_samples.py"""
from parts import *

D={}
D['eqt_lat_pulldown']=('Lat pulldown', head('Lat pulldown',190)
 + g(F,14,p('M96,442L132,422M408,442L444,422'))
 + stack(352,64,264)
 + g(F,16,p('M114,432H426M330,432V84Q330,64 310,64H190M330,64H410'))
 + g(F,14,p('M214,346V432'))
 + g(F,10,p('M330,288H262'))
 + g(FD,4,p('M196,84V172'))
 + pulley(196,72) + pulley(316,72,10)
 + roller(230,290)
 + pad('M178,338H250','M182,329H246',22)
 + dot(306,288,7)
 + g(A,10,p('M104,198L134,176H258L288,198')))

D['eqt_leg_press_seated']=('Seated leg press', head('Seated leg press',215)
 + g(F,14,p('M50,442L86,422M432,442L468,422'))
 + stack(392,150,264)
 + g(F,10,p('M384,150H464'))
 + g(F,16,p('M68,432H450M372,432V296L326,270'))
 + g(F,12,p('M112,384H244M132,384V432M224,384V432M100,384L84,330'))
 + pad('M150,356L228,344','M152,346L226,334')
 + pad('M134,338L92,214','M124,338L84,220')
 + g(A,9,p('M206,330V296'))
 + dot(244,384,7)
 + g(FD,10,p('M330,190L352,336'))
 + g(A,18,p('M306,196L328,342')))

D['eqt_chest_press']=('Chest press machine', head('Chest press machine',185)
 + g(F,14,p('M140,442L176,422M420,442L456,422'))
 + stack(378,100,264)
 + g(FD,12,p('M308,88L246,108V168'))
 + g(F,16,p('M158,432H438M340,432V120Q340,100 320,100H290M340,100H436'))
 + g(F,14,p('M270,352V432'))
 + g(F,10,p('M340,230H322M340,300H322'))
 + pad('M318,204V320','M308,208V316',22)
 + pad('M234,342H304','M238,333H300',22)
 + dot(270,392,7)
 + g(F,14,p('M290,100L200,128V250'))
 + dot(290,100,10,FD)
 + g(A,11,p('M200,226V276M200,250H178')))

def tower(x, s):  # s=+1 left tower (inner side to the right), -1 right tower
    inner=x+s*22
    t=f'<rect x="{x-22}" y="64" width="44" height="368" rx="8" fill="{F}"/>\n'
    t+=f'<rect x="{x-14}" y="292" width="28" height="126" rx="3" fill="{W}"/>\n'
    t+=g(L,2,p(''.join(f'M{x-11},{y}H{x+11}' for y in range(306,416,14))),' opacity=".75"')
    t+=g(L,4,p(f'M{x},86V270'),' stroke-dasharray="1 13"')
    t+=g(A,7,p(f'M{x-s*20},327H{x-s*2}'))
    t+=f'<rect x="{min(inner,inner+s*14)-2}" y="112" width="18" height="30" rx="4" fill="{A}"/>\n'
    px=inner+s*22
    t+=g(FD,4,p(f'M{px},134L{px+s*40},214'))
    t+=pulley(px,127,12)
    hx=px+s*40
    t+=g(A,5,p(f'M{hx},212L{hx-17},240M{hx},212L{hx+17},240'))
    t+=g(A,10,p(f'M{hx-19},242H{hx+19}'))
    return t
D['eqt_cable_crossover']=('Cable crossover', head('Cable crossover',215)
 + g(F,14,p('M58,446L118,414M394,446L454,414'))
 + g(FD,10,p('M196,60Q256,40 316,60'))
 + g(F,16,p('M92,64H420'))
 + tower(92,1)+tower(420,-1))

D['eqt_treadmill']=('Treadmill', head('Treadmill',215)
 + g(FD,14,p('M446,372L420,160'))
 + g(A,10,p('M424,214L330,226'))
 + f'<path d="M52,408H366L410,376H96Z" fill="{P}"/>\n'
 + g(PL,4,p('M120,392H150M200,392H230M280,392H310'))
 + g(F,22,p('M60,420H372'))
 + g(FD,8,p('M70,438H100'))
 + f'<path d="M366,436V398L400,366H452Q466,366 466,380V436Z" fill="{F}"/>\n'
 + f'<path d="M366,398L400,366H452L424,398Z" fill="{FD}"/>\n'
 + g(F,18,p('M408,392L374,176'))
 + console(317,198)
 + g(A,13,p('M378,236L276,250')))

D['eqt_bench_adjustable']=('Adjustable bench', head('Adjustable bench',185)
 + g(F,14,p('M120,444L176,414M370,444L426,414'))
 + g(F,16,p('M150,400H398M150,400V428M398,400V428'))
 + g(F,12,p('M214,262L262,400M350,318V400'))
 + g(L,4,p('M232,382H330'),' stroke-dasharray="1 13"')
 + dot(250,366,8)
 + pad('M290,312L132,186','M298,302L140,176',30)
 + pad('M318,314L400,300','M318,301L398,287',30)
 + dot(134,438,10,FD)
 + g(A,9,p('M408,392H436')))

D['eqt_dumbbells']=('Dumbbells', head('Dumbbells',205)
 + g(A,13,p('M268,262H392'))
 + hexhead(206,214,64,96,FD,F)+hexhead(388,214,64,96,FD,F)
 + g(A,18,p('M150,366H290'))
 + g(L,2,p('M186,358V374M204,358V374M222,358V374M240,358V374M258,358V374'),' opacity=".6"')
 + hexhead(64,300,92,132,W,PL)+hexhead(284,300,92,132,W,PL))

D['eqt_pull_up_dip_assisted']=('Assisted pull-up and dip machine', head('Assisted pull-up and dip machine',180)
 + g(F,14,p('M146,442L182,422M412,442L448,422'))
 + stack(382,60,250)
 + g(F,16,p('M164,432H430M360,432V60H444'))
 + g(F,12,p('M360,60H250M360,238H290M360,376L262,356M360,408H322'))
 + g(A,10,p('M250,60H204L182,82M290,238H228'))
 + g(A,9,p('M322,408H296'))
 + pad('M196,352H272','M200,343H268',22))

write(D)
