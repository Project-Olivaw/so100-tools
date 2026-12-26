"""Draws docs/img/*.png from the CAD: ./cad.sh pictures. The arm in arm-at-rack.png is the official SO-100 (TheRobotStudio, Apache-2.0) from ../../sim/so100."""
import json
import math
import pathlib
import sys

import cadquery as cq
import numpy as np
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont

import assemble as A
import check
import coupling as c
import geom as g
import layout as L
import parts
import rack
import screws
import wrist

pv.OFF_SCREEN = True
ROOT = pathlib.Path(__file__).parents[2]
OUT = ROOT / "docs" / "img"
FONTS = ROOT / "docs" / "manual" / "latex" / "fonts"
COL = {"white": "#f3f1ec", "orange": "#f95b16", "black": "#2b2a28", "yellow": "#fdc507", "ice": "#78c4e0", "motor": "#33373c", "red": "#de2329", "arm": "#dcd9d2", "steel": "#9ea7b0"}
INK, BLUE = (30, 40, 48), (31, 95, 191)
SS = 2


def font(size, bold=True):
    return ImageFont.truetype(str(FONTS / f"SourceSansPro-{'Bold' if bold else 'Regular'}.otf"), size)


def mesh(s, tol=0.05):
    v, f = s.tessellate(tol, 0.15)
    return pv.PolyData(np.array([p.toTuple() for p in v]), np.hstack([[3, *t] for t in f]))


class Scene:
    def __init__(self, size, view, center, scale, up=(0, 0, 1), bg="#ffffff"):
        self.size, self.c, self.k = size, np.array(center, float), scale
        self.d = np.array(view, float) / np.linalg.norm(view)
        self.r = np.cross(-self.d, np.array(up, float)); self.r /= np.linalg.norm(self.r)
        self.u = np.cross(self.r, -self.d)
        self.p = pv.Plotter(window_size=(size[0] * SS, size[1] * SS), lighting="none")
        self.p.set_background(bg)
        for at, power in (((self.d + 0.9 * self.u - 0.6 * self.r), 0.62), ((self.d - 0.2 * self.u + 0.9 * self.r), 0.32), ((-0.4 * self.d + self.u), 0.25)):
            self.p.add_light(pv.Light(position=tuple(self.c + 900 * at), focal_point=tuple(self.c), intensity=power, light_type="scene light"))
        self.notes, self.pts = [], []

    def fit(self, left=40, right=40, top=40, bottom=40):
        """Moves and scales the picture until everything drawn so far fits between these margins (pixels)."""
        q = np.vstack(self.pts)
        x, y = q @ self.r, q @ self.u
        w, h = self.size[0] - left - right, self.size[1] - top - bottom
        mm = max((x.max() - x.min()) / w, (y.max() - y.min()) / h)              # per pixel
        self.k = mm * self.size[1] / 2
        cx, cy = (x.max() + x.min()) / 2 - (left - right) / 2 * mm, (y.max() + y.min()) / 2 + (top - bottom) / 2 * mm
        self.c = cx * self.r + cy * self.u + (np.mean(q, axis=0) @ self.d) * self.d

    def add(self, m, col, edges=True, opacity=1.0, angle=25):
        m = m if isinstance(m, pv.DataSet) else mesh(m)
        self.pts.append(np.asarray(m.points))
        self.p.add_mesh(m, color=COL.get(col, col), ambient=0.42, diffuse=0.80, specular=0.08, specular_power=10, opacity=opacity, smooth_shading=False)
        if edges:
            e = m.clean().extract_feature_edges(angle, boundary_edges=False, manifold_edges=False, non_manifold_edges=False)
            if e.n_points:
                self.p.add_mesh(e, color="#1e2830" if col not in ("black", "motor") else "#6b747c", line_width=1.4 * SS, lighting=False)

    def px(self, q):
        """Pixel of a point."""
        v = np.array(q, float) - self.c
        h = self.size[1]
        return self.size[0] / 2 + v @ self.r / self.k * h / 2, h / 2 - v @ self.u / self.k * h / 2

    def note(self, text, at, by, size=26):
        self.notes.append((text, at, by, size))

    def image(self):
        cam = self.p.camera
        cam.position, cam.focal_point, cam.up = tuple(self.c + 1500 * self.d), tuple(self.c), tuple(self.u)
        self.p.enable_parallel_projection(); cam.parallel_scale = self.k; cam.clipping_range = (1, 4000)
        self.p.enable_ssao(radius=self.k / 12, bias=self.k / 90, kernel_size=128, blur=True)
        self.p.enable_anti_aliasing("ssaa")
        im = Image.fromarray(self.p.screenshot(return_img=True)).resize(self.size, Image.LANCZOS)
        self.p.close()
        d = ImageDraw.Draw(im)
        for text, at, by, size in self.notes:
            x, y = self.px(at); tx, ty = x + by[0], y + by[1]
            d.line([(x, y), (tx, ty)], fill=BLUE, width=3); d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=BLUE)
            box = d.multiline_textbbox((0, 0), text, font=font(size)); w, h = box[2], box[3]
            lx = tx + 8 if by[0] >= 0 else tx - w - 8
            d.rectangle([lx - 5, ty - h / 2 - 4, lx + w + 5, ty + h / 2 + 6], fill=(255, 255, 255)); d.multiline_text((lx, ty - h / 2 - 2), text, font=font(size), fill=INK)
        return im


def sheet(images, titles, cols, name, pad=16):
    w, h = images[0].size
    rows = math.ceil(len(images) / cols)
    out = Image.new("RGB", (cols * w + (cols + 1) * pad, rows * (h + 46) + pad), (255, 255, 255))
    d = ImageDraw.Draw(out)
    for i, (im, t) in enumerate(zip(images, titles)):
        x, y = pad + (i % cols) * (w + pad), pad + (i // cols) * (h + 46)
        out.paste(im, (x, y + 42)); d.text((x + 6, y + 4), t, font=font(28), fill=INK)
    save(out, name)


def save(im, name):
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(OUT / name, optimize=True)
    print(name, im.size, round((OUT / name).stat().st_size / 1000), "kB", flush=True)


# ---- what is drawn
TOOL_COL = {"shoe": "orange", "soft": "black", "card": "white", "bars": "black"}


def arm_side(jaw=0.0):
    out = [(wrist.body(), "white"), (wrist.door(), "white"), (L.turn_jaw(wrist.knuckle(), jaw), "white"), (L.to_fixed(c.latch(False)), "yellow"), (L.to_moving(c.latch(False), jaw), "yellow")]
    return out + [(s, "motor") for s in check.servo()]


def tool(name, jaw):
    red = name in ("spatula", "hook")
    return [(s, "red" if red and k.endswith("shoe") else TOOL_COL[k.rsplit("_", 1)[1]]) for k, s in A.place(name, parts.tool(name), jaw).items()]


def tools_picture():
    ims, names = [], []
    says = {"fingers": "fingers: what the arm had before", "finray": "finray: soft, wraps round shapes", "vee": "vee: pens, screwdrivers, tubes", "tweezer": "tweezer: small things", "spatula": "spatula: flat things on a table",
            "grab": "grab: loose things, screws, beans", "hook": "hook: handles, with a gate"}
    for n in ("fingers", "finray", "vee", "tweezer", "spatula", "grab", "hook"):
        s = Scene((560, 640), (0.55, -1.0, 0.42), (-6, 0, 60), 78)
        for m, col in arm_side(18) + tool(n, 18):
            s.add(m, col)
        ims.append(s.image()); names.append(says[n])
    sheet(ims, names, 4, "tools.png")


def exploded():
    s = Scene((1500, 1300), (0.85, -1.0, 0.32), (16, 0, 92), 86)
    steel = {n: q for n, q in screws.arm_side().items() if n[:4] in ("scr8", "scr6")}
    for m, col in [(wrist.body(), "white"), (wrist.door().translate(cq.Vector(0, -14, 0)), "white"), (wrist.knuckle(), "white"), (L.to_moving(c.latch(False)), "yellow")] + [(q, "motor") for q in check.servo()]:
        s.add(m, col)
    for n, q in steel.items():
        if "door" in n:
            s.add(q.translate(cq.Vector(0, -30, 0)), "steel")
        elif "knuckle_a" in n:
            s.add(q, "steel")
    s.add(L.to_fixed(c.latch(True)).translate(cq.Vector(30, 0, 0)), "yellow")
    s.add(screws.arm_side()["m2_latch_fixed"].translate(cq.Vector(46, 0, 0)), "steel")
    t = parts.tool("fingers")
    for q, col in (("shoe", "orange"), ("card", "white"), ("bars", "black")):
        s.add(L.to_fixed(t["fixed", q]).translate(cq.Vector(0, 0 if q == "shoe" else -16, 52)), col)
    s.add(L.to_moving(t["moving", "shoe"]).translate(cq.Vector(0, 0, 52)), "orange")
    s.fit(left=230, right=520, top=40, bottom=60)
    s.note("stub", (L.SX + 1, -6, L.SZ + 24), (330, -60))
    s.note("latch: a thin leaf with a nose", (L.SX + 36, -4, L.SZ + 8), (60, 110))
    s.note("card: tells the camera which tool", (L.SX + 4, -26, L.SZ + 52 + 22), (270, -140))
    s.note("groove for the rack's plate", (L.SX + 8, -6, L.SZ + 52 + sum(L.SHOE["groove_z_mm"]) / 2), (240, -30))
    s.note("motor 6\nturns\nthis half", (L.JX - 9, L.Y_HORNS[0] - 4, L.JZ), (-150, -90))
    save(s.image(), "exploded.png")


def section():
    half = g.box(-90, 90, 0, 90, -90, 200)
    cut = lambda q: q.intersect(half)                                         # noqa: E731
    pushed = rack.OUTER - (c.face_x(5.0) + L.LATCH["nose_out_mm"])
    ims = []
    for parked in (False, True):
        s = Scene((900, 1000), (0, -1, 0), (6, 0, 13), 24)
        s.add(cut(c.stub().fuse(g.box(-9, 9, -9, 9, -12, 0.0))), "white"); s.add(cut(c.shoe()), "orange")
        s.add(cut(c.latch(out=pushed if parked else 0.0)), "yellow")
        if parked:
            s.add(cut(rack.plate().translate(cq.Vector(-L.SX, 0, -L.SZ))).intersect(g.box(-24, 13, -1, 12, -20, 60)), "ice")
            s.note("the rack's plate\npushes the nose in", (rack.OUTER + 3, 0, rack.Z0 - L.SZ + 1.5), (70, 170), 28)
            s.note("free: the stub pulls out", (0, 0, -8), (150, 40), 28)
        else:
            s.note("the nose hooks\nunder the ring", (c.ring_edge_x() + 0.6, 0, c.RING[1] + 0.8), (110, -150), 28)
            s.note("leaf", (c.face_x(16) - 0.7, 0, 16), (190, -60), 28)
            s.note("stub (arm)", (0, 0, -8), (150, 40), 28)
            s.note("shoe (tool)", (0, 0, L.STUB["length_mm"] + 2), (150, -40), 28)
        ims.append(s.image())
    sheet(ims, ["On the arm: latched", "In the rack: open, and only here"], 2, "latch-section.png")


def rack_picture():
    poses = json.loads((ROOT / "docs" / "design" / "poses.json").read_text())
    names = poses["stations"]
    for kind, view, size, scale, centre, with_arm in (("rack.png", (-1.0, -1.15, 0.75), (1500, 1150), 118, None, False), ("arm-at-rack.png", (-0.35, -1.5, 0.75), (1700, 1150), 215, None, True)):
        pts = []
        s = Scene(size, view, poses["look_rack"] if not with_arm else poses["look_arm"], scale)
        for i, n in enumerate(names):
            t = np.array(poses["seat"][n])
            put = lambda sh, t=t: mesh(sh).transform(t, inplace=False)        # noqa: E731
            for m, col in [(rack.plate(), "ice"), (rack.foot(), "white")] + ([(k, "yellow") for k in rack.keys()] if i else []):
                s.add(put(m), col)
            if not (with_arm and n == poses["held"]):
                for m, col in tool(n, 0):
                    s.add(put(m), col)
            pts.append(t)
        if with_arm:
            t = np.array(poses["wrist"])
            for m, col in arm_side(0) + tool(poses["held"], 0):
                s.add(mesh(m).transform(t, inplace=False), col)
            for f, t, col in poses["arm"]:
                s.add(pv.read(ROOT / "sim" / "so100" / "assets" / f).scale(1000 if poses["metres"] else 1, inplace=False).transform(np.array(t), inplace=False), "motor" if "Motor" in f else "arm", angle=40)
        s.fit()
        save(s.image(), kind)


JOBS = {"tools": tools_picture, "exploded": exploded, "section": section, "rack": rack_picture}
if __name__ == "__main__":
    for j in sys.argv[1:] or JOBS:
        JOBS[j]()
