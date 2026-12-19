# -*- coding: utf-8 -*-
"""{발푸르기스의 밤} 형상 전용 이펙트 (2) — 엄숙한 애도(유리 탄환 · 나비) · 사랑과 증오(마법소녀)."""

import math
import random

from nhc_data import *

WP_PINK = "#FF8FC8"
WP_PINK_L = "#FFD3EA"
GL_W, GL_B = "#F4F4F4", "#0B0D14"


class WalpurgisFx2Mixin:
    # ---------------- 엄숙한 애도/D ----------------
    def _wp_gun(self, sx, sy, tx, ty, side, dur):
        cv = self.canvas
        ang = math.atan2(ty - sy, tx - sx)
        ox, oy = sx + (-38 if side == "L" else 38), sy - 24
        fill, edge = (GL_W, GL_B) if side == "L" else (GL_B, GL_W)
        bx, by = ox + math.cos(ang) * 40, oy + math.sin(ang) * 40
        gx, gy = ox - math.sin(ang) * -14, oy + math.cos(ang) * 14
        items = [cv.create_line(ox, oy, bx, by, fill=edge, width=14, capstyle="round", tags="fx"),
                 cv.create_line(ox, oy, bx, by, fill=fill, width=9, capstyle="round", tags="fx"),
                 cv.create_line(ox, oy, gx, gy, fill=fill, width=9, capstyle="round", tags="fx")]
        self.add_fx(items, dur)
        return bx, by

    def _wp_glass(self, mx, my, tx, ty, side):
        cv = self.canvas
        fill, edge = (GL_W, GL_B) if side == "L" else (GL_B, GL_W)
        tx += random.uniform(-26, 26)
        ty += random.uniform(-26, 26)
        ang = math.atan2(ty - my, tx - mx)
        flash = cv.create_oval(mx - 9, my - 9, mx + 9, my + 9, fill=edge, outline=fill, tags="fx")
        self.add_fx([flash], 0.07)
        poly = cv.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, fill=fill, outline=edge, width=2, tags="fx")

        def up(p, e):
            x, y = mx + (tx - mx) * p, my + (ty - my) * p
            c, s = math.cos(ang), math.sin(ang)
            cv.coords(poly, x + c * 16, y + s * 16, x - s * 4, y + c * 4, x - c * 14, y - s * 14, x + s * 4, y - c * 4)
        self.add_fx([poly], 0.13, up)

        def land():
            sp = cv.create_oval(tx - 5, ty - 5, tx + 5, ty + 5, fill=fill, outline=edge, width=2, tags="fx")
            self.add_fx([sp], 0.14, lambda p, e: cv.coords(sp, tx - 5 - 8 * p, ty - 5 - 8 * p,
                                                           tx + 5 + 8 * p, ty + 5 + 8 * p))
        self.root.after(120, land)

    def _wp_volley(self, u, tg, seq):
        """seq: [(지연 초, 'L'|'R'|'B')]. 마지막 탄이 닿을 때의 ms 를 돌려준다."""
        sx, sy = self.center_of(u.id)
        tx, ty = self.center_of(tg.id)
        end = max(d for d, _ in seq)
        pos = {side: self._wp_gun(sx, sy, tx, ty, side, end + 0.3) for side in ("L", "R")}
        for d, hands in seq:
            for side in (("L", "R") if hands == "B" else (hands,)):
                mx, my = pos[side]
                self.root.after(int(d * 1000), lambda mx=mx, my=my, sd=side: self._wp_glass(mx, my, tx, ty, sd))
        self.root.after(int(end * 1000) + 120, lambda: self.fx_flash(tg.id, GL_W, "gray25"))
        return int(end * 1000) + 130

    def fx_wp_mourn(self, u, k, i, tg):
        if k == "wp_mourn_1":                      # 쌍권총 2회
            return self._wp_volley(u, tg, [(0, "B"), (0.2, "B")])
        if k == "wp_mourn_2":                      # 권총 8회 난사 + 반대 권총 1발
            return self._wp_volley(u, tg, [(j * 0.06, "L") for j in range(8)] + [(0.06 * 8 + 0.12, "R")])
        if i == 0:                                 # 스킬 3 — 1타: 한 발
            return self._wp_volley(u, tg, [(0, "L")])
        if i in (1, 2):                            # 2~3타: 쌍권총 12발 (타당 6발)
            return self._wp_volley(u, tg, [(j * 0.05, "LR"[j % 2]) for j in range(6)])
        self.fx_slash(tg.id, 1, WP_WING)           # 4타: 가격 + 나비
        self.root.after(120, lambda: self.wp_fx_butterflies(tg))
        return 280

    def wp_fx_butterflies(self, target):
        """검정·하양 나비가 대상에게서 날아오른다 (스킬 4타 · 나비 발동 때 공통)."""
        cv = self.canvas
        cx, cy = self.center_of(target.id)
        flock = []
        for n in range(9):
            side, edge = (GL_W, GL_B) if n % 2 == 0 else (GL_B, GL_W)
            wl = cv.create_polygon(0, 0, 0, 0, 0, 0, fill=side, outline=edge, width=1, tags="fx")
            wr = cv.create_polygon(0, 0, 0, 0, 0, 0, fill=side, outline=edge, width=1, tags="fx")
            flock.append((wl, wr, random.uniform(-1.1, 1.1) - math.pi / 2, random.uniform(70, 150),
                          random.uniform(0, 6), side, edge))

        def up(p, e):
            fade = max(0.0, (p - 0.7) / 0.3)
            for wl, wr, ang, dist, ph, side, edge in flock:
                d = dist * p
                x = cx + math.cos(ang) * d + math.sin(p * 9 + ph) * 8
                y = cy + math.sin(ang) * d - 30 * p
                f = 0.35 + 0.65 * abs(math.cos(p * 26 + ph))
                s = 15 * (1 - 0.3 * p)
                cv.coords(wl, x, y, x - s * f, y - s * 0.9, x - s * 0.9 * f, y + s * 0.6)
                cv.coords(wr, x, y, x + s * f, y - s * 0.9, x + s * 0.9 * f, y + s * 0.6)
                for w in (wl, wr):
                    cv.itemconfig(w, fill=lerp_color(side, BG, fade), outline=lerp_color(edge, BG, fade))
        self.add_fx([w for f in flock for w in f[:2]], 0.95, up)

    # ---------------- 사랑과 증오의 이름으로/D ----------------
    def _wp_pal(self, u):
        if u.wp.get("queen"):
            return dict(main=WP_PINK, dark="#12081A", sky=WP_SKY, light=WP_PINK_L, queen=True)
        return dict(main=WP_PINK, dark=WP_PINK_L, sky=WP_SKY, light="#FFFFFF", queen=False)

    def fx_wp_love(self, u, k, tl):
        pal = self._wp_pal(u)
        if k.endswith("_1"):
            return self._wp_love_star(u, tl[0], pal)
        if k.endswith("_2"):
            return self._wp_love_circle(tl[0], pal)
        return self._wp_love_heart(u, tl, pal)

    def _wp_love_star(self, u, tg, pal):
        cv = self.canvas
        sx, sy = self.center_of(u.id)
        tx, ty = self.center_of(tg.id)
        self._wp_swing(sx + 20, sy - 6, 78, -175, -20, 0.28, pal["main"], 5, pal["light"], pal["sky"],
                       16, 18, hit_at=0.9)

        def launch():
            star = cv.create_polygon(*([sx, sy] * 10), fill=pal["light"], outline=pal["main"], width=3, tags="fx")
            tr = cv.create_line(sx, sy, sx, sy, fill=pal["sky"], width=6, capstyle="round", tags="fx")

            def pos(q):
                return sx + (tx - sx) * q, sy + (ty - sy) * q - math.sin(q * math.pi) * 50

            def up(p, e):
                x, y = pos(p)
                cv.coords(star, *self._wp_star(x, y, 20 * (1 - 0.5 * max(0, p - 0.85) / 0.15), p * 9))
                x0, y0 = pos(max(0.0, p - 0.3))
                cv.coords(tr, x0, y0, x, y)
                cv.itemconfig(tr, fill=lerp_color(pal["sky"], BG, p * 0.6))
            self.add_fx([star, tr], 0.4, up)
            self.root.after(380, lambda: (
                self._wp_impact(tg.id, [pal["main"], pal["sky"], pal["light"]], 0.3, 85),
                self.fx_particles(tg.id, pal["light"], n=14, spread=120, dur=0.6, size=3)))
        self.root.after(250, launch)
        return 650

    def _wp_circle_items(self, n_ticks=10):
        cv = self.canvas
        o1 = cv.create_oval(0, 0, 0, 0, outline="", width=3, tags="fx")
        o2 = cv.create_oval(0, 0, 0, 0, outline="", width=2, tags="fx")
        return o1, o2, [cv.create_line(0, 0, 0, 0, width=3, tags="fx") for _ in range(n_ticks)]

    def _wp_circle_update(self, o1, o2, ticks, cx, cy, r, rot, c1, c2, sq=1.0):
        cv = self.canvas
        cv.coords(o1, cx - r, cy - r * sq, cx + r, cy + r * sq)
        cv.coords(o2, cx - r * 0.72, cy - r * 0.72 * sq, cx + r * 0.72, cy + r * 0.72 * sq)
        cv.itemconfig(o1, outline=c1)
        cv.itemconfig(o2, outline=c2)
        n = len(ticks)
        for j, t in enumerate(ticks):
            a = rot + math.tau * j / n
            cv.coords(t, cx + math.cos(a) * r * 0.72, cy + math.sin(a) * r * 0.72 * sq,
                      cx + math.cos(a) * r, cy + math.sin(a) * r * sq)
            cv.itemconfig(t, fill=c2)

    def _wp_love_circle(self, tg, pal):
        cv = self.canvas
        cx, cy = self.center_of(tg.id)
        wx, wy = cx - 170, cy + 30
        self._wp_swing(cx - 120, cy - 140, 150, -100, 38, 0.3, pal["main"], 5, pal["light"], pal["sky"],
                       16, 20, hit_at=0.65,
                       on_hit=lambda: self._wp_impact(tg.id, [pal["main"], pal["light"]], 0.2, 70))

        def charge():
            wand = cv.create_line(wx, wy, cx - 30, cy, fill=pal["sky"], width=8, capstyle="round", tags="fx")
            wand2 = cv.create_line(wx, wy, cx - 30, cy, fill=pal["main"], width=4, capstyle="round", tags="fx")
            o1, o2, ticks = self._wp_circle_items()

            def up(p, e):
                if p < 0.72:
                    q = p / 0.72
                    r = 20 + 60 * q + 4 * math.sin(p * 40)
                    c1, c2 = pal["main"], pal["sky"]
                else:
                    q = (p - 0.72) / 0.28
                    r = 80 + 80 * q
                    c1, c2 = lerp_color(pal["light"], BG, q), lerp_color(pal["sky"], BG, q)
                    cv.itemconfig(wand, fill=lerp_color(pal["sky"], BG, q))
                    cv.itemconfig(wand2, fill=lerp_color(pal["main"], BG, q))
                self._wp_circle_update(o1, o2, ticks, cx, cy, r, p * 8, c1, c2, 0.6)
            self.add_fx([wand, wand2, o1, o2] + ticks, 0.9, up)
            self.root.after(650, lambda: (
                self._wp_impact(tg.id, [pal["light"], pal["main"], pal["sky"]], 0.5, 140),
                self.fx_particles(tg.id, pal["sky"], n=24, spread=170, dur=0.7, size=4)))
        self.root.after(380, charge)
        return 380 + 650

    def _wp_heart_pts(self, cx, cy, r, steps=48):
        pts = []
        for j in range(steps):
            t = math.tau * j / steps
            x = 16 * math.sin(t) ** 3
            y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts += [cx + x * max(r, 0.5) / 16, cy + y * max(r, 0.5) / 16]
        return pts

    def _wp_love_heart(self, u, tl, pal):
        """거대한 하트 마법진이 앞에 생기고, 거기서 빔이 4초간 나간다."""
        cv = self.canvas
        sx, sy = self.center_of(u.id)
        mx = sum(self.center_of(t.id)[0] for t in tl) / len(tl)
        my = sum(self.center_of(t.id)[1] for t in tl) / len(tl)
        hx, hy = sx + (mx - sx) * 0.45, sy + (my - sy) * 0.45 - 20
        R, total, beam_dur, start = 120, 5.0, 4.0, 0.55
        fill = cv.create_polygon(*self._wp_heart_pts(hx, hy, 1), fill=pal["dark"], outline="",
                                 stipple="gray50", tags="fx")
        h1 = cv.create_polygon(*self._wp_heart_pts(hx, hy, 1), fill="", outline=pal["main"], width=6, tags="fx")
        h2 = cv.create_polygon(*self._wp_heart_pts(hx, hy, 1), fill="", outline=pal["sky"], width=3, tags="fx")
        o1, o2, ticks = self._wp_circle_items(14)

        def up(p, e):
            t = p * total
            g = min(1.0, t / 0.5)
            g = g * g * (3 - 2 * g)
            out = max(0.0, (t - (total - 0.4)) / 0.4)
            r = R * g * (1 + 0.04 * math.sin(t * 9))
            cv.coords(fill, *self._wp_heart_pts(hx, hy, r))
            cv.coords(h1, *self._wp_heart_pts(hx, hy, r))
            cv.coords(h2, *self._wp_heart_pts(hx, hy, r * 0.74))
            cv.itemconfig(h1, outline=lerp_color(pal["main"], BG, out))
            cv.itemconfig(h2, outline=lerp_color(pal["sky"], BG, out))
            cv.itemconfig(fill, fill=lerp_color(pal["dark"], BG, out))
            self._wp_circle_update(o1, o2, ticks, hx, hy - 6, max(r, 1) * 1.3, t * 1.6,
                                   lerp_color(pal["main"], BG, out), lerp_color(pal["sky"], BG, out), 0.95)
        self.add_fx([fill, h1, h2, o1, o2] + ticks, total, up)

        outer = pal["dark"] if pal["queen"] else pal["sky"]
        core = pal["sky"] if pal["queen"] else WHITE
        layers = ((50, outer), (28, pal["main"]), (12, core))

        def beams():
            for tg in tl:
                tx, ty = self.center_of(tg.id)
                ang = math.atan2(ty - hy, tx - hx)
                ex, ey = tx + math.cos(ang) * 40, ty + math.sin(ang) * 40
                bs = [cv.create_line(hx, hy, hx, hy, fill=c, width=w, capstyle="round", tags="fx")
                      for w, c in layers]

                def up(p, e, bs=bs, ex=ex, ey=ey):
                    grow = min(1.0, p / 0.06)
                    x, y = hx + (ex - hx) * grow, hy + (ey - hy) * grow
                    pulse = 1 + 0.18 * math.sin(p * beam_dur * 22)
                    f = max(0.0, (p - 0.9) / 0.1)
                    for it, (w, c) in zip(bs, layers):
                        cv.coords(it, hx, hy, x, y)
                        cv.itemconfig(it, width=max(1, w * pulse * (1 - f)), fill=lerp_color(c, BG, f))
                self.add_fx(bs, beam_dur, up)
                for k in range(0, int(beam_dur * 1000), 260):
                    self.root.after(k, lambda t=tg: (
                        self.fx_particles(t.id, pal["main"], n=7, spread=100, dur=0.45, size=3),
                        self.fx_particles(t.id, pal["sky"], n=4, spread=130, dur=0.45, size=3),
                        self.shakes.__setitem__(t.id, max(self.shakes.get(t.id, 0), 0.12))))
        self.root.after(int(start * 1000), beams)
        dmg_ms = int((start + 0.5) * 1000)
        return dmg_ms, int((start + beam_dur) * 1000) - dmg_ms + 100
