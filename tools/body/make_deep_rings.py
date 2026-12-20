"""Write the deep_front and deep_back views of body_outlines.json from the surface views.

    python tools/body/make_deep_rings.py
        reads the front and back regions of data/reference/sources/body_outlines.json and
        rewrites its deep_front and deep_back views in place
    python tools/body/make_deep_rings.py --outlines PATH [--out PATH]

A deep muscle is drawn as if the surface muscle over it were lifted away. Where a deep region
ends on the visible border of a surface muscle it takes the smoothed points of that border, so
the two lines are the same line and no strip of the surface muscle is left between them. The
free edges of a deep region are corner-cut here, and the region is written with smooth 0. The
front and back views are kept as they are, character for character. Run this after any change
to a front or back region, then run tools/make_body_hex.py.
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_OUTLINES = REPO_ROOT / "data" / "reference" / "sources" / "body_outlines.json"
DEEP_Z = 100  # the first deep region's z; above every surface region
MARKER = '    "deep_front": ['

_spec = importlib.util.spec_from_file_location("make_body_hex", REPO_ROOT / "tools" / "make_body_hex.py")
mbh = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mbh)


def near(ring, p):
    """Index of the ring point closest to p."""
    return min(range(len(ring)), key=lambda i: (ring[i][0] - p[0]) ** 2 + (ring[i][1] - p[1]) ** 2)


def stretch(ring, a, b):
    """Points of the ring from the one nearest a to the one nearest b, the short way round."""
    i, j, n = near(ring, a), near(ring, b), len(ring)
    forward = [ring[(i + k) % n] for k in range((j - i) % n + 1)]
    backward = [ring[(i - k) % n] for k in range((i - j) % n + 1)]
    return forward if len(forward) <= len(backward) else backward


def curve(*pts, passes=2):
    """Corner cutting on an open line: the two end points stay."""
    pts = [tuple(p) for p in pts]
    for _ in range(passes):
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            out += [(0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]),
                    (0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1])]
        out.append(pts[-1])
        pts = out
    return [(round(x, 2), round(y, 2)) for x, y in pts]


def at(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def deep_views(views):
    """(deep_front regions, deep_back regions), each a list of (id, muscle_id, ring, smooth)."""
    def smoothed(view, region_id):
        r = next(r for r in views[view] if r["id"] == region_id)
        return [(round(x, 2), round(y, 2)) for x, y in mbh.smooth_ring(r["polygons"][0], r.get("smooth", 0))]

    out = []

    def deep(region_id, muscle_id, *parts):
        ring = []
        for part in parts:
            for p in part:
                p = (round(p[0], 2), round(p[1], 2))
                if not ring or ring[-1] != p:
                    ring.append(p)
        if ring[0] == ring[-1]:
            ring.pop()
        out.append((region_id, muscle_id, ring, 0))

    def plain(region_id, muscle_id, ring):
        out.append((region_id, muscle_id, ring, 2))

    front = lambda region_id: smoothed("front", region_id)
    back = lambda region_id: smoothed("back", region_id)
    sil = front("silhouette")

    # ---- deep front ----
    da = stretch(front("deltoid_anterior"), (140, 356), (184, 432))
    deep("deep_pectoralis_minor", "mus_pectoralis_minor", da,
         curve(da[-1], (172, 446), (150, 448), (134, 498), (120, 518), (92, 528), (76, 492), (82, 430), (116, 388), da[0]))
    ss = stretch(sil, (175, 440), (163, 585))
    deep("deep_subscapularis", "mus_subscapularis", ss, curve(ss[-1], (134, 582), (130, 500), (146, 444), ss[0]))
    cs = stretch(sil, (177, 437), (201, 627))
    cd = stretch(front("deltoid_anterior"), (204, 464), (184, 434))
    deep("deep_coracobrachialis", "mus_coracobrachialis", cs,
         curve(cs[-1], (238, 627), (232, 557), (224, 510), cd[0]), cd)
    ob, ra, pe = front("external_oblique"), front("rectus_abdominis"), front("pectineus")
    sa, tf = front("sartorius"), front("tensor_fasciae_latae")
    q = ob[near(ob, (116, 897))]
    r = ra[near(ra, (72, 700))]
    io_sil = stretch(sil, (153, 650), (146, 795))
    deep("deep_internal_oblique", "mus_internal_oblique", io_sil, stretch(tf, (146, 795), (150, 852)),
         stretch(sa, (150, 852), (127, 889)), stretch(ob, (127, 889), q), [r], stretch(ra, r, (72, 640)), [io_sil[0]])
    deep("deep_transversus_abdominis", "mus_transversus_abdominis", stretch(ra, r, (34.5, 954)),
         stretch(pe, (34.5, 954), (81.8, 924.4)), stretch(ob, (81.8, 924.4), q))
    rf, kn = front("rectus_femoris"), front("knee")
    a, b = rf[near(rf, (146, 1048))], rf[near(rf, (110, 1030))]
    deep("deep_vastus_intermedius", "mus_vastus_intermedius", stretch(rf, a, (106, 1400)), [(106, 1412.5)],
         stretch(kn, (102, 1413), (92, 1414.5)), [(88, 1415)], stretch(rf, (88, 1400), b))
    p = at(a, b, 0.667)
    c = sa[near(sa, (84, 1030))]
    deep("deep_psoas_major", "mus_psoas_major", stretch(sa, c, (102, 972)), stretch(pe, (102, 972), (81.8, 924.4)),
         stretch(ob, (81.8, 924.4), q), [p, b])
    deep("deep_iliacus", "mus_iliacus", stretch(ob, q, (127, 889)), stretch(sa, (127, 889), (150, 852)),
         stretch(tf, (150, 852), (147, 1040)), [a, p])
    gr, al = front("gracilis"), front("adductor_longus")
    g1, s1 = gr[near(gr, (31, 1040))], sa[near(sa, (72, 1082))]
    deep("deep_adductor_brevis", "mus_adductor_brevis", stretch(gr, g1, (8, 1007)), stretch(al, (7, 1007), (30, 971)),
         stretch(pe, (30, 962), (88, 1019)), stretch(sa, (88, 1019), s1))
    deep_front, out = out, []

    # ---- deep back ----
    tr, gm = back("trapezius"), back("gluteus_maximus")
    t1, t2 = tr[near(tr, (72, 404))], tr[near(tr, (150, 360))]
    j = (68, 378)
    deep("deep_rhomboids", "mus_rhomboids", [(0, 452), (0, 316), j], stretch(tr, t1, (41, 520)),
         curve(tr[near(tr, (41, 520))], (20, 490), (0, 452)))
    t34 = stretch(tr, (36, 248), (58, 280))
    deep("deep_levator_scapulae", "mus_levator_scapulae", t34, curve(t34[-1], (66, 300), (84, 359)), [j],
         curve(j, (44, 326), (24, 276), (22, 240), t34[0]))
    deep("deep_supraspinatus", "mus_supraspinatus", curve(j, (100, 340), (144, 336), t2), stretch(tr, t2, t1))
    plain("deep_quadratus_lumborum", "mus_quadratus_lumborum",
          [(56, 650), (96, 656), (100, 798), (60, 818), (55.4, 827.8), (60, 760)])
    deep("deep_multifidus", "mus_multifidus", [(8, 868), (8, 640)], curve((8, 640), (32, 640), (34, 760), (32, 868), (8, 868)))
    ms = stretch(sil, (170, 875), (184, 1000))
    mg = stretch(gm, (184, 1000), (120, 888))
    deep("deep_gluteus_minimus", "mus_gluteus_minimus", ms, mg, curve(mg[-1], (110, 862), (150, 848), ms[0]))
    plain("deep_piriformis", "mus_piriformis",
          [(8, 900), (60, 898), (112, 924), (162, 950), (164, 980), (112, 968), (60, 960), (4, 956)])
    plain("deep_tibialis_posterior", "mus_tibialis_posterior", [(70, 1556), (98, 1556), (98, 1700), (88, 1770), (70, 1770)])
    return deep_front, out


def _num(v):
    return str(int(v)) if float(v).is_integer() else f"{v:.2f}".rstrip("0")


def _view_text(name, regions, last):
    lines = [f'    "{name}": [']
    for i, (region_id, muscle_id, ring, smooth) in enumerate(regions):
        sm = f' "smooth": {smooth},' if smooth else ""
        points = ", ".join(f"[{_num(x)}, {_num(y)}]" for x, y in ring)
        lines.append(f'      {{"id": "{region_id}", "muscle_id": "{muscle_id}", "body_part": null, "z": {DEEP_Z + i},{sm}\n'
                     f'       "polygons": [\n         [{points}]]}}' + ("," if i < len(regions) - 1 else ""))
    lines.append("    ]" if last else "    ],")
    return "\n".join(lines)


def rewrite(text):
    """The outline file text with its deep views built again from its front and back views."""
    if MARKER in text:
        head = text[:text.index(MARKER)]
    else:
        tail = "\n  }\n}\n"
        if not text.endswith(tail):
            raise ValueError("the outline file does not end with the views block")
        head = text[:-len(tail)] + ",\n"
    views = json.loads(head.rstrip().rstrip(",") + "\n  }\n}\n")["views"]
    deep_front, deep_back = deep_views(views)
    return head + _view_text("deep_front", deep_front, False) + "\n" + _view_text("deep_back", deep_back, True) + "\n  }\n}\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--outlines", type=Path, default=DEFAULT_OUTLINES)
    ap.add_argument("--out", type=Path, default=None, help="where to write (default: the outline file itself)")
    args = ap.parse_args(argv)
    text = rewrite(args.outlines.read_text(encoding="utf-8"))
    json.loads(text)
    (args.out or args.outlines).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
