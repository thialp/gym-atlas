"""FROZEN after style approval on 2026-12-20: batch drawers import this file and do not edit
it. Batch-only helpers go in tools/build_batch_<a|b|c>.py. See plan.md.

Shared palette and parts for the Gym Atlas equipment drawings (see style.md).
Path data in the drawings is hand-written; these helpers only keep colours and
repeated parts identical across files. Output files are standalone SVGs."""
import os
F='#8792A5'; FD='#667187'; P='#465268'; PL='#7482A0'; W='#4D586C'; L='#D8DEE8'; A='#F06A1F'; S='#7A8496'
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','data','reference','images','equipment')

def head(title, rx=200):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img">'
            f'<title>{title}</title>\n<ellipse cx="256" cy="446" rx="{rx}" ry="20" fill="{S}" opacity=".28"/>\n')
def g(color, w, body, extra=''):
    return f'<g fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{extra}>{body}</g>\n'
def p(d): return f'<path d="{d}"/>'
def stack(x, top, ptop, bot=424, w=64, pin=3):
    """Weight stack: two guide rods, plate block, slits, accent selector pin."""
    s=g(FD,5,p(f'M{x+16},{top}V{bot}M{x+w-16},{top}V{bot}'))
    s+=f'<rect x="{x}" y="{ptop}" width="{w}" height="{bot-ptop}" rx="5" fill="{W}"/>\n'
    ys=range(ptop+14,bot-4,14)
    s+=g(L,2,p(''.join(f'M{x+5},{y}H{x+w-5}' for y in ys)),' opacity=".75"')
    py=ptop+14*pin+7
    s+=g(A,7,p(f'M{x-9},{py}H{x+14}'))
    return s
def pad(d, hl, w=24): return g(P,w,p(d))+g(PL,5,p(hl))
def pulley(x,y,r=13): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{FD}"/><circle cx="{x}" cy="{y}" r="{r*0.35:.1f}" fill="{L}"/>\n'
def dot(x,y,r=7,c=A): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>\n'

def hexhead(x,y,w,h,c,fc):
    """Hex dumbbell or plate head seen from the side."""
    k=w*0.14
    return (f'<path d="M{x+k},{y}H{x+w-k}L{x+w},{y+k}V{y+h-k}L{x+w-k},{y+h}H{x+k}L{x},{y+h-k}V{y+k}Z" fill="{c}"/>\n'
            + g(fc,3,p(f'M{x+5},{y+h*0.3:.0f}H{x+w-5}M{x+5},{y+h*0.7:.0f}H{x+w-5}')))
def roller(x, y, l=28, w=26):
    """Roller pad: a short pad, l long and w thick, starting at (x, y) and running right.
    Use for thigh, shin and ankle rollers."""
    return pad(f'M{x},{y}H{x+l}', f'M{x+2},{y-w*0.38:.0f}H{x+l-2}', w)
def plate_on_horn(x, y, n=2, r=44, l=70, side=1):
    """Weight horn with n plates, for plate-loaded machines. The horn starts at (x, y) on the
    frame and runs l to the right (side=1) or left (side=-1). Plates are seen nearly edge-on:
    14 wide, 2r tall, the first one 14 from the frame, with a light rim line on the lit edge."""
    s=g(FD,10,p(f'M{x},{y}H{x+side*l}'))
    for i in range(n):
        cx=x+side*(21+i*17)
        s+=f'<rect x="{cx-7}" y="{y-r}" width="14" height="{2*r}" rx="6" fill="{W}"/>\n'
        s+=g(L,2,p(f'M{cx-3},{y-r+8}V{y+r-8}'),' opacity=".75"')
    return s
def barbell(x1, x2, y, sleeve=46):
    """Barbell from x1 to x2 at height y: accent bar the user grips, frame-shade sleeves
    (sleeve long, 14 thick) at both ends, a light collar where they meet. Add plates with
    plate_on_horn(x, y, l=0) style rects if the type needs them."""
    return (g(A,9,p(f'M{x1+sleeve},{y}H{x2-sleeve}'))
            + g(FD,14,p(f'M{x1},{y}H{x1+sleeve}M{x2-sleeve},{y}H{x2}'))
            + g(L,3,p(f'M{x1+sleeve},{y-9}V{y+9}M{x2-sleeve},{y-9}V{y+9}')))
def flywheel(x, y, r=60, fan=False):
    """Flywheel centred on (x, y). Solid frame-shade disc with a light ring and hub (bikes,
    rower, ski erg, arm ergometer). fan=True gives the open fan wheel of an air bike or
    rower: a frame ring, six light blades and a hub."""
    if fan:
        import math
        b=''.join(f'M{x+0.28*r*math.cos(t):.0f},{y+0.28*r*math.sin(t):.0f}L{x+0.78*r*math.cos(t):.0f},{y+0.78*r*math.sin(t):.0f}'
                  for t in (i*math.pi/3+0.3 for i in range(6)))
        return (f'<circle cx="{x}" cy="{y}" r="{r-5}" fill="{FD}"/>\n'
                + g(L,6,p(b),' opacity=".75"')
                + f'<circle cx="{x}" cy="{y}" r="{r-5}" fill="none" stroke="{F}" stroke-width="10"/>\n'
                + f'<circle cx="{x}" cy="{y}" r="{r*0.16:.0f}" fill="{L}"/>\n')
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{FD}"/>\n'
            + f'<circle cx="{x}" cy="{y}" r="{r*0.72:.0f}" fill="none" stroke="{L}" stroke-width="3" opacity=".75"/>\n'
            + f'<circle cx="{x}" cy="{y}" r="{r*0.16:.0f}" fill="{L}"/>\n')
def console(x, y, s=1.0):
    """Cardio console with its lower left corner near (x, y): a frame-shade slab tilted toward
    the user on the left, with a light screen. About 126 wide and 78 tall at s=1. Draw it
    after the upright that carries it."""
    return (f'<g transform="translate({x},{y}) scale({s})">'
            f'<path d="M-5,-60L111,-78Q119,-79 120,-71L125,-28Q126,-20 118,-19L9,0Q1,1 0,-7Z" fill="{FD}"/>'
            f'<path d="M17,-46L97,-59L101,-34L21,-20Z" fill="{L}"/></g>\n')
def pedal(x, y, l=44, dy=0, w=9):
    """Pedal or step: an accent line from (x, y), l long, rising by dy (negative dy tilts the
    far end up). Use w=9 for pedals and steps, 12 for a stair tread or a foot platform."""
    return g(A,w,p(f'M{x},{y}L{x+l},{y+dy}'))
def write(drawings):
    for k,(t,svg) in drawings.items():
        with open(os.path.join(OUT,k+'.svg'),'w') as f: f.write(svg+'</svg>\n')
        print(k, len(svg)+7, 'bytes')
