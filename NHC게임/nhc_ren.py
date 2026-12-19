# -*- coding: utf-8 -*-
"""시지프 백화점 {르누아르} 형상 — 신발관/N · 방송실/H · 건조장/C 의 전투 동작."""

import random

from nhc_data import *

REN_IDS = ("wp_ren_n", "wp_ren_h", "wp_ren_c")
RULES = ("nolenoir", "noattack", "nodefend")
RULE_NAME = {"nolenoir": "르누아르 형상 지정 금지", "noattack": "공격 금지", "nodefend": "수비 금지"}


class RenMixin:
    def ren_reset(self, aid):
        if aid == "wp_ren_n":
            return dict(pres=0, coat=25, eve=0, guard_round=None, fx_all=False)
        if aid == "wp_ren_h":
            return dict(pres=0, warn=0, ready=0, read_next=0, read_round=None, listen=0, listen_next=False, fx_listen=False)
        return dict(pres=0, bullets=6, pen=0, last=None, fx_all=False)

    def ren_atk(self, u):
        w = u.wp
        b = w["pres"] // 10
        if u.aspect_id == "wp_ren_n":
            b += min(4, w["coat"] // 25)
        return b

    def ren_cut(self, u):
        return u.wp["pres"] // 20

    # ---------------- 라운드 시작 ----------------
    def ren_round_start(self):
        allies = [a for a in self.allies() if a.alive and a.aspect_id in REN_IDS]
        for u in allies:
            w = u.wp
            if u.aspect_id == "wp_ren_n":
                if w["coat"] >= 100:
                    w["coat"], w["eve"] = 0, 1
                    self.fx_number(u.id, "아르뮈르 에비이예", REN_Y, 15, dy=-14)
                    self.log("[르누아르 원단 코트] %s이(가) [아르뮈르 에비이예]로 변했다." % u.name, REN_Y)
                sh = min(min(50, w["coat"] // 2), max(0, 50 - u.shield))
                if sh > 0:
                    u.shield += sh
                    self.fx_number(u.id, "보호막 +%d" % sh, REN_Y, 14, dy=-12)
            elif u.aspect_id == "wp_ren_h":
                if w["listen"] > 0:
                    w["listen"] -= 1
                if w["listen_next"]:
                    w["listen_next"], w["listen"] = False, 3
                    self.fx_number(u.id, "경청의 시간 3", REN_Y, 15, dy=-14)
                    self.log("[경청의 시간] %s — 스킬 2·3 강화!" % u.name, REN_Y)
                w["ready"] = min(2, w["ready"] + w["read_next"])
                w["read_next"] = 0
                if w["ready"] >= 2:
                    w["ready"], w["listen_next"] = 0, True
                    self.log("[낭독 준비] 가득 참 — 다음 턴 경청의 시간 3.", REN_G)
            else:
                if self.round > 1 and w["bullets"] <= 1:
                    lack = 6 - w["bullets"]
                    w["bullets"] = 6
                    u.hp = max(1, u.hp - 2 * lack)
                    self.fx_number(u.id, "탄환 보충 (체력 -%d)" % (2 * lack), REN_Y, 14, dy=-12)
                    self.log("[죄수] %s이(가) 탄환을 보충했다 (체력 -%d)." % (u.name, 2 * lack), REN_Y)
                self.ren_rules(u)

    def ren_rules(self, u):
        w = u.wp
        foes = [e for e in self.enemies() if e.alive]
        if any(e.wp_d.get("viol", 0) >= 3 for e in foes):
            w["pen"] = min(3, w["pen"] + 1)
            self.log("[태너리 규칙] 규칙위반 3인 적이 있다 — 벌칙 %d." % w["pen"], REN_G)
        else:
            for e in self.enemies():
                e.wp_d.pop("rule", None)
            if foes:
                e = random.choice(foes)
                r = random.choice(RULES)
                e.wp_d["rule"] = r
                self.fx_number(e.id, "규칙: %s" % RULE_NAME[r], REN_G, 14, dy=-14)
                self.log("[태너리 규칙] %s에게 [규칙 — %s] 부여." % (e.name, RULE_NAME[r]), REN_G)

    def ren_rule_check(self, e, plan):
        """적이 규칙을 어겼는지 본다 (적의 행동 시작 시)."""
        r = e.wp_d.get("rule")
        if not r or e.side != "enemy" or not e.alive:
            return
        pt = plan.get("type")
        tgt = self.units.get(plan.get("target"))
        bad = ((r == "noattack" and pt not in ("guard", "evade", "imperial_servant"))
               or (r == "nodefend" and pt in ("guard", "evade"))
               or (r == "nolenoir" and tgt is not None and tgt.side == "ally" and tgt.aspect_id in REN_IDS))
        if not bad:
            return
        e.wp_d["viol"] = min(3, e.wp_d.get("viol", 0) + 1)
        self.fx_number(e.id, "규칙위반 %d" % e.wp_d["viol"], REN_Y, 15, dy=-14)
        self.log("[태너리 규칙] %s이(가) [%s]을(를) 어겼다 — 규칙위반 %d." % (e.name, RULE_NAME[r], e.wp_d["viol"]), REN_Y)
        for c in self.allies():
            if c.alive and c.aspect_id == "wp_ren_c":
                c.wp["pen"] = min(3, c.wp["pen"] + 1)
                self.log("   └ %s 규칙위반에 의하는 벌칙 %d." % (c.name, c.wp["pen"]), REN_G)

    # ---------------- 방송실 — 경고방송 ----------------
    def ren_share(self, attacker, target, raw):
        """수비 행동을 쓰지 않은 아군이 맞을 때 방송실/H 가 절반을 대신 받는다. 줄어든 피해를 돌려준다."""
        if raw <= 1 or target.side != "ally" or target.status in ("guard", "evade"):
            return raw
        h = next((a for a in self.allies() if a.aspect_id == "wp_ren_h" and a.alive and a is not target
                  and a.wp["warn"] > 0), None)
        if h is None:
            return raw
        w = h.wp
        w["warn"] = 0
        share = raw // 2
        red = min(75, 50 + 5 * (w["pres"] // 5))
        dealt = max(1, round(share * (1 - red / 100.0)))
        if w["read_round"] != self.round:
            w["read_round"] = self.round
            w["read_next"] += 1
        self.log("[경고방송] %s이(가) %s의 피해 %d 를 대신 받는다 (분담 %d → %d, %d%% 감소)." %
                 (h.name, target.name, share, share, dealt, red), REN_Y)
        self.fx_number(h.id, "경고방송!", REN_Y, 15, dy=-14)
        try:
            self.fx_wp_ren_warn(h, target)
        except Exception as ex:
            print("ren warn fx:", ex)
        self.apply_damage(attacker, h, dealt, "hit", lambda d: None, skip_defense=True, transfer=True)
        return raw - share

    # ---------------- 신발관 — 방어 → 원킥-쿠튀르 ----------------
    def ren_guard_skill(self, u):
        w = u.wp
        if u.aspect_id != "wp_ren_n" or w["coat"] < 100 or w["guard_round"] == self.round:
            return None
        alive = [e for e in self.enemies() if e.alive]
        if not alive:
            return None
        w["guard_round"] = self.round
        return dict(type="skill", idx=-1, skill=dict(WP_REN_N_S3B, cost=0), target=random.choice(alive).id)

    # ---------------- 계획 ----------------
    def wp_plan_ren(self, u, k, H):
        w = u.wp
        if k == "wp_rn_1":
            return [H(20)]
        if k == "wp_rn_2":
            return [H(35, brk=5)]
        if k == "wp_rn_3":
            return [H(15), H(15), H(20)]
        if k == "wp_rn_3b":
            return [H(15), H(15), H(20), H(30, brk=10)]
        if k == "wp_rh_1":
            return [H(20)]
        if k in ("wp_rh_2", "wp_rh_3"):
            ls = w["listen"] > 0
            w["fx_listen"] = ls
            return [H((30 if k.endswith("2") else 55) + (15 if ls else 0))]
        if k == "wp_rc_1":
            return [H(20)]
        if k == "wp_rc_2":
            return [H(35, end=lambda: w.__setitem__("bullets", max(0, w["bullets"] - 1)))]
        if k == "wp_rc_3":
            allhit = w["bullets"] >= 6
            w["fx_all"] = allhit
            hits = [H(20, "A" if allhit else "T"), H(20, "A" if allhit else "T"), H(30, "A" if allhit else "R")]
            hits[-1]["end"] = lambda: w.__setitem__("bullets", max(0, w["bullets"] - 2))
            return hits

        def clear():
            w["pen"] = 0
            for e in self.enemies():
                e.wp_d["viol"] = 0
                e.wp_d.pop("rule", None)
            self.log("[퍼니싱 버니싱 피니싱] 규칙위반에 의하는 벌칙을 전부 제거했다.", REN_G)
        return [H(55, brk=15, end=clear)]

    def ren_after_action(self, u, sk, done):
        """건조장/C — 벌칙 3이면 행동 종료 후 퍼니싱 버니싱 피니싱."""
        w = u.wp
        foes = [e for e in self.enemies() if e.alive]
        if not (u.alive and foes and w["pen"] >= 3 and sk["kind"] != "wp_rc_32"):
            return False
        last = self.units.get(w["last"])
        tg = last if last is not None and last.alive else random.choice(foes)
        self.log("%s의 벌칙 3 — 행동 종료 후 [%s] 자동 발동!" % (u.name, WP_REN_C_S32["name"]), REN_Y)
        self.execute_wp(u, WP_REN_C_S32, dict(target=tg.id, auto=True), lambda: self.schedule(120, done))
        return True

    def ren_badges(self, u):
        w, aid, F, D = u.wp, u.aspect_id, "#FFFFFF", "#2A1C00"
        b = [("보존 %d" % w["pres"], REN_G, D)]
        if aid == "wp_ren_n":
            b.append(("원단 코트 %d" % w["coat"], REN_Y, D))
            if w["eve"]:
                b.append(("아르뮈르 에비이예", REN_G, D))
        elif aid == "wp_ren_h":
            b.append(("경고방송 %d" % w["warn"], REN_Y, D))
            b.append(("낭독 준비 %d/2" % w["ready"], REN_G, D))
            if w["listen"]:
                b.append(("경청의 시간 %d" % w["listen"], REN_Y, D))
        else:
            b.append(("죄수-탄환 %d/6" % w["bullets"], REN_Y, D))
            b.append(("벌칙 %d/3" % w["pen"], REN_G, D))
        return b
