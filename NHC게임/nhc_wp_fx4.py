# -*- coding: utf-8 -*-
"""{발푸르기스의 밤} 형상 전용 이펙트 (4) — 새벽사무소 3종 (스티그마 공방제 불꽃 무기).
해결사/N: 불꽃 검 · 해결사/D: 관(칼날 4개가 나오는 케이스) · 대표/H: 노을빛 검.
주황·불길·노랑·빨강 공통. wp_fx 에서 fx_wp_dawn() 으로 들어온다 (피해 ms, 그 뒤 기다릴 ms)."""

import math
import random

from nhc_data import *


class WalpurgisFx4Mixin:
    # ---------------- 팔레트 · 기본 도구 ----------------
    def _dw_pal(self, strong=False):
        if strong:
            return dict(core="#FFFDE0", mid="#FFE45C", edge="#FFB020", glow="#FFF08A", w=1.4, strong=True)
        return dict(core="#FFF1C2", mid="#FF9A2E", edge="#E5412D", glow="#FFC857", w=1.0, strong=False)

    def _dw_hit(self, tid, pal, size=1.0):
        cx, cy = self.center_of(tid)
        self._wp_ring(cx, cy, 10, 70 * size, pal["mid"], 0.35, 4 * size)
        self._wp_ring(cx, cy, 6, 44 * size, pal["core"], 0.28, 3)
        self.fx_particles(tid, pal["mid"], n=int(9 * size) + 2, spread=90 * size, dur=0.5, size=3)
        self.fx_particles(tid, pal["edge"], n=int(5 * size) + 2, spread=110 * size, dur=0.55, size=3)
        self.fx_flash(tid, pal["mid"], "gray50")
        self.shakes[tid] = max(self.shakes.get(tid, 0), 0.12 + 0.12 * size)
        if pal.get("strong"):
            self._wp_ring(cx, cy, 14, 100 * size, pal["glow"], 0.45, 3)

    def _dw_flame(self, x, y, scale=1.0, dur=0.7):
        """작은 불길 — 혀 모양 불꽃이 피어올랐다 사라진다."""
        cv = self.canvas
        tongues = []
        for k in range(4):
            ox = (k - 1.5) * 9 * scale + random.uniform(-3, 3)
            it = cv.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, fill="#FF9A2E", outline="", tags="fx")
            tongues.append((it, ox, random.uniform(0.7, 1.2), random.uniform(0, 6)))

        def up(p, e):
            f = min(1.0, p / 0.8)
            for it, ox, hs, ph in tongues:
                h = (26 + 14 * math.sin(p * 18 + ph)) * scale * hs * (1 - 0.5 * p)
                w = 8 * scale * (1 - 0.6 * p)
                bx, by = x + ox, y - 10 * p * scale
                cv.coords(it, bx - w, by, bx - w * 0.5, by - h * 0.55, bx + math.sin(p * 12 + ph) * 3, by - h,
                          bx + w * 0.5, by - h * 0.55, bx + w, by)
                col = lerp_color("#FFD35A", "#E5412D", f)
                cv.itemconfig(it, fill=lerp_color(col, BG, max(0.0, (p - 0.55) / 0.45)))
        self.add_fx([t[0] for t in tongues], dur, up)

    def _dw_streak(self, x1, y1, x2, y2, pal, dur=0.16, delay=0.0, w=6):
        cv = self.canvas

        def go():
            glow = cv.create_line(x1, y1, x1, y1, fill=pal["edge"], width=w * 2.4 * pal["w"], capstyle="round", tags="fx")
            mid = cv.create_line(x1, y1, x1, y1, fill=pal["mid"], width=w * 1.5 * pal["w"], capstyle="round", tags="fx")
            core = cv.create_line(x1, y1, x1, y1, fill=pal["core"], width=w * 0.7 * pal["w"], capstyle="round", tags="fx")

            def up(p, e):
                q = min(1.0, p * 1.7)
                hx, hy = x1 + (x2 - x1) * q, y1 + (y2 - y1) * q
                t0 = max(0.0, q - 0.55)
                tx, ty = x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0
                f = max(0.0, (p - 0.55) / 0.45)
                for it, c in ((glow, pal["edge"]), (mid, pal["mid"]), (core, pal["core"])):
                    cv.coords(it, tx, ty, hx, hy)
                    cv.itemconfig(it, fill=lerp_color(c, BG, f))
            self.add_fx([glow, mid, core], dur, up)
        if delay:
            self.root.after(int(delay * 1000), go)
        else:
            go()

    # ---------------- 무기 ----------------
    def _dw_wpn(self, kind, pal, pose, dur, delay=0.0, blades=4):
        """kind: 'case'(관 — 칼날이 나온다) | 'sword'. pose(p) → (x, y, 각도(rad), 칼날 길이)."""
        cv = self.canvas

        def go():
            parts = []                                  # (item, 원래 색)
            if kind == "case":
                body = cv.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, fill="#1B1410", outline=pal["mid"], width=2, tags="fx")
                stripe = cv.create_line(0, 0, 0, 0, fill=pal["edge"], width=3, tags="fx")
                parts += [(body, "#1B1410"), (stripe, pal["edge"])]
            else:
                hd = cv.create_line(0, 0, 0, 0, fill="#2A1C14", width=9, capstyle="round", tags="fx")
                gd = cv.create_line(0, 0, 0, 0, fill=pal["mid"], width=4, capstyle="round", tags="fx")
                parts += [(hd, "#2A1C14"), (gd, pal["mid"])]
            bw = 5 if kind == "case" else 7
            bl = []
            for _ in range(blades):
                e_ = cv.create_line(0, 0, 0, 0, fill=pal["edge"], width=bw + 5, capstyle="round", tags="fx")
                c_ = cv.create_line(0, 0, 0, 0, fill=pal["core"], width=bw, capstyle="round", tags="fx")
                bl.append((e_, c_))
                parts += [(e_, pal["edge"]), (c_, pal["core"])]

            def up(p, e):
                ox, oy, a, ext = pose(p)
                c, s = math.cos(a), math.sin(a)
                nx, ny = -s, c
                if kind == "case":
                    L, W = 60, 11
                    cv.coords(parts[0][0], ox - c * L + nx * W, oy - s * L + ny * W, ox + nx * W, oy + ny * W,
                              ox - nx * W, oy - ny * W, ox - c * L - nx * W, oy - s * L - ny * W)
                    cv.coords(parts[1][0], ox - c * L, oy - s * L, ox, oy)
                else:
                    cv.coords(parts[0][0], ox - c * 30, oy - s * 30, ox, oy)
                    cv.coords(parts[1][0], ox + nx * 13, oy + ny * 13, ox - nx * 13, oy - ny * 13)
                for k, (e_, c_) in enumerate(bl):
                    off = (k - (blades - 1) / 2) * 8
                    bx = ox + nx * off
                    by = oy + ny * off
                    cv.coords(e_, bx, by, bx + c * ext, by + s * ext)
                    cv.coords(c_, bx, by, bx + c * ext, by + s * ext)
                f = max(0.0, (p - 0.85) / 0.15)
                if f > 0:
                    for it, col in parts:
                        if cv.type(it) == "polygon":
                            cv.itemconfig(it, fill=lerp_color(col, BG, f), outline=lerp_color(pal["mid"], BG, f))
                        else:
                            cv.itemconfig(it, fill=lerp_color(col, BG, f))
            self.add_fx([p[0] for p in parts], dur, up)
        if delay:
            self.root.after(int(delay * 1000), go)
        else:
            go()

    def _dw_origin(self, u):
        sx, sy = self.center_of(u.id)
        return sx + 16, sy - 28

    # ---------------- 동작 ----------------
    def _dw_cut(self, tgt_id, beta, pal, delay=0.0, dur=0.24, L=250, weapon=None, blades=4, hit=1.0, at=None):
        """베기 — 칼날이 beta 방향(도, 아래 90°)으로 대상을 가로지른다. 피해 시각(초)을 돌려준다."""
        cx, cy = at if at else self.center_of(tgt_id)
        r = math.radians(beta)
        dx, dy = math.cos(r), math.sin(r)
        if weapon:
            kind, ext = weapon
            am = r - math.pi / 2
            ox, oy = cx - math.cos(am) * ext, cy - math.sin(am) * ext
            sweep = math.radians(125)

            def pose(p):
                t = 0.5 - 0.5 * math.cos(math.pi * min(1.0, p / 0.7)) if p < 0.7 else 1.0
                return ox, oy, am + sweep * (t - 0.5), ext
            self._dw_wpn(kind, pal, pose, dur + 0.1, delay, blades)
        self._dw_streak(cx - dx * L / 2, cy - dy * L / 2, cx + dx * L / 2, cy + dy * L / 2, pal,
                        dur * 0.7, delay + dur * 0.25, 7)
        t_hit = delay + dur * 0.5
        if hit:
            self.root.after(int(t_hit * 1000), lambda: self._dw_hit(tgt_id, pal, hit))
        return t_hit

    def _dw_stab(self, u, tg, pal, delay=0.0, dur=0.28, kind="case", blades=4, ext=130, hit=1.0,
                 deep=False, hold=0.0):
        """찌르기 — 무기가 시전자에서 대상으로 뻗는다. deep=True 면 깊게 박았다가 천천히 거둬낸다."""
        sx, sy = self._dw_origin(u)
        tx, ty = self.center_of(tg.id)
        d = math.hypot(tx - sx, ty - sy)
        a = math.atan2(ty - sy, tx - sx)
        reach = max(0.0, d - ext)

        def q_of(p):
            if deep:
                if p < 0.25:
                    return (p / 0.25) ** 0.6
                if p < 0.25 + hold:
                    return 1.0
                return max(0.0, 1.0 - (p - 0.25 - hold) / (0.75 - hold)) ** 1.6
            return math.sin(math.pi * min(1.0, p)) ** 0.6

        def pose(p):
            q = q_of(p)
            return sx + math.cos(a) * reach * q, sy + math.sin(a) * reach * q, a, ext * (0.6 + 0.4 * q)
        self._dw_wpn(kind, pal, pose, dur, delay, blades)
        t_hit = delay + dur * (0.22 if deep else 0.45)
        self.root.after(int(t_hit * 1000), lambda: (
            self._dw_streak(tx - math.cos(a) * 90, ty - math.sin(a) * 90, tx + math.cos(a) * 40,
                            ty + math.sin(a) * 40, pal, 0.12, 0, 6),
            self._dw_hit(tg.id, pal, hit)))
        if deep:
            self.root.after(int((delay + dur * (0.25 + hold)) * 1000), lambda: (
                self.fx_particles(tg.id, pal["core"], n=12, spread=80, dur=0.6, size=3),
                self._wp_ring(tx, ty, 50, 8, pal["mid"], 0.4, 3)))
        return t_hit

    def _dw_spin(self, u, pal, delay=0.0, dur=0.24, kind="case", turns=1.0, ext=90, blades=4, aim=None):
        """시전자 곁에서 무기를 돌린다."""
        ox, oy = self._dw_origin(u)
        a0 = aim if aim is not None else -math.pi / 2

        def pose(p):
            return ox, oy, a0 + math.tau * turns * p, ext
        self._dw_wpn(kind, pal, pose, dur, delay, blades)

    def _dw_orbit(self, tg, pal, delay=0.0, dur=0.4, R=110, ext=95, kind="case", blades=4, turns=1.0, phase=0.0):
        """대상 둘레를 빙빙 돌면서 안쪽으로 벤다."""
        cx, cy = self.center_of(tg.id)

        def pose(p):
            phi = phase + math.tau * turns * p
            ox, oy = cx + math.cos(phi) * R, cy + math.sin(phi) * R * 0.7
            return ox, oy, phi + math.pi, ext
        self._dw_wpn(kind, pal, pose, dur, delay, blades)
        for k in range(3):
            tk = delay + dur * (0.25 + 0.3 * k)
            ang = phase + math.tau * turns * (0.25 + 0.3 * k)
            self.root.after(int(tk * 1000), lambda ang=ang: self._dw_streak(
                cx + math.cos(ang) * R * 0.9, cy + math.sin(ang) * R * 0.6, cx - math.cos(ang) * R * 0.5,
                cy - math.sin(ang) * R * 0.35, pal, 0.14, 0, 6))

    def _dw_dash(self, x1, y1, x2, y2, pal, delay=0.0, dur=0.2):
        """시전자가 적 사이를 가로질러 달린다 — 그림자와 불길 꼬리."""
        cv = self.canvas

        def go():
            ghost = cv.create_oval(x1 - 14, y1 - 22, x1 + 14, y1 + 22, fill="#1B1410", outline=pal["mid"], width=2, tags="fx")

            def up(p, e):
                x, y = x1 + (x2 - x1) * p, y1 + (y2 - y1) * p
                cv.coords(ghost, x - 14, y - 22, x + 14, y + 22)
                cv.itemconfig(ghost, outline=lerp_color(pal["mid"], BG, max(0.0, (p - 0.7) / 0.3)))
            self.add_fx([ghost], dur, up)
            self._dw_streak(x1, y1, x2, y2, pal, dur, 0, 12)
        if delay:
            self.root.after(int(delay * 1000), go)
        else:
            go()

    def _dw_halo(self, u, pal, dur=0.6, R=70):
        """강화된 빛 — 시전자 둘레에서 노란 빛이 맥동한다."""
        cv = self.canvas
        sx, sy = self.center_of(u.id)
        o1 = cv.create_oval(0, 0, 0, 0, outline=pal["glow"], width=4, tags="fx")
        o2 = cv.create_oval(0, 0, 0, 0, outline=pal["core"], width=2, tags="fx")

        def up(p, e):
            r = R * (0.6 + 0.8 * p)
            f = max(0.0, (p - 0.5) / 0.5)
            cv.coords(o1, sx - r, sy - r, sx + r, sy + r)
            cv.coords(o2, sx - r * 0.7, sy - r * 0.7, sx + r * 0.7, sy + r * 0.7)
            cv.itemconfig(o1, outline=lerp_color(pal["glow"], BG, f))
            cv.itemconfig(o2, outline=lerp_color(pal["core"], BG, f))
        self.add_fx([o1, o2], dur, up)

    def _dw_charge(self, u, pal, dur=0.4, R=60):
        """자세를 잡는 동안 시전자에게 불꽃이 모인다."""
        cv = self.canvas
        sx, sy = self.center_of(u.id)
        ox, oy = sx, sy - 10
        pts = [(random.random() * math.tau, random.uniform(0.7, 1.1), cv.create_oval(0, 0, 0, 0, fill=pal["mid"], outline="", tags="fx"))
               for _ in range(14)]

        def up(p, e):
            for a, k, it in pts:
                r = R * k * 1.6 * (1 - p) + 6
                x, y = ox + math.cos(a + p * 3) * r, oy + math.sin(a + p * 3) * r * 0.8
                s = 4 * (1 - 0.4 * p)
                cv.coords(it, x - s, y - s, x + s, y + s)
                cv.itemconfig(it, fill=pal["core"] if k > 0.95 else pal["mid"])
        self.add_fx([p[2] for p in pts], dur, up)

    def _dw_boom(self, tid, pal, size=0.6):
        """아주 작은 폭발."""
        cx, cy = self.center_of(tid)
        self._wp_ring(cx, cy, 4, 46 * size * 1.6, pal["core"], 0.25, 3)
        self._wp_ring(cx, cy, 6, 70 * size * 1.6, pal["edge"], 0.32, 3)
        self.fx_particles(tid, pal["mid"], n=10, spread=70, dur=0.4, size=3)
        self.fx_flash(tid, pal["core"], "gray50")
        self.shakes[tid] = max(self.shakes.get(tid, 0), 0.14)

    def _dw_sunset(self, u, dur=2.0):
        """노을이 지듯 흐린 주황빛이 시전자 뒤에서 번진다."""
        cv = self.canvas
        sx, sy = self.center_of(u.id)
        glows = [cv.create_oval(0, 0, 0, 0, fill="", outline="", tags="fx") for _ in range(4)]
        rays = [cv.create_line(0, 0, 0, 0, fill=BG, width=6, capstyle="round", tags="fx") for _ in range(11)]
        tones = ["#5A2A18", "#7A3A1C", "#9A4A1E", "#B8641F"]

        def up(p, e):
            g = min(1.0, p / 0.85)
            ease = g * g * (3 - 2 * g)
            out = max(0.0, (p - 0.9) / 0.1)
            for k, it in enumerate(glows):
                r = (110 + 70 * k) * (0.4 + 0.6 * ease) * (1 + 0.03 * math.sin(p * 20 + k))
                cv.coords(it, sx - r, sy - r * 0.8, sx + r, sy + r * 0.8)
                cv.itemconfig(it, fill=lerp_color(BG, tones[k], ease * (1 - out) * 0.9), stipple="gray50")
            for k, it in enumerate(rays):
                a = math.pi + math.pi * (k + 0.5) / len(rays)
                r0, r1 = 60, 90 + 330 * ease
                cv.coords(it, sx + math.cos(a) * r0, sy + math.sin(a) * r0, sx + math.cos(a) * r1, sy + math.sin(a) * r1)
                cv.itemconfig(it, fill=lerp_color(BG, "#E8903C", ease * 0.55 * (1 - out)), width=4 + 8 * ease)
        self.add_fx(glows + rays, dur, up)

    def wp_blaze_loop(self):
        """작열지대 — 필드 바닥에서 작은 불길이 드문드문 일렁인다 (가볍게)."""
        if getattr(self, "_blaze_on", False):
            return
        self._blaze_on = True

        def tick():
            try:
                if self.game_over or not self.wp_blaze() or len(self.effects) > 40:
                    if self.game_over or not self.wp_blaze():
                        self._blaze_on = False
                        return
                else:
                    foes = [e for e in self.enemies() if e.alive]
                    if foes:
                        e = random.choice(foes)
                        x, y = self.center_of(e.id)
                        self._dw_flame(x + random.uniform(-50, 50), y + 38, random.uniform(0.5, 0.8), 0.8)
            except Exception:
                self._blaze_on = False
                return
            self.root.after(380, tick)
        tick()

    # ---------------- 진입점 ----------------
    def fx_wp_dawn(self, u, sk, h, i, total, tl):
        k = sk["kind"]
        if k.startswith("wp_dn"):
            return self._dw_n(u, k, i, tl)
        if k.startswith("wp_dd"):
            return self._dw_d(u, k, i, tl)
        return self._dw_h(u, k, i, tl)

    # ---------------- 해결사/N — 불꽃 검 ----------------
    def _dw_n(self, u, k, i, tl):
        pal = self._dw_pal()
        wax = bool(u.wp.get("wax"))
        tg = tl[0]
        big = k == "wp_dn_3b"
        if k == "wp_dn_1":                                           # 위에서 아래로
            ms = int(self._dw_cut(tg.id, 90, pal, 0.1, 0.3, 260, ("sword", 160), 1, 1.0) * 1000)
            tail = 120
        elif k == "wp_dn_2":                                         # 가로 → 세로 → 대각선
            beta = (0, 90, 40)[min(i, 2)]
            ms = 0
            for t in tl:
                ms = int(self._dw_cut(t.id, beta, pal, 0.0, 0.2, 230, ("sword", 150) if len(tl) == 1 else None,
                                      1, 0.8) * 1000)
            tail = 50
        else:                                                        # 자세를 잡고 → 돌진
            wind = 0.55 if big else 0.38
            sx, sy = self._dw_origin(u)
            tx, ty = self.center_of(tg.id)
            a = math.atan2(ty - sy, tx - sx)
            self._dw_charge(u, pal, wind, 70 if big else 55)
            self._dw_wpn("sword", pal, lambda p: (sx + math.sin(p * 40) * 1.5, sy, a + math.pi * 0.82, 150), wind, 0, 1)
            go_t = wind
            self._dw_dash(sx, sy, tx - 30, ty + 10, pal, go_t, 0.14)
            ms = int(self._dw_cut(tg.id, 20 if not big else 10, pal, go_t + 0.1, 0.24, 300 if big else 250,
                                  ("sword", 170), 1, 1.7 if big else 1.3) * 1000)
            if big:
                self.root.after(ms, lambda: self._dw_flame(tx, ty + 20, 1.3, 0.9))
            tail = 120
        if wax:                                                      # 불안정 밀랍날개 — 작은 불길
            for t in tl:
                x, y = self.center_of(t.id)
                self.root.after(ms, lambda x=x, y=y: self._dw_flame(x, y + 20, 0.6, 0.6))
        return ms, tail

    # ---------------- 해결사/D — 관 (칼날 4개) ----------------
    def _dw_d(self, u, k, i, tl):
        strong = u.wp.get("coffin_pre", 0) >= 20
        pal = self._dw_pal(strong)
        tg = tl[0]
        if strong and i == 0:
            self._dw_halo(u, pal, 0.7, 80)
        if k in ("wp_dd_1", "wp_dd_1b"):                             # 돌리듯 베고 → 칼날로 찌르기
            self._dw_spin(u, pal, 0.0, 0.2, "case", 1.0, 90)
            self._dw_cut(tg.id, -25, pal, 0.14, 0.2, 230, None, 4, 0.7)
            ms = int(self._dw_stab(u, tg, pal, 0.3, 0.26, "case", 4, 130, 1.0) * 1000)
            return ms, 80
        if k == "wp_dd_2":                                           # 2번 베고 → 칼날이 휘몰아쳐 2회 가격
            self._dw_cut(tg.id, 25, pal, 0.0, 0.2, 240, ("case", 130), 4, 0.8)
            self._dw_cut(tg.id, 155, pal, 0.2, 0.2, 240, ("case", 130), 4, 0.8)
            self._dw_orbit(tg, pal, 0.45, 0.5, 105, 95, "case", 4, 1.5)
            self.root.after(int(0.72 * 1000), lambda: self._dw_hit(tg.id, pal, 0.8))
            self.root.after(int(0.9 * 1000), lambda: self._dw_hit(tg.id, pal, 1.1))
            return 920, 100
        if k == "wp_dd_3":                                           # 관을 세우고 3번 가격
            sx, sy = self._dw_origin(u)
            self._dw_charge(u, pal, 0.3, 55)
            self._dw_wpn("case", pal, lambda p: (sx, sy, -math.pi / 2, 60 + 60 * p), 0.3, 0, 4)
            self._dw_stab(u, tg, pal, 0.3, 0.22, "case", 1, 120, 0.8)
            self._dw_cut(tg.id, 90, pal, 0.55, 0.24, 260, ("case", 140), 2, 0.9)
            ms = int(self._dw_stab(u, tg, pal, 0.85, 0.32, "case", 4, 150, 1.6) * 1000)
            return ms, 100
        if k == "wp_dd_3b":                                          # 사출-정오 — 5번 찌르기, 마지막은 강하게
            last = i == 4
            ms = int(self._dw_stab(u, tg, pal, 0.0, 0.3 if last else 0.22, "case", 4, 150 if last else 125,
                                   1.7 if last else 0.9) * 1000)
            return ms, 70
        # wp_dd_dis — 정오의 해체: 2번 찌르고 → 3번 빙빙 돌며 베고 → 깊게 찔러 칼날을 거둔다
        if i < 2:
            return int(self._dw_stab(u, tg, pal, 0.0, 0.24, "case", 4, 130, 1.0) * 1000), 60
        if i < 4:
            self._dw_orbit(tg, pal, 0.0, 0.34, 110, 95, "case", 4, 1.0, random.uniform(0, 6))
            self.root.after(250, lambda: self._dw_hit(tg.id, pal, 1.0))
            return 250, 60
        ms = int(self._dw_stab(u, tg, pal, 0.0, 0.8, "case", 4, 150, 1.9, deep=True, hold=0.25) * 1000)
        return ms, 520

    # ---------------- 대표/H — 노을빛 검 ----------------
    def _dw_h(self, u, k, i, tl):
        pal = self._dw_pal()
        tg = tl[0]
        sx, sy = self._dw_origin(u)
        if k == "wp_dh_1":                                           # 2번 베기
            self._dw_cut(tg.id, 55, pal, 0.0, 0.2, 240, ("sword", 150), 1, 0.8)
            ms = int(self._dw_cut(tg.id, 125, pal, 0.16, 0.2, 240, ("sword", 150), 1, 1.0) * 1000)
            return ms, 60
        if k == "wp_dh_2":                                           # 가로지르며 4번 베기
            cx, cy = self.center_of(tg.id)
            self._dw_dash(cx - 230, cy, cx + 230, cy, pal, 0.0, 0.34)
            ms = 0
            for n in range(4):
                bx = cx + (n - 1.5) * 55
                ms = int(self._dw_cut(tg.id, (-35, 35, -35, 35)[n], pal, 0.04 + n * 0.07, 0.14, 150, None, 1,
                                      0.7 if n < 3 else 1.1, (bx, cy)) * 1000)
            return ms, 80
        if k == "wp_dh_3":                                           # 아래로 · 위로 · 가로질러 · 뒤에서 내려찍기
            cx, cy = self.center_of(tg.id)
            self._dw_cut(tg.id, 90, pal, 0.0, 0.22, 250, ("sword", 150), 1, 0.8)
            self._dw_cut(tg.id, -90, pal, 0.24, 0.22, 250, ("sword", 150), 1, 0.8)
            self._dw_dash(cx - 220, cy + 10, cx + 220, cy + 10, pal, 0.5, 0.2)
            ms = int(self._dw_cut(tg.id, 90, pal, 0.72, 0.28, 300, ("sword", 170), 1, 1.7, (cx + 40, cy)) * 1000)
            self.root.after(ms, lambda: self._dw_flame(cx + 40, cy + 20, 1.2, 0.8))
            return ms, 100
        # wp_dh_3b — 새벽녘
        order = sorted(tl, key=lambda t: self.center_of(t.id)[0])
        if not order:
            order = tl
        lx, rx = self.center_of(order[0].id)[0], self.center_of(order[-1].id)[0]
        ry = self.center_of(order[0].id)[1]
        if i == 0:                                                   # 모두 가격 + 작은 폭발
            for t in tl:
                self._dw_cut(t.id, 60, pal, 0.0, 0.18, 200, ("sword", 140) if len(tl) == 1 else None, 1, 0.6)
                self.root.after(100, lambda t=t: self._dw_boom(t.id, pal, 0.6))
            return 100, 60
        if i in (1, 2):                                              # 적을 가로지르며 베기
            fwd = i == 1
            x1, x2 = (rx + 90, lx - 90) if fwd else (lx - 90, rx + 90)
            self._dw_dash(x1, ry, x2, ry, pal, 0.0, 0.3)
            seq = sorted(tl, key=lambda t: self.center_of(t.id)[0], reverse=fwd)
            for n, t in enumerate(seq):
                tt = 0.04 + 0.3 * (n + 0.5) / max(1, len(seq)) * 0.85
                self._dw_cut(t.id, (-40, 40)[n % 2], pal, tt - 0.05, 0.16, 190, None, 1, 0.8)
            return 190, 130
        # 4타 — 노을이 지듯 2초 빛을 내다가 매우 크게 벤다
        self._dw_sunset(u, 2.0)
        self._dw_charge(u, pal, 1.8, 70)
        t_cut = 2.0
        self._dw_wpn("sword", pal, lambda p: (sx, sy, -math.pi / 2 - 0.25 + math.sin(p * 30) * 0.01, 150 + 50 * p), 2.0, 0, 1)
        for t in tl:
            cx, cy = self.center_of(t.id)
            self._dw_streak(cx + 330, cy - 160, cx - 330, cy + 160, pal, 0.22, t_cut, 20)
            self.root.after(int((t_cut + 0.08) * 1000), lambda t=t: self._dw_hit(t.id, pal, 2.0))
            self.root.after(int((t_cut + 0.1) * 1000), lambda cx=cx, cy=cy: self._dw_flame(cx, cy + 20, 1.4, 1.0))
        self.root.after(int(t_cut * 1000), lambda: self._wp_ring(sx, sy, 20, 380, pal["glow"], 0.5, 6, 0.8))
        return int((t_cut + 0.12) * 1000), 350
