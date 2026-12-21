"""히든 보스전 — enlxmfflsdis (지령[쪽지] 로 진입).

양손(오른손·왼손)이 체력 300 이하가 되기 전까지 보스는 피해를 받지 않는다.
양손이 모두 300 이하가 되면 융합(enlxmffla), 보스 체력 1200 이하가 되면 분리(양손 체력 700).
"""
import random

from nhc_data import *

HX_SKY = "#7FDBFF"
HX_TEAL = "#18C7B8"
HX_TEAL_D = "#0B5F63"
HX_NAVY = "#243B8F"
HX_NAVY_D = "#101B4A"
HX_BLACK = "#04070C"
HX_BG = "#02050A"

HX_ALLY_HP, HX_ALLY_BRK = 500, 300
HX_BOSS_HP, HX_BOSS_BRK = 2000, 1          # 격파체력 없음 — 격파 불가
HX_HAND_HP, HX_HAND_BRK = 1000, 500
HX_FUSE_HP = 300           # 양손이 이 체력 이하가 되면 보스는 피해를 받고, 둘 다면 융합
HX_SPLIT_HP = 1200         # 융합 중 보스 체력이 이 이하면 분리
HX_SPLIT_HAND_HP = 700
HX_VK_HP = 1000
HX_VK_START = 7
HX_REWARD_SHARDS = 2000
HX_BOSS_ACTIONS = 4        # 1 + 3
HX_FUSED_ACTIONS = 2       # 융합 중 -2
HX_HAND_ACTIONS = 2        # 1 + 1
HX_NAMES = {"HB": "enlxmfflsdis", "HL": "왼손", "HR": "오른손"}

HX_CMD = {
    "cmd1": dict(name="지령 I", cost=2), "cmd2": dict(name="지령 II", cost=2),
    "cmd3": dict(name="지령 III", cost=2), "cmd4": dict(name="지령 IV", cost=2),
}
HX_HAND_SKILLS = {
    "fist": dict(name="거대 주먹", cost=3),
    "press": dict(name="압축", cost=4),
    "chain": dict(name="연속 주먹", cost=5),
    "lock": dict(name="잠금", cost=6),
}


class HiddenMixin:
    hxs = None
    hx_pending = False
    hx_restore = False
    hx_snap = None

    # ---------------- 쪽지 ----------------
    def hx_roll_note(self):
        """일반 웨이브마다 10% — 한 게임에 한 번만 지령[쪽지]를 가진 적이 나온다."""
        if self.__dict__.get("hx_note_seen") or self.hxs:
            return
        if random.random() >= 0.10:
            return
        pool = [e for e in self.enemies() if e.alive]
        if not pool:
            return
        e = random.choice(pool)
        e.has_note = True
        self.hx_note_seen = True
        self.log("%s이(가) 수상한 쪽지를 들고 있다." % e.name, HX_SKY)

    def hx_note_drop(self, target, queued):
        if getattr(target, "has_note", False):
            target.has_note = False
            total = self.add_item("command_note", 1)
            queued.append(("적 처치 보상: 지령[쪽지] +1 (보유 %d개)" % total, ITEM_TIER_COLOR[3]))
            self.fx_number(target.id, "+1 지령[쪽지]", ITEM_TIER_COLOR[3], 15, dy=-66)

    def hx_use_note(self):
        inv = self.__dict__.get("inventory", {})
        if inv.get("command_note", 0) <= 0:
            return
        if (self.lobby or self.hxs or self.game_over or self.state != "plan"
                or self.busy or not self.acting or self.boss_mode):
            self.status_msg = "지금은 쪽지를 쓸 수 없다. 행동을 지정하는 차례에 사용하세요."
            self.inv_open = False
            self.render()
            return
        inv["command_note"] -= 1
        self.inv_open = False
        self.hx_enter()

    # ---------------- 진입 / 복귀 ----------------
    def hx_enter(self):
        self.hx_snap = dict(
            enemy_ids=list(self.enemy_ids), boss_mode=self.boss_mode, round=self.round,
            enemies={i: self.units[i] for i in self.enemy_ids if i in self.units},
            allies={u.id: dict(hp=u.hp, max_hp=u.max_hp, brk=u.brk, max_brk=u.max_brk,
                               broken=u.broken, broken_skips=u.broken_skips, shield=u.shield)
                    for u in self.allies()})
        self.epoch += 1
        self._action_epoch = self.epoch
        self.cancel_flow()
        self.modal = None
        self.state = "idle"
        for u in self.allies():
            u.hp = u.max_hp = HX_ALLY_HP
            u.brk = u.max_brk = HX_ALLY_BRK
            u.broken = False
            u.broken_skips = 0
            u.shield = 0
            u.status = None
            u.plan = None
            u.speed = 0
            u.curse_turns = 0
            u.immortal_turns = 0
        self.hx_pending = True
        self.spawn_wave()
        self.hx_pending = False
        self.round = 1
        self.log("지령[쪽지]가 빛난다 — 히든 보스전. 아군 체력 %d · 격파체력 %d." %
                 (HX_ALLY_HP, HX_ALLY_BRK), HX_SKY)
        self.banner("HIDDEN BATTLE", "enlxmfflsdis")
        self.status_msg = "히든 보스 접근 중..."
        beep([(110, 200), (82, 240), (65, 380)], self.sound)
        self.render()
        self._action_epoch = self.epoch
        self.schedule(1800, self._wave_go)

    def hx_spawn(self):
        from nhc_battle import Unit
        boss = Unit("HB", HX_NAMES["HB"], "히든 보스", "enemy", HX_BOSS_HP, HX_BOSS_BRK,
                    normal_dmg=25, skill_cost=2)
        boss.hx = "boss"
        boss.max_sp = MAX_SP + 2
        boss.sp = 2
        hands = []
        for uid in ("HL", "HR"):
            h = Unit(uid, HX_NAMES[uid], "양손", "enemy", HX_HAND_HP, HX_HAND_BRK,
                     normal_dmg=20, skill_cost=3)
            h.hx = "hand"
            h.max_sp = MAX_SP + 1
            h.sp = 3
            hands.append(h)
        for u in [boss] + hands:
            self.units[u.id] = u
        self.enemy_ids = ["HL", "HB", "HR"]
        self.boss_mode = False
        self.hxs = dict(boss=boss, L=self.units["HL"], R=self.units["HR"], fused=False,
                        split_done=False, vk=None, vk_max=None, vk_turn=False, won=False)

    def hx_win(self):
        h = self.hxs
        if h["won"]:
            return
        h["won"] = True
        self.busy = True
        for hand in (h["L"], h["R"]):
            hand.hp = 0
        self.aspect_shards += HX_REWARD_SHARDS
        first = not self.__dict__.get("hx_ticket_given")
        if first:
            self.hx_ticket_given = True
            self.aspect_ticket3 = self.__dict__.get("aspect_ticket3", 0) + 2
        self.log("enlxmfflsdis를 쓰러뜨렸다!", HX_SKY)
        if first:
            self.log("클리어 보상: 3성 형상 선택권 +2 (보유 %d장) · 조각 +%d" %
                     (self.aspect_ticket3, HX_REWARD_SHARDS), SPC)
        else:
            self.log("클리어 보상: 조각 +%d (선택권은 한 번만 받는다)" % HX_REWARD_SHARDS, SPC)
        got_d = "wp_dis" not in self.owned_aspects
        if got_d:
            self.owned_aspects.add("wp_dis")
            self.log("히든 보스 전용 형상 [enlxmffldis/D]를 획득했다! (도감에서 장착)", HX_SKY)
        self.banner("CLEAR", ("3성 형상 선택권 +2 · " if first else "") + ("enlxmffldis/D · " if got_d else "") + "조각 +%d" % HX_REWARD_SHARDS)
        beep([(523, 90), (659, 90), (784, 90), (1046, 200)], self.sound)
        self.render()
        self.schedule(2600, self.hx_return)

    def hx_return(self):
        snap = self.hx_snap
        if not snap:
            return
        self.hxs = None
        try:
            self.canvas.delete("hxbg")
            self.canvas.configure(bg=theme_of(self.phase)["bg"])
        except Exception:
            pass
        self._hx_bg_drawn = False
        self.game_over = False
        self.modal = None
        self.hx_snap_saved = snap
        self.hx_snap = None
        for uid in ("HB", "HL", "HR"):
            self.units.pop(uid, None)
        for u in self.allies():
            s = snap["allies"].get(u.id)
            if s:
                u.hp, u.max_hp, u.brk, u.max_brk = s["hp"], s["max_hp"], s["brk"], s["max_brk"]
                u.broken, u.broken_skips, u.shield = s["broken"], s["broken_skips"], s["shield"]
            u.status = None
            u.plan = None
            u.hx_atk_round = u.hx_dr_round = u.hx_brk_round = None
        self.epoch += 1
        self._action_epoch = self.epoch
        self.cancel_flow()
        self.busy = False
        self.state = "idle"
        self.hx_restore = True
        self.spawn_wave()
        self.hx_restore = False
        self.round = snap["round"]
        self.log("히든 보스전이 끝났다. 원래 전투로 돌아온다.", TXT)
        self.status_msg = "원래 전투로 복귀..."
        self.begin_wave(700)

    def hx_restore_wave(self):
        snap = self.hx_snap_saved
        self.units.update(snap["enemies"])
        self.enemy_ids = list(snap["enemy_ids"])
        self.boss_mode = snap["boss_mode"]

    # ---------------- 상태 ----------------
    def hx_invuln(self, u=None):
        h = self.hxs
        u = u or (h and h["boss"])
        return bool(h) and u.hx == "boss" and not h["fused"] and u.hp > 0

    def hx_immune(self, u):
        h = self.hxs
        return bool(h) and u.hx is not None and u.hp > 0 and (
            (u.hx == "boss" and not h["fused"]) or (u.hx == "hand" and h["fused"]))

    def hx_untargetable(self, u):
        h = self.hxs
        if not h:
            return False
        return (u.hx == "boss" and not h["fused"]) or (u.hx == "hand" and h["fused"])

    def hx_sealed(self, u):
        return u.side == "ally" and getattr(u, "hx_seal_round", None) == self.round

    def hx_prio(self, u):
        """Children of the City — enlxmffla 가 아니면 속도와 무관하게 먼저 행동한다."""
        h = self.hxs
        return 1 if (h and u.hx == "boss" and not h["fused"]) else 0

    def hx_actions(self, u):
        h = self.hxs
        if u.hx == "boss":
            return HX_FUSED_ACTIONS if h["fused"] else HX_BOSS_ACTIONS
        return HX_HAND_ACTIONS

    def hx_round_start(self):
        h = self.hxs
        if not h:
            return
        boss = h["boss"]
        boss.sp = min(boss.max_sp, boss.sp + 1)          # 매턴 SP 추가 +1
        for u in (boss, h["L"], h["R"]):
            u.hx_cd = max(0, u.hx_cd - 1)
            u.hx_lock_cd = max(0, u.hx_lock_cd - 1)
        h["vk_turn"] = False
        if h["vk"] is not None:
            h["vk"] -= 1
            if h["vk"] <= 0:
                h["vk"] = 0
                h["vk_turn"] = True
                self.log("wlfud:vkauf 0 — 이번 턴 enlxmfflsdis는 [뒤틀린 검]만 사용한다!", HX_TEAL)
            else:
                self.log("wlfud:vkauf %d" % h["vk"], HX_TEAL_D if h["vk"] > 2 else HX_TEAL)
        for u in self.allies():
            if getattr(u, "hx_seal_round", None) == self.round:
                self.log("%s의 수비행동이 봉인됐다." % u.name, HX_TEAL)

    def hx_after_speed(self):
        if not self.hxs:
            return
        for e in self.enemies():
            if e.hx_spd and e.alive:
                e.speed = min(6, max(e.speed, 1) + e.hx_spd)
                e.hx_spd = 0

    def hx_check(self):
        """융합 · 분리 · wlfud:vkauf 판정."""
        h = self.hxs
        if not h or h["won"]:
            return
        boss, L, R = h["boss"], h["L"], h["R"]
        if boss.hp <= 0:
            return
        boss.broken = False
        boss.broken_skips = 0
        boss.brk = boss.max_brk
        for hand in (L, R):
            hand.broken = False
            hand.broken_skips = 0
            hand.brk = hand.max_brk
            if hand.hp <= 0:
                hand.hp = 1
        if not h["fused"]:
            if L.hp <= HX_FUSE_HP and R.hp <= HX_FUSE_HP:
                h["fused"] = True
                boss.status = None
                boss.hx_hold = 0
                for e in (L, R):
                    e.plans, e.plan = [], None
                self.log("양손의 체력이 한계에 이르렀다 — enlxmfflsdis가 양손과 융합한다! [enlxmffla]", HX_SKY)
                self.fx_number(boss.id, "enlxmffla", HX_SKY, 24, dy=-20)
                self.hx_fx_fuse(True)
        else:
            if boss.hp <= HX_SPLIT_HP and not h["split_done"]:
                h["fused"] = False
                h["split_done"] = True
                boss.hx_hold = 0
                for e in (L, R):
                    e.hp = max(e.hp, HX_SPLIT_HAND_HP)
                    self.fx_heal(e.id, "회복")
                self.log("enlxmffla가 사라지고 양손과 분리된다. 양손의 체력이 %d까지 회복됐다." %
                         HX_SPLIT_HAND_HP, HX_SKY)
                self.hx_fx_fuse(False)
        if h["vk"] is None and (h["fused"] or boss.hp <= HX_VK_HP):
            h["vk"], h["vk_max"] = HX_VK_START, HX_VK_START
            self.log("enlxmfflsdis가 wlfud:vkauf %d 을(를) 얻었다." % HX_VK_START, HX_TEAL)

    # ---------------- 피해 훅 ----------------
    def hx_guard_hold(self, target, raw, fixed, skip_defense):
        """버티기 — 자신에게 오는 3회의 공격에 방어행동."""
        if (target.hx == "boss" and target.hx_hold > 0 and raw > 0 and not fixed
                and not skip_defense and target.status not in ("guard", "evade")
                and not self.hx_invuln(target)):
            target.hx_hold -= 1
            target.status = "guard"
            self.log("%s의 [버티기] — 방어행동 (남은 %d회)." % (target.name, target.hx_hold), HX_TEAL)

    def hx_reduce(self, target, dmg):
        if dmg > 1 and getattr(target, "hx_dr_round", None) == self.round:
            red = max(1, dmg - 10)
            self.log("%s의 [지령 III]로 피해 %d → %d." % (target.name, dmg, red), HX_SKY)
            return red
        return dmg

    def hx_brk_bonus(self, attacker):
        if attacker is not None and getattr(attacker, "hx_brk_round", None) == self.round:
            return attacker.hx_brk_amt
        return 0

    # ---------------- AI ----------------
    def hx_decide(self, e):
        h = self.hxs
        e.plans, e.plan = [], None
        allies = [a for a in self.allies() if a.alive]
        if not allies or h["boss"].hp <= 0:
            return
        if e.hx == "hand":
            if e.hp <= HX_FUSE_HP:
                self.log("%s은(는) 체력이 %d 이하라 행동할 수 없다." % (e.name, HX_FUSE_HP), MUT)
                return
            for _ in range(HX_HAND_ACTIONS):
                p = self.hx_hand_pick(e, allies)
                if p:
                    e.plans.append(p)
        else:
            self.hx_boss_plan(e, allies)
        e.plan = e.plans[0] if e.plans else None

    def hx_normal(self, e, allies):
        e.sp = min(e.max_sp, e.sp + 1)
        return dict(type="normal", target=random.choice(allies).id)

    def hx_hand_pick(self, e, allies):
        opts = []
        for k, s in HX_HAND_SKILLS.items():
            if e.sp >= s["cost"] and not (k == "lock" and e.hx_lock_cd > 0):
                opts.append(k)
        if not opts:
            return self.hx_normal(e, allies)
        k = random.choice(opts)
        e.sp -= HX_HAND_SKILLS[k]["cost"]
        if k == "lock":
            e.hx_lock_cd = 4              # 사용 후 3턴간 사용 불가
            free = [a for a in allies if getattr(a, "hx_seal_round", None) != self.round + 1]
            tgt = random.choice(free or allies)
        else:
            tgt = random.choice(allies)
        return dict(type="hx_skill", kind=k, target=tgt.id)

    def hx_boss_plan(self, e, allies):
        h = self.hxs
        if h["vk_turn"]:
            e.plans.append(dict(type="hx_skill", kind="sword", target=None))
            return
        n = self.hx_actions(e)
        for _ in range(n):
            if h["fused"]:
                hold_planned = any(p.get("kind") == "hold" for p in e.plans)
                if e.hx_hold == 0 and not hold_planned and e.sp >= 3:
                    e.sp -= 3
                    e.plans.append(dict(type="hx_skill", kind="hold", target=e.id))
                else:
                    e.plans.append(self.hx_normal(e, allies))
                continue
            hands = [h["L"], h["R"]]
            able = [x for x in hands if x.hp > HX_FUSE_HP]
            opts = []
            if e.sp >= 2:
                opts += [("cmd%d" % i, 25) for i in range(1, 5)]
            hurt = [x for x in hands if x.hp < x.max_hp - 20]
            if e.sp >= 6 and e.hx_cd == 0 and (hurt or e.hp < e.max_hp - 100):
                opts.append(("rep", 45 if hurt else 15))
            opts.append(("normal", 12 if e.sp >= 2 else 100))
            tot = sum(w for _, w in opts)
            r = random.random() * tot
            kind = "normal"
            for k, w in opts:
                if r < w:
                    kind = k
                    break
                r -= w
            if kind == "normal":
                e.plans.append(self.hx_normal(e, allies))
            elif kind == "rep":
                e.sp -= 6
                e.hx_cd = 4
                tgt = min(hurt, key=lambda x: x.hp / x.max_hp) if hurt else e
                e.plans.append(dict(type="hx_skill", kind="rep", target=tgt.id))
            else:
                e.sp -= 2
                pool = able or hands
                e.plans.append(dict(type="hx_skill", kind=kind, target=random.choice(pool).id))

    # ---------------- 실행 ----------------
    def hx_execute(self, u, plan, done):
        k = plan["kind"]
        if k in HX_CMD:
            self.hx_do_cmd(u, plan, done)
        elif k == "rep":
            self.hx_do_rep(u, plan, done)
        elif k == "hold":
            u.hx_hold = 3
            self.log("%s: [버티기] — 앞으로 오는 3회의 공격에 방어행동을 취한다." % u.name, HX_TEAL)
            self.fx_flash(u.id, HX_TEAL)
            self.fx_number(u.id, "버티기", HX_TEAL, 20, dy=-20)
            self.schedule(600, done)
        elif k == "sword":
            self.hx_do_sword(u, done)
        else:
            self.hx_do_hand(u, plan, done)

    def hx_do_cmd(self, u, plan, done):
        t = self.units.get(plan["target"])
        h = self.hxs
        if not t or not t.alive or t.hx not in ("hand", "boss"):
            t = u
        is_hand = t.hx == "hand"
        k = plan["kind"]
        name = HX_CMD[k]["name"]
        self.log("%s: [%s] → %s" % (u.name, name, t.name), HX_SKY)
        self.hx_fx_cmd(t.id)
        if k == "cmd1":
            t.hx_atk_round = self.round
            msg = "공격력 +5 (이번 턴)"
        elif k == "cmd2":
            t.hx_spd = 2
            msg = "다음 턴 속도 +2"
        elif k == "cmd3":
            t.hx_dr_round = self.round
            msg = "받는 피해 -10 (이번 턴)"
        else:
            t.hx_brk_round = self.round
            t.hx_brk_amt = 10 if is_hand else 5
            msg = "격파피해 +%d (이번 턴)" % t.hx_brk_amt
        self.fx_number(t.id, msg, HX_SKY, 15, dy=-18)
        self.log("   └ %s: %s" % (t.name, msg), HX_SKY)
        self.schedule(650, done)

    def hx_do_rep(self, u, plan, done):
        t = self.units.get(plan["target"]) or u
        amt = 40 if t.hx == "hand" else 30
        before = t.hp
        t.hp = min(t.max_hp, t.hp + amt)
        self.hx_fx_cmd(t.id)
        self.fx_heal(t.id, "+%d" % (t.hp - before))
        self.log("%s: [수복] → %s 체력 %d 회복." % (u.name, t.name, t.hp - before), HEAL)
        self.hx_check()
        self.schedule(700, done)

    def hx_do_sword(self, u, done):
        h = self.hxs
        targets = [a for a in self.allies() if a.alive]
        u.sp = 0
        self.log("%s: [뒤틀린 검] — 모든 아군에게 95 피해!" % u.name, HX_TEAL)
        newmax = max(3, (h["vk_max"] or HX_VK_START) - 2)
        h["vk"] = h["vk_max"] = newmax
        self.log("wlfud:vkauf를 다시 %d 얻었다." % newmax, HX_TEAL)
        ms = self.hx_fx_sword(targets)
        left = [len(targets)]

        def landed(t, d):
            self.log("   └ %s에게 %d 피해." % (t.name, d), DMG)
            left[0] -= 1
            if left[0] <= 0:
                self.schedule(500, done)

        def strike():
            if not targets:
                self.schedule(300, done)
                return
            for t in targets:
                self.apply_damage(u, t, 95, "heavy", lambda d, t=t: landed(t, d))
        self.schedule(ms, strike)

    def hx_do_hand(self, u, plan, done):
        t = self.valid_target(u, plan, "ally")
        if not t:
            self.schedule(300, done)
            return
        k = plan["kind"]
        nm = HX_HAND_SKILLS[k]["name"]
        self.log("%s: [%s] → %s" % (u.name, nm, t.name), HX_TEAL)

        def hit(dmg, delay, after=None, last=True):
            def go():
                def cb(d):
                    self.log("   └ %s에게 %d 피해." % (t.name, d), DMG)
                    if after:
                        after(d)
                    if last:
                        done()
                self.apply_damage(u, t, dmg, "hit", cb)
            self.schedule(delay, go)

        if k == "fist":
            ms = self.hx_fx_fist(u.id, t.id)
            hit(50, ms)
        elif k == "chain":
            ms = self.hx_fx_chain(u.id, t.id)
            hit(60, ms)
        elif k == "lock":
            ms = self.hx_fx_lock(u.id, t.id)

            def seal(d):
                t.hx_seal_round = self.round + 1
                self.log("   └ %s의 수비행동이 다음 턴 동안 봉인된다." % t.name, HX_TEAL)
                self.fx_number(t.id, "수비 봉인", HX_TEAL, 16, dy=-24)
            hit(70, ms, seal)
        else:                                   # 압축 — 2회 적중
            ms = self.hx_fx_press(u.id, t.id)

            def second(d):
                if t.alive:
                    self.ub_break_fixed(t, 15, "압축")
            hit(30, ms[0], last=False)
            self.schedule(ms[1], lambda: self.apply_damage(
                u, t, 20, "hit",
                lambda d: (self.log("   └ %s에게 %d 피해 (2회 적중)." % (t.name, d), DMG),
                           second(d), done())))

    # ---------------- 표시 ----------------
    def hx_badges(self, u):
        out = []
        h = self.hxs
        if not h:
            return out
        if u.hx == "boss":
            if h["fused"]:
                out.append(("enlxmffla", HX_TEAL, "#021014"))
            elif u.hp > 0:
                out.append(("무적", HX_NAVY, "#FFFFFF"))
            if h["vk"] is not None:
                out.append(("wlfud:vkauf %d" % h["vk"], HX_SKY, "#021014"))
            if u.hx_hold > 0:
                out.append(("버티기 %d" % u.hx_hold, HX_TEAL_D, "#FFFFFF"))
        elif u.hx == "hand":
            if h["fused"]:
                out.append(("융합 중", HX_TEAL, "#021014"))
            elif u.hp <= HX_FUSE_HP:
                out.append(("행동불가", HX_NAVY, "#FFFFFF"))
        if u.hx and getattr(u, "hx_atk_round", None) == self.round:
            out.append(("공격+5", HX_SKY, "#021014"))
        if u.hx and getattr(u, "hx_dr_round", None) == self.round:
            out.append(("피해-10", HX_SKY, "#021014"))
        if u.hx and getattr(u, "hx_brk_round", None) == self.round:
            out.append(("격파+%d" % u.hx_brk_amt, HX_SKY, "#021014"))
        if u.hx_spd:
            out.append(("속도+%d" % u.hx_spd, HX_SKY, "#021014"))
        if u.side == "ally" and getattr(u, "hx_seal_round", None) in (self.round, self.round + 1):
            out.append(("수비 봉인", HX_TEAL, "#021014"))
        return out

    def hx_plan_text(self, u):
        names = []
        for p in u.plans:
            if p["type"] == "hx_skill":
                k = p["kind"]
                names.append((HX_CMD.get(k) or HX_HAND_SKILLS.get(k)
                              or dict(name={"rep": "수복", "hold": "버티기",
                                            "sword": "뒤틀린 검"}[k]))["name"])
            else:
                names.append("공격")
        return "▶ " + " · ".join(names) if names else "▶ 행동 불가"
