# -*- coding: utf-8 -*-
"""enlxmffldis/D 전용 이펙트 — 뒤틀린 대검 휘두름 · 막고 튕겨내기 · 부식."""
import math
import random

from nhc_data import *


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class DisFxMixin:
    # ---------------- 공통: 뒤틀린 대검 ----------------
    def _dis_sword_new(self, edge_color=None):
        cv = self.canvas
        return [cv.create_polygon(0, 0, 0, 0, 0, 0, fill=DIS_BLACK, outline=DIS_C, width=2, tags="fx"),
                cv.create_line(0, 0, 0, 0, fill=edge_color or DIS_SKY, width=2, tags="fx"),
                cv.create_polygon(0, 0, 0, 0, 0, 0, fill=DIS_NAVY, outline=DIS_C, width=2, tags="fx"),
                cv.create_line(0, 0, 0, 0, fill="#101B4A", width=7, capstyle="round", tags="fx")]

    def _dis_sword_set(self, its, px, py, ang, L=170.0):
        """손잡이 (px, py) 에서 ang(라디안, 0=오른쪽, π/2=아래) 방향으로 뻗은 지그재그 대검."""
        cv = self.canvas
        dx, dy = math.cos(ang), math.sin(ang)
        nx, ny = -dy, dx
        hw = [16, 12, 19, 11, 16, 8, 1]
        left, right, mid = [], [], []
        for k in range(7):
            t = 16 + (L - 16) * k / 6.0
            zig = 4 if k % 2 else -4
            cx, cy = px + dx * t, py + dy * t
            left.append((cx + nx * (-hw[k] + zig), cy + ny * (-hw[k] + zig)))
            right.append((cx + nx * (hw[k] + zig), cy + ny * (hw[k] + zig)))
            mid.append((cx + nx * zig * 0.3, cy + ny * zig * 0.3))
        cv.coords(its[0], *[c for pt in left + right[::-1] for c in pt])
        cv.coords(its[1], *[c for pt in mid for c in pt])
        gx, gy = px + dx * 14, py + dy * 14
        cv.coords(its[2], gx + nx * 26, gy + ny * 26, gx + nx * 20 - dx * 10, gy + ny * 20 - dy * 10,
                  gx - nx * 20 - dx * 10, gy - ny * 20 - dy * 10, gx - nx * 26, gy - ny * 26,
                  gx + dx * 7, gy + dy * 7)
        cv.coords(its[3], px - dx * 36, py - dy * 36, px + dx * 14, py + dy * 14)

    def _dis_ring(self, x, y, r0, r1, color, dur=0.35, width=3, delay=0.0):
        self._hx_ring(x, y, r0, r1, color, dur, width, delay)

    # ---------------- 의지의 검 — 뒤틀린 대검 휘두름 ----------------
    def fx_dis_blade(self, u, t, i, total):
        cv = self.canvas
        tx, ty = self.center_of(t.id)
        last = i == total - 1
        side = -1 if i % 2 == 0 else 1
        px, py = tx + side * 95, ty - 100
        if last:
            px, py = tx + 20, ty - 150
        dur = 0.36
        its = self._dis_sword_new(DIS_COR if last else DIS_SKY)
        trail = cv.create_line(0, 0, 0, 0, fill=DIS_C, width=4, smooth=True, tags="fx")
        pts = []

        def ang_of(p):
            if last:
                return math.radians(-100 + 190 * _ease(p))
            a = math.radians(-70 + 150 * _ease(p))
            return a if side < 0 else math.pi - a

        def up(p, e):
            a = ang_of(p)
            self._dis_sword_set(its, px, py, a)
            pts.append((px + math.cos(a) * 160, py + math.sin(a) * 160))
            seg = pts[-8:]
            if len(seg) >= 2:
                cv.coords(trail, *[c for pt in seg for c in pt])
            if p > 0.85:
                for it in its + [trail]:
                    cv.itemconfig(it, state="hidden")
        up(0, None)
        self.add_fx(its + [trail], dur + 0.05, up)

        def impact():
            self.shakes[t.id] = max(self.shakes.get(t.id, 0), 0.3)
            self.fx_flash(t.id, DIS_SKY, "gray25")
            self._hx_burst(tx, ty, DIS_C, 12, 80, 3, 0.4)
            self._hx_burst(tx, ty, DIS_NAVY, 8, 60, 4, 0.4)
            self._dis_ring(tx, ty, 6, 54, DIS_SKY, 0.3, 3)
            self.render()
        self.root.after(int(dur * 0.55 * 1000), impact)
        return int(dur * 0.55 * 1000)

    # ---------------- 도시의 의지 — 대검으로 막고 있다가 튕겨내듯 휘두름 ----------------
    def fx_dis_guard_swing(self, u, t):
        cv = self.canvas
        sx, sy = self.center_of(u.id)
        tx, ty = self.center_of(t.id)
        d = 1 if tx >= sx else -1
        its = self._dis_sword_new()
        hx0, hy0 = sx + d * 58, sy + 34
        hold, swing = 0.55, 0.3
        dur = hold + swing + 0.1
        halo = cv.create_arc(hx0 - 60, hy0 - 170, hx0 + 60, hy0 - 30, start=0, extent=359,
                             outline=DIS_C, style="arc", width=3, tags="fx")

        def up(p, e):
            t_ = p * dur
            if t_ < hold:
                a = -math.pi / 2 + 0.05 * math.sin(t_ * 50) * (1 if d > 0 else -1)
                px, py = hx0, hy0
                if random.random() < 0.35:
                    self._hx_burst(hx0 + random.uniform(-14, 14), hy0 - random.uniform(60, 130),
                                   random.choice((DIS_SKY, DIS_C)), 3, 36, 2, 0.2)
                cv.itemconfig(halo, outline=lerp_color(DIS_C, DIS_BLACK, 0.5 + 0.4 * math.sin(t_ * 30)))
            else:
                f = _ease((t_ - hold) / swing)
                a0 = -math.pi / 2
                a = a0 + (math.radians(25) - a0) * f
                px, py = hx0 + (tx - sx) * 0.35 * f, hy0 + (ty - sy) * 0.35 * f
                cv.itemconfig(halo, state="hidden")
            aa = a if d > 0 else math.pi - a
            self._dis_sword_set(its, px, py, aa, 180)
            if t_ > hold + swing:
                for it in its:
                    cv.itemconfig(it, state="hidden")
        up(0, None)
        self.add_fx(its + [halo], dur, up)
        ms = int((hold + swing * 0.8) * 1000)

        def impact():
            self.shakes[t.id] = max(self.shakes.get(t.id, 0), 0.45)
            self.fx_flash(t.id, DIS_SKY, "gray50")
            self._dis_ring(tx, ty, 10, 90, DIS_SKY, 0.4, 5)
            self._dis_ring(tx, ty, 6, 62, DIS_C, 0.35, 3, 0.05)
            self._hx_burst(tx, ty, DIS_C, 18, 130, 4, 0.5)
            self._hx_burst(tx, ty, DIS_SKY, 10, 160, 2, 0.4)
            self.render()
        self.root.after(ms, impact)
        return ms

    # ---------------- 불길한 낙인 두 번째 타 — 낙인이 찍힌다 ----------------
    def fx_dis_brand(self, t):
        tx, ty = self.center_of(t.id)
        cv = self.canvas
        its = [cv.create_oval(tx - 40, ty - 40, tx + 40, ty + 40, outline=DIS_C, width=3, tags="fx"),
               cv.create_text(tx, ty, text="E", fill=DIS_SKY, font=(self.fm, 34, "bold"), tags="fx")]

        def up(p, e):
            s = 1.5 - 0.5 * _ease(min(1, p * 2.5))
            r = 40 * s
            cv.coords(its[0], tx - r, ty - r, tx + r, ty + r)
            col = lerp_color(DIS_C, DIS_BLACK, max(0.0, (p - 0.5) * 1.6))
            cv.itemconfig(its[0], outline=col)
            cv.itemconfig(its[1], fill=lerp_color(DIS_SKY, DIS_BLACK, max(0.0, (p - 0.5) * 1.6)),
                          font=(self.fm, int(34 * s), "bold"))
        up(0, None)
        self.add_fx(its, 0.7, up)
        self._dis_ring(tx, ty, 10, 70, DIS_NAVY, 0.4, 4, 0.12)
        self._hx_shake_hit(t.id, 0.12, 0.3)
        return 220

    # ---------------- 부식 ----------------
    def fx_dis_corr_apply(self, tid, weak=False):
        """부식이 번지며 스며드는 연출 — 아래에서 올라오는 연둣빛 방울."""
        cv = self.canvas
        tx, ty = self.center_of(tid)
        n = 6 if weak else 16
        drops = []
        for _ in range(n):
            drops.append(dict(x=tx + random.uniform(-62, 62), y=ty + random.uniform(10, 60),
                              r=random.uniform(2, 5 if not weak else 3), ph=random.uniform(0, 0.4),
                              it=cv.create_oval(0, 0, 0, 0, fill=DIS_COR, outline="", tags="fx")))
        film = None if weak else cv.create_rectangle(tx - 78, ty - 60, tx + 78, ty + 60, fill=DIS_COR,
                                                     outline="", stipple="gray12", tags="fx")

        def up(p, e):
            for d in drops:
                f = max(0.0, min(1.0, (p - d["ph"]) / 0.6))
                x, y, r = d["x"] + 4 * math.sin(f * 9 + d["ph"] * 10), d["y"] - 50 * f, d["r"] * (1 - 0.5 * f)
                cv.coords(d["it"], x - r, y - r, x + r, y + r)
                cv.itemconfig(d["it"], fill=lerp_color(DIS_COR, DIS_BLACK, f * 0.8))
        up(0, None)
        self.add_fx([d["it"] for d in drops] + ([film] if film else []), 0.8, up)

    def fx_dis_corr_hit(self, tid):
        """부식으로 추가 피해 — 갈라지고 녹아내리는 연출."""
        cv = self.canvas
        tx, ty = self.center_of(tid)
        cracks = []
        for _ in range(7):
            a = random.uniform(0, math.tau)
            r = random.uniform(30, 70)
            cracks.append((a, r, cv.create_line(0, 0, 0, 0, fill=DIS_COR, width=2, tags="fx")))
        mist = cv.create_oval(tx - 60, ty - 40, tx + 60, ty + 40, outline=DIS_COR, width=2, tags="fx")

        def up(p, e):
            for a, r, it in cracks:
                q = min(1.0, p * 3)
                cv.coords(it, tx + math.cos(a) * 10, ty + math.sin(a) * 8,
                          tx + math.cos(a + 0.2) * r * q * 0.6, ty + math.sin(a + 0.2) * r * q * 0.45,
                          tx + math.cos(a) * r * q, ty + math.sin(a) * r * q * 0.7)
                cv.itemconfig(it, fill=lerp_color(DIS_COR, DIS_BLACK, max(0.0, p - 0.4) * 1.5))
            s = 0.6 + 0.6 * p
            cv.coords(mist, tx - 60 * s, ty - 40 * s, tx + 60 * s, ty + 40 * s)
            cv.itemconfig(mist, outline=lerp_color(DIS_COR, DIS_BLACK, p))
        up(0, None)
        self.add_fx([it for _, _, it in cracks] + [mist], 0.6, up)
        self._hx_burst(tx, ty, DIS_COR, 10, 60, 3, 0.45)
        self.fx_flash(tid, DIS_COR, "gray25")
        self.shakes[tid] = max(self.shakes.get(tid, 0), 0.15)

    def fx_dis_skill(self, u, sk, h, i, total, tl):
        k, t = sk["kind"], tl[0]
        if k == "wp_ds_1":
            return self.fx_dis_blade(u, t, i, total)
        if k == "wp_ds_2":
            return self.fx_dis_guard_swing(u, t)
        if i == 0:
            return self.hx_fx_lock(u.id, t.id)
        return self.fx_dis_brand(t)
