# -*- coding: utf-8 -*-
"""enlxmffldis/D — 감정고조 · 뒤틀림 · 지령 · 부식. 수치는 nhc_data.py(DIS_*, WP_DIS_*)."""

import random

from nhc_data import *
from nhc_dis_fx import DisFxMixin


class DisMixin(DisFxMixin):
    def dis_reset(self, u):
        u.max_sp = MAX_SP + 1
        u.sp = min(u.sp, u.max_sp)
        return dict(emo=1, cmds=[], cmd_round=-9, cmd_prev=-9, cmd_plan=None, debt=0)

    def dis_roll(self, u):
        w = u.wp
        w["cmds"] = random.sample(["c1", "c2", "c3", "c4"], 2 if w["emo"] >= DIS_EMO_MAX else 1)

    def dis_twisted(self, u):
        return self.is_wp(u, "wp_dis") and u.wp.get("emo", 1) >= DIS_EMO_MAX

    def dis_ready(self, u):
        w = u.wp
        return u.alive and w["cmd_plan"] is None and self.round - w["cmd_round"] >= DIS_CMD_CD

    # ---------------- 라운드 시작 ----------------
    def dis_round_start(self):
        for e in self.units.values():
            c = e.wp_d.get("corrode", 0)
            if c > 0:
                e.wp_d["corrode"] = c // 2          # 턴 종료 시 수치/2 만큼 감소
        for u in self.allies():
            if not u.alive or not self.is_wp(u, "wp_dis"):
                continue
            w = u.wp
            w["cmd_plan"] = None
            if w["debt"] > 0:
                lose = min(u.sp, w["debt"])
                u.sp -= lose
                w["debt"] = 0
                if lose:
                    self.log("[불길한 힘] %s의 SP -%d." % (u.name, lose), DIS_C)
            tw = self.dis_twisted(u)
            if tw and u.hp < u.max_hp:
                u.hp = min(u.max_hp, u.hp + 5)
                self.fx_number(u.id, "+5", HEAL, 16, dy=-14)
            w["open"] = False
            self.dis_roll(u)

    def dis_atk_bonus(self, u):
        return 5 if self.dis_twisted(u) else 0

    def dis_speed_bonus(self, u):
        return 1 if u.wp.get("emo", 1) >= 2 else 0

    def dis_badges(self, u):
        w = u.wp
        b = [("감정고조 %s" % ("I", "II", "III")[w["emo"] - 1], DIS_C, "#FFFFFF")]
        if self.dis_twisted(u):
            b.append(("뒤틀림", DIS_NAVY, "#FFFFFF"))
        if w["cmd_plan"]:
            b.append(("지령 예약", DIS_SKY, "#04070C"))
        if w["debt"]:
            b.append(("불길한 힘 -%d" % w["debt"], DIS_BLACK, DIS_SKY))
        return b

    # ---------------- 스킬 ----------------
    def wp_plan_dis(self, u, k, H):
        if k == "wp_ds_1":
            return [H(random.randint(10, 15)), H(random.randint(10, 15)),
                    H(random.randint(15, 20), post=lambda tg, d: self.dis_corrode(tg, 2))]
        if k == "wp_ds_2":
            got = self.gain_sp(u, 1)
            if got:
                self.log("[도시의 의지] SP +%d 환급." % got, DIS_C)
            return [H(45, post=lambda tg, d: self.dis_corrode(tg, 2))]
        return [H(30), H(40, post=lambda tg, d: (self.dis_seal(tg), self.dis_corrode(tg, 3)))]

    def dis_corrode(self, t, n, weak=False):
        if not t.alive or n <= 0:
            return
        t.wp_d["corrode"] = t.wp_d.get("corrode", 0) + n
        self.fx_number(t.id, "부식 +%d" % n, DIS_COR, 14, dy=-26)
        self.log("   └ %s에게 부식 %d 부여 (합계 %d)." % (t.name, n, t.wp_d["corrode"]), DIS_COR)
        self.fx_dis_corr_apply(t.id, weak)

    def dis_seal(self, t):
        if not t.alive:
            return
        if t.side == "enemy":
            t.wp_d["dis_seal"] = self.round + 1
        else:
            t.hx_seal_round = self.round + 1
        self.fx_number(t.id, "수비 봉인", DIS_C, 14, dy=-40)
        self.log("   └ %s의 수비행동이 다음 턴 동안 봉인된다." % t.name, DIS_C)

    # ---------------- 지령 (선택 UI) ----------------
    def dis_cmd_list(self, u):
        w = u.wp
        if not w["cmds"] or (w["emo"] >= DIS_EMO_MAX and len(w["cmds"]) < 2):
            self.dis_roll(u)
        return list(w["cmds"]) + (["sword", "force"] if self.dis_twisted(u) else [])

    def dis_cmd_buttons(self, u, x, y, w):
        if not self.is_wp(u, "wp_dis"):
            return
        ww = u.wp
        bx = x + w - 16
        if self.pending and self.pending.get("type") == "dis_cmd":
            self.hbtn(bx, y + 8, None, 24, "← 취소", self.cancel_pending, MUT, anchor="ne")
            return
        if ww["cmd_plan"]:
            nm = DIS_CMDS[ww["cmd_plan"]["key"]]["name"]
            self.hbtn(bx, y + 8, None, 24, "지령 [%s] 예약됨 · 취소" % nm, self.dis_cancel_cmd, DIS_SKY, anchor="ne")
            return
        if not self.dis_ready(u):
            wait = DIS_CMD_CD - (self.round - ww["cmd_round"])
            self.txt(bx, y + 14, "지령 — %d턴 뒤 사용 가능" % wait, 12, MUT, mono=True, anchor="ne")
            return
        self.hbtn(bx, y + 8, None, 24, "지령 ▲" if ww.get("open") else "지령", self.dis_toggle_cmd, DIS_C, anchor="ne")
        if ww.get("open"):
            self._dis_popup = (u, x, y, w)

    def dis_cmd_popup(self):
        if not self.__dict__.get("_dis_popup"):
            return
        u, x, y, w = self._dis_popup
        self._dis_popup = None
        keys = self.dis_cmd_list(u)
        gap, ph = 10, 70
        py = y - ph - 8
        cw = (w - 32 - gap * (len(keys) - 1)) / len(keys)
        self.canvas.create_rectangle(x, py - 6, x + w, py + ph + 4, fill=PANEL, outline=DIS_C, tags="ui")
        for n, key in enumerate(keys):
            cx = x + 16 + n * (cw + gap)
            d = DIS_CMDS[key]
            col = DIS_SKY if d.get("twist") else DIS_C
            self.canvas.create_rectangle(cx, py, cx + cw, py + ph - 8, fill=PANEL2, outline=col, tags="ui")
            self.txt(cx + 10, py + 6, d["name"], 14, col, bold=True)
            self.wtxt(cx + 10, py + 28, cw - 20, d["desc"].replace("뒤틀림 전용 · ", ""), 10, MUT, mono=True)
            self.buttons.append(dict(x=cx, y=py, w=cw, h=ph - 8, cb=(lambda k=key: self.dis_choose_cmd(k))))

    def dis_toggle_cmd(self):
        u = self.acting
        if self.state != "plan" or self.busy or not u or not self.is_wp(u, "wp_dis"):
            return
        u.wp["open"] = not u.wp.get("open")
        self.render()

    def dis_choose_cmd(self, key):
        u = self.acting
        if self.state != "plan" or self.busy or not u or not self.is_wp(u, "wp_dis") or not self.dis_ready(u):
            return
        if key not in self.dis_cmd_list(u):
            return
        u.wp["open"] = False
        if DIS_CMDS[key]["ally"]:
            self.pending = dict(type="dis_cmd", key=key, side="ally")
            self.status_msg = "[%s] 대상으로 지정할 아군을 선택하세요." % DIS_CMDS[key]["name"]
            self.render()
        elif key == "force":
            w = u.wp
            w["cmd_prev"], w["cmd_round"] = w["cmd_round"], self.round
            self.pending = None
            self.status_msg = None
            self.busy = True

            def fin():
                self.busy = False
                self.status_msg = None
                self.render()
            self.dis_do_cmd(u, dict(key="force", target=None), fin)
        else:
            self.dis_reserve(u, key, None)

    def dis_reserve(self, u, key, tid):
        w = u.wp
        w["cmd_prev"], w["cmd_round"] = w["cmd_round"], self.round
        w["cmd_plan"] = dict(key=key, target=tid)
        w["open"] = False
        self.pending = None
        self.status_msg = None
        self.log("%s: 지령 [%s] 예약 — 속도와 무관하게 가장 먼저 사용한다." % (u.name, DIS_CMDS[key]["name"]), DIS_C)
        self.render()

    def dis_cancel_cmd(self):
        u = self.acting
        if self.state != "plan" or self.busy or not u or not self.is_wp(u, "wp_dis") or not u.wp["cmd_plan"]:
            return
        u.wp["cmd_round"] = u.wp["cmd_prev"]
        u.wp["cmd_plan"] = None
        self.render()

    # ---------------- 지령 (해결) ----------------
    def dis_cmd_phase(self, cont):
        todo = [u for u in self.allies() if u.alive and self.is_wp(u, "wp_dis") and u.wp.get("cmd_plan")]
        if not todo:
            cont()
            return
        self.busy = True
        self._action_epoch = self.epoch

        def step(i):
            if self.game_over:
                return
            if i >= len(todo):
                self.busy = False
                self.schedule(200, cont)
                return
            u = todo[i]
            plan, u.wp["cmd_plan"] = u.wp["cmd_plan"], None
            if not u.alive:
                step(i + 1)
                return

            def nxt():
                if self.check_end():
                    return
                step(i + 1)
            self.dis_do_cmd(u, plan, nxt)
        step(0)

    def dis_do_cmd(self, u, plan, done):
        w, key = u.wp, plan["key"]
        name = DIS_CMDS[key]["name"]
        self.status_msg = "%s — 지령 [%s]" % (u.name, name)
        self.log("%s: 지령 [%s]!" % (u.name, name), DIS_C)
        if w["emo"] < DIS_EMO_MAX:
            w["emo"] += 1
            self.fx_number(u.id, "감정고조 %s" % ("I", "II", "III")[w["emo"] - 1], DIS_C, 14, dy=-34)
            self.log("   └ 감정고조 %s." % ("I", "II", "III")[w["emo"] - 1], DIS_C)
            if w["emo"] >= DIS_EMO_MAX:
                self.log("   └ 뒤틀림 — 공격력 +5 · 매턴 체력 5 회복 · 지령에 뒤틀린 검·불길한 힘 추가.", DIS_SKY)
        self.render()
        if key in ("c1", "c2", "c3", "c4"):
            t = self.units.get(plan["target"])
            if not t or not t.alive:
                t = u
            self.hx_fx_cmd(t.id)
            if key == "c1":
                heal = min(20, t.max_hp - t.hp)
                t.hp += heal
                msg = "체력 +%d" % heal
            elif key == "c2":
                t.wp_d["dis_atk"] = self.round
                msg = "공격력 +5 (이번 턴)"
            elif key == "c3":
                msg = "SP +%d" % self.gain_sp(t, 1)
            else:
                t.wp_d["dis_dr"] = self.round
                msg = "받는 피해 -10 (이번 턴)"
            self.fx_number(t.id, msg, DIS_SKY, 15, dy=-18)
            self.log("   └ %s: %s" % (t.name, msg), DIS_SKY)
            self.schedule(650, done)
        elif key == "force":
            self.hx_fx_cmd(u.id)
            got = self.gain_sp(u, 2)
            w["debt"] = got
            self.fx_number(u.id, "SP +%d" % got, SPC, 15, dy=-18)
            self.log("   └ %s: SP +%d (다음 턴 같은 만큼 감소)." % (u.name, got), DIS_SKY)
            self.dis_corrode_self(u)
            self.schedule(800, done)
        else:
            targets = [e for e in self.enemies() if e.alive]
            self.hx_fx_cmd(u.id)
            ms = self.hx_fx_sword(targets, ENEMY_Y)
            left = [len(targets)]

            def landed(t, d):
                self.log("   └ %s에게 %d 피해." % (t.name, d), DMG)
                self.dis_corrode(t, 5)
                left[0] -= 1
                if left[0] <= 0:
                    self.schedule(500, done)

            def strike():
                if not targets:
                    self.schedule(300, done)
                    return
                for t in targets:
                    self.apply_damage(u, t, 80, "heavy", lambda d, t=t: landed(t, d))
            self.schedule(ms, strike)

    def dis_corrode_self(self, u):
        self.fx_dis_corr_apply(u.id, True)
