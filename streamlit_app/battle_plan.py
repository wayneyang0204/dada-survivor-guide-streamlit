"""Mode-specific reading paths. Advice uses the corresponding local guide's scope."""
from __future__ import annotations

from dataclasses import dataclass
from html import escape
import re

from next_step import MODES, FOCUSES
from tech_routes import TECH_ROUTES, next_tech_effect, recorded_tech_energy
from field_tools import elaine_pet_limit


@dataclass(frozen=True)
class Tactic:
    issue: str
    headline: str
    action: str
    stop: str
    link: str
    slug: str
    focus: str


AUTO, DAMAGE, SLOW, SURVIVE = FOCUSES
LABELS = dict(zip(MODES, ("末世迴響", "月礦遠征", "主線推關", "區域行動")))
TACTICS = {
    MODES[0]: (
        Tactic("打王不夠痛", "用無人機打王，先檢查裂傷",
               "主位用維納托、塔洛莎已覺醒 4 級時，把塔洛莎的被動裝進連攜槽，讓無人機命中施加裂傷。",
               "還沒開連攜槽就保留原隊。換完只比較同一首領的傷害。",
               "連攜帶誰", "link-passives", DAMAGE),
        Tactic("成形太慢", "雙絕槍先看永恆神鑄第 1 階",
               "先看武器是否已有開局進化效果。若還在第 0 階，預覽第 1 階要用的神器核心、材料裝和永恆之石。",
               "已到第 1 階就先記錄首次進化時間，別為同一效果繼續升。",
               "查神鑄材料", "ss-material-recipes", SLOW),
        Tactic("想換項鍊", "先計時，再決定是否換下徽記",
               "保留破壞者徽記的成績。已有神罰項鍊永恆神鑄 1 階，再看技能升級觸發的 20 秒狂怒能否蓋住爆發期。",
               "只換項鍊。若開局傷害損失補不回來，先留徽記。",
               "項鍊比較表", "ss-necklace-window", DAMAGE),
    ),
    MODES[1]: (
        Tactic("雙寵搭配", "伊狑帶雙寵，先看第二隻的上限",
               "把不同種類的異寵放進輔助欄。伊狑覺醒 5 級時，第二隻最多用到紅 1 技能，覺醒 8 級才到紅 5。",
               "固定同一首領，先比較切換前後的增益時間，保留現役主位。",
               "查雙寵上限", "elaine-build", DAMAGE),
        Tactic("神火接力", "先有神火，再用洛基接餘燼",
               "已有哪吒覺醒 6 級和洛基覺醒 4 級，再試神火結束時能否接上餘燼。單帶洛基無法產生神火。",
               "同一場記下斷檔時間。循環接不上，先別重置現有連攜。",
               "查神火循環", "divine-fire-team", DAMAGE),
        Tactic("調整諧振", "先看換支援後會掉哪一檔",
               "把雙生無人機、雷電的原始能量和換位後預覽放在一起比。無人機從 2,100 掉到 2,099，就會失去該檔的力場易傷強化。",
               "若一邊升檔、另一邊降檔，先保留原配置做對照。",
               "試算換位得失", "twin-tech-milestones", AUTO),
    ),
    MODES[2]: (
        Tactic("被怪包圍", "先保住走位空間，查第一次倒下的原因",
               "重打同一關，留意怪潮出現時主力是否成形。被包圍就先試範圍清怪，留出退路，別把所有欄位都給打王技能。",
               "撐過同一波再補單體傷害。若只在首領戰倒下，改查首領。",
               "查技能與補給", "skill-evolutions", SURVIVE),
        Tactic("超武沒出", "主力五星後，確認配套補給",
               "普通雷電發射器配能量塊，足球配運動鞋。走一般無人機路線時，兩架都要五星，再看合成選項。",
               "補給槽滿了就先調整選技次序，局外諧振無法代替當局合成。",
               "查超武合成表", "skill-evolutions", SLOW),
        Tactic("首領超時", "先查主力成形，再換一個輸出選項",
               "記下進首領戰時的主力星級與剩餘時間。若清怪已穩，下一場只把一個多餘的清怪選項改成單體輸出。",
               "比較同一關的擊殺時間。若撐不到首領，先換回原配置。",
               "比較實戰成績", "boss-testing", DAMAGE),
    ),
    MODES[3]: (
        Tactic("從哪裡打", "第 53 季區域一，先試黑洞領主",
               "先看首領入口是否開放。能進就直接試打，打不過再打重返地球與迷陣突圍拿強化。",
               "通關後核對跳過的小關獎勵，別為這個模式升局外裝備。",
               "查看區域一路線", "regional-action", AUTO),
        Tactic("迷宮卡關", "重返地球找四角，迷陣固定走一側",
               "重返地球先收四角物品再回中央。迷陣突圍選定一側牆走到底，岔路先別切換方向。",
               "取得強化後再試首領。此路線只對應第 53 季區域一。",
               "查關卡順序", "regional-action", AUTO),
        Tactic("首領打不過", "科萌留盾，先躲黑洞再輸出",
               "第 53 季區域一可試量子球與殲滅光線。危險時用科萌的電子保護，若仍常倒下再補防護。",
               "技能按當局選項調整。先確認能存活再換傷害技能。",
               "查首領打法", "regional-action", SURVIVE),
    ),
}


def current_tactic(mode, issue):
    choices = TACTICS[mode]
    return next((item for item in choices if item.issue == issue), choices[0])


def matching_tactics(query):
    """Resolve only full game questions, leaving unknown item names to normal search."""
    q = re.sub(r"[\s，,。？?！!]", "", query)
    q = re.sub(r"^(?:請問)?(?:我想知道|我想問|現在|目前)?", "", q)
    if q in ("最強配裝", "後期配裝", "畢業裝", "終局配裝", "怎麼配裝", "配裝推薦"):
        return [(mode, TACTICS[mode][0]) for mode in MODES]
    for mode, name in LABELS.items():
        variants = {name, mode, name[:2]}
        if mode == MODES[1]:
            variants.add("遠征")
        for prefix in sorted(variants, key=len, reverse=True):
            if not q.startswith(prefix):
                continue
            suffix = q[len(prefix):]
            if suffix in ("配裝", "怎麼配", "怎麼配裝", "怎麼打", "配裝推薦", "最強配裝", "攻略", "怎麼搭配"):
                return [(mode, item) for item in TACTICS[mode]]
            for item in TACTICS[mode]:
                if suffix == item.issue:
                    return [(mode, item)]
    return []


def preferred_questions(p, choice):
    if not choice or choice[0] != p["mode"]:
        return ()
    tactic = current_tactic(*choice)
    if p["growth_focus"] != tactic.focus:
        return ()
    return {"link-passives": ("drone", "taloxa", "dark_matter"),
            "ss-material-recipes": ("weapon", "weapon_e"),
            "ss-necklace-window": ("neck", "memory"),
            "elaine-build": ("pet", "pet_skills", "pet_star"),
            "twin-tech-milestones": ("drone", "dark_matter")}.get(tactic.slug, ())


def select_mode():
    import streamlit as st
    mode = st.session_state.battle_mode
    st.session_state["battle_choice"] = (mode, TACTICS[mode][0].issue)


def select_issue(mode):
    import streamlit as st
    st.session_state["battle_choice"] = (mode, st.session_state.battle_issue)


def open_route(mode, issue):
    import streamlit as st
    from guide_ui import open_tool
    from decision_ui import save
    from quick_ui import focus_questions
    tactic = current_tactic(mode, issue)
    focus_questions(None)
    st.session_state["battle_choice"] = (mode, tactic.issue)
    values = {"mode": mode, "growth_focus": tactic.focus}
    if st.session_state.get("player_profile") or mode == MODES[3]:
        before = st.session_state.get("player_profile", {})
        if any(before.get(k) != v for k, v in values.items()):
            save(values, in_route_callback=True)
    else:
        st.session_state["setup_mode"] = mode
        st.session_state["setup_focus"] = tactic.focus
    open_tool()


def personal_detail(p, mode, tactic):
    if not p:
        return ""
    if tactic.slug == "elaine-build" and p.get("survivor") == "伊狑":
        return elaine_note(p)
    if tactic.slug == "link-passives" and p.get("survivor") == "維納托" and p.get("taloxa") is not None:
        level = p["taloxa"]
        if level < 4:
            return f"塔洛莎目前覺醒 {level} 級，距連攜被動還差 {4-level} 級。先用已解鎖的被動。"
        return "塔洛莎已達覺醒門檻，確認被動放在連攜槽，並檢查無人機命中。"
    if tactic.slug == "ss-material-recipes" and p.get("weapon") == "雙絕槍" and p.get("weapon_e") is not None:
        if p["weapon_e"] >= 1:
            return "雙絕槍已過第 1 階，下一場記錄首次進化時間，不必重複投入。"
        return "目前永恆神鑄第 0 階。到第 1 階要神器核心 1 顆、史詩材料裝 1 件、永恆之石 10 顆和基礎科技素材 500 份。"
    return ""


def elaine_note(p):
    info = elaine_pet_limit(p.get("awakening"), None)
    if not info.get("limit"):
        return "覺醒第 1 級才開放第二隻異寵。先確認有不同種類的異寵。" if info.get("state") == "locked" else "填入伊狑覺醒等級，確認第二隻異寵的技能上限。"
    n = info["limit"]
    return f"伊狑覺醒 {p['awakening']} 級，協同異寵的技能上限是{'黃' if n <= 5 else '紅'} {n if n <= 5 else n-5}。先檢查輔助欄是否放了不同種類的異寵。"


def render_tactics(guides):
    import streamlit as st
    from guide_ui import open_shortcut
    profile = st.session_state.get("player_profile", {})
    mode, issue = st.session_state.get("battle_choice", (profile.get("mode", MODES[0]), None))
    tactic = current_tactic(mode, issue)
    st.session_state.setdefault("battle_mode", mode)
    with st.container(key="battle_panel"):
        st.markdown('<div class="tactic-header"><strong>實戰配裝</strong><span>選模式，再選卡關原因</span></div>', unsafe_allow_html=True)
        mode = st.radio("戰鬥模式", MODES, format_func=LABELS.get, horizontal=True,
                        key="battle_mode", on_change=select_mode, width="stretch")
        issues = [t.issue for t in TACTICS[mode]]
        # Each mode has its own set of problems. Restore the last one on article return.
        issue = st.radio("卡關原因", issues, index=issues.index(tactic.issue) if tactic.issue in issues else 0,
                         horizontal=True, key="battle_issue", on_change=select_issue, args=(mode,), width="stretch")
        tactic = current_tactic(mode, issue)
        guide = next(g for g in guides if g["slug"] == tactic.slug)
        source = "本站比較方法" if not guide.get("sources") else guide["sources"][0][0].split("｜")[0] + " · 核對 " + (guide.get("checked") or "詳見原文")
        personal = personal_detail(profile, mode, tactic)
        note = ("<b>依你的配置</b>　" + escape(personal)) if personal else escape(tactic.action)
        st.markdown(f"""<div class="battle-advice" aria-live="polite"><h2>{escape(tactic.headline)}</h2>
            <p>{note}</p><p class="tactic-stop"><b>停手點</b><span>{escape(tactic.stop)}</span></p></div>""", unsafe_allow_html=True)
        with st.container(key="battle_links"):
            detail, apply = st.columns([1, 1.15],gap="small")
            detail.button(tactic.link, key="battle_read", on_click=open_shortcut, args=(tactic.slug,), width="stretch")
            action = "用此模式重排" if profile else "看我的下一步 →"
            apply.button(action, key="start_upgrade", on_click=open_route, args=(mode, issue), width="stretch", type="primary")
        st.caption(source + ("　·　重排會更新模式與問題" if profile else "　·　可略過角色資料"))


def _floor(part, energy):
    """Highest recorded effect still active. Below the first row, no floor is known."""
    return max((n for n, _ in TECH_ROUTES[part]["milestones"] if n <= energy), default=None)


def _threshold_summary(energies):
    """Compare gaps, without treating the difference as transferable inventory."""
    if any(energy is None for energy in energies.values()):
        return []
    lines, gaps = [], []
    for part, energy in energies.items():
        name = part.split("（")[0].removeprefix("雙生")
        floor = _floor(part, energy)
        current = f"{name} {energy:,}"
        if floor is not None:
            current += f"，保住 {floor:,} 檔" if floor < energy else "，剛好達標，別降能量"
        else:
            current += "，還沒到表內第一檔"
        step = next_tech_effect(part, energy)
        if "target" in step:
            gap = step["gap"]
            gaps.append((gap, name))
            lines.append(f"{current}。距 {step['target']:,} 還差 {gap:,}（{step['effect']}）。")
        else:
            lines.append(f"{current}。已達表內最高檔。")
    if not gaps:
        title = "兩件都已達表內最高檔，先核對遊戲內的更高效果"
    elif len(gaps) == 2 and gaps[0][0] == gaps[1][0]:
        title = f"兩件距下一檔都差 {gaps[0][0]:,} 能量"
    else:
        gap, name = min(gaps)
        title = f"先預覽{name}，距下一檔還差 {gap:,} 能量"
    return [(title, "\n".join(lines))]


def threshold_advice(profile: dict) -> list[tuple[str, str]]:
    """Require two explicitly confirmed Twinborn forms, including when energy is zero."""
    return _threshold_summary({part: recorded_tech_energy(profile, part) for part in TECH_ROUTES})


def transfer_report(pairs):
    """Use observed before/after energy, never assume support energy transfers 1:1."""
    gains, losses, pending = [], [], []
    for part, (before, after) in pairs.items():
        route = TECH_ROUTES[part]
        if any(type(n) is not int or not 0 <= n <= 1_000_000 for n in (before, after)):
            raise ValueError("請輸入換位前後的整數能量。")
        name = part.split("（")[0]
        for n, effect in route["milestones"]:
            row = f"{name} {n:,}｜{effect}"
            if before < n <= after:
                gains.append(row)
            if after < n <= before:
                losses.append(row)
        floor = _floor(part, before)
        if floor is not None and after < floor:
            # One refill restores all crossed effects, even after a multi-tier drop.
            pending.append(f"{name}要保住原本的 {floor:,} 檔，還差 {floor-after:,} 能量，先補回再換。")
        else:
            next_point = next((n for n, _ in route["milestones"] if n > after), None)
            pending.append(f"{name}距 {next_point:,} 還差 {next_point-after:,}" if next_point else f"{name}已到表內最高檔")
    verdict = ("有升也有降，先保留原配置做對照" if gains and losses else
               "會失去已有效果，先別換" if losses else
               "有新效果，先在同一首領試打" if gains else "沒有跨過表內門檻，先保留原配置")
    return dict(gains=gains, losses=losses, pending=pending, verdict=verdict)


def render_transfer():
    import streamlit as st
    profile = st.session_state.get("player_profile", {})
    summary = st.container()
    comparing = st.toggle("比較無人機與雷電換位前後", key="transfer_enabled")
    pairs = {}
    if comparing:
        st.caption("只適用雙生無人機態和雙生雷電態。請看遊戲換位預覽，填兩邊實際能量，不必先拆配件。")
        for i, part in enumerate(TECH_ROUTES):
            left, right = st.columns(2, gap="small")
            name = part.split("（")[0]
            saved = recorded_tech_energy(profile, part)
            original = left.number_input(name + "原能量", min_value=0, max_value=1000000, value=saved, key=f"transfer_old_{i}_{saved}")
            preview = right.number_input(name + "換位後", min_value=0, max_value=1000000, value=None, key=f"transfer_new_{i}_{saved}")
            pairs[part] = (original, preview)
    if not comparing or any(None in pair for pair in pairs.values()):
        advice = (_threshold_summary({part: before for part, (before, _) in pairs.items()})
                  if comparing else threshold_advice(profile))
        for title, body in advice:
            with summary:
                rows = "".join(f"<p>{escape(line)}</p>" for line in body.splitlines())
                st.markdown(f'<section class="scenario-answer" aria-label="雙生諧振門檻">'
                            f'<h3>{escape(title)}</h3>{rows}</section>', unsafe_allow_html=True)
                st.caption("依別說筆記 2025 年收錄的技能門檻比較。先核對遊戲預覽，兩邊能量未必能等量交換。")
        if comparing:
            missing = sum(value is None for pair in pairs.values() for value in pair)
            st.caption(f"再填 {missing} 個數字，就會列出得失與回補量。試算不更改配置。")
    else:
        result = transfer_report(pairs)
        st.markdown("**" + result["verdict"] + "**")
        for row in result["losses"]:
            st.warning("失去　" + row)
        for row in result["gains"]:
            st.success("新增　" + row)
        for line in result["pending"]:
            st.write(line)
        st.caption("按本文收錄門檻比較，請核對遊戲預覽。單項效果無法直接相加成總傷害。")
