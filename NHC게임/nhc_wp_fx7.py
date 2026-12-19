# -*- coding: utf-8 -*-
"""{발푸르기스의 밤} 형상 전용 이펙트 (7) — 눈물로 벼려낸 검/N (하양·검정·파랑의 레이피어).
지키는 검은 N 주위에 세로로, 꿰뚫는 검은 가로로 떠다닌다. 절망일 때 꿰뚫는 검이 함께 찌른다.
wp_fx 에서 fx_wp_sword() 로 들어온다 (피해 ms, 그 뒤 기다릴 ms)."""

import math
import random
import time

from nhc_data import *

RP_W, RP_B, RP_K, RP_G = "#F4F7FF", "#4A7BFF", "#14182A", "#CFE0FF"


class WalpurgisFx7Mixin:
    def _rp_pal(self):
        return dict(core=RP_W, mid="#7FB2FF", edge="#1B2A5C", glow=RP_G, w=1.0, strong=False, tint=RP_B, n=True)

    # ---------------- 떠다니는 검 (카드 위에 그린다) ----------------
    def _rp_static(self, cx, cy, ang, L):
        cv = self.canvas
        c, s = math.cos(ang), math.sin(ang)
        tx, ty = cx + c * L / 2, cy + s * L / 2
        bx, by = cx - c * L / 2, cy - s * L / 2
        gx, gy = tx - c * L * 0.7, ty - s * L * 0.7
        cv.create_line(bx, by, gx, gy, fill=RP_K, width=4, capstyle="round", tags="ui")
        cv.create_line(gx - s * 6, gy + c * 6, gx + s * 6, gy - c * 6, fill=RP_B, width=3, capstyle="round", tags="ui")
        cv.create_line(gx, gy, tx, ty, fill=RP_W, width=2, capstyle="round", tags="ui")
        cv.create_line(gx, gy, tx, ty, fill=RP_B, width=1, tags="ui")

    def wp_draw_floaters(self, u, x, y, w, h):
        wd = getattr(u, "wp", None) or {}
        t = time.monotonic()
        g, p = min(5, wd.get("guard", 0)), min(5, wd.get("pierce", 0))
        for k in range(g):                                   # 지키는 검 — 세로
            cx = x + w * (k + 1) / (g + 1)
            self._rp_static(cx, y - 16 + math.sin(t * 2.2 + k * 1.3) * 4, -math.pi / 2, 46)
        for k in range(p):                                   # 꿰뚫는 검 — 적에게 날아갈 준비로 가로
            self._rp_static(x + w - 40 + math.sin(t * 2.6 + k) * 3, y + 34 + k * 15, 0.0, 58)

    # ---------------- 레이피어 ----------------
    def _rp_wpn(self, pose, dur, delay=0.0, L=200):
        cv = self.canvas

        def go():
            grip = cv.create_line(0, 0, 0, 0, fill=RP_K, width=7, capstyle="round", tags="fx")
            guard = cv.create_line(0, 0, 0, 0, fill=RP_B, width=4, capstyle="round", tags="fx")
            blade = cv.create_line(0, 0, 0, 0, fill=RP_W, width=4, capstyle="round", tags="fx")
            edge = cv.create_line(0, 0, 0, 0, fill=RP_B, width=1, tags="fx")
            items = [grip, guard, blade, edge]

            def up(p, e):
                ps = pose(p)
                if ps is None:
                    for it in items:
                        cv.coords(it, 0, 0, 0, 0)
                    return
                tx, ty, a, s = ps
                c, sn = math.cos(a), math.sin(a)
                l = L * s
                gx, gy = tx - c * l * 0.7, ty - sn * l * 0.7
                cv.coords(blade, tx, ty, gx, gy)
                cv.coords(edge, tx, ty, gx, gy)
                cv.coords(guard, gx - sn * 9, gy + c * 9, gx + sn * 9, gy - c * 9)
                cv.coords(grip, gx, gy, tx - c * l, ty - sn * l)
                f = max(0.0, (p - 0.86) / 0.14)
                if f > 0:
                    for it, col in ((grip, RP_K), (guard, RP_B), (blade, RP_W), (edge, RP_B)):
                        cv.itemconfig(it, fill=lerp_color(col, BG, f))
            self.add_fx(items, dur, up)
        if delay:
            self.root.after(int(delay * 1000), go)
        else:
            go()

    def _rp_stab(self, ox, oy, tid, delay, dur, kf, depth=1.0, size=1.0, hit=True, off=(0, 0), jitter=0):
        """ox,oy 에서 대상으로 찌른다. 피해 시각(초)을 돌려준다."""
        tx, ty = self.center_of(tid)
        tx += off[0] + random.uniform(-jitter, jitter)
        ty += off[1] + random.uniform(-jitter, jitter)
        a = math.atan2(ty - oy, tx - ox)
        dist = math.hypot(tx - ox, ty - oy)
        d0 = 60.0
        dT = dist + 4 + (depth - 1.0) * 45
        c, s = math.cos(a), math.sin(a)
        peak = max(kf, key=lambda k: k[1])[0]
        pal = self._rp_pal()

        def pose(p):
            q = self._sp_kf(kf, p)
            d = d0 + q * (dT - d0)
            return ox + c * d, oy + s * d, a, 1.0
        self._rp_wpn(pose, dur, delay)
        t_hit = delay + dur * peak
        self._sp_streak(ox + c * d0, oy + s * d0, tx, ty, pal, max(0.0, t_hit - dur * 0.2), dur * 0.3, 4)
        if hit:
            self.root.after(int(max(0, t_hit) * 1000), lambda: self._dw_hit(tid, pal, size))
        return t_hit

    def _rp_glow(self, tid, delay, dur):
        """칼끝에서 빛나며 — 찌르기 직전 칼끝에 빛이 모인다."""
        cv = self.canvas
        tx, ty = self.center_of(tid)

        def go():
            o1 = cv.create_oval(0, 0, 0, 0, fill=RP_B, outline="", tags="fx")
            o2 = cv.create_oval(0, 0, 0, 0, fill=RP_W, outline="", tags="fx")
            spk = [cv.create_line(0, 0, 0, 0, fill=RP_G, width=2, tags="fx") for _ in range(4)]

            def up(p, e):
                r = 8 + 26 * math.sin(math.pi * min(1, p * 0.9)) + 14 * p
                cx, cy = tx, ty + 70 - 40 * p
                cv.coords(o1, cx - r, cy - r, cx + r, cy + r)
                cv.coords(o2, cx - r * 0.45, cy - r * 0.45, cx + r * 0.45, cy + r * 0.45)
                for i, ln in enumerate(spk):
                    a = i * math.pi / 4 + p * 3
                    cv.coords(ln, cx - math.cos(a) * r * 2, cy - math.sin(a) * r * 2,
                              cx + math.cos(a) * r * 2, cy + math.sin(a) * r * 2)
            self.add_fx([o1, o2] + spk, dur, up)
        self.root.after(int(delay * 1000), go)

    def _rp_with_pierce(self, u, ox, oy, tid, delay, dur, kf, depth, size, n=None):
        """주인 N 의 찌르기에 꿰뚫는 검이 같이 찌른다."""
        n = min(5, u.wp.get("pierce", 0)) if n is None else n
        for k in range(n):
            self._rp_stab(ox - 30 + k * 14, oy - 14 - (k % 2) * 12, tid, delay + 0.03 * (k + 1), dur, kf, depth,
                          size * 0.6, jitter=14)

    # ---------------- 진입점 ----------------
    def fx_wp_sword(self, u, sk, h, i, total, tl):
        k = sk["kind"]
        tg = tl[0]
        tid = tg.id
        ox, oy = self._sp_origin(u)
        despair = "_d" in k
        slot = k[-1]
        kf = [(0, 0), (0.4, 1.0), (1, 0)]
        W = (lambda d, dur, kk, dep, sz: self._rp_with_pierce(u, ox, oy, tid, d, dur, kk, dep, sz)) if despair \
            else (lambda *a: None)
        S = lambda d, dur, kk=kf, dep=1.0, sz=0.8: (self._rp_stab(ox, oy, tid, d, dur, kk, dep, sz),
                                                 W(d, dur, kk, dep, sz))[0]
        if despair and slot == "3" and total >= 4 and i == total - 1:        # 눈물 벼리기 3 — 박힌 칼 3개가 튀어나와 4자루가 동시에
            cx, cy = self.center_of(u.id)
            for n in range(3):
                bx, by = cx - 24 + n * 24, cy + 10
                self.fx_particles(u.id, RP_B, n=8, spread=40, dur=0.4, size=3)
                self._rp_stab(bx, by, tid, 0.28, 0.4, [(0, 0), (0.1, -0.3), (0.5, 1.0), (1, 0)], 1.1, 1.0, hit=False)
            ms = self._rp_stab(ox, oy, tid, 0.28, 0.4, [(0, 0), (0.1, -0.3), (0.5, 1.0), (1, 0)], 1.1, 2.0)
            return int(ms * 1000), 260
        if slot == "1":                                      # 2번 찌르기
            S(0.0, 0.24)
            ms = S(0.32, 0.3, [(0, 0), (0.4, 1.0), (1, 0)], 1.15, 1.2)
            return int(ms * 1000), 100
        if slot == "2":                                      # 1번, 그리고 빠르게 3번
            S(0.0, 0.28)
            ms = 0
            for n in range(3):
                ms = S(0.45 + n * 0.14, 0.16, kf, 1.0 + n * 0.1, 0.8 + n * 0.2)
            return int(ms * 1000), 100
        if not despair:                                      # 스킬 3 — 3번, 1번, 칼끝이 빛나며 찌르기
            for n in range(3):
                S(n * 0.17, 0.18)
            S(0.7, 0.26, kf, 1.1, 1.0)
            self._rp_glow(tid, 1.05, 0.5)
            ms = S(1.5, 0.4, [(0, 0), (0.25, -0.45), (0.5, 1.0), (1, 0)], 1.5, 2.2)
            return int(ms * 1000), 220
        if i == 0:                                           # 절망 — 6번
            ms = 0
            for n in range(6):
                ms = S(n * 0.12, 0.16, kf, 1.0, 0.7)
            return int(ms * 1000), 100
        if i == 1:                                           # 1번
            ms = S(0.0, 0.28, kf, 1.15, 1.1)
            return int(ms * 1000), 120
        self._rp_glow(tid, 0.0, 0.5)                         # 칼끝에서 빛나며 찌르기
        ms = S(0.5, 0.4, [(0, 0), (0.25, -0.45), (0.5, 1.0), (1, 0)], 1.5, 2.2)
        return int(ms * 1000), 220
