# -*- coding: utf-8 -*-
"""{발푸르기스의 밤} 형상 전용 이펙트 (1) — 공통 도구 · 후회 · 마탄 · 적안참회.
wp_fx() 는 피해가 들어갈 때까지의 ms 를 돌려준다. (피해 ms, 그 뒤 기다릴 ms) 튜플도 가능.
엄숙한 애도 · 사랑과 증오는 nhc_wp_fx2.py. 눈물로 벼려낸 검 · 잔향·외로움 · 호넷-변조 는 아직 칼 베기."""

import math
import random

from nhc_data import *
from nhc_wp_fx2 import WalpurgisFx2Mixin
from nhc_wp_fx3 import WalpurgisFx3Mixin
from nhc_wp_fx4 import WalpurgisFx4Mixin
from nhc_wp_fx5 import WalpurgisFx5Mixin
from nhc_wp_fx6 import WalpurgisFx6Mixin
from nhc_wp_fx7 import WalpurgisFx7Mixin
from nhc_wp_fx8 import WalpurgisFx8Mixin


class WalpurgisFxMixin(WalpurgisFx2Mixin, WalpurgisFx3Mixin, WalpurgisFx4Mixin, WalpurgisFx5Mixin, WalpurgisFx6Mixin, WalpurgisFx7Mixin, WalpurgisFx8Mixin):
    def _wp_ring(self, cx, cy, r0, r1, color, dur=0.4, width=4, squash=0.7):
        ring = self.canvas.create_oval(cx, cy, cx, cy, outline=color, width=width, tags="fx")

        def up(p, e):
            r = r0 + (r1 - r0) * p
            self.canvas.coords(ring, cx - r, cy - r * squash, cx + r, cy + r * squash)
            self.canvas.itemconfig(ring, outline=lerp_color(color, BG, p), width=max(1, width * (1 - p)))
        self.add_fx([ring], dur, up)

    def _wp_burst(self, uid, colors, n=10, spread=110):
        for c in colors:
            self.fx_particles(uid, c, n=n, spread=spread, dur=0.55, size=3)

    def _wp_swing(self, px, py, L, a0, a1, dur, shaft, shaft_w, head, edge, head_w, head_len,
                  perp=False, hit_at=0.6, on_hit=None, delay=0):
        """막대형 무기를 피벗을 중심으로 휘두른다 (각도: 오른쪽 0°, 아래 90°). 타격 시각(ms)을 돌려준다."""
        cv = self.canvas

        def build():
            mk = lambda c, w: cv.create_line(px, py, px, py, fill=c, width=w, capstyle="round", tags="fx")
            sh_e, sh = mk(edge, shaft_w + 4), mk(shaft, shaft_w)
            hd_e, hd = mk(edge, head_w + 5), mk(head, head_w)

            def up(p, e):
                t = min(1.0, p / hit_at)
                ang = a0 + (a1 - a0) * (t ** 1.8)
                if p > hit_at:
                    ang += (a1 - a0) * 0.04 * math.sin((p - hit_at) * 14)
                rad = math.radians(ang)
                ex, ey = px + L * math.cos(rad), py + L * math.sin(rad)
                if perp:
                    nx, ny = -math.sin(rad), math.cos(rad)
                    seg = (ex - nx * head_len / 2, ey - ny * head_len / 2, ex + nx * head_len / 2, ey + ny * head_len / 2)
                else:
                    seg = (ex - math.cos(rad) * head_len, ey - math.sin(rad) * head_len, ex, ey)
                cv.coords(sh_e, px, py, ex, ey)
                cv.coords(sh, px, py, ex, ey)
                cv.coords(hd_e, *seg)
                cv.coords(hd, *seg)
                f = max(0.0, (p - 0.8) / 0.2)
                for it, c in ((sh_e, edge), (sh, shaft), (hd_e, edge), (hd, head)):
                    cv.itemconfig(it, fill=lerp_color(c, BG, f))
            self.add_fx([sh_e, sh, hd_e, hd], dur, up)
        if delay:
            self.root.after(int(delay * 1000), build)
        else:
            build()
        if on_hit:
            self.root.after(int(delay * 1000 + dur * hit_at * 1000), on_hit)
        return int(delay * 1000 + dur * hit_at * 1000)

    def _wp_impact(self, uid, colors, shake=0.3, ring_r=90):
        cx, cy = self.center_of(uid)
        self._wp_ring(cx, cy, 10, ring_r, colors[0], 0.4, 5)
        self._wp_burst(uid, colors, 10, 100)
        self.fx_flash(uid, colors[0], "gray50")
        self.shakes[uid] = max(self.shakes.get(uid, 0), shake)

    def _wp_star(self, x, y, r, rot=0.0):
        pts = []
        for k in range(10):
            a = -math.pi / 2 + math.pi * k / 5 + rot
            rr = r if k % 2 == 0 else r * 0.42
            pts += [x + math.cos(a) * rr, y + math.sin(a) * rr]
        return pts

    # ---------------- 진입점 ----------------
    def wp_fx(self, u, sk, h, i, total, tl):
        k = sk["kind"]
        try:
            if k.startswith("wp_regret"):
                return self.fx_wp_regret(tl)
            if k in ("wp_bullet_1", "wp_bullet_2"):
                return self.fx_wp_stock(tl[0].id)
            if k == "wp_bullet_3":
                return self.fx_wp_aim(u, tl)
            if k.startswith("wp_redeye"):
                return self.fx_wp_clubs(tl, k)
            if k.startswith("wp_mourn"):
                return self.fx_wp_mourn(u, k, i, tl[0])
            if k.startswith(("wp_love", "wp_hate")):
                return self.fx_wp_love(u, k, tl)
            if k.startswith("wp_echo"):
                return self.fx_wp_echo(u, k, i, total, tl)
            if k.startswith("wp_hornet"):
                return self.fx_wp_hornet(u, k, i, total, tl)
            if k.startswith(("wp_rn_", "wp_rh_", "wp_rc_")):
                return self.fx_wp_ren(u, sk, h, i, total, tl)
            if k.startswith("wp_ds_"):
                return self.fx_dis_skill(u, sk, h, i, total, tl)
            if k.startswith("wp_sword"):
                return self.fx_wp_sword(u, sk, h, i, total, tl)
            if k.startswith("wp_wd_"):
                return self.fx_wp_wedge_d(u, sk, h, i, total, tl)
            if k.startswith(("wp_wn_", "wp_wc_")):
                return self.fx_wp_wedge(u, sk, h, i, total, tl)
            if k.startswith(("wp_dn_", "wp_dd_", "wp_dh_")):
                return self.fx_wp_dawn(u, sk, h, i, total, tl)
        except Exception as ex:           # 이펙트 오류가 전투를 멈추지 않게
            print("wp_fx error:", ex)
        col = {"wp_sword": WP_TEAR, "wp_echo": WP_PETAL, "wp_hornet": WP_SPORE}.get(self.wp_id(u), DMG)
        for tg in tl:
            self.fx_slash(tg.id, 1, col)
        return 260

    # ---------------- 후회/N — 회백색 망치 ----------------
    def fx_wp_regret(self, tl):
        ms = 0
        for tg in tl:
            cx, cy = self.center_of(tg.id)
            L = 170
            ms = self._wp_swing(cx, cy - 10 - L, L, -40, 90, 0.5, "#9AA7B8", 9, "#E4E7EC", "#6C7889",
                                44, 96, perp=True, hit_at=0.62,
                                on_hit=lambda t=tg: self._wp_impact(t.id, ["#E4E7EC", "#9AA7B8"], 0.4, 100))
        return ms

    # ---------------- 마탄/H — 개머리판 · 조준 사격 ----------------
    def fx_wp_stock(self, tid):
        cx, cy = self.center_of(tid)
        return self._wp_swing(cx - 60, cy + 190, 230, -155, -62, 0.45, WP_BLACK_D, 7, "#10162E", WP_NAVY_L,
                              20, 70, hit_at=0.6,
                              on_hit=lambda: self._wp_impact(tid, [WP_NAVY_L, WP_NAVY], 0.3, 80))

    def fx_wp_aim(self, u, tl):
        sx, sy = self.center_of(u.id)
        order = sorted(tl, key=lambda t: -self.center_of(t.id)[0])     # 적 전체면 오른쪽 → 왼쪽
        multi = len(order) > 1
        aim, gap = (0.22, 0.2) if multi else (0.5, 0)
        end = 0
        for n, tg in enumerate(order):
            self._wp_aim_one(sx, sy, tg.id, n * gap, aim)
            end = int((n * gap + aim + 0.16) * 1000)
        return end

    def _wp_aim_one(self, sx, sy, tid, start, aim):
        cv = self.canvas
        cx, cy = self.center_of(tid)

        def go():
            ring = cv.create_oval(cx, cy, cx, cy, outline=WP_NAVY_L, width=3, tags="fx")
            h_ = cv.create_line(cx, cy, cx, cy, fill=WP_NAVY_L, width=2, tags="fx")
            v_ = cv.create_line(cx, cy, cx, cy, fill=WP_NAVY_L, width=2, tags="fx")

            def up(p, e):
                r = 22 + 70 * (1 - p) ** 2
                d = r + 14
                cv.coords(ring, cx - r, cy - r, cx + r, cy + r)
                cv.coords(h_, cx - d, cy, cx + d, cy)
                cv.coords(v_, cx, cy - d, cx, cy + d)
                col = lerp_color(WP_NAVY_L, WHITE, max(0.0, (p - 0.8) / 0.2))
                cv.itemconfig(ring, outline=col)
                cv.itemconfig(h_, fill=col)
                cv.itemconfig(v_, fill=col)
            self.add_fx([ring, h_, v_], aim, up)
            self.root.after(int(aim * 1000), shoot)

        def shoot():
            flash = cv.create_oval(sx - 16, sy - 30, sx + 16, sy + 2, fill=WHITE, outline=WP_NAVY_L,
                                   width=3, tags="fx")
            self.add_fx([flash], 0.1)
            trail = cv.create_line(sx, sy, sx, sy, fill=WHITE, width=4, capstyle="round", tags="fx")
            glow = cv.create_line(sx, sy, sx, sy, fill=WP_NAVY_L, width=10, capstyle="round", tags="fx")

            def up(p, e):
                q = min(1.0, p * 1.4)
                x, y = sx + (cx - sx) * q, sy + (cy - sy) * q
                x0, y0 = sx + (cx - sx) * max(0, q - 0.35), sy + (cy - sy) * max(0, q - 0.35)
                cv.coords(trail, x0, y0, x, y)
                cv.coords(glow, x0, y0, x, y)
                f = max(0.0, (p - 0.7) / 0.3)
                cv.itemconfig(trail, fill=lerp_color(WHITE, BG, f))
                cv.itemconfig(glow, fill=lerp_color(WP_NAVY_L, BG, f))
            self.add_fx([glow, trail], 0.16, up)
            self.root.after(130, lambda: self._wp_impact(tid, [WP_NAVY_L, WP_NAVY, WHITE], 0.4, 100))
        if start:
            self.root.after(int(start * 1000), go)
        else:
            go()

    # ---------------- 적안·참회/C — 하양·빨강 둔기 ----------------
    def fx_wp_clubs(self, tl, k):
        big = k in ("wp_redeye_3", "wp_redeye_3b")
        both = k != "wp_redeye_1"
        ms = 0
        L = 230 if big else 190
        hw, hl = (40, 84) if big else (32, 66)
        ca, sa = math.cos(math.radians(40)), math.sin(math.radians(40))
        for tg in tl:
            cx, cy = self.center_of(tg.id)
            ms = self._wp_swing(cx - L * ca, cy - L * sa, L, -80, 40, 0.42, "#BDBDBD", 9, "#FFFFFF",
                                "#8A8A8A", hw, hl, hit_at=0.62,
                                on_hit=lambda t=tg: self._wp_impact(t.id, [WP_PEN, "#BDBDBD"], 0.3, 85))
            if both:
                self._wp_swing(cx + L * ca, cy - L * sa, L, 260, 140, 0.42, "#7A1F24", 9, WP_RED,
                               "#FFB0B0", hw, hl, hit_at=0.62, delay=0.16,
                               on_hit=lambda t=tg: self._wp_impact(t.id, [WP_RED, "#FFB0B0"],
                                                                   0.5 if big else 0.3, 110 if big else 85))
        return ms + (160 if both else 0)
