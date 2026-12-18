# -*- coding: utf-8 -*-
"""시지프 백화점 {르누아르} 이펙트 — 신발관/N(신발·지팡이) · 방송실/H(새장 망치) · 건조장/C(우산·죄수 탄환).
검정·노랑·황금 톤. wp_fx 에서 fx_wp_ren() 으로 들어온다 (피해 ms, 그 뒤 기다릴 ms)."""

import math
import random

from nhc_data import *

RK, RY, RG, RW = "#15110A", "#FFD23F", "#D4AF37", "#FFF3B0"


class WalpurgisFx8Mixin:
    def _rn_pal(self):
        return dict(core=RW, mid=RY, edge=RG, glow="#FFE680", w=1.0, strong=False, tint=RK, n=True)

    def _rn_wave(self, x, y, size, delay):
        """바닥에서 터지는 황금/검정 파동."""
        def go():
            self._wp_ring(x, y, 8, 60 * size, RG, 0.45, 4)
            self._wp_ring(x, y, 4, 40 * size, RK, 0.4, 5)
            self._wp_ring(x, y, 4, 80 * size, RY, 0.5, 2)
            for _ in range(int(5 * size) + 3):
                self.fx_particles_at(x, y, random.choice((RY, RG, RK)))
        self.root.after(int(delay * 1000), go)

    def _rn_hit(self, tid, delay, size=1.0):
        pal = self._rn_pal()
        self.root.after(int(max(0, delay) * 1000), lambda: self._sp_hit(tid, pal, size))

    # ---------------- 도구 ----------------
    def _rn_tool(self, kind, pose, dur, delay=0.0):
        """pose(p) → (x, y, 각도, 크기, 펼침 0~1) 또는 None."""
        cv = self.canvas

        def go():
            if kind == "shoe":
                parts = [cv.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, fill=RK, outline=RG, width=2, tags="fx"),
                         cv.create_line(0, 0, 0, 0, fill=RY, width=3, tags="fx")]
            elif kind == "cane":
                parts = [cv.create_line(0, 0, 0, 0, fill=RK, width=7, capstyle="round", tags="fx"),
                         cv.create_oval(0, 0, 0, 0, fill=RG, outline=RY, width=2, tags="fx"),
                         cv.create_line(0, 0, 0, 0, fill=RY, width=2, tags="fx")]
            elif kind == "hammer":
                parts = [cv.create_line(0, 0, 0, 0, fill=RK, width=7, capstyle="round", tags="fx"),
                         cv.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, fill=RK, outline=RG, width=3, tags="fx"),
                         cv.create_oval(0, 0, 0, 0, outline=RY, width=2, tags="fx"),
                         cv.create_oval(0, 0, 0, 0, fill=RY, outline="", tags="fx")]
            else:
                parts = [cv.create_line(0, 0, 0, 0, fill=RK, width=5, capstyle="round", tags="fx"),
                         cv.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, fill=RK, outline=RG, width=3, smooth=True, tags="fx"),
                         cv.create_line(0, 0, 0, 0, fill=RY, width=2, tags="fx")]

            def up(p, e):
                ps = pose(p)
                if ps is None:
                    for it in parts:
                        cv.coords(it, 0, 0, 0, 0)
                    return
                x, y, a, s, op = ps
                c, sn = math.cos(a), math.sin(a)
                nx, ny = -sn, c

                def pt(d, o):
                    return x - c * d + nx * o, y - sn * d + ny * o
                if kind == "shoe":
                    cv.coords(parts[0], *pt(0, 0), *pt(30 * s, 14 * s), *pt(70 * s, 12 * s), *pt(70 * s, -12 * s),
                              *pt(30 * s, -14 * s))
                    cv.coords(parts[1], *pt(0, 12 * s), *pt(70 * s, 12 * s))
                elif kind == "cane":
                    L = 170 * s
                    cv.coords(parts[0], x, y, *pt(L, 0))
                    ex, ey = pt(L, 0)
                    cv.coords(parts[1], ex - 9, ey - 9, ex + 9, ey + 9)
                    cv.coords(parts[2], x, y, *pt(30 * s, 0))
                elif kind == "hammer":
                    L = 150 * s
                    hx, hy = x, y
                    bx, by = pt(L, 0)
                    cv.coords(parts[0], bx, by, hx, hy)
                    cv.coords(parts[1], *pt(-6 * s, 34 * s), *pt(-6 * s, -34 * s), *pt(40 * s, -34 * s), *pt(40 * s, 34 * s))
                    cx2, cy2 = pt(60 * s, 0)
                    cv.coords(parts[2], cx2 - 16 * s, cy2 - 20 * s, cx2 + 16 * s, cy2 + 20 * s)
                    cv.coords(parts[3], cx2 - 5 * s, cy2 - 5 * s, cx2 + 5 * s, cy2 + 5 * s)
                else:
                    L = 150 * s
                    cv.coords(parts[0], x, y, *pt(L, 0))
                    w = (10 + 52 * op) * s
                    cv.coords(parts[1], *pt(0, 0), *pt(30 * s, w), *pt(75 * s * (0.5 + 0.5 * op), w * 1.1),
                              *pt(100 * s * (0.4 + 0.6 * op), 0), *pt(75 * s * (0.5 + 0.5 * op), -w * 1.1),
                              *pt(30 * s, -w), *pt(0, 0))
                    cv.coords(parts[2], x, y, *pt(L, 0))
            self.add_fx(parts, dur, up)
        if delay:
            self.root.after(int(delay * 1000), go)
        else:
            go()

    def _rn_move(self, kind, ox, oy, tx, ty, delay, dur, lift=0.0, spin=0.0, s=1.0, op=0.0, back=True):
        """주인에서 대상까지 갔다 돌아오는 동작. 피해 시각(초)을 돌려준다."""
        a = math.atan2(ty - oy, tx - ox)

        def pose(p):
            q = math.sin(math.pi * min(1.0, p * (1.0 if back else 0.5))) if back else min(1.0, p / 0.5)
            q = min(1.0, q * 1.1) if back else q
            x = ox + (tx - ox) * q
            y = oy + (ty - oy) * q - lift * math.sin(math.pi * p)
            return x, y, a + spin * (p - 0.5), s, op
        self._rn_tool(kind, pose, dur, delay)
        return delay + dur * 0.5

    def _rn_say(self, x, y, text, delay):
        cv = self.canvas

        def go():
            bg = cv.create_oval(x - 70, y - 22, x + 70, y + 22, fill=RK, outline=RY, width=2, tags="fx")
            tx = cv.create_text(x, y, text=text, fill=RY, font=(self.fm, 16, "bold"), tags="fx")

            def up(p, e):
                dx = random.uniform(-2, 2) * (1 - p)
                cv.move(bg, dx, 0)
                cv.move(tx, dx, 0)
            self.add_fx([bg, tx], 0.7, up)
        self.root.after(int(delay * 1000), go)

    def _rn_hands(self, tl, delay):
        """새장에서 나온 검은 손들이 내려친다."""
        cv = self.canvas
        for t in tl:
            cx, cy = self.center_of(t.id)
            for k in range(5):
                hx = cx - 80 + k * 40
                d = delay + k * 0.06

                def go(hx=hx, cx=cx, cy=cy, t=t):
                    palm = cv.create_oval(0, 0, 0, 0, fill=RK, outline=RG, width=2, tags="fx")
                    fing = [cv.create_line(0, 0, 0, 0, fill=RK, width=5, capstyle="round", tags="fx") for _ in range(4)]

                    def up(p, e):
                        y = cy - 190 + 190 * min(1.0, p / 0.55)
                        cv.coords(palm, hx - 18, y - 14, hx + 18, y + 14)
                        for i, f in enumerate(fing):
                            cv.coords(f, hx - 13 + i * 9, y + 10, hx - 15 + i * 10, y + 34)
                    self.add_fx([palm] + fing, 0.6, up)
                    self.root.after(330, lambda: self._rn_hit(t.id, 0, 0.8))
                self.root.after(int(d * 1000), go)

    def _rn_bullets(self, ox, oy, tl, delay, n=1, size=1.0):
        """죄수 탄환 — 작은 검은 사람 모양이 날아간다."""
        cv = self.canvas
        for k in range(n):
            tg = tl[k % len(tl)]
            tx, ty = self.center_of(tg.id)
            tx += random.uniform(-14, 14)
            ty += random.uniform(-14, 14)
            d = delay + k * 0.1

            def go(tx=tx, ty=ty, tg=tg):
                head = cv.create_oval(0, 0, 0, 0, fill=RK, outline=RY, width=2, tags="fx")
                body = cv.create_line(0, 0, 0, 0, fill=RK, width=5 * size, capstyle="round", tags="fx")
                stripe = cv.create_line(0, 0, 0, 0, fill=RY, width=2, tags="fx")

                def up(p, e):
                    x, y = ox + (tx - ox) * p, oy + (ty - oy) * p
                    cv.coords(head, x - 6 * size, y - 6 * size, x + 6 * size, y + 6 * size)
                    cv.coords(body, x, y + 6 * size, x - (tx - ox) * 0.05, y + 26 * size)
                    cv.coords(stripe, x - 4, y + 12 * size, x + 4, y + 12 * size)
                self.add_fx([head, body, stripe], 0.32, up)
                self.root.after(300, lambda: self._rn_hit(tg.id, 0, 0.8 * size))
            self.root.after(int(d * 1000), go)

    def fx_wp_ren_warn(self, h, target):
        x, y = self.center_of(h.id)
        self._rn_say(x, y - 60, "경고방송!", 0.0)
        tx, ty = self.center_of(target.id)
        self._sp_streak(x, y, tx, ty, self._rn_pal(), 0.0, 0.3, 5)

    # ---------------- 진입점 ----------------
    def fx_wp_ren(self, u, sk, h, i, total, tl):
        k = sk["kind"]
        tg = tl[0]
        tid = tg.id
        ox, oy = self._sp_origin(u)
        tx, ty = self.center_of(tid)
        pal = self._rn_pal()
        w = u.wp
        if k.startswith("wp_rn_"):
            return self._rn_fx_n(k, i, ox, oy, tx, ty, tid, tl)
        if k.startswith("wp_rh_"):
            return self._rn_fx_h(k, w, ox, oy, tx, ty, tid, tl)
        return self._rn_fx_c(k, w, i, total, ox, oy, tx, ty, tid, tl, pal)

    def _rn_fx_n(self, k, i, ox, oy, tx, ty, tid, tl):
        if k == "wp_rn_1":                                  # 검정 신발로 2번 차기
            self._rn_hit(tid, self._rn_move("shoe", ox, oy, tx, ty, 0.0, 0.34, 18), 0.8)
            ms = self._rn_move("shoe", ox, oy, tx, ty, 0.4, 0.34, -10)
            self._rn_hit(tid, ms, 1.0)
            return int(ms * 1000), 160
        if k == "wp_rn_2":                                  # 위로 차고, 가로로 차고, 지팡이로 끌어와 쾅
            ms = self._rn_move("shoe", ox, oy, tx, ty - 40, 0.0, 0.36, 70, -0.8)
            self._rn_hit(tid, ms, 0.8)
            ms = self._rn_move("shoe", ox, oy, tx, ty, 0.45, 0.32, 0)
            self._rn_hit(tid, ms, 0.9)
            self._rn_pull(ox, oy, tx, ty, 0.9)
            self._rn_move("cane", ox, oy - 10, tx, ty - 30, 0.9, 0.5, 20, 1.2, 1.0, 0, False)
            self._rn_wave(tx, ty + 60, 0.8, 1.35)
            self._rn_hit(tid, 1.35, 1.0)
            return 1350, 220
        n = (4 if k == "wp_rn_3b" else 3)
        d = 0.0
        if i == 0:
            self._rn_pull(ox, oy, tx, ty, 0.0)
            d = 0.5
        size = 0.8 + 0.6 * i
        ms = self._rn_move("cane", ox, oy - 10, tx, ty - 30, d, 0.4, 30, 1.0)
        self._rn_wave(tx, ty + 60, size, ms)
        self._rn_hit(tid, ms, size)
        return int(ms * 1000), 120

    def _rn_pull(self, ox, oy, tx, ty, delay):
        pal = self._rn_pal()
        for j in range(3):
            self._sp_streak(tx + (j - 1) * 24, ty, ox + 40, oy + j * 8, pal, delay + j * 0.06, 0.3, 4)

    def _rn_fx_h(self, k, w, ox, oy, tx, ty, tid, tl):
        listen = bool(w.get("fx_listen"))
        if k == "wp_rh_1":                                  # 새장 망치로 2번
            ms = self._rn_move("hammer", ox, oy, tx, ty, 0.0, 0.4, 40, -1.0)
            self._rn_hit(tid, ms, 0.8)
            ms = self._rn_move("hammer", ox, oy, tx, ty, 0.5, 0.4, 40, -1.0)
            self._rn_hit(tid, ms, 1.0)
            return int(ms * 1000), 160
        if k == "wp_rh_2":                                  # 한번 치고 바닥으로 내려치기
            ms = self._rn_move("hammer", ox, oy, tx, ty, 0.0, 0.4, 30, -1.0)
            self._rn_hit(tid, ms, 0.8)
            d = 0.55
            if listen:
                self._rn_say(ox + 30, oy - 70, "#@%!#$!", 0.5)
                d = 1.15
            ms = self._rn_move("hammer", ox, oy, tx, ty + 40, d, 0.5, 120, -1.6)
            self._rn_wave(tx, ty + 60, 1.0, ms)
            self._rn_hit(tid, ms, 1.2)
            return int(ms * 1000), 200
        ms = self._rn_move("hammer", ox, oy + 20, ox + 40, oy + 60, 0.0, 0.3, 0, 0.5, 0.9)     # 손잡이로 바닥을 톡
        self._rn_wave(ox + 40, oy + 80, 0.4, 0.15)
        ms = self._rn_move("hammer", ox, oy, tx, ty, 0.4, 0.35, 0, -1.0)                       # 가로로
        self._rn_hit(tid, ms, 0.8)
        ms = self._rn_move("hammer", ox, oy, tx, ty - 50, 0.85, 0.35, 90, -1.4)                # 위로
        self._rn_hit(tid, ms, 0.9)
        d = 1.3
        if listen:
            self._rn_say(ox + 30, oy - 70, "#@!#%!!#", 1.25)
            self._rn_hands(tl, 1.85)
            d = 1.85
        ms = self._rn_move("hammer", ox, oy, tx, ty + 40, d, 0.5, 130, -1.6)
        self._rn_wave(tx, ty + 60, 1.4, ms)
        self._rn_hit(tid, ms, 1.5 if not listen else 1.8)
        return int(ms * 1000), 260

    def _rn_fx_c(self, k, w, i, total, ox, oy, tx, ty, tid, tl, pal):
        a = math.atan2(ty - oy, tx - ox)
        if k == "wp_rc_1":                                  # 찌르고 위로 베어올리기
            ms = self._rn_move("umbrella", ox, oy, tx, ty, 0.0, 0.34, 0, 0, 1.0, 0.0)
            self._rn_hit(tid, ms, 0.8)
            ms = self._rn_move("umbrella", ox, oy + 30, tx, ty - 50, 0.45, 0.4, -50, -1.2)
            self._rn_hit(tid, ms, 1.0)
            return int(ms * 1000), 160
        if k == "wp_rc_2":                                  # 찌르기, 베기, 펼쳐 쏘기
            ms = self._rn_move("umbrella", ox, oy, tx, ty, 0.0, 0.3)
            ms = self._rn_move("umbrella", ox, oy, tx, ty, 0.4, 0.34, 40, -1.0)
            self._rn_hit(tid, 0.2, 0.7)
            self._rn_hit(tid, ms, 0.8)
            self._rn_move("umbrella", ox, oy, ox + math.cos(a) * 80, oy + math.sin(a) * 80, 0.85, 0.5, 0, 0, 1.0, 1.0, False)
            self._rn_bullets(ox + math.cos(a) * 80, oy + math.sin(a) * 80, tl, 1.1)
            return 1400, 200
        if k == "wp_rc_32":                                 # 퍼니싱 버니싱 피니싱 — 한 발로 3번 밟고, 두 발로 착지하며 밟는다
            for n in range(3):
                d = n * 0.36
                self._rn_stomp(tx + (-18 if n % 2 else 18), ty, d, 0.3)
                self._rn_hit(tid, d + 0.2, 0.7 + 0.15 * n)
                self._rn_wave(tx, ty + 50, 0.5 + 0.2 * n, d + 0.2)
            d = 1.2
            self._rn_stomp(tx - 30, ty, d, 0.42, 190)
            self._rn_stomp(tx + 30, ty, d, 0.42, 190)
            self._rn_wave(tx, ty + 50, 1.8, d + 0.3)
            self._rn_hit(tid, d + 0.3, 1.8)
            return int((d + 0.3) * 1000), 300
        if i < 2:                                           # 우산을 펼치고 손이 튀어나와 친다
            self._rn_move("umbrella", ox, oy - 40, ox, oy - 40, 0.0, 0.5, 0, 0, 1.0, 1.0)
            ms = self._rn_fist(tx, ty, 0.2)
            self._rn_hit(tid, ms, 1.0)
            return int(ms * 1000), 140
        allhit = bool(w.get("fx_all"))                      # 앞으로 펼쳐 죄수 6마리
        fx, fy = ox + math.cos(a) * 80, oy + math.sin(a) * 80
        self._rn_move("umbrella", ox, oy, fx, fy, 0.0, 0.7, 0, 0, 1.0, 1.0, False)
        self._rn_bullets(fx, fy, tl if allhit else [tg for tg in tl], 0.3, 6)
        return 900, 260

    def _rn_fist(self, tx, ty, delay):
        cv = self.canvas

        def go():
            f = cv.create_oval(0, 0, 0, 0, fill=RK, outline=RY, width=3, tags="fx")

            def up(p, e):
                q = min(1.0, p / 0.5)
                x, y = tx - 140 + 140 * q, ty - 110 + 110 * q
                r = 18
                cv.coords(f, x - r, y - r, x + r, y + r)
            self.add_fx([f], 0.45, up)
        self.root.after(int(delay * 1000), go)
        return delay + 0.22

    def _rn_stomp(self, x, y, delay, dur, h=140):
        """위에서 신발이 내려와 밟는다."""
        def pose(p):
            q = min(1.0, p / 0.7)
            q = q * q
            if p > 0.7:
                return x, y - 4, 0.15, 1.0, 0
            return x, y - h * (1 - q) - 4, 0.15 - 0.4 * (1 - q), 1.0, 0
        self._rn_tool("shoe", pose, dur + 0.25, delay)
