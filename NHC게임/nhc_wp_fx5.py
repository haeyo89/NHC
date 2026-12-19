# -*- coding: utf-8 -*-
"""{발푸르기스의 밤} 형상 전용 이펙트 (5) — 쐐기사무소 해결사 N / C (마상창).
창은 손잡이 2/3 · 날 1/3 의 길고 큰 날을 가진 마상창이다. 기본 색은 노랑/하양, N 은 핑크빛, C 는 반짝임을 더한다.
연이 발동하면 반대쪽 해결사가 합공한다. wp_fx 에서 fx_wp_wedge() 로 들어온다 (피해 ms, 그 뒤 기다릴 ms)."""

import math
import random

from nhc_data import *


class WalpurgisFx5Mixin:
    def _sp_pal(self, isn):
        return dict(core="#FFFFFF", mid="#FFE680", edge="#F5B800", glow="#FFF6B0", w=1.0, strong=False,
                    tint=WP_WEDGE_N if isn else WP_WEDGE_C, n=isn)

    @staticmethod
    def _sp_kf(kf, p):
        for (t0, q0), (t1, q1) in zip(kf, kf[1:]):
            if p <= t1:
                f = 0.0 if t1 == t0 else (p - t0) / (t1 - t0)
                f = f * f * (3 - 2 * f)
                return q0 + (q1 - q0) * f
        return kf[-1][1]

    # ---------------- 창 ----------------
    def _sp_wpn(self, pal, pose, dur, delay=0.0):
        """pose(p) → (끝 x, 끝 y, 각도 rad, 크기) 또는 None. 창은 손잡이 2/3 · 날 1/3."""
        cv = self.canvas

        def go():
            grip = cv.create_line(0, 0, 0, 0, fill=pal.get("grip", "#B58A00"), width=8, capstyle="round", tags="fx")
            shaft = cv.create_line(0, 0, 0, 0, fill=pal.get("shaft", "#FFF3C4"), width=5, capstyle="round", tags="fx")
            blade = cv.create_polygon(0, 0, 0, 0, 0, 0, fill=pal["mid"], outline=pal["tint"], width=3, tags="fx")
            vein = cv.create_line(0, 0, 0, 0, fill=pal["core"], width=2, tags="fx")
            items = [grip, shaft, blade, vein]

            def up(p, e):
                ps = pose(p)
                if ps is None:
                    for it in items:
                        cv.coords(it, 0, 0, 0, 0)
                    return
                tx, ty, a, s = ps
                c, sn = math.cos(a), math.sin(a)
                nx, ny = -sn, c
                L = 190 * s
                bl = L / 3.0
                w = 15 * s * pal.get("bw", 1.0)
                tp = pal.get("tip", 0.42)
                bx, by = tx - c * bl, ty - sn * bl
                ex, ey = tx - c * L, ty - sn * L

                def pt(d, o):
                    return tx - c * d + nx * o, ty - sn * d + ny * o
                cv.coords(blade, tx, ty, *pt(bl * tp, w), *pt(bl, w * 0.5), *pt(bl, -w * 0.5), *pt(bl * tp, -w))
                cv.coords(vein, tx - c * 4, ty - sn * 4, bx, by)
                cv.coords(shaft, bx, by, ex, ey)
                cv.coords(grip, ex, ey, tx - c * (L * 0.68), ty - sn * (L * 0.68))
                f = max(0.0, (p - 0.86) / 0.14)
                if f > 0:
                    cv.itemconfig(grip, fill=lerp_color(pal.get("grip", "#B58A00"), BG, f))
                    cv.itemconfig(shaft, fill=lerp_color(pal.get("shaft", "#FFF3C4"), BG, f))
                    cv.itemconfig(blade, fill=lerp_color(pal["mid"], BG, f), outline=lerp_color(pal["tint"], BG, f))
                    cv.itemconfig(vein, fill=lerp_color(pal["core"], BG, f))
            self.add_fx(items, dur, up)
        if delay:
            self.root.after(int(delay * 1000), go)
        else:
            go()

    def _sp_stars(self, x, y, pal, n=8, spread=70, dur=0.6):
        """반짝임 — 네 꼭지 별이 깜박이며 사라진다."""
        cv = self.canvas
        items = []
        for _ in range(n):
            ox, oy = random.uniform(-spread, spread), random.uniform(-spread * 0.8, spread * 0.8)
            items.append((cv.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                                            fill=random.choice((pal["core"], pal["tint"], pal["mid"])),
                                            outline="", tags="fx"), ox, oy, random.uniform(5, 11), random.random() * 6))

        def up(p, e):
            for it, ox, oy, r, ph in items:
                k = max(0.0, math.sin(math.pi * p + math.sin(p * 14 + ph) * 0.6)) * r
                cx, cy = x + ox, y + oy - 10 * p
                m = k * 0.28
                cv.coords(it, cx, cy - k, cx + m, cy - m, cx + k, cy, cx + m, cy + m,
                          cx, cy + k, cx - m, cy + m, cx - k, cy, cx - m, cy - m)
        self.add_fx([i[0] for i in items], dur, up)

    def _sp_hit(self, tid, pal, size=1.0):
        cx, cy = self.center_of(tid)
        self._dw_hit(tid, pal, size)
        if pal["n"]:
            self._wp_ring(cx, cy, 8, 62 * size, pal["tint"], 0.4, 3)
            self.fx_particles(tid, pal["tint"], n=int(6 * size) + 3, spread=80 * size, dur=0.55, size=3)
        else:
            self._sp_stars(cx, cy, pal, int(7 * size) + 3, 62 * size, 0.7)

    # ---------------- 동작 ----------------
    def _sp_origin(self, u, dy=0):
        sx, sy = self.center_of(u.id)
        return sx + 18, sy - 24 + dy

    def _sp_thrust(self, ox, oy, tid, pal, delay, dur, kf, depth=1.0, size=1.0, hit=True, tx_off=(0, 0)):
        """ox,oy 에서 대상으로 찌른다. kf=(시각, 앞으로 뻗은 정도) 키프레임 — 음수는 뒤로 뺀 것. 피해 시각(초)을 돌려준다."""
        tx, ty = self.center_of(tid)
        tx += tx_off[0]
        ty += tx_off[1]
        a = math.atan2(ty - oy, tx - ox)
        dist = math.hypot(tx - ox, ty - oy)
        d0 = 70.0
        dT = dist + 8 - (1.0 - depth) * 60 if depth <= 1 else dist + 8 + (depth - 1.0) * 55
        c, s = math.cos(a), math.sin(a)
        peak_t = max(kf, key=lambda k: k[1])[0]

        def pose(p):
            q = self._sp_kf(kf, p)
            d = d0 + q * (dT - d0)
            return ox + c * d, oy + s * d, a, 1.0
        self._sp_wpn(pal, pose, dur, delay)
        t_hit = delay + dur * peak_t
        self._sp_streak(ox + c * d0, oy + s * d0, tx + c * 20, ty + s * 20, pal, t_hit - dur * 0.22, dur * 0.3)
        if hit:
            self.root.after(int(max(0, t_hit) * 1000), lambda: self._sp_hit(tid, pal, size))
        return t_hit

    def _sp_streak(self, x1, y1, x2, y2, pal, delay, dur=0.14, w=6):
        self._dw_streak(x1, y1, x2, y2, pal, dur, max(0.0, delay), w)

    def _sp_spin(self, ox, oy, pal, delay, dur, turns=3.0):
        a0 = random.uniform(0, math.tau)

        def pose(p):
            a = a0 + math.tau * turns * p
            return ox + math.cos(a) * 95, oy + math.sin(a) * 95, a, 1.0
        self._sp_wpn(pal, pose, dur, delay)
        self._sp_ring_trail(ox, oy, pal, delay, dur)

    def _sp_ring_trail(self, x, y, pal, delay, dur):
        cv = self.canvas

        def go():
            o = cv.create_oval(0, 0, 0, 0, outline=pal["tint"], width=3, tags="fx")

            def up(p, e):
                r = 60 + 50 * p
                cv.coords(o, x - r, y - r * 0.7, x + r, y + r * 0.7)
                cv.itemconfig(o, outline=lerp_color(pal["tint"], BG, p))
            self.add_fx([o], dur + 0.1, up)
        self.root.after(int(delay * 1000), go)

    def _sp_swing(self, ox, oy, tid, pal, delay, dur, sweep, mirror=False, size=0.9):
        """창을 크게 휘두른다 (sweep: 시작각 → 끝각 상대 라디안). 피해 시각(초)."""
        tx, ty = self.center_of(tid)
        a = math.atan2(ty - oy, tx - ox)
        R = math.hypot(tx - ox, ty - oy) + 5
        s0, s1 = sweep if not mirror else (-sweep[0], -sweep[1])

        def pose(p):
            ph = a + s0 + (s1 - s0) * (p if p < 1 else 1)
            return ox + math.cos(ph) * R, oy + math.sin(ph) * R, ph, 1.0
        self._sp_wpn(pal, pose, dur, delay)
        t_hit = delay + dur * 0.5
        xs = [ox + math.cos(a + s0 + (s1 - s0) * f) * R for f in (0.15, 0.85)]
        ys = [oy + math.sin(a + s0 + (s1 - s0) * f) * R for f in (0.15, 0.85)]
        self._sp_streak(xs[0], ys[0], xs[1], ys[1], pal, delay + dur * 0.15, dur * 0.6, 9)
        self.root.after(int(t_hit * 1000), lambda: self._sp_hit(tid, pal, size))
        return t_hit

    def _sp_after(self, x1, y1, x2, y2, pal, delay, dur=0.9):
        """대각선 베기의 잔상 — 선이 그어지고 천천히 사라진다."""
        cv = self.canvas

        def go():
            lines = []
            for col, wd, off in ((pal["tint"], 20, 0), (pal["mid"], 11, 0), (pal["core"], 5, 0)):
                lines.append((cv.create_line(x1, y1, x1, y1, fill=col, width=wd, capstyle="round", tags="fx"), col))

            def up(p, e):
                g = min(1.0, p / 0.18)
                f = max(0.0, (p - 0.3) / 0.7)
                hx, hy = x1 + (x2 - x1) * g, y1 + (y2 - y1) * g
                for it, col in lines:
                    cv.coords(it, x1, y1, hx, hy)
                    cv.itemconfig(it, fill=lerp_color(col, BG, f))
            self.add_fx([l[0] for l in lines], dur, up)
        if delay:
            self.root.after(int(delay * 1000), go)
        else:
            go()

    def _sp_slash(self, u_origin, tid, pal, delay, dur=0.3, mirror=False):
        """검처럼 대각선으로 베며 잔상을 남긴다. 피해 시각(초)."""
        tx, ty = self.center_of(tid)
        sg = -1 if mirror else 1
        x1, y1 = tx + sg * 190, ty - 160
        x2, y2 = tx - sg * 190, ty + 160
        a0 = math.atan2(y2 - y1, x2 - x1)

        def pose(p):
            q = min(1.0, p / 0.8)
            q = q * q * (3 - 2 * q)
            return x1 + (x2 - x1) * q, y1 + (y2 - y1) * q, a0 + sg * (1.1 - 2.0 * q) + math.pi * 0.0, 1.0
        self._sp_wpn(pal, pose, dur + 0.15, delay)
        self._sp_after(x1, y1, x2, y2, pal, delay + dur * 0.25)
        t_hit = delay + dur * 0.5
        self.root.after(int(t_hit * 1000), lambda: self._sp_hit(tid, pal, 1.6))
        return t_hit

    # ---------------- 진입점 ----------------
    def fx_wp_wedge_assist(self, s, tg):
        """연: 새벽에 등을 맞대고 — 쐐기사무소 해결사가 가세해 한 번 찌른다."""
        pal = self._sp_pal(s.aspect_id == "wp_wedge_n")
        ox, oy = self._sp_origin(s)
        self._sp_thrust(ox, oy, tg.id, pal, 0.0, 0.3, [(0, 0), (0.45, 1.0), (1, 0)], 1.0, 0.9)

    def fx_wp_wedge(self, u, sk, h, i, total, tl):
        k = sk["kind"]
        isn = k.startswith("wp_wn_")
        slot = k[-1]
        pal = self._sp_pal(isn)
        tg = tl[0]
        ox, oy = self._sp_origin(u)
        pt = self.wp_wedge_partner(u)
        ren = bool(u.wp.get("fx_ren") and pt is not None and pt.alive)
        px, py = self._sp_origin(pt, 30) if pt is not None else (ox, oy)
        ppal = self._sp_pal(pt.aspect_id == "wp_wedge_n") if pt is not None else pal
        last = i == total - 1
        if slot == "1":                                     # 한 번 찌르고, 잠시 뒤 더 깊게
            self._sp_thrust(ox, oy, tg.id, pal, 0.0, 0.26, [(0, 0), (0.4, 1.0), (1, 0)], 0.75, 0.6)
            ms = self._sp_thrust(ox, oy, tg.id, pal, 0.5, 0.36, [(0, 0), (0.18, -0.3), (0.5, 1.0), (1, 0)], 1.25, 1.2)
            if ren:                                         # 합공 — 한 번 더 찌른다
                self._sp_thrust(px, py, tg.id, ppal, ms + 0.12, 0.3, [(0, 0), (0.4, 1.0), (1, 0)], 1.15, 1.0)
                return int(ms * 1000), 520
            return int(ms * 1000), 120
        if slot == "2":                                     # 빠르게 한 바퀴 → 찌르기 → 뒤로 뺐다가 깊게
            self._sp_spin(ox, oy, pal, 0.0, 0.24, 3.0)
            self._sp_thrust(ox, oy, tg.id, pal, 0.27, 0.2, [(0, 0), (0.45, 1.0), (1, 0)], 0.8, 0.7)
            if ren:
                self._sp_thrust(px, py, tg.id, ppal, 0.27, 0.2, [(0, 0), (0.45, 1.0), (1, 0)], 0.8, 0.7)
            kf = [(0, 0), (0.32, -0.55), (0.5, -0.55), (0.6, 1.0), (1, 0)]
            ms = self._sp_thrust(ox, oy, tg.id, pal, 0.55, 0.46, kf, 1.3, 1.7)
            if ren:
                self._sp_thrust(px, py, tg.id, ppal, 0.55, 0.46, kf, 1.3, 1.4)
            return int(ms * 1000), 240
        if slot == "3":
            mid = total - 2
            if i == 0:                                      # 찌르고 뺀다
                ms = self._sp_thrust(ox, oy, tg.id, pal, 0.0, 0.3, [(0, 0), (0.4, 1.0), (0.6, 1.0), (1, -0.2)], 1.0, 1.0)
                if ren:
                    self._sp_thrust(px, py, tg.id, ppal, 0.0, 0.3, [(0, 0), (0.4, 1.0), (0.6, 1.0), (1, -0.2)], 1.0, 0.8)
                return int(ms * 1000), 90
            if not last:                                    # 휘두르기
                ms = 0
                arcs = 2 if i == 1 else 1
                for n in range(arcs):
                    sgn = (i + n) % 2 == 0
                    sweep = (-0.9, 0.9) if sgn else (0.9, -0.9)
                    ms = self._sp_swing(ox, oy, tg.id, pal, n * 0.2, 0.26, sweep, False, 0.85)
                    if ren:
                        self._sp_swing(px, py, tg.id, ppal, n * 0.2, 0.26, sweep, True, 0.7)
                return int(ms * 1000), 80 + (arcs - 1) * 200
            self._sp_swing(ox, oy, tg.id, pal, 0.0, 0.24, (-0.9, 0.9), False, 0.8)       # 마지막 — 휘두른 뒤 대각선 베기
            if ren:
                self._sp_swing(px, py, tg.id, ppal, 0.0, 0.24, (-0.9, 0.9), True, 0.7)
            ms = self._sp_slash((ox, oy), tg.id, pal, 0.3, 0.32)
            if ren:
                self._sp_slash((px, py), tg.id, ppal, 0.3, 0.32, mirror=True)           # 반대 대각선 — X 자 잔상
            return int(ms * 1000), 520
        # 특수 스킬 — 빠르고 확실한 3연 찌르기
        kf = [(0, 0), (0.4, 1.0), (1, 0)]
        if not last:
            ms = self._sp_thrust(ox, oy, tg.id, pal, 0.0, 0.2, kf, 1.0, 0.9)
            return int(ms * 1000), 30
        ms = self._sp_thrust(ox, oy, tg.id, pal, 0.0, 0.42, [(0, 0), (0.25, -0.4), (0.5, 1.0), (1, 0)], 1.3, 1.8)
        if ren:
            self._sp_thrust(px, py, tg.id, ppal, 0.05, 0.42, [(0, 0), (0.25, -0.4), (0.5, 1.0), (1, 0)], 1.3, 1.4)
        return int(ms * 1000), 260
