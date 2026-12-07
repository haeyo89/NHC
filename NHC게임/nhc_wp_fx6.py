# -*- coding: utf-8 -*-
"""{발푸르기스의 밤} 형상 전용 이펙트 (6) — 쐐기사무소 대표/D (네이비·회색의 날카로운 마상창).
쐐기사무소 N/C(nhc_wp_fx5)와 같은 창이지만 날이 좁고 길다. 합공 때는 새벽사무소 대표/H(칼)와 쐐기사무소 N/C(창)가 같이 나온다.
wp_fx 에서 fx_wp_wedge_d() 로 들어온다 (피해 ms, 그 뒤 기다릴 ms)."""

import math

from nhc_data import *


class WalpurgisFx6Mixin:
    def _wd_pal(self):
        return dict(core="#F2F5FF", mid="#98A4BC", edge="#34478A", glow="#C9D3EA", w=1.0, strong=False,
                    tint="#4C6FD6", n=True, bw=0.6, tip=0.82, grip="#3A4660", shaft="#C4CCDD")

    def _wd_equipped(self, aid):
        return next((a for a in self.allies() if a.aspect_id == aid), None)

    def _wd_cut_all(self, tl, beta, delay, dur=0.3, size=0.9):
        dp = self._dw_pal()
        for t in tl:
            self._dw_cut(t.id, beta, dp, delay, dur, 260, ("sword", 160), 1, size)

    def _wd_lift(self, tl, delay):
        """적을 위로 들어올린다 — 위로 솟구치는 줄기."""
        pal = self._wd_pal()
        for t in tl:
            cx, cy = self.center_of(t.id)
            for k in (-22, 0, 22):
                self._sp_streak(cx + k, cy + 60, cx + k, cy - 140, pal, delay, 0.35, 5)
            self.root.after(int(delay * 1000), lambda t=t: self.fx_particles(t.id, "#C9D3EA", n=10, spread=60, dur=0.5, size=3))

    def _wd_stand(self, x, y, pal, delay, dur):
        self._sp_wpn(pal, lambda p: (x, y - 110, -math.pi / 2, 1.0), dur, delay)

    def _wd_nc(self, tl, delay=0.0):
        """쐐기사무소 N·C 가 각각 창으로 아래로 베고, 창을 세운다. D 가 그 사이를 가를 시각(초)을 돌려준다."""
        parts = [p for p in (self._wd_equipped("wp_wedge_n"), self._wd_equipped("wp_wedge_c")) if p is not None]
        if not parts:
            return delay
        cx = sum(self.center_of(t.id)[0] for t in tl) / len(tl)
        cy = sum(self.center_of(t.id)[1] for t in tl) / len(tl)
        for idx, p in enumerate(parts):
            ppal = self._sp_pal(p.aspect_id == "wp_wedge_n")
            px, py = self._sp_origin(p, 20)
            for t in tl:
                self._sp_swing(px, py, t.id, ppal, delay, 0.3, (-1.2, 0.3), idx == 1, 0.8)
            self._wd_stand(cx + (-130 if idx == 0 else 130), cy + 20, ppal, delay + 0.36, 0.75)
        return delay + 0.7

    def _wd_slam_ring(self, x, y, delay):
        self.root.after(int(delay * 1000), lambda: self._wp_ring(x, y, 10, 90, "#4C6FD6", 0.45, 4))

    # ---------------- 진입점 ----------------
    def fx_wp_wedge_d(self, u, sk, h, i, total, tl):
        k = sk["kind"]
        pal = self._wd_pal()
        tg = tl[0]
        tid = tg.id
        ox, oy = self._sp_origin(u)
        tx, ty = self.center_of(tid)
        kf1 = [(0, 0), (0.4, 1.0), (1, 0)]
        ren = bool(u.wp.get("fx_ren"))
        dawn_h = self._wd_equipped("wp_dawn_h")
        dawn_d = self._wd_equipped("wp_dawn_d")

        if k == "wp_wd_1":                                  # 빠르게 3번 찌르기
            ms = 0
            for n in range(3):
                ms = self._sp_thrust(ox, oy, tid, pal, n * 0.17, 0.2, kf1, 1.0, 0.8)
            return int(ms * 1000), 80
        if k == "wp_wd_2":
            if i == 0:                                      # 한 번 찌르고
                ms = self._sp_thrust(ox, oy, tid, pal, 0.0, 0.28, kf1, 1.0, 0.9)
                return int(ms * 1000), 140
            kf = [(0, 0), (0.3, -0.45), (0.5, -0.45), (0.58, 1.0), (1, 0)]            # 고쳐 잡고 깊고 빠르게 돌진
            ms = self._sp_thrust(ox, oy, tid, pal, 0.0, 0.5, kf, 1.5, 1.7)
            self._sp_streak(ox, oy, tx, ty, pal, ms - 0.16, 0.2, 12)
            return int(ms * 1000), 240
        if k == "wp_wd_3":                                  # 찌르기 → 고쳐 잡고 찌르기 → 들어올리기 → 깊게 → 내던지기
            a = math.atan2(ty - oy, tx - ox)
            ca, sa = math.cos(a), math.sin(a)
            dist = math.hypot(tx - ox, ty - oy)
            d_in, d_deep = dist + 4, dist + 52
            DUR = 2.0
            ease = lambda f: f * f * (3 - 2 * f)

            def pose(p):                                   # 찌른 창을 그대로 두었다가 → 더 깊게 → 그 자리에서 바닥으로
                if p < 0.12:
                    d, lift, ang, dx, dy = 70 + (d_in - 70) * ease(p / 0.12), 0, a, 0, 0
                elif p < 0.4:
                    d, lift, ang, dx, dy = d_in, 0, a, math.sin(p * 90) * 1.5, 0
                elif p < 0.5:
                    d, lift, ang, dx, dy = d_in + (d_deep - d_in) * ease((p - 0.4) / 0.1), 0, a, 0, 0
                elif p < 0.72:
                    d, lift, ang, dx, dy = d_deep, 62 * ease((p - 0.5) / 0.22), a - 0.18 * ease((p - 0.5) / 0.22), 0, 0
                else:
                    f = ease(min(1.0, (p - 0.72) / 0.14))
                    d, lift, ang, dx, dy = d_deep, 62 * (1 - f), a + (math.pi / 2 - a) * f, 0, 0
                    px, py = ox + ca * d, oy + sa * d - 62
                    return px + (tx - px) * f, py + (ty + 92 - py) * f, ang, 1.0
                return ox + ca * d + dx, oy + sa * d - lift + dy, ang, 1.0
            self._sp_wpn(pal, pose, DUR, 0.0)
            self.root.after(240, lambda: self._sp_hit(tid, pal, 0.8))
            self.root.after(1000, lambda: self._sp_hit(tid, pal, 1.5))
            self._sp_streak(ox + ca * 70, oy + sa * 70, tx, ty, pal, 0.1, 0.16, 8)
            self._sp_streak(ox + ca * 70, oy + sa * 70, tx + 40, ty, pal, 0.85, 0.18, 12)
            self._wd_lift([tg], 1.1)
            self._sp_streak(tx, ty - 170, tx, ty + 92, pal, 1.55, 0.2, 14)
            self._wd_slam_ring(tx, ty + 92, 1.68)
            if ren and dawn_h is not None:                  # 합공 — 대표/H 가 3번 베며 적 뒤로, 깊게 찌를 때 아래로 함께
                dp = self._dw_pal()
                for n, beta in enumerate((20, 160, 40)):
                    self._dw_cut(tid, beta, dp, n * 0.12, 0.25, 250, ("sword", 150), 1, 0.7)
                self._sp_streak(tx - 160, ty + 10, tx + 170, ty - 8, dp, 0.4, 0.2, 9)
                self._dw_cut(tid, 90, dp, 0.95, 0.3, 300, ("sword", 160), 1, 1.2)
            return 1750, 220
        if k == "wp_wd_3b":                                 # 전방을 가로지르며 찌르기
            base = 0.0
            if i == 0 and ren:
                base = self._wd_nc(tl, 0.0)
            if i < total - 1:
                ms = self._sp_thrust(ox, oy, tid, pal, base, 0.24, [(0, 0), (0.35, -0.2), (0.5, 1.0), (1, 0)], 1.25, 1.0)
                self._sp_streak(tx - 240, ty + 4, tx + 240, ty - 4, pal, ms - 0.08, 0.2, 10)
                return int(ms * 1000), 70
            kf = [(0, 0), (0.3, -0.5), (0.5, -0.5), (0.6, 1.0), (1, 0)]
            ms = self._sp_thrust(ox, oy, tid, pal, base, 0.5, kf, 1.9, 1.9)
            self._sp_streak(tx - 320, ty, tx + 320, ty, pal, ms - 0.1, 0.25, 18)
            return int(ms * 1000), 300

        # 3-3 · 3-4 — 모든 적, 3타
        is4 = k == "wp_wd_3d"
        if i == 0:                                          # 베고 함께 들어올린다
            ms = 0.0
            if is4 and (dawn_d is not None or dawn_h is not None):
                self._wd_cut_all(tl, 30, 0.0, 0.3, 1.0)
                self._wd_cut_all(tl, 150, 0.14, 0.3, 1.0)
                ms = 0.2
            else:
                if dawn_d is not None:
                    self._wd_cut_all(tl, 30, 0.0, 0.3, 0.9)
                for n, t in enumerate(tl):
                    ms = self._sp_thrust(ox, oy, t.id, pal, 0.1 + 0.05 * n, 0.26, kf1, 1.0, 0.8)
            self._wd_lift(tl, ms + 0.15)
            return int((ms + 0.2) * 1000), 330
        if i == 1:                                          # 쐐기사무소 N·C 가 좌우로 베고 창을 세운 사이 D 가 가른다
            base = self._wd_nc(tl, 0.0)
            ms = base
            for n, t in enumerate(tl):
                ms = self._sp_thrust(ox, oy, t.id, pal, base, 0.3, [(0, 0), (0.35, -0.2), (0.5, 1.0), (1, 0)], 1.3, 1.1)
            cy = sum(self.center_of(t.id)[1] for t in tl) / len(tl)
            xs = [self.center_of(t.id)[0] for t in tl]
            self._sp_streak(min(xs) - 260, cy, max(xs) + 260, cy, pal, base, 0.22, 14)
            return int(ms * 1000), 220
        if not is4:                                         # 3-3 마지막 — 대표/H 의 내려찍기
            if dawn_h is not None:
                self._wd_cut_all(tl, 90, 0.2, 0.35, 1.3)
            ms = 0.0
            for n, t in enumerate(tl):
                ms = self._sp_thrust(ox, oy, t.id, pal, 0.35, 0.4, [(0, 0), (0.25, -0.4), (0.5, 1.0), (1, 0.4)], 1.4, 1.4)
                cx, cy = self.center_of(t.id)
                self._wd_slam_ring(cx, cy + 70, ms + 0.1)
            return int((ms + 0.1) * 1000), 260
        # 3-4 마지막 — 고쳐 잡고 섬광, 모두를 한 번에 관통, 포즈 정지
        pts = [self.center_of(t.id) for t in tl]
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        a = math.atan2(cy - oy, cx - ox)
        self._sp_wpn(pal, lambda p: (ox + math.cos(a) * 70, oy + math.sin(a) * 70 - 40 * math.sin(math.pi * min(1, p / 0.5)),
                                     a - 0.5 * (1 - min(1, p / 0.5)), 1.0), 0.55, 0.0)
        flash_at = 0.5
        for t in tl:
            self.root.after(int(flash_at * 1000), lambda t=t: self.fx_flash(t.id, "#FFFFFF", "gray50"))
        xs = [p[0] for p in pts]
        for col, wd in ((pal["tint"], 34), (pal["glow"], 18), ("#FFFFFF", 8)):
            self._dw_streak(min(xs) - 330, cy, max(xs) + 330, cy, dict(pal, core=col, mid=col, edge=col, glow=col),
                            0.3, flash_at, wd)
        for n, t in enumerate(tl):
            self.root.after(int((flash_at + 0.12) * 1000), lambda t=t: self._sp_hit(t.id, pal, 2.0))
        reach = max(math.hypot(x - ox, y - oy) for x, y in pts) + 80
        self._sp_wpn(pal, lambda p: (ox + math.cos(a) * reach, oy + math.sin(a) * reach, a, 1.15), 2.1, flash_at + 0.1)
        return int((flash_at + 0.12) * 1000), 2000
