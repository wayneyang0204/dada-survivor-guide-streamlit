"""Session-local guide Q&A. Only explicit scenarios and published rules are used."""

import html
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import guide_content as content
import guide_ui
import next_step
import streamlit as st
from activity_status import current_playbook
from data_engine import EVENT_PLAYBOOKS
from direction_tools import operating_steps, related_guide
from field_tools import pet_milestone
from quick_start import parse_snapshot, ss_recipe
from tech_routes import TECH_ROUTES, next_tech_effect

SAMPLES = ("我該先升什麼？", "本期活動怎麼玩？", "雙生雷電1600", "紅色自選箱怎麼選？")
PRIVATE = re.compile(
    r"帳密|密碼|驗證碼|金鑰|身分證|帳號[:：=]|password|cookie|token|api.?key|@|https?://|\d{8,}|^\d{6}$",
    re.IGNORECASE,
)
FOLLOW = {"然後呢", "接下來呢", "下一檔呢", "那下一檔呢", "下一檔", "再下一檔", "再來呢", "下一階呢"}


def guide_action(guide):
    if guide.get("game_entry"):
        return guide["game_entry"]
    section = guide["sections"][0]
    rows = section.get("rows", [])
    detail = section.get("body") or "\n".join(" · ".join(map(str, row)) for row in rows[:3])
    return section["title"] + "\n" + (detail or guide["caution"])


def answer(text, context=None, profile=None, now=None):
    """Return an answer and a bounded topic context, never a profile update."""
    previous = context or {}
    p = next_step.clean_profile(profile or {})
    q = content.normalize(text)[:240].strip(" ?!。")
    q = re.sub(r"^(?:我)?(?:請問一下|請問|想問一下|想請問|想知道|想問|幫我算一下|幫我算)[, ]*", "", q)
    q = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", q)
    q = q.replace(" ", "")
    guides = content.dated_guides(content.GUIDES, now)

    def reply(message, slug=None, prompts=(), **state):
        return {"message": message, "slug": slug, "prompts": prompts, "context": dict(slug=slug, **state)}

    if PRIVATE.search(q) or PRIVATE.search(content.normalize(text).replace(" ", "")):
        return reply("請只輸入遊戲名稱、等級或材料數量，別貼帳密、驗證碼或連結。")
    if any(t in q for t in ("載具能量", "載具極限提升", "通用零件模組")) or (
            "載具" in q and any(t in q for t in ("滿星", "分解", "極限強化"))):
        guide = content.get_guide("vehicle-energy-551", guides)
        return reply(guide["verdict"], guide["slug"], ("怎麼操作？",))
    if any(t in q for t in ("凜冬海域", "魚王之證", "釣魚積分", "冬季釣魚", "釣魚大賽")) or q in ("釣魚", "釣魚怎麼玩"):
        guide = content.get_guide("winter-fishing-2026", guides)
        phase = guide["phase"]
        message = guide["summary"] + guide["verdict"] if phase["state"] == "active" else phase["action"]
        return reply(message, guide["slug"], ("怎麼操作？",), event=guide["slug"])
    if "別說筆記" in q and any(t in q for t in ("哪裡", "來源", "禮包", "兌換碼", "序號")):
        return reply("別說筆記的無課攻略有列日期、序號和兌換入口，沒有逐碼註明原始公告。清單裡的「查看來源」可對照官方與社群紀錄。", gifts=True)
    if any(t in q for t in ("手機接續", "傳出紀錄", "接收紀錄", "帳號同步", "換手機", "轉移帳號", "手機開啟")):
        return reply("從首頁按「手機接續」。電腦已存帳號時，掃開站條碼會直接到「接收紀錄」。在電腦顯示移轉碼，手機拍下後輸入 12 位解鎖碼就能預覽。核對尾號再匯入，之後不會自動同步。", gifts=True)
    if any(t in q for t in ("連續兌換", "全部兌換", "自動兌換", "批次兌換", "所有帳號兌換")):
        return reply("在「兌換碼」按「連續兌換」，網站會先排快到期的碼，略過各帳號已標記的項目。貼上編號、完成官方驗證並提交，成功後按「確認已領，繼續」，就會切換並複製下一筆編號。本站無法代為驗證或查詢入帳。", gifts=True)
    if any(t in q for t in ("多帳號", "新增帳號", "切換帳號", "移除帳號", "分身兌換")):
        return reply("在「兌換碼」按「新增帳號」，填暱稱和遊戲編號。點上方選單切換，或按「編輯」移除。每組帳號分開記錄已領序號，只存在目前的瀏覽器。請勿把編號貼在對話裡。", gifts=True)
    if guide_ui.asks_for_codes(q):
        return reply("點首頁的「領兌換碼」，已核對的序號會帶入同頁的官方表單。選好帳號後按「複製編號」，貼入表單並填寫圖片驗證碼。成功再按「標記已領」。本站無法代為驗證或確認入帳。", gifts=True)
    from battle_plan import matching_tactics, LABELS, personal_detail
    if matches := matching_tactics(q):
        if len({m for m, _ in matches}) > 1:
            return reply("你主要打哪個模式？短場看成形時間，長場看增益能維持多久。", prompts=tuple(name+"配裝" for name in LABELS.values()))
        mode, first = matches[0]
        detail = personal_detail(p, mode, first) or first.action
        prompts = tuple(LABELS[m] + t.issue for m, t in matches[1:])
        return reply(first.headline + "。\n\n" + detail + "\n\n" + first.stop, first.slug, prompts, action=detail, stop=first.stop)
    if not q or q in ("你好", "嗨", "哈囉", "hi", "hello", "可以問什麼", "怎麼用"):
        return reply("可以問升級順序、活動、配件或裝備。試試「維納托 R6，下一步？」", prompts=SAMPLES[:2])
    prior = content.get_guide(previous.get("slug"), guides)
    if q in (
        "為什麼",
        "為什麼呢",
        "原因",
        "有什麼限制",
        "怎麼做",
        "在哪裡",
        "怎麼操作",
        "哪裡升",
        "怎麼升",
        "何時停",
        "要停在哪",
    ):
        if not prior:
            return reply("想問哪個項目？請告訴我特工、裝備或活動名稱。", prompts=SAMPLES[:2])
        phase = prior.get("phase")
        if phase and phase["state"] != "active":
            return reply(phase["action"], prior["slug"], ("本期活動怎麼玩？",))
        if q.startswith("為什麼") or q in ("原因", "有什麼限制"):
            detail = previous.get("reason") or prior["caution"]
        elif "停" in q:
            detail = previous.get("stop") or prior.get("stop") or prior["verdict"]
        else:
            detail = previous.get("action") or guide_action(prior)
        return {"message": detail, "slug": prior["slug"], "prompts": (), "context": previous}

    gap_question = q in ("還差多少", "差多少", "還缺多少", "夠嗎")
    if previous.get("event") and gap_question:
        if previous.get("stars") is not None:
            return answer(f"{previous['stars']}星", previous, p, now)
        if (
            previous["event"] == "kite-flyer-board-2026"
            and prior
            and prior.get("phase", {}).get("state") == "active"
        ):
            return reply("請回覆目前累計的星數，例如「203 星」。", prior["slug"], event=previous["event"])
        return answer("本期活動", profile=p, now=now)
    if gap_question:
        if previous.get("part"):
            return answer(
                (previous["form"] or "") + previous["part"] + str(previous["energy"]), profile=p, now=now
            )
        if previous.get("level") and previous.get("owned") is not None:
            return answer(f"{previous['owned']}顆覺醒核心", previous, p, now)
        if previous.get("level"):
            return reply(
                "你目前有幾顆覺醒核心？例如「我有 20 顆」。",
                prior["slug"],
                level=previous["level"],
                taloxa=previous.get("taloxa"),
            )
        return reply(
            "要算哪一項？請寫上物品和目前數值，例如「雙生雷電 1600」或「維納托 R6」。", prompts=SAMPLES[:2]
        )

    if q in ("下一步", "我的下一步", "下一步呢") or re.fullmatch(
        r"我?(?:現在|目前)?(?:應該|該|要)?(?:優先|先)?升級?(?:什麼|哪個|哪一個)", q
    ):
        plan = next_step.priority_brief(p)
        first = plan["primary"]
        if first:
            gaps = [c["label"] + " " + c["detail"] for c in first["checks"] if c["state"] == "short"]
            detail = "、".join(gaps) or first["cost"] or first["effect"] or first["why"]
            slug = {
                "dark_matter": "collectible-breakpoints",
                "memory": "collectible-breakpoints",
                "boots_set": "collectible-sets",
                "zone": "regional-action",
            }.get(first["id"], related_guide(first))
            how = operating_steps(first)
            action = "\n".join([how["entry"], *how["steps"][:2]])
            state = {}
            if first["id"] == "venato" and p["awakening"] in (6, 7):
                state.update(level=p["awakening"], owned=p["awakening_cores"], taloxa=p["taloxa"])
            return reply(
                f"{plan['label']} · {first['title']}\n{detail}\n{first['stop']}",
                slug,
                ("怎麼操作？", "為什麼？"),
                reason=plan["reason"],
                action=action,
                **state,
            )
        if hint := plan["technology_hint"]:
            return answer("雙生" + hint["name"] + str(hint["current"]), profile=p, now=now)
        return reply(
            "先把已有的紅收藏放進已開空槽，再檢查寵物助戰技能。要排花材料的項目，可以告訴我主位與覺醒，例如「維納托 R6」。",
            "upgrade-roadmap",
            ("收藏還是寵物先升？", "特工要升幾星？"),
        )

    brief = current_playbook(EVENT_PLAYBOOKS, now)
    star = re.fullmatch(
        r"(?:我|那)?(?:現在|已經|目前|本期)?(活動|風箏幸運棋)?(?:有|到)?(\d{1,6})星[,、]?(?:了|呢|還差多少|差多少|能拿什麼)?",
        q,
    )
    if (
        content.asks_for_event(q)
        or (star and (previous.get("event") or star[1]))
        or q in ("活動還有多久", "活動到幾號", "活動怎麼做", "目前什麼活動", "現在什麼活動", "現在有什麼活動")
    ):
        if brief["state"] == "unknown":
            return reply("尚無已核對的本期時段。先核對遊戲倒數，不沿用歷史獎勵。", "event-budget")
        slug = brief["guides"][0]
        model = next(m for m in EVENT_PLAYBOOKS if m.get("guide_slug") == slug)
        if star and (
            (not star[1] and previous.get("event") != slug)
            or (star[1] == "風箏幸運棋" and model["name"] != star[1])
        ):
            return reply("活動已換期，請重新核對本期進度。", slug, ("本期活動怎麼玩？",))
        message = model["name"] + " · " + brief["action"]
        stars = None
        if brief["state"] == "active":
            milestones = model.get("milestones") if slug == "kite-flyer-board-2026" else None
            if star and milestones:
                stars = int(star[2])
                options = [(n, prize) for n, prize in milestones if n > stars]
                message += "\n" + (
                    "、".join(f"{n} 星{prize}還差 {n - stars} 星" for n, prize in options[:2])
                    or "已達本站最高收錄檔，先領完獎勵。"
                )
                message += "\n星數看實際落格，不能保證固定骰數達標。"
            else:
                message += "\n" + model["verdict"]
                if milestones:
                    message += "\n回覆目前星數，例如「203 星」，可以算下一檔差額。"
        action = "\n".join(text for _, text in brief["steps"])
        return reply(message, slug, ("怎麼操作？",), event=slug, action=action, stars=stars)

    # Full matches keep targets, comparisons, and negated values out of calculations.
    tech = re.fullmatch(
        r"(?:我|那)?(?:目前|現在)?(雙生|普通)?(無人機|雷電)(?:諧振|能量)?(?:已經|現在|目前)?(\d{1,7})了?[,、]?(?:下一檔呢?|下一步呢?|還差多少|怎麼升|要升到多少|怎麼辦|呢)?",
        q,
    )
    more = re.fullmatch(r"(?:那|如果是|改成|現在|目前)?(\d{1,7})(?:呢|了|能量)?", q)
    if tech or (previous.get("part") and (more or q in FOLLOW or q in ("雙生", "是雙生", "普通", "是普通"))):
        if tech:
            form, name, energy = tech[1], tech[2], int(tech[3])
        else:
            form, name = previous["form"], previous["part"]
            energy = int(more[1]) if more else previous["energy"]
            if q in FOLLOW:
                energy = previous.get("target") or energy
            if q.endswith(("雙生", "普通")):
                form = q[-2:]
        if energy > 1_000_000:
            return reply("能量請填 0 到 1,000,000 的整數。")
        if form == "普通":
            return reply(
                "普通" + name + "不能套用雙生效果表。請先看這件配件遊戲內的下一個效果門檻。",
                "resonance-planning",
            )
        part = next(k for k in TECH_ROUTES if k.startswith("雙生" + name))
        result = next_tech_effect(part, energy)
        heading = ("" if form else "若為") + "雙生" + name
        message = f"{heading} {energy:,}，{result['message']}"
        if result.get("target"):
            message += "\n" + result["effect"] + "。先確認替換支援後不會掉其他主力門檻。"
        if not form:
            message += "\n普通配件不適用。"
        prompts = (
            ("下一檔呢？", "怎麼操作？")
            if form and result.get("target")
            else ("是雙生", "是普通")
            if not form
            else ()
        )
        return reply(
            message,
            "twin-tech-milestones",
            prompts,
            part=name,
            form=form,
            energy=energy,
            target=result.get("target"),
            action=result.get("action"),
            reason=result.get("stop"),
        )

    recipe = re.fullmatch(
        r"(?:ss|神鑄|雙絕槍)?([ev])([0-5])(?:升到|到|→|升|->)\1?([0-5])(?:要多少(?:材料|核心)?|材料|怎麼升)?", q
    )
    if recipe:
        start, end = int(recipe[2]), int(recipe[3])
        if start >= end:
            return reply("目標階級要高於目前階級，例如 E3 到 E5。", "ss-material-recipes")
        cost = ss_recipe(start, end)
        other = "V" if recipe[1] == "e" else "E"
        note = f"升 4 階前需先有 {other}3，前置材料另計。" if cost["other_path_min"] else ""
        return reply(
            f"{recipe[1].upper()}{start} → {recipe[1].upper()}{end} 需 {cost['cores']} 顆神器核心、{cost['stones']} 顆陣營之石、{cost['base']} 基礎素材。\n史詩材料裝備 {cost['epic']} 件，傳奇 {cost['legendary']} 件。{note}",
            "ss-material-recipes",
        )

    hero = re.fullmatch(
        r"(?:我|主位)?(?:現在|目前)?(?:是)?維納托(?:r|覺醒)([0-8])星?[,、]?(?:塔洛莎(?:r|覺醒)([0-8])[,、]?)?(?:(?:有|還有)?(\d{1,5})(?:個|顆)?覺醒核心)?[,、]?(?:接下來|之後)?(?:下一步呢?|怎麼升|要升什麼|要多少核心|怎麼辦|夠嗎|可以升了嗎|呢)?",
        q,
    )
    if previous.get("level") and re.fullmatch(r"(?:我|那)?(?:還有|只有|有)?\d{1,5}(?:個|顆)", q):
        q += "覺醒核心"
    cores = re.fullmatch(
        r"(?:我|那)?(?:現在|目前)?(?:只有|還有|有)?(\d{1,5})(?:顆|個)?(覺醒核心|核心)[,、]?(?:呢|夠嗎|還差多少)?",
        q,
    )
    if cores and previous.get("level") is None and (p["survivor"] != "維納托" or p["awakening"] not in (6, 7)):
        if cores[2] == "覺醒核心":
            return reply(
                "你要升哪位特工？請回覆目前的覺醒階級，例如「維納托 R6」。目前可試算維納托 R6 和 R7 的下一階。",
                pending_cores=int(cores[1]),
            )
        return reply("請註明覺醒核心或神器核心，並告訴我特工或裝備目前的階級。")
    if hero or (
        cores and (previous.get("level") is not None or p["survivor"] == "維納托" and cores[2] == "覺醒核心")
    ):
        level = int(hero[1]) if hero else previous.get("level", p["awakening"])
        if level not in (6, 7):
            return reply(
                "這份逐階成本表只核對了維納托 R6 至 R8，其他階級請對照遊戲預覽。", "survivor-awakening"
            )
        owned = (
            int(cores[1])
            if cores
            else int(hero[3])
            if hero[3]
            else previous.get("pending_cores", p["awakening_cores"])
        )
        taloxa = int(hero[2]) if hero and hero[2] else p["taloxa"] if hero else previous.get("taloxa")
        step = next_step.recommend({"survivor": "維納托", "awakening": level, "awakening_cores": owned})[
            "primary"
        ]
        message = step["title"] + " 需 " + step["cost"] + "。"
        if owned is not None:
            message += f"\n若有 {owned} 顆，" + (
                f"還差 {30 - owned} 顆覺醒核心。" if owned < 30 else "核心已足，仍要核對碎片和量子。"
            )
        if taloxa is None or taloxa < 4:
            message += "\n無人機若還缺裂傷，先比較塔洛莎 R4 連攜。"
        elif taloxa >= 4:
            message += "\n塔洛莎已到 R4，確認裂傷被動已裝入。"
        if owned is None:
            message += "\n可接著輸入「我有 20 顆覺醒核心」。"
        how = operating_steps(step)
        return reply(
            message,
            "survivor-awakening",
            ("連攜帶誰？", "收藏還是寵物先升？"),
            level=level,
            taloxa=taloxa,
            owned=owned,
            reason=step["effect"],
            action="\n".join([how["entry"], *how["steps"][:2]]),
        )

    dark = re.fullmatch(
        r"(?:我的?|那)?(?:目前|現在)?暗物質(?:傀儡)?([黃紅])([1-5])了?[,、]?(?:呢|下一步|怎麼升|要升嗎)?", q
    )
    if dark:
        stars = int(dark[2]) + (5 if dark[1] == "紅" else 0)
        if stars == 10:
            return reply("暗物質傀儡已到紅5，先看其他收藏和套裝缺口。", "collectible-sets")
        step = next_step.recommend({"twin_drone": True, "dark_matter": stars}, "傳奇收藏自選")["primary"]
        return reply(
            f"如果無人機是主力，{step['title']}，效果為{step['effect']}。\n{step['stop']}",
            "collectible-breakpoints",
            ("有什麼限制？", "收藏還是寵物先升？"),
            reason=step["caution"],
        )

    pet = re.fullmatch(
        r"(?:我|那)?(?:目前|現在)?幽暗(?:之靈)?(?:覺醒)?([黃紅])([1-5])了?[,、]?(?:呢|下一步|怎麼升)?", q
    )
    if pet:
        node = pet_milestone("幽暗之靈", int(pet[2]) + (5 if pet[1] == "紅" else 0))
        message = node["message"]
        if node.get("target"):
            message = node["label"] + " · " + node["effect"] + "。\n" + message
        return reply(message, "umbral-soul", ("收藏還是寵物先升？",))

    if re.fullmatch(
        r"(?:我|那)?(?:該|要)?(?:先升級?)?(?:收藏品?(?:還是|跟|和|或)寵物|寵物(?:還是|跟|和|或)收藏品?)[,、]?(?:哪個|誰)?(?:先升級?|優先|先|呢)?",
        q,
    ):
        queue = [
            s
            for s in next_step.roadmap(p)["queue"]
            if s["system"] in ("普通典藏館", "進階典藏館", "收藏品", "寵物")
        ]
        message = "先把紅收藏放進空槽、裝好寵物技能。用無人機可比較暗物質傀儡黃3／黃5，幽暗之靈未黃4先查黃4易傷。先做材料齊的那一項。"
        if queue:
            message = f"先看這項 · {queue[0]['title']}（{queue[0]['status']}）\n{queue[0]['stop']}"
            if len(queue) > 1:
                message += "\n接著看 " + queue[1]["title"]
            message += "\n只比較已填項目，材料未核對時先別花。"
        return reply(message, "upgrade-roadmap", ("為什麼？",), compare=True)

    # Pass only fully recognised lists of current stats to the existing planner.
    # Never combine a hypothetical build with stock from the saved profile.
    if any(sep in q for sep in ",、;"):
        line = re.sub(r"[,、]?(?:之後的)?(?:下一步|先升什麼|怎麼升)$", "", q)
        line = re.sub(r"^(?:我)?(?:目前|現在)?(?:只有|還有|有)(?=\d)", "", line)
        snapshot = parse_snapshot(line)
        fields = snapshot["fields"]
        if (
            len(fields) >= 2
            and not snapshot["errors"]
            and not snapshot["unmatched"]
            and not any("未註明" in n for n in snapshot["notes"])
        ):
            plan = answer("我該先升什麼", profile=fields, now=now)
            plan["message"] = (
                "以" + fields["survivor"] + "為主位，" if fields.get("survivor") else "僅依這組數值，"
            ) + plan["message"]
            return plan

    if q in ("收藏", "收藏品", "那收藏呢", "那收藏品呢"):
        return reply(
            "先看箱子能選的品質。史詩收藏可補暴擊率，傳奇收藏要對照現役裝備和技能。若有空槽，先把已有的紅收藏放進典藏館。",
            "collectible-breakpoints",
            ("黃收藏先升什麼？", "紅色自選箱怎麼選？"),
        )
    aliases = {
        "特工要升幾星": "所有特工",
        "那寵物呢": "寵物怎麼升",
        "寵物": "寵物怎麼升",
        "紅色自選箱怎麼選": "紅色自選箱",
        "史詩收藏先升什麼": "史詩收藏",
    }
    lookup = aliases.get(q, q)
    for g in guides:
        for question, detail in g["faq"]:
            if content.normalize(question).replace(" ", "").strip("?。") == q:
                phase = g.get("phase")
                return reply(phase["action"] if phase and phase["state"] != "active" else detail, g["slug"])
    matches = content.search_guides(guides, lookup)
    if not matches:
        options = content.suggested_guides(guides, lookup)
        return reply(
            "沒有找到能直接回答這題的資料。請補上物品全名、模式或目前等級。",
            suggestions=[g["slug"] for g in options[:2]],
        )
    guide = matches[0]
    slug = guide["slug"]
    if (phase := guide.get("phase")) and phase["state"] != "active":
        return reply(phase["label"] + " · " + phase["action"], slug, ("本期活動怎麼玩？",))
    message = guide["verdict"]
    if slug == "divine-fire-team" and "忍者龜" in q:
        message = "本站沒有逐隻忍者龜的覺醒成本與效果，無法確認都要升 R1。" + message
    rows = content.answer_rows(guide, lookup)
    if rows:
        message += "\n" + "\n".join(" · ".join(row) for row in rows)
    prompts = (
        ("選諧振不好嗎？", "黃收藏先升什麼？") if slug == "red-choice-box" else ("怎麼操作？", "有什麼限制？")
    )
    return reply(message, slug, prompts, compare=slug == "upgrade-roadmap")


def toggle():
    st.session_state["shelf_open"] = False
    st.session_state["guide_chat_open"] = not st.session_state.get("guide_chat_open")


def change_page():
    st.session_state["shelf_open"] = False
    if st.session_state.get("scan_open"):
        from screenshot_ui import close_scan
        close_scan()
    st.session_state["guide_chat_open"] = False
    guide_ui.clear_article()


def read_article(slug):
    st.session_state["guide_chat_open"] = False
    guide_ui.open_guide(slug)
    if origin := st.session_state.get("article_origin"):
        origin["chat"] = True


def compare():
    st.session_state["guide_chat_open"] = False
    guide_ui.start_comparison("compare")


def clear():
    st.session_state.pop("guide_turns", None)
    st.session_state.pop("guide_notice", None)


def submit(question=None):
    text = (question or st.session_state.get("chat_prompt") or "").strip()[:240]
    if not text:
        return
    turns = st.session_state.get("guide_turns", [])
    context = turns[-1]["context"] if turns else {}
    now = datetime.now(ZoneInfo("Asia/Taipei"))
    if PRIVATE.search(content.normalize(text).replace(" ", "")):
        st.session_state["guide_notice"] = "請勿提供帳密、驗證碼或連結。試算請寫上物品和數量。"
        return
    st.session_state.pop("guide_notice", None)
    result = answer(text, context, st.session_state.get("player_profile"), now)
    st.session_state["guide_turns"] = [
        *turns[-7:],
        dict(question=text, time=now.strftime("%m/%d %H:%M"), **result),
    ]


def bubbles(turn):
    st.html(
        f'<div class="guide-dialog"><div class="player-question">{html.escape(turn["question"])}</div>'
        f'<div class="guide-reply"><small>紅鳶攻略　{turn["time"]}</small>{html.escape(turn["message"])}</div></div>'
    )


def render():
    turns = st.session_state.get("guide_turns", [])
    with st.container(key="guide_dialog"):
        title, reset = st.columns([3, 1], vertical_alignment="center")
        title.markdown("**紅鳶問答**")
        if turns or st.session_state.get("guide_notice"):
            reset.button("清除對話", key="clear_chat", on_click=clear, width="stretch")
        if len(turns) > 1:
            with st.expander(f"前面的問答（{len(turns) - 1}）"):
                for turn in turns[:-1]:
                    bubbles(turn)
        if turns:
            turn = turns[-1]
            bubbles(turn)
        else:
            st.caption("依站內攻略與「我的配置」回答。試算不會寫入配置，這次連線只保留最近 8 組問答。")
        if note := st.session_state.get("guide_notice"):
            st.warning(note)
        st.chat_input("直接問攻略，勿填帳密", key="chat_prompt", max_chars=240, on_submit=submit)
        prompts = turns[-1]["prompts"] if turns else SAMPLES
        for i in range(0, len(prompts), 2):
            for col, sample in zip(st.columns(2, gap="small"), prompts[i : i + 2]):
                col.button(
                    sample, key=f"chat_sample_{i}_{sample}", on_click=submit, args=(sample,), width="stretch"
                )
        if not turns:
            return
        if turn["context"].get("gifts"):
            st.button("查看兌換碼", key="chat_gifts", on_click=read_article, args=("gift-codes",), width="stretch")
        if turn["context"].get("compare"):
            st.button("比較我的收藏與寵物 →", key="chat_compare", on_click=compare, width="stretch")
        slugs = [turn["slug"]] if turn["slug"] else turn["context"].get("suggestions", [])
        for slug in slugs:
            if guide := content.get_guide(slug, content.GUIDES):
                st.button(
                    "讀攻略  ·  " + guide["title"] + " →",
                    key="chat_read_" + slug,
                    on_click=read_article,
                    args=(slug,),
                    width="stretch",
                )
