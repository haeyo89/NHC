# -*- coding: utf-8 -*-
"""{발푸르기스의 밤} 형상 전용 이펙트 (3) — 잔향·외로움(리볼버·크로스보우, 핑크/하늘) · 호넷-변조(여왕벌 무기, 주황/검정)."""

import math
import random

from nhc_data import *

PK, PK_L, SK = "#FF8FC8", "#FFD3EA", "#8FD8FF"
OR, OR_L, BK = "#FF8A1F", "#FFC04D", "#14110D"


class WalpurgisFx3Mixin:
    # ---------------- 공통: 무기 · 사격 ----------------
    def _wp_gunbody(self, u, tid, kind, dur):
        """시전자 앞에 무기를 그린다. 총구 좌표를 돌려준다."""
        cv = self.canvas
        sx, sy = self.center_of(u.id)
        tx, ty = self.center_of(tid)
        ox, oy = sx + 20, sy - 26
        a = math.atan2(ty - oy, tx - ox)
        c, s = math.cos(a), math.sin(a)
        nx, ny = -s, c
        items = []

        def ln(x1, y1, x2, y2, col, w):
            items.append(cv.create_line(x1, y1, x2, y2, fill=col, width=w, capstyle="round", tags="fx"))

        if kind == "revolver":
            mx, my = ox + c * 50, oy + s * 50
            ln(ox, oy, mx, my, SK, 12)
            ln(ox, oy, mx, my, PK, 7)
            items.append(cv.create_oval(ox + c * 14 - 13, oy + s * 14 - 13, ox + c * 14 + 13, oy + s * 14 + 13,
                                        fill=PK_L, outline=SK, width=3, tags="fx"))
            ln(ox, oy, ox + math.cos(a + 1.9) * 24, oy + math.sin(a + 1.9) * 24, PK, 9)
        elif kind == "crossbow":
            mx, my = ox + c * 62, oy + s * 62
            ln(ox, oy, mx, my, SK, 11)
            ln(ox, oy, mx, my, PK, 6)
            e1 = (mx - c * 16 + nx * 36, my - s * 16 + ny * 36)
            e2 = (mx - c * 16 - nx * 36, my - s * 16 - ny * 36)
            for e in (e1, e2):
                ln(mx, my, e[0], e[1], PK, 7)
            ln(e1[0], e1[1], ox + c * 28, oy + s * 28, PK_L, 2)
            ln(e2[0], e2[1], ox + c * 28, oy + s * 28, PK_L, 2)
        elif kind == "rifle":
            mx, my = ox + c * 82, oy + s * 82
            ln(ox - c * 24, oy - s * 24, ox, oy, BK, 11)
            ln(ox, oy, mx, my, BK, 10)
            ln(ox, oy, mx, my, OR, 5)
            ln(ox + c * 4, oy + s * 4, ox + c * 38, oy + s * 38, OR, 15)
            ln(ox + c * 4, oy + s * 4, ox + c * 38, oy + s * 38, BK, 7)
        else:                                           # shotgun
            mx, my = ox + c * 58, oy + s * 58
            for off, col in ((-4, OR), (4, OR_L)):
                ln(ox + nx * off, oy + ny * off, mx + nx * off, my + ny * off, BK, 11)
                ln(ox + nx * off, oy + ny * off, mx + nx * off, my + ny * off, col, 6)
            ln(ox + c * 12, oy + s * 12, ox + c * 34, oy + s * 34, OR, 17)
            ln(ox + c * 12, oy + s * 12, ox + c * 34, oy + s * 34, BK, 9)
        self.add_fx(items, dur)
        return mx, my

    def _wp_shot(self, mx, my, tx, ty, c1, c2, dur=0.09, width=4, small=True):
        cv = self.canvas
        fl = cv.create_oval(mx - 12, my - 12, mx + 12, my + 12, fill=c1, outline=c2, width=3, tags="fx")
        self.add_fx([fl], 0.07)
        glow = cv.create_line(mx, my, mx, my, fill=c2, width=width + 5, capstyle="round", tags="fx")
        core = cv.create_line(mx, my, mx, my, fill=c1, width=width, capstyle="round", tags="fx")

        def up(p, e):
            x, y = mx + (tx - mx) * p, my + (ty - my) * p
            x0, y0 = mx + (tx - mx) * max(0, p - 0.4), my + (ty - my) * max(0, p - 0.4)
            for it in (glow, core):
                cv.coords(it, x0, y0, x, y)
            f = max(0.0, (p - 0.75) / 0.25)
            cv.itemconfig(glow, fill=lerp_color(c2, BG, f))
            cv.itemconfig(core, fill=lerp_color(c1, BG, f))
        self.add_fx([glow, core], dur, up)
        self.root.after(int(dur * 900), lambda: self._wp_ring(tx, ty, 6, 34, c2, 0.25, 3))

    def _wp_bolt(self, mx, my, tx, ty, dur=0.18, big=1.0):
        cv = self.canvas
        ang = math.atan2(ty - my, tx - mx)
        c, s = math.cos(ang), math.sin(ang)
        glow = cv.create_line(mx, my, mx, my, fill=SK, width=int(10 * big), capstyle="round", tags="fx")
        shaft = cv.create_line(mx, my, mx, my, fill=PK, width=int(5 * big), capstyle="round", tags="fx")
        head = cv.create_polygon(0, 0, 0, 0, 0, 0, fill=PK_L, outline=PK, tags="fx")

        def up(p, e):
            x, y = mx + (tx - mx) * p, my + (ty - my) * p
            x0, y0 = x - c * 50 * big, y - s * 50 * big
            cv.coords(glow, x0, y0, x, y)
            cv.coords(shaft, x0, y0, x, y)
            cv.coords(head, x + c * 14, y + s * 14, x - s * 7 * big, y + c * 7 * big, x + s * 7 * big, y - c * 7 * big)
        self.add_fx([glow, shaft, head], dur, up)
        self.root.after(int(dur * 900), lambda: self._wp_ring(tx, ty, 8, 50 * big, PK, 0.3, 4))

    # ---------------- 잔향·외로움 ----------------
    def _wp_cylinder(self, u, eject=6, reload=False, dur=1.0, loaded=6, spread=0.4):
        """리볼버 실린더를 보여주고 탄환이 빠져나간다 (재장전이면 다시 채워진다)."""
        cv = self.canvas
        sx, sy = self.center_of(u.id)
        cx, cy, R = sx, sy - 105, 36
        body = cv.create_oval(cx - R, cy - R, cx + R, cy + R, fill="#1E2540", outline=SK, width=3, tags="fx")
        chambers = [cv.create_oval(0, 0, 0, 0, fill=PK, outline=PK_L, width=2, tags="fx") for _ in range(6)]
        casings = [cv.create_oval(0, 0, 0, 0, fill=PK_L, outline=PK, tags="fx") for _ in range(6)]

        def up(p, e):
            show = min(1.0, p / 0.12)
            fade = max(0.0, (p - 0.9) / 0.1)
            r = R * show
            cv.coords(body, cx - r, cy - r, cx + r, cy + r)
            cv.itemconfig(body, outline=lerp_color(SK, BG, fade), fill=lerp_color("#1E2540", BG, fade))
            for j in range(6):
                a = -math.pi / 2 + math.tau * j / 6 + p * 2.0
                px, py = cx + math.cos(a) * r * 0.58, cy + math.sin(a) * r * 0.58
                k = j - (loaded - eject)
                ej = 0 <= k and j < loaded
                t0 = 0.12 + spread * max(k, 0) / 6
                filled = j < loaded and not (ej and p > t0)
                if reload and p > 0.62 + 0.04 * j:
                    filled = True
                cr = 7 * show
                cv.coords(chambers[j], px - cr, py - cr, px + cr, py + cr)
                cv.itemconfig(chambers[j], fill=lerp_color(PK if filled else "#0B0F20", BG, fade),
                              outline=lerp_color(PK_L if filled else "#3A4470", BG, fade))
                if ej and t0 < p < t0 + 0.2:
                    q = (p - t0) / 0.2
                    qx, qy = px + (j - 2.5) * 14 * q, py + 70 * q * q + 12 * q
                    cv.coords(casings[j], qx - 5, qy - 5, qx + 5, qy + 5)
                    cv.itemconfig(casings[j], fill=lerp_color(PK_L, BG, q), outline=lerp_color(PK, BG, q))
                else:
                    cv.coords(casings[j], 0, 0, 0, 0)
        self.add_fx([body] + chambers + casings, dur, up)

    def fx_wp_echo(self, u, k, i, total, tl):
        tg = tl[0]
        tx, ty = self.center_of(tg.id)
        if k == "wp_echo_1":                               # 리볼버 2발 → 실린더 탄 배출
            mx, my = self._wp_gunbody(u, tg.id, "revolver", 0.5)
            self._wp_shot(mx, my, tx, ty, PK_L, PK)
            self.root.after(100, lambda: self._wp_shot(mx, my, tx, ty, PK_L, SK))
            have = max(0, u.wp.get("ammo", 6))
            self.root.after(260, lambda: self._wp_cylinder(u, min(2, have), False, 0.8, have))
            return 220, 350
        if k == "wp_echo_1b":                              # 6발 난사 → 마지막에 6발 배출 + 재장전
            mx, my = self._wp_gunbody(u, tg.id, "revolver", 0.25)
            self._wp_shot(mx, my, tx, ty, PK_L, PK if i % 2 == 0 else SK, 0.06)
            if i == total - 1:
                self.root.after(120, lambda: self._wp_cylinder(u, 6, True, 1.0, 6, 0.14))
                return 100, 700
            return 80
        if k == "wp_echo_2":                               # 리볼버 1발 → 배출 → 크로스보우 2발
            mx, my = self._wp_gunbody(u, tg.id, "revolver", 0.45)
            self._wp_shot(mx, my, tx, ty, PK_L, PK)
            have = max(0, u.wp.get("ammo", 6))
            self.root.after(160, lambda: self._wp_cylinder(u, min(1, have), False, 0.7, have))

            def bow():
                bx, by = self._wp_gunbody(u, tg.id, "crossbow", 0.55)
                self._wp_bolt(bx, by, tx, ty)
                self.root.after(230, lambda: self._wp_bolt(bx, by, tx, ty))
            self.root.after(620, bow)
            return 620 + 230 + 170, 0
        if k == "wp_echo_3":                               # 잔향이 심지로 모여 발사
            bx, by = self._wp_gunbody(u, tg.id, "crossbow", 0.85)
            self._wp_gather(bx, by, 0.55, 18, 1.0)
            self.root.after(560, lambda: self._wp_bolt(bx, by, tx, ty, 0.2, 1.4))
            return 560 + 190, 0
        # wp_echo_3b — 더 오래 차징 → 모든 적에게 동시 발사
        bx, by = self._wp_gunbody(u, tg.id, "crossbow", 1.7)
        self._wp_gather(bx, by, 1.2, 40, 1.8)
        for t in tl:
            ex, ey = self.center_of(t.id)
            self.root.after(1220, lambda ex=ex, ey=ey: self._wp_bolt(bx, by, ex, ey, 0.22, 1.8))
        return 1220 + 200, 0

    def _wp_gather(self, bx, by, dur, n, scale):
        """잔향(분홍·하늘 빛 알갱이)이 크로스보우 심지로 모여든다."""
        cv = self.canvas
        pts = []
        for _ in range(n):
            a = random.random() * math.tau
            d = random.uniform(80, 170) * scale
            pts.append((a, d, random.choice((PK, SK, PK_L)), cv.create_oval(0, 0, 0, 0, fill=PK, outline="", tags="fx")))
        core = cv.create_oval(0, 0, 0, 0, fill=PK_L, outline=SK, width=2, tags="fx")

        def up(p, e):
            for a, d, col, it in pts:
                q = min(1.0, p * 1.15) ** 1.6
                r = d * (1 - q)
                x, y = bx + math.cos(a + q * 2.5) * r, by + math.sin(a + q * 2.5) * r
                s = 4 * (1 - 0.4 * q)
                cv.coords(it, x - s, y - s, x + s, y + s)
                cv.itemconfig(it, fill=col)
            cr = (6 + 16 * scale * p) * (1 + 0.1 * math.sin(p * 40))
            cv.coords(core, bx - cr, by - cr, bx + cr, by + cr)
        self.add_fx([p[3] for p in pts] + [core], dur, up)

    # ---------------- 호넷-변조 ----------------
    def fx_wp_hornet(self, u, k, i, total, tl):
        tg = tl[0]
        tx, ty = self.center_of(tg.id)
        if k == "wp_hornet_1":                             # 라이플 2연사 (타당 1발)
            mx, my = self._wp_gunbody(u, tg.id, "rifle", 0.3)
            self._wp_shot(mx, my, tx, ty, OR_L, OR, 0.07)
            return 110
        if k == "wp_hornet_2":                             # 샷건으로 변조 후 3발
            pre = 0
            if i == 0:
                self._wp_transform(u)
                pre = 320
            self.root.after(pre, lambda: self._wp_blast(u, tg))
            return pre + 170
        if i < 3:                                          # 스킬 3 — 1~3타 라이플
            mx, my = self._wp_gunbody(u, tg.id, "rifle", 0.3)
            self._wp_shot(mx, my, tx, ty, OR_L, OR, 0.07)
            return 110
        self._wp_transform(u)                              # 4타 — 변조 + 총돌리기 2바퀴 + 일제 발포
        self._wp_spin(u, 0.2, 0.7)

        def fire():
            mx, my = self._wp_gunbody(u, tg.id, "shotgun", 0.3)
            for t in tl:
                ex, ey = self.center_of(t.id)
                self._wp_pellets(mx, my, ex, ey)
            self.root.after(250, lambda: self._wp_reload(u))
        self.root.after(950, fire)
        return 950 + 190, 650

    def _wp_transform(self, u):
        sx, sy = self.center_of(u.id)
        ox, oy = sx + 40, sy - 26
        self._wp_ring(ox, oy, 8, 70, OR_L, 0.35, 5, 1.0)
        fl = self.canvas.create_oval(ox - 28, oy - 28, ox + 28, oy + 28, fill=OR, outline=BK, width=3, tags="fx")
        self.add_fx([fl], 0.25, lambda p, e: self.canvas.itemconfig(fl, fill=lerp_color(OR_L, BG, p)))

    def _wp_pellets(self, mx, my, tx, ty):
        cv = self.canvas
        fl = cv.create_oval(mx - 18, my - 18, mx + 18, my + 18, fill=OR_L, outline=OR, width=4, tags="fx")
        self.add_fx([fl], 0.09)
        base = math.atan2(ty - my, tx - mx)
        dist = math.hypot(tx - mx, ty - my)
        pel = [(base + random.uniform(-0.2, 0.2), dist * random.uniform(0.85, 1.1),
                cv.create_oval(0, 0, 0, 0, fill=random.choice((OR, OR_L)), outline=BK, tags="fx"))
               for _ in range(9)]

        def up(p, e):
            for a, d, it in pel:
                x, y = mx + math.cos(a) * d * p, my + math.sin(a) * d * p
                cv.coords(it, x - 4, y - 4, x + 4, y + 4)
        self.add_fx([x[2] for x in pel], 0.16, up)
        self.root.after(150, lambda: (self._wp_ring(tx, ty, 8, 60, OR, 0.3, 5),
                                      self.fx_particles_at(tx, ty, OR_L)))

    def fx_particles_at(self, x, y, color):
        cv = self.canvas
        its = [(random.random() * math.tau, random.uniform(30, 80),
                cv.create_oval(0, 0, 0, 0, fill=color, outline="", tags="fx")) for _ in range(8)]

        def up(p, e):
            for a, d, it in its:
                cx, cy = x + math.cos(a) * d * p, y + math.sin(a) * d * p
                s = 3 * (1 - p)
                cv.coords(it, cx - s, cy - s, cx + s, cy + s)
        self.add_fx([i[2] for i in its], 0.4, up)

    def _wp_blast(self, u, tg):
        tx, ty = self.center_of(tg.id)
        mx, my = self._wp_gunbody(u, tg.id, "shotgun", 0.3)
        self._wp_pellets(mx, my, tx, ty)
        self.shakes[tg.id] = max(self.shakes.get(tg.id, 0), 0.25)

    def _wp_spin(self, u, delay, dur):
        """무기를 가볍게 2바퀴 돌리는 총돌리기."""
        cv = self.canvas
        sx, sy = self.center_of(u.id)
        ox, oy = sx + 20, sy - 26

        def go():
            e = cv.create_line(ox, oy, ox, oy, fill=BK, width=14, capstyle="round", tags="fx")
            b = cv.create_line(ox, oy, ox, oy, fill=OR, width=8, capstyle="round", tags="fx")
            g = cv.create_line(ox, oy, ox, oy, fill=OR_L, width=14, capstyle="round", tags="fx")

            def up(p, ev):
                a = -math.pi / 2 + p * math.tau * 2
                c, s = math.cos(a), math.sin(a)
                cv.coords(e, ox - c * 20, oy - s * 20, ox + c * 52, oy + s * 52)
                cv.coords(b, ox - c * 20, oy - s * 20, ox + c * 52, oy + s * 52)
                cv.coords(g, ox + c * 8, oy + s * 8, ox + c * 26, oy + s * 26)
            self.add_fx([e, b, g], dur, up)
        self.root.after(int(delay * 1000), go)

    def _wp_reload(self, u):
        """빈 탄창이 빠지고 새 탄창이 들어간다."""
        cv = self.canvas
        sx, sy = self.center_of(u.id)
        x, y = sx + 36, sy - 8
        old = cv.create_rectangle(x - 7, y - 16, x + 7, y + 16, fill=OR, outline=BK, width=2, tags="fx")
        new = cv.create_rectangle(x - 7, y + 60, x + 7, y + 92, fill=OR_L, outline=BK, width=2, tags="fx")

        def up(p, e):
            if p < 0.45:
                q = p / 0.45
                cv.coords(old, x - 7, y - 16 + 80 * q * q, x + 7, y + 16 + 80 * q * q)
                cv.itemconfig(old, fill=lerp_color(OR, BG, q))
            else:
                cv.coords(old, 0, 0, 0, 0)
            q2 = min(1.0, max(0.0, (p - 0.4) / 0.4))
            ny = y + 60 * (1 - q2)
            cv.coords(new, x - 7, ny - 16, x + 7, ny + 16)
            if p > 0.85:
                cv.itemconfig(new, fill=lerp_color(OR_L, BG, (p - 0.85) / 0.15))
        self.add_fx([old, new], 0.75, up)
        self.root.after(520, lambda: self._wp_ring(x, y - 6, 4, 28, OR_L, 0.25, 3, 1.0))
