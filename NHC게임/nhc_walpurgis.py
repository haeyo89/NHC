# -*- coding: utf-8 -*-
"""{발푸르기스의 밤} 로보토미 코퍼레이션 형상 8종 — 전투 동작.
수치·스킬 데이터는 nhc_data.py 에 있다. 이펙트는 아직 없어 모든 공격은 칼 베기(fx_slash)로 통일한다."""

import random

from nhc_data import *
from nhc_wp_fx import WalpurgisFxMixin
from nhc_ren import RenMixin, REN_IDS
from nhc_dis import DisMixin

WP_BULLET_CAP = 7


WEDGE_IDS = ("wp_wedge_n", "wp_wedge_c")
OFFICE_IDS = WEDGE_IDS + ("wp_wedge_d",)


class WalpurgisMixin(WalpurgisFxMixin, RenMixin, DisMixin):
    # ---------------- 판별 / 상태 ----------------
    def wp_id(self, u):
        if u is None or u.side != "ally":
            return None
        return u.aspect_id if u.aspect_id in WP_ID_LIST else None

    def is_wp(self, u, aid):
        return self.wp_id(u) == aid

    def wp_reset(self, u):
        aid = self.wp_id(u)
        w = {}
        if aid == "wp_bullet":
            w = dict(bullets=0)
        elif aid == "wp_redeye":
            w = dict(red=0, pen=0, white=0, s3b_round=None)
        elif aid == "wp_mourn":
            w = dict(wing=WP_WING_START)
        elif aid == "wp_love":
            w = dict(love=0, hyst=1, queen=False, queen_round=None)
        elif aid == "wp_sword":
            w = dict(tears=0, tear_turn=0, forge=0, forge_next=0, forge_clear=False, guard=0, pierce=0)
        elif aid == "wp_echo":
            w = dict(ammo=6, petal=0, a1b_round=None, a3b_round=None)
        elif aid == "wp_hornet":
            w = dict(shot=WP_SHOT_MAX, pod=WP_POD_MAX, ph=0, brk_pending=0)
        elif aid == "wp_dawn_n":
            w = dict(wax=False, wax_cd=0, wax_burn_round=None)
        elif aid == "wp_dawn_d":
            w = dict(coffin=0, coffin_pre=0, trig_round=None, trig_n=0)
        elif aid == "wp_dawn_h":
            w = dict(fire=0, fire_pre=0, trig_round=None)
        elif aid in REN_IDS:
            w = self.ren_reset(aid)
        elif aid == "wp_dis":
            w = self.dis_reset(u)
        elif aid == "wp_wedge_d":
            w = dict(vic=0, link=0, last=None, auto_round=None, s3b_round=None, survive_used=False,
                     office=0, office_done=False, fx_ren=False, fx_pair=False)
        elif aid in WEDGE_IDS:
            w = dict(intel=1, wedge_round=None, last=(0, 0), evade_round=None, fx_ren=False)
        u.wp = w
        if aid == "wp_dawn_h" and self.wp_blaze():
            self._blaze_on = False
            self.wp_blaze_loop()

    def wp_clear(self, u):
        u.wp = {}

    def wp_debuffs(self, t):
        n = sum(1 for c in (t.burn > 0, t.stun_turns > 0, t.broken, t.curse_turns > 0,
                            t.bloom_turns > 0, t.speed_minus > 0, t.fate_turns > 0) if c)
        return n + sum(1 for v in t.wp_d.values() if v > 0)

    # ---------------- 새벽사무소 ----------------
    def wp_dawn_units(self):
        return [a for a in self.__dict__.get("units", {}).values()
                if a.side == "ally" and a.aspect_id in ("wp_dawn_n", "wp_dawn_d", "wp_dawn_h")]

    def wp_dawn_active(self):
        """새벽사무소 형상 3인 이상 참여 — 새벽사무소 3 · 작열지대."""
        return len(self.wp_dawn_units()) >= 3

    def wp_dawn_stack(self, u):
        return 3 if self.wp_id(u) in ("wp_dawn_n", "wp_dawn_d", "wp_dawn_h") and self.wp_dawn_active() else 0

    def wp_blaze(self):
        return self.wp_dawn_active()

    def wp_dawn_find(self, aid):
        return next((a for a in self.wp_dawn_units() if a.aspect_id == aid), None)

    def wp_wax_check(self, u):
        w = u.wp
        if w["wax"] and u.broken:
            w["wax"], w["wax_cd"] = False, 2
            self.log("[불안정 밀랍날개] %s의 격파로 상태가 해제됐다." % u.name, WP_DAWN)

    def wp_skills(self, u):
        aid, w = self.wp_id(u), u.wp
        sk = list(u.skills)
        if aid == "wp_dawn_n" and w["wax"]:
            d, h = self.wp_dawn_find("wp_dawn_d"), self.wp_dawn_find("wp_dawn_h")
            s3 = dict(WP_DAWN_N_S3B)
            if d is not None and not d.alive and h is not None and not h.alive:
                s3["name"] = "다시 타오르는 일격"
            sk[2] = s3
            return sk
        if aid == "wp_ren_n" and w["eve"] >= 1:
            sk[2] = WP_REN_N_S3B
            return sk
        if aid == "wp_wedge_d" and w["link"] >= 4 and w["s3b_round"] != self.round:
            sk[2] = WP_WEDGE_D_S34 if w["link"] >= 5 else WP_WEDGE_D_S33
            return sk
        if aid == "wp_dawn_d" and w["coffin"] >= WP_COFFIN_MAX:
            sk[2] = WP_DAWN_D_S3B
            return sk
        if aid == "wp_dawn_h" and w["fire"] >= WP_COFFIN_MAX:
            sk[2] = WP_DAWN_H_S3B
            return sk
        if aid == "wp_redeye" and w["red"] >= 20 and w["pen"] >= 20 and w["s3b_round"] != self.round:
            sk[2] = WP_REDEYE_S3B
        elif aid == "wp_love":
            return list(WP_HATE_SKILLS) if w["queen"] else list(WP_LOVE_SKILLS)
        elif aid == "wp_sword":
            return list(WP_DESPAIR_SKILLS) if w["forge"] > 0 else list(WP_SWORD_SKILLS)
        return sk

    # ---------------- 수치 보정 (apply_damage 에서 호출) ----------------
    def wp_atk_bonus(self, u):
        aid, w = self.wp_id(u), u.wp
        bonus = w.get("office", 0) if aid in OFFICE_IDS else 0
        if aid in REN_IDS:
            bonus += self.ren_atk(u)
        if aid == "wp_dis":
            bonus += self.dis_atk_bonus(u)
        if aid == "wp_redeye":
            bonus += w["red"] // 2
        elif aid == "wp_sword" and w["forge"] > 0:
            bonus += 5
        elif aid == "wp_hornet" and w["ph"] >= 2:
            bonus += 5
        elif aid in WEDGE_IDS and w["intel"] >= 3:
            bonus += 3
        return bonus

    def wp_reduce(self, target, dmg):
        if dmg <= 0 or target.side != "ally":
            return dmg
        aid, w = self.wp_id(target), target.wp
        cut = 0
        if aid == "wp_regret":
            cut = 10
        elif aid == "wp_sword" and w["forge"] == 0:
            cut = 10
        elif aid == "wp_hornet" and w["ph"] >= 1:
            cut = 10
        elif aid in WEDGE_IDS and w["intel"] >= 5:
            cut = 10
        if aid in REN_IDS:
            cut += self.ren_cut(target)
        return max(1, dmg - cut) if cut else dmg

    def wp_wedge_evade_ready(self, u):
        if self.wp_id(u) not in WEDGE_IDS or u.wp["evade_round"] == self.round:
            return False
        other = "wedgeC" if u.aspect_id == "wp_wedge_n" else "wedgeN"
        return any(e.alive and e.wp_d.get(other, 0) >= 4 for e in self.enemies())

    def wp_office_round(self):
        """쐐기사무소 3 부여(전투당 1회) · 매턴 1 감소 · 버틴 대표/D 의 회복."""
        ofc = [a for a in self.allies() if a.aspect_id in OFFICE_IDS]
        for a in ofc:
            w = a.wp
            if w.get("office", 0) > 0 and w.get("office_stamp", self.round) < self.round:
                w["office"] -= 1
            if a.aspect_id == "wp_wedge_d" and w.get("revive_pending") and a.alive:
                w["revive_pending"] = False
                a.hp = min(a.max_hp, a.hp + a.max_hp // 2)
                a.broken, a.broken_skips = False, 0
                a.brk = min(a.max_brk, a.brk + a.max_brk // 2)
                self.fx_number(a.id, "회복", HEAL, 15, dy=-12)
                self.log("[새벽 쐐기] %s이(가) 쓰러지지 않고 일어섰다 — 체력·격파체력 절반 회복." % a.name, WP_WD_NAVY)
        d = next((a for a in ofc if a.aspect_id == "wp_wedge_d"), None)
        if d is not None and d.alive and not d.wp["office_done"] and len(ofc) >= 3:
            d.wp["office_done"] = True
            for a in ofc:
                a.wp["office"] = 3
                a.wp["office_stamp"] = self.round
                self.fx_number(a.id, "쐐기사무소 +3", WP_WD_NAVY, 14, dy=-12)
            self.log("[쐐기 사무소] 쐐기사무소 형상 %d인 — 모두에게 쐐기사무소 3 부여!" % len(ofc), WP_WD_NAVY)

    def wp_wedge_d_survive(self, u, projected):
        """전투불능에 이르는 피해 — 그 턴 동안 버틴다 (전투당 1회)."""
        if self.wp_id(u) != "wp_wedge_d" or u.wp["survive_used"] or projected > 0:
            return False
        u.wp["survive_used"] = True
        u.wp["revive_pending"] = True
        u.immortal_turns = 1
        self.fx_number(u.id, "버텼다!", WP_WD_NAVY, 17, dy=-14)
        self.log("[새벽 쐐기] %s이(가) 전투불능에 이르는 피해를 버텼다." % u.name, WP_WD_NAVY)
        return True

    def wp_gain_vic(self, u, n):
        if n > 0:
            u.wp["vic"] = min(WP_VIC_MAX, u.wp["vic"] + n)
            self.fx_number(u.id, "승기 +%d" % n, WP_WD_NAVY, 14, dy=-12)

    def wp_wedge_d_ok(self, aid):
        a = next((x for x in self.allies() if x.aspect_id == aid), None)
        return a is not None and a.alive and not a.broken

    def wp_plan_wedge_d(self, u, k, H):
        w = u.wp
        burn = lambda n: (lambda tg, d: self.wp_burn(tg, n))
        w["fx_ren"], w["fx_pair"] = False, False
        if k == "wp_wd_1":
            return [H(20)]
        if k == "wp_wd_2":
            return [H(15), H(25, brk=5)]
        if k == "wp_wd_3":
            ren = self.wp_wedge_d_ok("wp_dawn_h")
            w["fx_ren"] = ren
            if not ren:
                return [H(60)]
            self.log("연: [그 전에 끝내는게 낫지 않겠나?] — 새벽사무소 대표/H 합공!", WP_WD_NAVY)
            hit = H(65, post=burn(2))
            hit["end"] = lambda: w.__setitem__("link", min(WP_LINK_MAX, w["link"] + 1))
            return [hit]
        if k == "wp_wd_3b":
            ren = self.wp_wedge_d_ok("wp_wedge_n") and self.wp_wedge_d_ok("wp_wedge_c")
            w["fx_ren"] = ren
            if ren:
                self.log("연: [드잡이질은 돌아가서 하도록] — 쐐기사무소 N·C 합공!", WP_WD_NAVY)
            hits = [H(5), H(10), H(20, brk=5) if ren else H(10)]
            hits[-1]["end"] = lambda: (w.__setitem__("vic", 0),
                                       w.__setitem__("link", min(WP_LINK_MAX, w["link"] + (1 if ren else 0))),
                                       self.log("[새벽 쐐기] 승기를 전부 소모했다.", WP_WD_NAVY))
            return hits
        dawn = any(a.aspect_id in ("wp_dawn_d", "wp_dawn_h") for a in self.allies())
        pair = dawn and sum(1 for a in self.allies() if a.aspect_id in OFFICE_IDS) >= 3
        w["fx_pair"] = pair
        is4 = k == "wp_wd_3d"
        if pair:
            self.log("연: [침입로 확보, 전원 격돌!] 발동!", WP_WD_NAVY)
        if is4:
            hits = [H(20, "A"), H(20, "A"), H(55 + (35 if pair else 0), "A", brk=15 + (10 if pair else 0))]
            if pair:
                hits = [dict(h, post=burn(2)) for h in hits]
        else:
            hits = [H(20, "A"), H(15, "A"), H(35 + (25 if pair else 0), "A")]
            if pair:
                hits = [dict(h, post=burn(1)) for h in hits]

        def fin():
            if w["vic"] < 20:
                self.wp_gain_vic(u, 10)
            w["link"] = 0
        hits[-1]["end"] = fin
        return hits

    def wp_wedge_partner(self, u):
        return next((a for a in self.allies() if a is not u and a.aspect_id in WEDGE_IDS), None)

    def wp_wedge_key(self, u):
        return "wedgeN" if u.aspect_id == "wp_wedge_n" else "wedgeC"

    def wp_wedge_add(self, u, t, why):
        w = u.wp
        if not t.alive or w["wedge_round"] == self.round:
            return
        key = self.wp_wedge_key(u)
        if t.wp_d.get(key, 0) >= WP_WEDGE_MAX:
            return
        w["wedge_round"] = self.round
        t.wp_d[key] = t.wp_d.get(key, 0) + 1
        self.fx_number(t.id, "쐐기 +1", WP_WEDGE, 14, dy=-12)
        self.log("[쐐기 박기] %s에게 %s 부여 (%s) — %d." % (
            t.name, "쐐기-N" if key == "wedgeN" else "쐐기-C", why, t.wp_d[key]), WP_WEDGE)

    def wp_on_dodge(self, u, attacker):
        if self.wp_id(u) in WEDGE_IDS and attacker is not None and attacker.side == "enemy":
            self.wp_wedge_add(u, attacker, "회피 성공")

    def wp_wedge_evade_skill(self, u):
        """회피 → 빠르고 확실하게 꿰뚫어주마 (반대쪽 쐐기 4 이상인 적이 있을 때, 턴당 1회). 대체됐으면 스킬 계획을 돌려준다."""
        w = u.wp
        if self.wp_id(u) not in WEDGE_IDS or w["evade_round"] == self.round:
            return None
        other = "wedgeC" if u.aspect_id == "wp_wedge_n" else "wedgeN"
        cands = [e for e in self.enemies() if e.alive and e.wp_d.get(other, 0) >= 4]
        if not cands:
            return None
        w["evade_round"] = self.round
        tg = max(cands, key=lambda e: e.wp_d.get(other, 0))
        return dict(type="skill", idx=-1, skill=WP_WEDGE_N_X if u.aspect_id == "wp_wedge_n" else WP_WEDGE_C_X,
                    target=tg.id)

    def wp_speed_bonus(self, u):
        if self.wp_id(u) == "wp_dis":
            return self.dis_speed_bonus(u)
        if self.wp_id(u) == "wp_ren_n" and u.wp["eve"] >= 1:
            return 1
        if self.wp_id(u) in WEDGE_IDS:            # 전장파악 1: 속도 최소값 +1 · 2 이상: +2 (최대 6)
            return min(2, u.wp["intel"])
        return 1 if self.is_wp(u, "wp_hornet") and u.wp["ph"] >= 3 else 0

    # ---------------- 라운드 시작 ----------------
    def wp_round_start(self):
        self.ren_round_start()
        self.dis_round_start()
        for u in self.allies():
            aid = self.wp_id(u)
            if not aid or not u.alive:
                continue
            w = u.wp
            if aid == "wp_redeye":
                if w["white"] > 0:
                    w["white"] -= 1
                if w["pen"] > 0:
                    u.shield += w["pen"]
                    self.fx_number(u.id, "보호막 +%d" % w["pen"], WP_PEN, 15, dy=-12)
                    self.log("[참회] %s 보호막 +%d." % (u.name, w["pen"]), WP_PEN)
            elif aid == "wp_love":
                if w["queen"] and w["queen_round"] != self.round:
                    w["hyst"] = max(0, w["hyst"] - 1)
                    self.log("[증오의 여왕] 히스테리 -1 (%d)." % w["hyst"], WP_HATE)
                    if w["hyst"] <= 0:
                        w["queen"] = False
                        self.log("%s이(가) [사랑의 마법소녀]로 돌아왔다." % u.name, WP_LOVE)
            elif aid == "wp_sword":
                w["tear_turn"] = 0
                if w["forge_clear"]:
                    w["forge"], w["forge_clear"] = 0, False
                if w["forge_next"]:
                    w["forge"] = min(3, w["forge"] + w["forge_next"])
                    w["forge_next"] = 0
                if w["forge"] == 0:
                    w["guard"] = min(5, w["guard"] + 1)
                else:
                    w["pierce"] = min(5, w["pierce"] + 1)
                if w["guard"] > 0:
                    u.shield += min(20, w["guard"] * 2)
                    self.fx_number(u.id, "보호막 +%d" % min(20, w["guard"] * 2), WP_TEAR, 15, dy=-12)
            elif aid == "wp_dawn_n":
                if w["wax"]:
                    self.wp_self_brk(u, 2, "불안정 밀랍날개")
                    self.wp_wax_check(u)
                elif not u.broken:
                    if w["wax_cd"] > 0:
                        w["wax_cd"] -= 1
                    if w["wax_cd"] == 0 and u.brk >= 50:
                        u.brk -= 10
                        w["wax"] = True
                        self.fx_number(u.id, "불안정 밀랍날개", WP_DAWN, 15, dy=-12)
                        self.log("[불안정한 자아의 껍질] %s이(가) [불안정 밀랍날개] 상태가 됐다. (격파체력 -10)" % u.name, WP_DAWN)
            elif aid == "wp_hornet" and w["brk_pending"]:
                w["brk_pending"] = 0
                u.brk = max(1, u.brk - 3)
                w["shot"], w["pod"] = WP_SHOT_MAX, WP_POD_MAX
                self.log("[호넷-변조] 포자탄·포자산탄을 모두 보충했다 (격파체력 -3).", WP_SPORE)
        self.wp_office_round()
        for u in self.allies():
            if u.alive and self.wp_id(u) in WEDGE_IDS and self.round > 1:
                u.wp["intel"] = min(WP_INTEL_MAX, u.wp["intel"] + 1)
        for e in self.enemies():
            n = e.wp_d.get("wedgeN", 0) + e.wp_d.get("wedgeC", 0)
            if e.alive and n > 0:
                self.ub_break_fixed(e, n, "쐐기")
        for e in self.enemies():
            bf = e.wp_d.get("butterfly", 0)
            if e.alive and bf > 0:
                e.wp_d["butterfly"] = bf // 2

    # ---------------- 수비 행동 ----------------
    def wp_on_guard(self, u):
        aid, w = self.wp_id(u), u.wp
        if aid == "wp_ren_h":
            w["warn"] = 1
            self.fx_number(u.id, "경고방송 1", REN_Y, 14, dy=-12)
        if aid == "wp_bullet":
            w["bullets"] = min(WP_BULLET_CAP, w["bullets"] + 1)
        elif aid == "wp_sword":
            w["forge_next"] = min(3, w["forge_next"] + 1)
            self.log("[눈물 벼리기] 다음턴 +1 예약.", WP_HATE)

    def wp_on_evade(self, u):
        if self.is_wp(u, "wp_echo"):
            w = u.wp
            if w["petal"] <= 30:
                w["petal"] = min(WP_PETAL_MAX, w["petal"] + 10)
                self.fx_number(u.id, "꽃잎 +10", WP_PETAL, 14, dy=-12)
            u.speed_minus = max(u.speed_minus, 2)

    # ---------------- 자원 헬퍼 ----------------
    def wp_split_redeye(self, u, n):
        w = u.wp
        if w["white"] > 0:
            return
        for _ in range(n):
            opts = [k for k in ("red", "pen") if w[k] < 20]
            if not opts:
                break
            w[random.choice(opts)] += 1

    def wp_gain_love(self, u, n):
        w = u.wp
        w["love"] += n
        if w["love"] >= 20:
            w["love"] = 0
            w["hyst"] += 1
            self.log("[사랑·증오] 20 도달 — 히스테리 %d." % w["hyst"], WP_LOVE)
            if w["hyst"] >= 3 and not w["queen"]:
                w["queen"] = True
                w["queen_round"] = self.round
                self.log("%s이(가) [증오의 여왕]으로 변했다!" % u.name, WP_HATE)

    def wp_gain_tears(self, u, n):
        w = u.wp
        n = min(n, max(0, WP_TEAR_TURN_CAP - w["tear_turn"]), 20 - w["tears"])
        if n > 0:
            w["tears"] += n
            w["tear_turn"] += n

    def wp_use_shot(self, u, tl):
        w = u.wp
        if w["shot"] <= 0 and w["pod"] > 0:
            w["pod"] -= 1
            w["shot"] = 6
        if w["shot"] <= 0:
            return False
        w["shot"] -= 1
        for t in tl:
            t.burn += 2
            t.wp_d["spore"] = t.wp_d.get("spore", 0) + 1
        return True

    def wp_use_pod(self, u, tl):
        w = u.wp
        if w["pod"] <= 0:
            return False
        w["pod"] -= 1
        for t in tl:
            t.burn += 3
            t.wp_d["spore"] = t.wp_d.get("spore", 0) + 2
        return True

    def wp_self_brk(self, u, n, name):
        if n > 0 and u.alive and not u.broken:
            u.brk = max(0, u.brk - n)
            self.fx_number(u.id, "격파 -%d" % n, BRKC, 15, dy=-30)
            self.log("[%s] %s의 격파체력 -%d." % (name, u.name, n), BRKC)
            if u.brk == 0:
                u.broken = True
                u.broken_skips = 1
                self.log("💥 %s의 격파체력이 소진됐다 — 격파!" % u.name, BRKC)
                self.fx_break(u.id)

    def wp_burn(self, t, n):
        if t.alive:
            t.burn += n
            self.fx_number(t.id, "화상 +%d" % n, WP_FIRE, 14, dy=-30)
            self.log("   └ %s에게 화상 %d 부여 (누적 %d)." % (t.name, n, t.burn), WP_FIRE)

    def wp_black(self, t, n):
        if t.alive and n > 0:
            t.wp_d["black"] = t.wp_d.get("black", 0) + n
            self.fx_number(t.id, "흑염 +%d" % n, WP_BLACK, 14, dy=-12)
            self.log("   └ %s에게 흑염 %d 부여 (누적 %d)." % (t.name, n, t.wp_d["black"]), WP_BLACK)

    def wp_black_tick(self, unit, burn_dmg):
        """화상 피해 직후 — 화상×흑염 추가 체력 피해 (이후 흑염 소멸)."""
        bl = unit.wp_d.get("black", 0)
        if bl > 0 and burn_dmg > 0:
            unit.wp_d["black"] = 0
            self.log("[흑염] %s에게 화상 %d × 흑염 %d = %d 피해!" % (unit.name, burn_dmg, bl, burn_dmg * bl), WP_BLACK)
            return burn_dmg * bl
        return 0

    # ---------------- 타격 계획 ----------------
    def wp_plan(self, u, sk):
        k, w = sk["kind"], u.wp
        H = lambda dmg, who="T", **kw: dict(dmg=dmg, who=who, **kw)
        hits = []
        if k == "wp_regret_1":
            hits = [H(15)]
        elif k == "wp_regret_2":
            hits = [H(30)]
        elif k == "wp_regret_3":
            hits = [H(15), H(15), H(15, "A")]
        elif k == "wp_bullet_1":
            hits = [H(5, post=lambda tg, d: self.wp_burn(tg, 5))]
        elif k == "wp_bullet_2":
            if w["bullets"] <= 4:
                w["bullets"] += 1
            hits = [H(15, post=lambda tg, d: self.wp_burn(tg, 10))]
        elif k == "wp_bullet_3":
            b = w["bullets"]
            n = 1 + (1 if b >= 4 else 0) + (1 if b >= 6 else 0)
            bonus = 20 if b >= 7 else 0
            if b >= 7:
                w["bullets"] = 0
            self.wp_self_brk(u, b * 2, sk["name"])
            alive_n = sum(1 for e in self.enemies() if e.alive)
            if n > 1 and n >= alive_n:        # 적 전체가 대상 — 한 번에 모두 사격
                hits = [H(50 + bonus, "A", post=lambda tg, d, b=b: self.wp_black(tg, b))]
            else:
                hits = [H(50 + bonus, "T" if i == 0 else "O", post=lambda tg, d, b=b: self.wp_black(tg, b))
                        for i in range(n)]
            hits[0]["end"] = lambda: w.__setitem__("bullets", min(WP_BULLET_CAP, w["bullets"] + 1))
        elif k in ("wp_redeye_1", "wp_redeye_2"):
            extra = 4 if k.endswith("1") else 6
            hits = [H(sk["dmg"], end=lambda: (w["red"] + w["pen"] <= 20) and self.wp_split_redeye(u, extra))]
        elif k == "wp_redeye_3":
            hits = [H(45)]
        elif k == "wp_redeye_3b":
            w["s3b_round"] = self.round

            def burn_out():
                w["red"] = w["pen"] = 0
                w["white"] = 2
                self.log("%s — [하얗게 불태웠군]." % u.name, MUT)
            hits = [H(45, fixed=(w["red"] + w["pen"]) // 2, end=burn_out)]
        elif k in ("wp_mourn_1", "wp_mourn_2"):
            hits = [H(sk["dmg"], wing=3 if k.endswith("1") else 5)]
        elif k == "wp_mourn_3":
            hits = [H(15, wing=2), H(15, wing=2), H(10, wing=1), H(20, bf_extra=True)]
        elif k in ("wp_love_1", "wp_love_2", "wp_love_3"):
            n = int(sk["desc"].split("획득")[0].split()[-1])
            hits = [H(sk["dmg"], end=lambda: self.wp_gain_love(u, n))]
        elif k in ("wp_hate_1", "wp_hate_2"):
            hits = [H(sk["dmg"])]
        elif k == "wp_hate_3":
            hits = [H(60, "A" if w["hyst"] == 1 else "T")]
        elif k in ("wp_sword_1", "wp_sword_2", "wp_sword_d1", "wp_sword_d2"):
            lim, gain = (6, 2) if k.endswith("1") else (9, 3)
            add = min(15, 5 * w["pierce"]) if "_d" in k else 0
            hits = [H(sk["dmg"] + add, end=lambda: (w["tears"] <= lim) and self.wp_gain_tears(u, gain))]
        elif k == "wp_sword_3":
            bonus = 0
            if w["tears"] >= 15:
                bonus, w["tears"] = 10, 0
            hits = [H(35 + bonus)]
        elif k == "wp_sword_d3":
            bonus = 0
            if w["tears"] >= 15:
                bonus, w["tears"] = 10, 0
            add = 5 * w["pierce"] + bonus
            hits = [H(15 + add), H(20 + add), H(15 + add)]
            if w["forge"] >= 3:
                hits.append(H(15 + add))
                w["forge_clear"] = True
        elif k == "wp_echo_1":
            hits = [H(20, end=lambda: w.__setitem__("ammo", max(0, w["ammo"] - 2)))]
        elif k == "wp_echo_2":
            hits = [H(35, petal_bonus=True, end=lambda: w.__setitem__("ammo", max(0, w["ammo"] - 1)))]
        elif k == "wp_echo_3":
            hits = [H(55, petal_bonus=True)]
        elif k == "wp_echo_1b":
            hits = [H(5, "R", skip_def=True) for _ in range(5)] + [H(5, "R", skip_def=True, brk=5)]
        elif k == "wp_echo_3b":
            hits = [H(75, "A", end=lambda: w.__setitem__("petal", 0))]
        elif k == "wp_hornet_1":
            hits = [H(5, shot=True), H(5, shot=True)]
        elif k == "wp_hornet_2":
            hits = [H(10, pod=True, split=True), H(10, pod=True, split=True),
                    H(10, "O", pod=True, split=True, fallback=True)]
        elif k == "wp_hornet_3":
            hits = [H(15, "T", shot=True)] + [H(15, "R", shot=True) for _ in range(2)]
            hits.append(H(30, "A", pod=True, split=True, spore_fixed=True,
                          end=lambda: w.update(shot=WP_SHOT_MAX, pod=WP_POD_MAX)))
        elif k.startswith("wp_dn_"):
            hits = self.wp_plan_dawn_n(u, k, H)
        elif k.startswith("wp_dd_"):
            hits = self.wp_plan_dawn_d(u, k, H)
        elif k.startswith("wp_dh_"):
            hits = self.wp_plan_dawn_h(u, k, H)
        elif k.startswith("wp_wd_"):
            hits = self.wp_plan_wedge_d(u, k, H)
        elif k.startswith(("wp_wn_", "wp_wc_")):
            hits = self.wp_plan_wedge(u, k, H)
        elif k.startswith(("wp_rn_", "wp_rh_", "wp_rc_")):
            hits = self.wp_plan_ren(u, k, H)
        elif k.startswith("wp_ds_"):
            hits = self.wp_plan_dis(u, k, H)
        return hits

    def wp_plan_wedge(self, u, k, H):
        w = u.wp
        isn = k.startswith("wp_wn_")
        slot = k[-1]
        table = {
            True: {"1": [(15, 0)], "2": [(30, 5)], "3": [(15, 0), (15, 0), (15, 5)], "x": [(20, 0), (20, 0), (20, 10)]},
            False: {"1": [(20, 0)], "2": [(40, 5)], "3": [(15, 0), (20, 0), (25, 5)], "x": [(20, 0), (20, 0), (25, 15)]},
        }[isn]
        rows = [list(r) for r in table[slot]]
        pt = self.wp_wedge_partner(u)
        ren = bool(pt and pt.alive and not pt.broken and pt.wp.get("last") == (self.round, slot))
        w["last"] = (self.round, slot)
        w["fx_ren"] = ren
        if ren:
            self.log("연: [%s] — %s와 같은 스킬로 합공!" % ("제가 알아서 한다구요!" if isn else "뒤는 봐주시게나!", pt.name),
                     WP_WEDGE)
            if slot == "1":
                rows[0][0] += 10
            elif slot == "2":
                rows[0][0] += 15
                rows[0][1] += 10
            elif slot == "3":
                rows.append(list(rows[-1]))
            else:
                rows[-1][0] += 25
        if w["intel"] >= 4 and slot != "x":
            rows[-1][1] += 5
        hits = [H(d, brk=b) if b else H(d) for d, b in rows]
        if slot == "x":
            key = "wedgeC" if isn else "wedgeN"
            hits[-1]["post"] = lambda tg, d: tg.wp_d.pop(key, None)
        return hits

    def wp_plan_dawn_n(self, u, k, H):
        w = u.wp
        if k == "wp_dn_1":
            return [H(15 + (15 if w["wax"] else 0))]
        if k == "wp_dn_2":
            return [H(10, "A" if w["wax"] else "T") for _ in range(3)]

        def brk_up(n):
            if u.alive and not u.broken:
                u.brk = min(u.max_brk, u.brk + n)
                self.fx_number(u.id, "격파 +%d" % n, HEAL, 14, dy=-30)

        if k == "wp_dn_3":
            return [H(35, post=lambda tg, d: self.wp_burn(tg, 5), end=lambda: brk_up(5))]

        def hurt():
            self.wp_self_brk(u, 5, "타오르는 일격")
            self.wp_wax_check(u)
        return [H(65, post=lambda tg, d: self.wp_burn(tg, 5), end=hurt)]

    def wp_plan_dawn_d(self, u, k, H):
        w = u.wp
        c = w["coffin"]
        if k == "wp_dd_1":
            return [H(15 + (10 if c >= 20 else 0))]
        if k == "wp_dd_1b":
            return [H(10, end=lambda: (w["coffin"] <= 10) and self.wp_gain_coffin(u, 5))]
        if k == "wp_dd_2":
            return [H(25 + min(20, c // 10 * 10))]
        if k == "wp_dd_3":
            return [H(35 + min(15, c // 10 * 5))]
        burn = lambda n: (lambda tg, d: self.wp_burn(tg, n))
        if k == "wp_dd_3b":
            return [H(15, "T" if i == 0 else "R", post=burn(2)) for i in range(5)]
        hits = [H(15, "T" if i == 0 else "R", post=burn(3)) for i in range(4)]
        hits.append(H(20, "R", brk=15, brk_name="정오의 해체",
                      post=lambda tg, d: self.wp_dawn_back_to_back(tg),
                      end=lambda: (w.__setitem__("coffin", 0), self.log("[불꽃나비의 관] 전부 소비했다.", WP_DAWN_Y))))
        return hits

    def wp_plan_dawn_h(self, u, k, H):
        w = u.wp
        f = w["fire"]
        hi = f >= 20
        burn = lambda n: (lambda tg, d: self.wp_burn(tg, n))
        if k == "wp_dh_3b" and self.wp_wedge_d_ok("wp_wedge_d"):          # 연: 그 전에 끝내는게 낫지 않겠나?
            self.log("연: [그 전에 끝내는게 낫지 않겠나?] — 쐐기사무소 대표/D 가세!", WP_WD_NAVY)
            hits = self.wp_plan_dawn_h_base(u, k, H)
            for h in hits:
                prev = h.get("post")
                h["post"] = (lambda tg, d, prev=prev: (prev(tg, d) if prev else None, self.wp_burn(tg, 3),
                                                       self.ub_break_fixed(tg, 5, "그 전에 끝내는게 낫지 않겠나?")))
            return hits
        return self.wp_plan_dawn_h_base(u, k, H)

    def wp_plan_dawn_h_base(self, u, k, H):
        w = u.wp
        f = w["fire"]
        hi = f >= 20
        burn = lambda n: (lambda tg, d: self.wp_burn(tg, n))
        if k == "wp_dh_1":
            return [H(15 + (5 if hi else 0), post=burn(2))]
        if k == "wp_dh_2":
            return [H(25 + (10 if hi else 0), post=burn(3))]
        if k == "wp_dh_3":
            return [H(55 + (10 if hi else 0), post=burn(5 + (2 if hi else 0)))]
        hits = [H(20, "A", post=burn(1)), H(15, "A"), H(15, "A", post=burn(3)),
                H(20, "A", fixed_fn=lambda t: t.burn * 2)]
        hits[-1]["end"] = lambda: (w.__setitem__("fire", 0), self.log("[새벽불] 전부 소비했다.", WP_DAWN))
        return hits

    def wp_dawn_back_to_back(self, tg):
        """연: 새벽에 등을 맞대고 — 쐐기사무소 N·C 가 정오의 해체에 화상 2 · 추가 격파피해 5 를 보탠다."""
        for s in [a for a in self.allies() if a.aspect_id in WEDGE_IDS and a.alive and not a.broken]:
            if not tg.alive:
                break
            self.log("연: [새벽에 등을 맞대고] %s의 가세!" % s.name, WP_WEDGE)
            try:
                self.fx_wp_wedge_assist(s, tg)
            except Exception as ex:
                print("wedge assist fx:", ex)
            self.wp_burn(tg, 2)
            self.ub_break_fixed(tg, 5, "새벽에 등을 맞대고")

    def wp_gain_coffin(self, u, n):
        w = u.wp
        if n > 0:
            w["coffin"] = min(WP_COFFIN_MAX, w["coffin"] + n)
            self.fx_number(u.id, "관 +%d" % n, WP_DAWN_Y, 14, dy=-12)

    # ---------------- 실행 ----------------
    def execute_wp(self, u, sk, plan, done):
        t = self.valid_target(u, plan, "enemy")
        if not t or t.side != "enemy":
            self.log("%s의 [%s]은 목표를 잃었다." % (u.name, sk["name"]), MUT)
            self.schedule(300, done)
            return
        w, aid, cost = u.wp, self.wp_id(u), sk.get("cost", 0)
        hits = self.wp_plan(u, sk)
        col = {"wp_regret": WP_REGRET_C, "wp_bullet": WP_NAVY_L, "wp_redeye": WP_RED, "wp_mourn": WP_WING,
               "wp_love": WP_LOVE, "wp_sword": WP_TEAR, "wp_echo": WP_PETAL, "wp_hornet": WP_SPORE,
               "wp_dawn_n": WP_DAWN, "wp_dawn_d": WP_DAWN_Y, "wp_dawn_h": WP_DAWN,
               "wp_wedge_n": WP_WEDGE_N, "wp_wedge_c": WP_WEDGE, "wp_wedge_d": WP_WD_NAVY,
               "wp_ren_n": REN_Y, "wp_ren_h": REN_Y, "wp_ren_c": REN_Y, "wp_dis": DIS_C}[aid]
        if aid == "wp_dawn_d":
            w["coffin_pre"] = w["coffin"]
        if aid == "wp_ren_n":
            gain = {"1": 10, "2": 20, "3": 30, "3b": 30}.get(sk["kind"][6:], 0)
            if gain and w["coat"] < 100:
                w["coat"] = min(100, w["coat"] + gain)
                self.fx_number(u.id, "원단 코트 +%d" % gain, REN_Y, 14, dy=-26)
        if aid in REN_IDS and cost > 0:
            w["pres"] += cost
            self.fx_number(u.id, "보존 +%d" % cost, REN_G, 14, dy=-12)
        if aid == "wp_wedge_d":
            if sk["kind"] in ("wp_wd_3c", "wp_wd_3d"):
                w["s3b_round"] = self.round
            if cost > 0:
                self.wp_gain_vic(u, cost)
        if aid == "wp_love":
            self.wp_gain_love(u, cost)
        elif aid == "wp_sword":
            self.wp_gain_tears(u, cost)
        elif aid == "wp_dawn_d":
            extra = {"wp_dd_2": 3, "wp_dd_3": 5}.get(sk["kind"], 0) if w["coffin_pre"] <= 20 else 0
            self.wp_gain_coffin(u, cost + extra)      # 스킬 2·3: 사용 시 관이 20 이하면 추가 획득
        elif aid == "wp_dawn_h" and sk["kind"] != "wp_dh_3b":
            w["fire"] = min(WP_COFFIN_MAX, w["fire"] + cost)
            self.fx_number(u.id, "새벽불 +%d" % cost, WP_DAWN, 14, dy=-12)
        elif aid == "wp_redeye" and sk["kind"] != "wp_redeye_3b":
            self.wp_split_redeye(u, cost)
        self.log("%s: [%s]!" % (u.name, sk["name"]), col)
        state = dict(stop=False, used={t.id}, hit=False)

        def finish():
            for h in hits:
                if "end" in h:
                    h["end"]()
            if aid in ("wp_dawn_n", "wp_dawn_d", "wp_dawn_h") and state["hit"] and not plan.get("auto"):
                self.wp_dawn_chain(u, t, lambda: self.wp_after_action(u, sk, done))
            else:
                self.wp_after_action(u, sk, done)

        def run(i):
            if i >= len(hits) or not u.alive or state["stop"]:
                finish()
                return
            h = hits[i]
            alive = [e for e in self.enemies() if e.alive]
            if h["who"] == "A":
                tl = alive
            elif h["who"] == "R":
                tl = [random.choice(alive)] if alive else []
            elif h["who"] == "O":
                pool = [e for e in alive if e.id not in state["used"]]
                tl = [random.choice(pool)] if pool else ([t] if h.get("fallback") and t.alive else [])
            else:
                tl = [t] if t.alive else alive[:1]
            state["used"].update(e.id for e in tl)
            if not tl:
                if h["who"] == "O":
                    run(i + 1)
                else:
                    finish()
                return
            if h.get("wing") is not None and not self.wp_use_wing(u, h["wing"], state):
                run(i + 1)
                return
            if (h.get("shot") and not self.wp_use_shot(u, tl)) or (h.get("pod") and not self.wp_use_pod(u, tl)):
                self.wp_hornet_dry(u, state)
                run(i + 1)
                return
            fire(i, h, tl)

        def fire(i, h, tl):
            pending = [len(tl)]

            def fin():
                pending[0] -= 1
                if pending[0] == 0:
                    self.schedule(tail[0], lambda: run(i + 1))
            tail = [0]
            plans = []
            for tg in tl:
                dmg = h["dmg"]
                if h.get("split") and tg is not t:
                    dmg = max(1, dmg // 2)
                if h.get("wing"):
                    tg.wp_d["butterfly"] = tg.wp_d.get("butterfly", 0) + h["wing"]
                    self.fx_number(tg.id, "나비 +%d" % h["wing"], WP_WING, 14, dy=-12)
                plans.append((tg, dmg))
            r = self.wp_fx(u, sk, h, i, len(hits), tl)
            ms, tail[0] = (r if isinstance(r, tuple) else (r, 0))

            queue = []
            busy = [False]

            def pump():
                if busy[0] or not queue:
                    return
                tg, dmg = queue.pop(0)
                if not tg.alive:
                    fin()
                    pump()
                    return
                busy[0] = True

                def nxt():
                    busy[0] = False
                    fin()
                    pump()

                def after(dealt):
                    self.log("   └ %s에게 %d 피해." % (tg.name, dealt), col)
                    state["hit"] = state["hit"] or dealt > 0
                    self.wp_on_hit(u, tg, dealt, h, nxt)
                self.apply_damage(u, tg, dmg, "hit", after, skip_defense=bool(h.get("skip_def")))

            def hit_one(tg, dmg):
                queue.append((tg, dmg))
                pump()
            for tg, dmg in plans:
                self.schedule(ms, lambda tg=tg, dmg=dmg: hit_one(tg, dmg))

        run(0)

    def wp_hornet_dry(self, u, state):
        w = u.wp
        if w["shot"] <= 0 and w["pod"] <= 0:
            w["brk_pending"] = 1
            self.log("[호넷-변조] 탄이 바닥났다 — 시전 중단, 다음턴 격파체력 -3 후 보충.", WP_SPORE)
        else:
            self.log("[호넷-변조] 탄이 부족해 남은 타격이 중단됐다.", MUT)
        state["stop"] = True

    def wp_use_wing(self, u, n, state):
        w = u.wp
        if w["wing"] >= n:
            w["wing"] -= n
            return True
        lack = n - w["wing"]
        w["wing"] = WP_WING_MAX
        self.wp_self_brk(u, (lack + 1) // 2, "산나비·죽은나비 부족")
        self.log("%s의 산나비·죽은나비가 부족해 시전이 중단됐다." % u.name, MUT)
        state["stop"] = True
        return False

    def wp_on_hit(self, u, t, dealt, h, nxt):
        aid, w = self.wp_id(u), u.wp
        if aid == "wp_wedge_d" or aid == "wp_ren_c":
            w["last"] = t.id
        spore_before = t.wp_d.get("spore", 0)
        if "post" in h:
            h["post"](t, dealt)
        if aid == "wp_regret" and t.alive and self.wp_debuffs(t) >= 3:
            t.speed_minus = max(t.speed_minus, 3)
            self.fx_number(t.id, "속도 -3", WP_REGRET_C, 14, dy=-12)
            self.log("[떠밀린 후회] %s의 다음턴 속도 -3." % t.name, WP_REGRET_C)
        if aid == "wp_echo" and dealt > 0:
            gain = dealt // 5 + (5 if h.get("petal_bonus") and w["petal"] <= 15 else 0)
            w["petal"] = min(WP_PETAL_MAX, w["petal"] + gain)
        if aid == "wp_hornet" and ((not t.alive and spore_before > 0) or (t.alive and t.wp_d.get("spore", 0) >= 15)):
            w["ph"] = min(3, w["ph"] + 1)
            self.log("[충성 페로몬] %d." % w["ph"], WP_SPORE)
        if aid in WEDGE_IDS and dealt >= 25:
            self.wp_wedge_add(u, t, "25 이상 피해")
        if self.wp_dawn_stack(u) and t.alive and dealt > 0:
            self.wp_burn(t, self.wp_dawn_stack(u))
        if aid == "wp_dawn_n" and w["wax"] and t.alive and w["wax_burn_round"] != self.round and dealt > 0:
            w["wax_burn_round"] = self.round
            self.wp_burn(t, 4)
        extras = [h["fixed"]] if h.get("fixed") else []
        if h.get("fixed_fn") and t.alive:
            fx_n = h["fixed_fn"](t)
            if fx_n > 0:
                extras.append(fx_n)
        if aid == "wp_mourn" and t.alive:
            bf = t.wp_d.get("butterfly", 0)
            if bf > 0:
                self.wp_fx_butterflies(t)
                extras.append(bf)
                t.wp_d["butterfly"] = bf - 1
                bf2 = t.wp_d["butterfly"]
                if h.get("bf_extra") and bf2 > 0:
                    extras.append(bf2)
                    t.wp_d["butterfly"] = bf2 - 1
        if h.get("spore_fixed") and t.alive and t.wp_d.get("spore", 0) >= 10:
            extras.append(10)

        def chain(k):
            if k >= len(extras) or not t.alive:
                if h.get("brk") and t.alive:
                    self.ub_break_fixed(t, h["brk"], h.get("brk_name", "멈추지 않는 이야기"))
                nxt()
                return
            self.fx_slash(t.id, 1, WP_WING)
            self.apply_damage(u, t, extras[k], "hit", lambda d: (
                self.log("   └ 고정 피해 %d." % d, MUT), chain(k + 1)), fixed=True)
        chain(0)

    def wp_after_action(self, u, sk, done):
        """행동 종료 후 자동 발동 — 잔향·외로움의 스킬 1-2 / 3-2 (턴당 1회)."""
        enemies = [e for e in self.enemies() if e.alive]
        if self.is_wp(u, "wp_ren_c") and self.ren_after_action(u, sk, done):
            return
        if (u.alive and enemies and self.is_wp(u, "wp_wedge_d") and sk["kind"] != "wp_wd_3b"
                and u.wp["vic"] >= 25 and u.wp["auto_round"] != self.round):
            u.wp["auto_round"] = self.round
            last = self.units.get(u.wp["last"])
            tg = last if last is not None and last.alive else random.choice(enemies)
            self.log("%s의 승기 %d — 행동 종료 후 [%s] 자동 발동!" % (u.name, u.wp["vic"], WP_WEDGE_D_S3B["name"]), WP_WD_NAVY)
            self.execute_wp(u, WP_WEDGE_D_S3B, dict(target=tg.id, auto=True), lambda: self.schedule(120, done))
            return
        if (not u.alive or not enemies or not self.is_wp(u, "wp_echo")
                or sk["kind"] in ("wp_echo_1b", "wp_echo_3b")):
            self.schedule(260, done)
            return
        w = u.wp
        if w["ammo"] <= 0 and w["a1b_round"] != self.round:
            w["a1b_round"] = self.round
            auto = WP_ECHO_S1B

            def fin():
                self.wp_self_brk(u, 10, "탄환-외로움")
                w["ammo"] = 6
        elif w["petal"] >= WP_PETAL_MAX and w["a3b_round"] != self.round:
            w["a3b_round"] = self.round
            auto = WP_ECHO_S3B
            fin = lambda: None
        else:
            self.schedule(260, done)
            return
        self.log("%s의 행동 종료 후 [%s] 자동 발동!" % (u.name, auto["name"]), WP_PETAL)
        self.execute_wp(u, auto, dict(target=random.choice(enemies).id),
                        lambda: (fin(), self.schedule(120, done)))

    def wp_dawn_chain(self, u, t, cont):
        """새벽사무소 형상의 스킬이 적중하면 — 해결사/D 는 스킬 1-2(턴당 2회), 대표/H 는 스킬 1(턴당 1회)."""
        todo = []
        for e in self.wp_dawn_units():
            if e is u or not e.alive or e.broken or not e.wp:
                continue
            if e.aspect_id == "wp_dawn_d":
                if e.wp["trig_round"] != self.round:
                    e.wp["trig_round"], e.wp["trig_n"] = self.round, 0
                if e.wp["trig_n"] < 2:
                    todo.append((e, WP_DAWN_D_S1B))
            elif e.aspect_id == "wp_dawn_h" and e.wp["trig_round"] != self.round:
                todo.append((e, e.skills[0]))

        def step(k):
            alive = [x for x in self.enemies() if x.alive]
            if k >= len(todo) or not u.alive and False or not alive:
                cont()
                return
            e, sk = todo[k]
            if not e.alive:
                step(k + 1)
                return
            if e.aspect_id == "wp_dawn_d":
                e.wp["trig_n"] += 1
            else:
                e.wp["trig_round"] = self.round
            tg = t if t.alive else random.choice(alive)
            self.log("%s가 호응해 [%s] 추가 발동!" % (e.name, sk["name"]), WP_DAWN)
            self.execute_wp(e, sk, dict(target=tg.id, auto=True), lambda: self.schedule(120, lambda: step(k + 1)))
        step(0)

    def wp_on_kill(self):
        """적 처치 — 불안정한 자아의 껍질: 격파체력 10 회복."""
        for e in self.wp_dawn_units():
            if e.aspect_id == "wp_dawn_n" and e.alive and not e.broken:
                e.brk = min(e.max_brk, e.brk + 10)
                self.fx_number(e.id, "격파 +10", HEAL, 14, dy=-30)

    def wp_echo_trigger(self, attacker, target, dealt, nxt):
        """아군이 공격으로 적에게 20 이상 피해를 입히면 잔향·외로움이 그 대상에게 스킬 1 (턴당 1회)."""
        if dealt < 20 or not target.alive:
            nxt()
            return
        for e in self.allies():
            if (e is attacker or not e.alive or e.broken or not self.is_wp(e, "wp_echo")
                    or e.wp.get("trig_round") == self.round):
                continue
            e.wp["trig_round"] = self.round
            self.log("%s가 공격에 호응해 [%s] 추가 발동!" % (e.name, e.skills[0]["name"]), WP_PETAL)
            self.execute_wp(e, e.skills[0], dict(target=target.id), lambda: self.schedule(120, nxt))
            return
        nxt()

    # ---------------- 배지 ----------------
    def wp_badges(self, u):
        aid = self.wp_id(u)
        w = getattr(u, "wp", {})
        b, F, D = [], "#FFFFFF", "#2A1C00"
        if aid == "wp_bullet":
            b.append(("마탄 %d/%d" % (w["bullets"], WP_BULLET_CAP), WP_NAVY, F))
        elif aid == "wp_redeye":
            b += [("적안 %d" % w["red"], WP_RED, F), ("참회 %d" % w["pen"], WP_PEN, D)]
            if w["white"] > 0:
                b.append(("하얗게 불태웠군", MUT, "#0F1216"))
        elif aid == "wp_mourn":
            b.append(("산나비·죽은나비 %d" % w["wing"], WP_WING, D))
        elif aid == "wp_love":
            b += [("증오의 여왕" if w["queen"] else "사랑의 마법소녀", WP_HATE if w["queen"] else WP_LOVE, F),
                  ("사랑·증오 %d" % w["love"], WP_LOVE, F), ("히스테리 %d" % w["hyst"], WP_HATE, F)]
        elif aid == "wp_sword":
            des = w["forge"] > 0
            b += [("절망" if des else "가호", WP_HATE if des else WP_TEAR, F if des else D),
                  ("눈물 %d" % w["tears"], WP_TEAR, D), ("벼리기 %d" % w["forge"], WP_HATE, F)]
            if w["guard"]:
                b.append(("지키는 검 %d" % w["guard"], WP_TEAR, D))
            if w["pierce"]:
                b.append(("꿰뚫는 검 %d" % w["pierce"], WP_HATE, F))
        elif aid == "wp_echo":
            b += [("탄환 %d" % w["ammo"], WP_PETAL, D), ("꽃잎 %d" % w["petal"], WP_PETAL, D)]
        elif aid == "wp_hornet":
            b += [("포자탄 %d" % w["shot"], WP_SPORE, D), ("포자산탄 %d" % w["pod"], WP_SPORE, D)]
            if w["ph"]:
                b.append(("페로몬 %d" % w["ph"], WP_SPORE, D))
        elif aid in ("wp_dawn_n", "wp_dawn_d", "wp_dawn_h"):
            if aid == "wp_dawn_n":
                if w["wax"]:
                    b.append(("불안정 밀랍날개", WP_DAWN, D))
                d, h = self.wp_dawn_find("wp_dawn_d"), self.wp_dawn_find("wp_dawn_h")
                if d is not None:
                    b.append(("정오" if d.alive else "고독한 정오", WP_DAWN_Y, D))
                if self.wp_dawn_active() and h is not None:
                    b.append(("새벽에서 노을로" if h.alive else "타오르는 노을", WP_DAWN_R, F))
            elif aid == "wp_dawn_d":
                b.append(("관 %d/%d" % (w["coffin"], WP_COFFIN_MAX), WP_DAWN_Y, D))
            else:
                b.append(("새벽불 %d/%d" % (w["fire"], WP_COFFIN_MAX), WP_DAWN, D))
            if self.wp_dawn_active():
                b.append(("새벽사무소 3", WP_DAWN, D))
        elif aid in REN_IDS:
            b += self.ren_badges(u)
        elif aid == "wp_dis":
            b += self.dis_badges(u)
        elif aid == "wp_wedge_d":
            b.append(("승기 %d/%d" % (w["vic"], WP_VIC_MAX), WP_WD_NAVY, F))
            b.append(("새벽의 연계 %d/%d" % (w["link"], WP_LINK_MAX), WP_WD_GRAY, D))
        elif aid in WEDGE_IDS:
            b.append(("전장파악 %d/%d" % (w["intel"], WP_INTEL_MAX), WP_WEDGE_N if aid == "wp_wedge_n" else WP_WEDGE_C, D))
            if self.wp_wedge_partner(u) is not None:
                b.append(("집중좀 해요!" if aid == "wp_wedge_n" else "내 움직임에 맞추시게!", WP_WEDGE, D))
        if aid in OFFICE_IDS and w.get("office", 0) > 0:
            b.append(("쐐기사무소 %d" % w["office"], WP_WD_NAVY, F))
        for key, name, col in (("black", "흑염", WP_BLACK), ("spore", "포자", WP_SPORE),
                               ("butterfly", "나비", WP_WING)):
            v = getattr(u, "wp_d", {}).get(key, 0)
            if v > 0:
                b.append(("%s %d" % (name, v), col, F if key == "black" else D))
        return b
