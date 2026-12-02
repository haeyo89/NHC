# -*- coding: utf-8 -*-
"""{발푸르기스의 밤} 로보토미 코퍼레이션 형상 8종 — 전투 동작.
수치·스킬 데이터는 nhc_data.py 에 있다. 이펙트는 아직 없어 모든 공격은 칼 베기(fx_slash)로 통일한다."""

import random

from nhc_data import *
from nhc_wp_fx import WalpurgisFxMixin

WP_BULLET_CAP = 7


class WalpurgisMixin(WalpurgisFxMixin):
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
        u.wp = w

    def wp_clear(self, u):
        u.wp = {}

    def wp_debuffs(self, t):
        n = sum(1 for c in (t.burn > 0, t.stun_turns > 0, t.broken, t.curse_turns > 0,
                            t.bloom_turns > 0, t.speed_minus > 0, t.fate_turns > 0) if c)
        return n + sum(1 for v in t.wp_d.values() if v > 0)

    def wp_skills(self, u):
        aid, w = self.wp_id(u), u.wp
        sk = list(u.skills)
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
        bonus = 0
        if aid == "wp_redeye":
            bonus += w["red"] // 2
        elif aid == "wp_sword" and w["forge"] > 0:
            bonus += 5
        elif aid == "wp_hornet" and w["ph"] >= 2:
            bonus += 5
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
        return max(1, dmg - cut) if cut else dmg

    def wp_speed_bonus(self, u):
        return 1 if self.is_wp(u, "wp_hornet") and u.wp["ph"] >= 3 else 0

    # ---------------- 라운드 시작 ----------------
    def wp_round_start(self):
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
            elif aid == "wp_hornet" and w["brk_pending"]:
                w["brk_pending"] = 0
                u.brk = max(1, u.brk - 3)
                w["shot"], w["pod"] = WP_SHOT_MAX, WP_POD_MAX
                self.log("[호넷-변조] 포자탄·포자산탄을 모두 보충했다 (격파체력 -3).", WP_SPORE)
        for e in self.enemies():
            bf = e.wp_d.get("butterfly", 0)
            if e.alive and bf > 0:
                e.wp_d["butterfly"] = bf // 2

    # ---------------- 수비 행동 ----------------
    def wp_on_guard(self, u):
        aid, w = self.wp_id(u), u.wp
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
        return hits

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
               "wp_love": WP_LOVE, "wp_sword": WP_TEAR, "wp_echo": WP_PETAL, "wp_hornet": WP_SPORE}[aid]
        if aid == "wp_love":
            self.wp_gain_love(u, cost)
        elif aid == "wp_sword":
            self.wp_gain_tears(u, cost)
        elif aid == "wp_redeye" and sk["kind"] != "wp_redeye_3b":
            self.wp_split_redeye(u, cost)
        self.log("%s: [%s]!" % (u.name, sk["name"]), col)
        state = dict(stop=False, used={t.id})

        def finish():
            for h in hits:
                if "end" in h:
                    h["end"]()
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
        extras = [h["fixed"]] if h.get("fixed") else []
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
                    self.ub_break_fixed(t, h["brk"], "멈추지 않는 이야기")
                nxt()
                return
            self.fx_slash(t.id, 1, WP_WING)
            self.apply_damage(u, t, extras[k], "hit", lambda d: (
                self.log("   └ 고정 피해 %d." % d, MUT), chain(k + 1)), fixed=True)
        chain(0)

    def wp_after_action(self, u, sk, done):
        """행동 종료 후 자동 발동 — 잔향·외로움의 스킬 1-2 / 3-2 (턴당 1회)."""
        enemies = [e for e in self.enemies() if e.alive]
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
        for key, name, col in (("black", "흑염", WP_BLACK), ("spore", "포자", WP_SPORE),
                               ("butterfly", "나비", WP_WING)):
            v = getattr(u, "wp_d", {}).get(key, 0)
            if v > 0:
                b.append(("%s %d" % (name, v), col, F if key == "black" else D))
        return b
