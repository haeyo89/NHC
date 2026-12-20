"""히든 보스전 이펙트 — 검정 · 청록 · 남색, 지령은 작은 하늘색 반짝이, 배경은 밝은 하늘 / 검정."""
import math
import random

from nhc_data import *
from nhc_hx import (HX_SKY, HX_TEAL, HX_TEAL_D, HX_NAVY, HX_NAVY_D, HX_BLACK, HX_BG)


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _kf(t, keys):
    """keys: [(시각, (값, ...)), ...] — 사이를 부드럽게 보간한다."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            q = _smooth((t - t0) / max(1e-6, t1 - t0))
            return tuple(x + (y - x) * q for x, y in zip(a, b))
    return keys[-1][1]


class HiddenFxMixin:
    # ---------------- 배경 ----------------
    def hx_draw_bg(self):
        cv = self.canvas
        if self.__dict__.get("_hx_bg_drawn"):
            return
        self._hx_bg_drawn = True
        n = 18
        top, bot = "#2C8FC0", "#02050A"
        bh = WIN_H / n
        for i in range(n):
            c = lerp_color(top, bot, _smooth(i / (n - 1) * 1.15))
            cv.create_rectangle(0, i * bh, WIN_W, (i + 1) * bh + 1, fill=c, outline="", tags="hxbg")
        cx = WIN_W / 2
        for k, (dx, w) in enumerate(((-330, 70), (-150, 40), (0, 90), (160, 45), (340, 75))):
            cv.create_polygon(cx + dx * 0.15, 0, cx + dx * 0.15 + w, 0, cx + dx * 1.5 + w * 2.6, WIN_H,
                              cx + dx * 1.5 - w * 0.6, WIN_H, fill="#9BE3FF", outline="",
                              stipple="gray12", tags="hxbg")
        cv.create_oval(cx - 360, -170, cx + 360, 150, fill="#BDEEFF", outline="", stipple="gray25", tags="hxbg")
        cv.create_oval(cx - 190, -110, cx + 190, 80, fill="#E6FAFF", outline="", stipple="gray50", tags="hxbg")
        rnd = random.Random(11)
        tw = bool(self.active_blink_on)
        for i in range(46):
            x, y = rnd.uniform(0, WIN_W), rnd.uniform(0, WIN_H * 0.85)
            s = rnd.uniform(1.5, 4.5) * (1.0 if (i % 2 == 0) == tw else 0.55)
            col = HX_SKY if y < WIN_H * 0.5 else HX_TEAL
            cv.create_polygon(x, y - s * 2, x + s * 0.6, y - s * 0.6, x + s * 2, y, x + s * 0.6, y + s * 0.6,
                              x, y + s * 2, x - s * 0.6, y + s * 0.6, x - s * 2, y, x - s * 0.6, y - s * 0.6,
                              fill=col, outline="", tags="hxbg")

    # ---------------- 도형 도우미 ----------------
    def _hx_ring(self, x, y, r0, r1, color, dur=0.35, width=3, delay=0.0):
        def go():
            it = self.canvas.create_oval(x, y, x, y, outline=color, width=width, tags="fx")

            def up(p, e):
                r = r0 + (r1 - r0) * p
                self.canvas.coords(it, x - r, y - r, x + r, y + r)
                self.canvas.itemconfig(it, outline=lerp_color(color, HX_BG, p * 0.9))
            up(0, None)
            self.add_fx([it], dur, up)
        self.root.after(int(delay * 1000), go)

    def _hx_burst(self, x, y, color, n=10, spread=60, size=3, dur=0.45, delay=0.0):
        def go():
            cv = self.canvas
            items, vel = [], []
            for _ in range(n):
                a = random.random() * math.tau
                sp = spread * (0.4 + random.random() * 0.8)
                items.append(cv.create_oval(x, y, x, y, fill=color, outline="", tags="fx"))
                vel.append((math.cos(a) * sp, math.sin(a) * sp))

            def up(p, e):
                for it, (vx, vy) in zip(items, vel):
                    cx, cy = x + vx * p, y + vy * p
                    s = size * (1 - p * 0.8)
                    cv.coords(it, cx - s, cy - s, cx + s, cy + s)
                    cv.itemconfig(it, fill=lerp_color(color, HX_BG, p))
            up(0, None)
            self.add_fx(items, dur, up)
        self.root.after(int(delay * 1000), go)

    def _hx_shake_hit(self, tid, delay, power=0.3):
        def go():
            self.shakes[tid] = max(self.shakes.get(tid, 0), power)
            self.fx_flash(tid, HX_TEAL, "gray25")
            self.render()
        self.root.after(int(delay * 1000), go)

    # ---------------- 손 ----------------
    def _hx_hand_new(self):
        cv = self.canvas
        palm = cv.create_rectangle(0, 0, 0, 0, fill=HX_BLACK, outline=HX_TEAL, width=2, tags="fx")
        fing = [cv.create_rectangle(0, 0, 0, 0, fill=HX_NAVY_D, outline=HX_TEAL, width=2, tags="fx")
                for _ in range(4)]
        thumb = cv.create_line(0, 0, 0, 0, fill=HX_NAVY, width=9, capstyle="round", tags="fx")
        return [palm] + fing + [thumb]

    def _hx_hand_set(self, its, cx, cy, s, op, sy=1):
        cv = self.canvas

        def Y(d):
            return cy + sy * d * s

        def rect(it, x0, d0, x1, d1):
            ya, yb = sorted((Y(d0), Y(d1)))
            cv.coords(it, x0, ya, x1, yb)
        L = cx - 0.5 * s
        rect(its[0], L, -0.45, cx + 0.5 * s, 0.45)
        for i in range(4):
            x0 = L + i * 0.26 * s
            rect(its[1 + i], x0, -0.45 - 0.8 * op, x0 + 0.22 * s, -0.40 + 0.5 * (1 - op))
        tipx = (cx - 0.95 * s) * op + (cx - 0.12 * s) * (1 - op)
        tipd = -0.2 * op + 0.02 * (1 - op)
        cv.coords(its[5], cx - 0.48 * s, Y(0.18), tipx, Y(tipd))

    def _hx_hand_anim(self, keys, dur, delay=0.0):
        def go():
            its = self._hx_hand_new()

            def up(p, e):
                cx, cy, s, op, sy = _kf(p * dur, keys)
                self._hx_hand_set(its, cx, cy, s, op, -1 if sy < 0 else 1)
            up(0, None)
            self.add_fx(its, dur, up)
        self.root.after(int(delay * 1000), go)

    # ---------------- 지령 — 작은 하늘색 반짝이 ----------------
    def hx_fx_cmd(self, tid):
        cv = self.canvas
        tx, ty = self.center_of(tid)
        stars = []
        for _ in range(14):
            stars.append(dict(x=tx + random.uniform(-70, 70), y=ty + random.uniform(-45, 45),
                              s=random.uniform(3, 7), ph=random.uniform(0, 0.5),
                              it=cv.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                                                   fill=random.choice((HX_SKY, "#BDEEFF", HX_SKY)),
                                                   outline="", tags="fx")))

        def up(p, e):
            for st in stars:
                f = max(0.0, min(1.0, (p - st["ph"]) / 0.5))
                s = st["s"] * math.sin(math.pi * f)
                x, y = st["x"], st["y"] - 18 * p
                c = 0.28 * s
                cv.coords(st["it"], x, y - s, x + c, y - c, x + s, y, x + c, y + c,
                          x, y + s, x - c, y + c, x - s, y, x - c, y - c)
        up(0, None)
        self.add_fx([st["it"] for st in stars], 0.95, up)
        self.fx_flash(tid, HX_SKY, "gray12")
        return 450

    # ---------------- 거대 주먹 — 주먹을 두 번 쥐고 내리친다 ----------------
    def hx_fx_fist(self, sid, tid):
        sx, sy = self.center_of(sid)
        tx, ty = self.center_of(tid)
        k = [(0, (sx, sy, 40, 1, 1)), (0.30, (tx, ty - 90, 62, 1, 1)),
             (0.42, (tx, ty - 90, 60, 0, 1)), (0.50, (tx, ty - 98, 64, 0, 1)),
             (0.60, (tx, ty - 98, 64, 1, 1)), (0.72, (tx, ty - 98, 62, 0, 1)),
             (0.80, (tx, ty - 125, 68, 0, 1)), (0.92, (tx, ty - 8, 92, 0, 1)),
             (1.10, (tx, ty - 8, 92, 0, 1))]
        self._hx_hand_anim(k, 1.15)
        for d in (0.42, 0.72):
            self._hx_ring(tx, ty - 95, 30, 8, HX_SKY, 0.25, 2, d)
        self._hx_ring(tx, ty, 14, 90, HX_TEAL, 0.4, 4, 0.92)
        self._hx_burst(tx, ty, HX_TEAL, 12, 70, 3, 0.45, 0.92)
        self._hx_shake_hit(tid, 0.92, 0.32)
        return 920

    # ---------------- 압축 — 손을 펴고 확 쥐어잡는다 (2회) ----------------
    def hx_fx_press(self, sid, tid):
        sx, sy = self.center_of(sid)
        tx, ty = self.center_of(tid)
        k = [(0, (sx, sy, 40, 1, 1)), (0.30, (tx, ty - 14, 100, 1, 1)),
             (0.40, (tx, ty - 14, 100, 1, 1)), (0.50, (tx, ty - 8, 62, 0, 1)),
             (0.68, (tx, ty - 14, 100, 1, 1)), (0.80, (tx, ty - 8, 62, 0, 1)),
             (1.00, (tx, ty - 8, 62, 0, 1))]
        self._hx_hand_anim(k, 1.05)
        for d in (0.40, 0.68):
            self._hx_ring(tx, ty, 105, 8, HX_SKY, 0.16, 3, d)
        for d in (0.50, 0.80):
            self._hx_burst(tx, ty, HX_NAVY, 8, 50, 4, 0.35, d)
            self._hx_burst(tx, ty, HX_TEAL, 6, 40, 3, 0.35, d)
            self._hx_shake_hit(tid, d, 0.22)
        return (500, 800)

    # ---------------- 연속 주먹 — 편 손으로 바닥을 3번 내려친다 ----------------
    def hx_fx_chain(self, sid, tid):
        sx, sy = self.center_of(sid)
        tx, ty = self.center_of(tid)
        up_y, dn_y = ty - 150, ty - 30
        k = [(0, (sx, sy, 40, 1, -1)), (0.28, (tx, up_y, 84, 1, -1)),
             (0.40, (tx, dn_y, 84, 1, -1)), (0.52, (tx, up_y + 30, 84, 1, -1)),
             (0.64, (tx, dn_y, 84, 1, -1)), (0.76, (tx, up_y + 15, 84, 1, -1)),
             (0.88, (tx, dn_y, 90, 1, -1)), (1.05, (tx, dn_y, 90, 1, -1))]
        self._hx_hand_anim(k, 1.1)
        gy = ty + 42
        for i, d in enumerate((0.40, 0.64, 0.88)):
            self._hx_flat_wave(tx, gy, 60 + 25 * i, HX_TEAL if i < 2 else HX_SKY, d)
            self._hx_shake_hit(tid, d, 0.18 + 0.08 * i)
        self._hx_burst(tx, gy - 10, HX_NAVY, 12, 80, 4, 0.5, 0.88)
        return 880

    def _hx_flat_wave(self, x, y, w, color, delay):
        def go():
            it = self.canvas.create_oval(x, y, x, y, outline=color, width=3, tags="fx")

            def up(p, e):
                rw, rh = w * (0.3 + p * 1.7), w * 0.16 * (0.3 + p * 1.7)
                self.canvas.coords(it, x - rw, y - rh, x + rw, y + rh)
                self.canvas.itemconfig(it, outline=lerp_color(color, HX_BG, p))
            up(0, None)
            self.add_fx([it], 0.4, up)
        self.root.after(int(delay * 1000), go)

    # ---------------- 잠금 — 문자를 휘갈겨 쏘아 작게 폭발 ----------------
    def hx_fx_lock(self, sid, tid):
        cv = self.canvas
        sx, sy = self.center_of(sid)
        tx, ty = self.center_of(tid)
        ch = random.choice(("E", "F", "G", "%"))
        px, py = sx + (40 if tx > sx else -40), sy - 70
        self._hx_hand_anim([(0, (sx, sy, 38, 1, 1)), (0.2, (px, py + 46, 54, 0.7, 1)),
                            (0.45, (px + 6, py + 48, 54, 0.6, 1)), (0.6, (px, py + 50, 54, 1, 1)),
                            (0.8, (px, py + 50, 54, 1, 1))], 0.8)
        lines = []
        for _ in range(8):
            pts = [(px + random.uniform(-34, 34), py + random.uniform(-34, 34)) for _ in range(6)]
            lines.append((pts, cv.create_line(0, 0, 0, 0, fill=random.choice((HX_TEAL, HX_SKY, HX_NAVY)),
                                              width=3, tags="fx")))
        shadow = cv.create_text(px + 3, py + 3, text=ch, fill=HX_NAVY_D, font=(self.fm, 12, "bold"),
                                tags="fx", state="hidden")
        glyph = cv.create_text(px, py, text=ch, fill=HX_TEAL, font=(self.fm, 12, "bold"),
                               tags="fx", state="hidden")
        dur = 1.0

        def up(p, e):
            t = p * dur
            for i, (pts, it) in enumerate(lines):
                q = max(0.0, min(1.0, (t - i * 0.045) / 0.14))
                m = q * (len(pts) - 1)
                n = int(m)
                seg = pts[:n + 1]
                if n < len(pts) - 1:
                    a, b = pts[n], pts[n + 1]
                    f = m - n
                    seg = seg + [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)]
                if len(seg) >= 2 and t < 0.62:
                    cv.coords(it, *[c for pt in seg for c in pt])
                else:
                    cv.coords(it, 0, 0, 0, 0)
            if 0.42 <= t < 0.88:
                size = int(24 + 44 * _smooth((t - 0.42) / 0.12))
                if t < 0.62:
                    x, y = px, py
                else:
                    f = _smooth((t - 0.62) / 0.26)
                    x, y = px + (tx - px) * f, py + (ty - py) * f
                    if random.random() < 0.6:
                        self._hx_burst(x, y, HX_SKY, 1, 18, 2, 0.25)
                for it in (shadow, glyph):
                    cv.itemconfig(it, state="normal", font=(self.fm, max(14, size - (int((t - 0.62) * 60) if t > 0.62 else 0)), "bold"))
                cv.coords(shadow, x + 3, y + 3)
                cv.coords(glyph, x, y)
            else:
                cv.itemconfig(shadow, state="hidden")
                cv.itemconfig(glyph, state="hidden")
        up(0, None)
        self.add_fx([it for _, it in lines] + [shadow, glyph], dur, up)
        self._hx_ring(tx, ty, 6, 46, HX_TEAL, 0.3, 3, 0.88)
        self._hx_burst(tx, ty, HX_TEAL, 10, 48, 3, 0.4, 0.88)
        self._hx_burst(tx, ty, HX_NAVY, 6, 36, 4, 0.4, 0.88)
        self._hx_shake_hit(tid, 0.88, 0.2)
        return 880

    # ---------------- 뒤틀린 검 — 아군 머리 위로 대검이 내려치고 폭발, 바닥에 자국 ----------------
    def hx_fx_sword(self, targets):
        cv = self.canvas
        self.add_fx([cv.create_rectangle(0, 0, WIN_W, WIN_H, fill=HX_BLACK, outline="",
                                         stipple="gray50", tags="fx")], 0.9)
        for i, a in enumerate(targets):
            self._hx_greatsword(a.id, 0.12 * i)

    def _hx_greatsword(self, tid, delay):
        def go():
            cv = self.canvas
            tx, ty = self.center_of(tid)
            gy = ty + 52
            top, hit_t, dur = -140, 0.5, 0.75
            blade = cv.create_polygon(0, 0, 0, 0, 0, 0, fill=HX_BLACK, outline=HX_TEAL, width=2, tags="fx")
            edge = cv.create_line(0, 0, 0, 0, fill=HX_SKY, width=2, tags="fx")
            guard = cv.create_polygon(0, 0, 0, 0, 0, 0, fill=HX_NAVY, outline=HX_TEAL, width=2, tags="fx")
            grip = cv.create_line(0, 0, 0, 0, fill=HX_NAVY_D, width=8, capstyle="round", tags="fx")
            aura = cv.create_oval(0, 0, 0, 0, outline=HX_TEAL, width=2, tags="fx")
            items = [aura, grip, blade, guard, edge]
            L = 150

            def up(p, e):
                t = p * dur
                q = _smooth(min(1.0, t / hit_t)) ** 1.6
                tip = top + (gy - top) * q
                wob = (1 - q) * 10 * math.sin(t * 40)
                x = tx + wob
                ys = [tip - L + L * k / 6.0 for k in range(7)]
                lw = [0, 17, 11, 19, 10, 16, 0]
                lw[6] = 2
                left = [(x - lw[k] - (4 if k % 2 else -4), ys[k]) for k in range(7)]
                right = [(x + lw[k] + (4 if k % 2 else -4), ys[k]) for k in range(7)]
                pts = [c for pt in left + right[::-1] for c in pt]
                cv.coords(blade, *pts)
                cv.coords(edge, *[c for k in range(7) for c in (x + (lw[k] * 0.2 if k % 2 else -lw[k] * 0.2), ys[k])])
                gy0 = tip - L
                cv.coords(guard, x - 30, gy0, x - 22, gy0 - 12, x + 22, gy0 - 12, x + 30, gy0, x, gy0 + 7)
                cv.coords(grip, x, gy0 - 12, x, gy0 - 52)
                r = 34 + 10 * math.sin(t * 24)
                cv.coords(aura, x - r, tip - L * 0.5 - r, x + r, tip - L * 0.5 + r)
                cv.itemconfig(aura, outline=lerp_color(HX_TEAL, HX_BG, 0.3 + 0.6 * (1 - q)))
                if t >= hit_t:
                    f = (t - hit_t) / (dur - hit_t)
                    for it in items:
                        cv.itemconfig(it, state="hidden")
                    return f
            up(0, None)
            self.add_fx(items, dur, up)

            def impact():
                self.shakes[tid] = max(self.shakes.get(tid, 0), 0.4)
                self.fx_flash(tid, HX_SKY, "gray50")
                for k, col in enumerate((HX_SKY, HX_TEAL, HX_NAVY)):
                    self._hx_ring(tx, gy, 8, 95 + 30 * k, col, 0.4 + 0.06 * k, 5 - k)
                self._hx_burst(tx, gy - 10, HX_TEAL, 18, 120, 4, 0.6)
                self._hx_burst(tx, gy - 10, HX_NAVY, 12, 90, 5, 0.6)
                self._hx_burst(tx, gy - 10, HX_SKY, 8, 150, 2, 0.5)
                self._hx_scar(tx, gy)
                self.render()
            self.root.after(int(hit_t * 1000), impact)
        self.root.after(int(delay * 1000), go)

    def _hx_scar(self, x, y):
        """폭발한 자리에 남는 그을린 자국 — 검은 타원과 갈라진 청록 금."""
        cv = self.canvas
        its = [cv.create_oval(x - 78, y - 15, x + 78, y + 15, fill=HX_BLACK, outline=HX_NAVY, width=2, tags="fx"),
               cv.create_oval(x - 46, y - 8, x + 46, y + 8, fill=HX_NAVY_D, outline="", tags="fx")]
        cracks = []
        for _ in range(7):
            a = random.uniform(0, math.tau)
            r1, r2 = random.uniform(22, 40), random.uniform(60, 96)
            cracks.append(cv.create_line(x + math.cos(a) * r1, y + math.sin(a) * r1 * 0.2,
                                         x + math.cos(a + 0.15) * (r1 + r2) / 2, y + math.sin(a + 0.15) * (r1 + r2) * 0.1,
                                         x + math.cos(a) * r2, y + math.sin(a) * r2 * 0.2,
                                         fill=HX_TEAL, width=2, tags="fx"))

        def up(p, e):
            if p > 0.6:
                c = (p - 0.6) / 0.4
                cv.itemconfig(its[0], outline=lerp_color(HX_NAVY, HX_BG, c))
                for ck in cracks:
                    cv.itemconfig(ck, fill=lerp_color(HX_TEAL, HX_BG, c))
        self.add_fx(its + cracks, 2.6, up)

    # ---------------- 융합 / 분리 ----------------
    def hx_fx_fuse(self, fuse):
        h = self.hxs
        bx, by = self.center_of(h["boss"].id)
        for hand in (h["L"], h["R"]):
            hx_, hy = self.center_of(hand.id)
            if fuse:
                self._hx_burst(bx, by, HX_SKY, 16, 120, 3, 0.7)
                self._hx_ring(hx_, hy, 20, 100, HX_TEAL, 0.5, 4)
            else:
                self._hx_burst(hx_, hy, HX_TEAL, 16, 110, 3, 0.7)
            self.fx_flash(hand.id, HX_TEAL, "gray50")
        self._hx_ring(bx, by, 10, 170, HX_SKY, 0.6, 5)
        self.fx_flash(h["boss"].id, HX_SKY, "gray50")
