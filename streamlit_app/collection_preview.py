"""Read-only catalogue hints from the same dated tables as the guide and planner."""
from __future__ import annotations

from html import escape

import guide_content as content
import next_step as engine
from screenshot_facts import GUN_SET, SHOE_SET


def _guide(slug):
    return content.get_guide(slug, content.GUIDES)


def _effects():
    # The guide covers only selected items. Never extrapolate a bonus by rarity.
    epic = _guide("epic-collectibles")
    effects = dict(engine.LEGENDARY_EFFECTS)
    for section in epic["sections"]:
        if "catalog_star" in section:
            star = engine.STARS.index(section["catalog_star"])
            for name, _, effect, _ in section["rows"]:
                effects.setdefault(content.normalize(name.split("（")[0]), {})[star] = effect
        elif "catalog_item" in section:
            milestones = effects.setdefault(section["catalog_item"], {})
            milestones.update({engine.STARS.index(star): effect for star, effect, _ in section["rows"]})
    return effects


EFFECTS = _effects()
SUPPORTED = frozenset(EFFECTS).union(GUN_SET, SHOE_SET)


def matching_item(matches, query):
    """An exact name takes priority over a longer name with the same prefix."""
    if len(matches) == 1:
        return matches[0]
    term = content.normalize(query)
    return next((x for x in matches if content.normalize(x["name"]) == term or str(x["id"]) == term), None)


def saved_star(profile, name):
    # A manually corrected field supersedes the screenshot it came from.
    if name in SHOE_SET and len(profile.get("boot_stars", [])) == 4:
        return profile["boot_stars"][SHOE_SET.index(name)]
    field = {"暗物質傀儡": "dark_matter", "記憶編輯器": "memory"}.get(name)
    if field and field in profile:
        return profile[field]
    star = profile.get("scan_inventory", {}).get("item:" + name, -1)
    return star if star >= 0 else None


def _set_status(name, profile, current):
    if name not in GUN_SET + SHOE_SET:
        return None
    boots = name in SHOE_SET
    members = SHOE_SET if boots else GUN_SET
    stars = {n: current if n == name else saved_star(profile, n) for n in members}
    missing = [n for n, v in stars.items() if v is None]
    low = [f"{n}（{engine.STARS[v]}）" for n, v in stars.items() if v is not None and v < 3]
    count = 4 - len(missing) - len(low)
    notes = []
    if low:
        notes.append("還沒到黃3　" + "、".join(low))
    if missing:
        notes.append("星級待確認　" + "、".join(missing))
    if count == 4:
        notes.append("四件均已達標，不必為了這個套裝效果再升星。")
    section = next(s for s in _guide("collectible-sets")["sections"]
                   if s.get("rows") and s["rows"][0][0] == members[0])
    if boots and (profile.get("ss_boots") is False or profile.get("ice_armor_ready") is False):
        notes.append("目前未穿冰霜戰靴或冰甲未生效，先保留套裝材料。")
    if not boots and profile.get("weapon") not in (None, "雙絕槍"):
        notes.append("目前武器不是雙絕槍，先保留套裝材料。")
    return {"title": section["title"].split(" · ")[0], "count": count, "notes": notes, "effect": section["body"]}


def _condition(name, target, profile):
    if profile.get("mode") == engine.MODES[3]:
        return "區域行動先核對當季規則，不要為這一關投入局外材料。"
    if name == "記憶編輯器" and target != 8:
        if profile.get("neck") not in (None, "破壞者徽記"):
            return "目前未用破壞者徽記，先跳過這個專屬效果。"
        if target in (3, 5) and profile.get("crit_mode") == profile.get("mode") and profile.get("crit_more_useful") is False:
            return "這個模式已確認不缺暴擊率，先留箱。"
        return "先確認仍用破壞者徽記，且能觸發低血量效果。"
    if name == "暗物質傀儡" and target != 8:
        return "使用普通或雙生無人機時，先看飛彈在實戰中的傷害占比。"
    if target == 8 and name not in engine.LEGENDARY_EFFECTS:
        return "確認本模式仍缺暴擊率，再比較可選期數和所缺碎片。"
    if name == "水動推力腳蹼":
        return "只按普通無人機的效果評估。雙生形態先核對遊戲內文字。"
    if name == "火元素之珠":
        return "有使用榴槤、鐵蒺藜或對應雙生技能時，再考慮投入。"
    return "達到門檻後先試打，再決定要不要繼續升星。"


def preview(name, profile, current):
    """Never write a trial star back to the account or reuse an unrelated quote."""
    effects = EFFECTS.get(name, {})
    target = next((n for n in sorted(effects) if current is not None and n > current), None)
    result = {"effects": effects, "target": target, "set": _set_status(name, profile, current),
              "condition": _condition(name, target, profile) if target else "", "cost": ""}
    if target and name in engine.LEGENDARY_EFFECTS and current == saved_star(profile, name):
        plan = engine.recommend(profile, "傳奇收藏自選")
        field = "memory" if name == "記憶編輯器" else "dark_matter"
        for step in [plan["primary"], *plan["alternatives"]]:
            if step and step["id"] == field and step["update"].get(field) == target:
                for check in step["checks"]:
                    if check["label"] == "傳奇收藏自選箱" and check.get("needed") is not None:
                        result["cost"] = "傳奇收藏自選箱　" + check["detail"] + "。開箱前核對可選期數及其他材料。"
    return result


def render_item(item, prefix):
    import streamlit as st
    name = item["name"]
    if name not in SUPPORTED:
        st.caption("本件尚無站內核對過的星級效果，請以遊戲內預覽為準。")
        return
    profile = st.session_state.get("player_profile", {})
    saved = saved_star(profile, name)
    with st.container(key=prefix + "_star_card"):
        st.markdown(f'<div class="collection-heading"><strong>{escape(name)}</strong>'
                    f'<span>{escape(item["quality"])} · {escape(item["edition_label"])}</span></div>',
                    unsafe_allow_html=True)
        star = st.selectbox("目前星級（僅試算）", range(len(engine.STARS)), index=saved,
                            format_func=engine.STARS.__getitem__, placeholder="選星級，看下一個效果",
                            key=f"{prefix}_star_{item['id']}_{saved}")
        if saved is not None:
            st.caption("已存配置　" + engine.STARS[saved] + ("，目前為試算，不會改動配置。" if star != saved else ""))
        result = preview(name, profile, star)
        target, effects = result["target"], result["effects"]
        sources = []
        if effects:
            sources.append("collectible-breakpoints" if name in engine.LEGENDARY_EFFECTS else "epic-collectibles")
            if target:
                st.markdown(f'<div class="collection-next"><strong>下一個收錄效果　{engine.STARS[target]}</strong>'
                            f'<div>{escape(effects[target])}</div></div>', unsafe_allow_html=True)
                st.write(result["condition"])
                if result["cost"]:
                    st.caption(result["cost"])
            elif star is not None:
                st.write("已達本站收錄的最高效果，先保留材料。")
            with st.expander("已收錄的單件效果", expanded=star is None):
                for n, effect in sorted(effects.items()):
                    st.write(f"**{engine.STARS[n]}**　{effect}")
        group = result["set"]
        if group:
            sources.append("collectible-sets")
            st.markdown(f"**{group['title']}**　黃3以上 {group['count']}／4 件")
            for line in group["notes"]:
                st.write(line)
            st.caption(group["effect"])
        links = []
        for slug in sources:
            guide = _guide(slug)
            label = {"collectible-breakpoints":"傳奇", "epic-collectibles":"史詩", "collectible-sets":"套裝"}[slug]
            source = guide["sources"][-1 if item["edition"] == 9 else 0][1]
            if slug == "collectible-sets" and name in SHOE_SET:
                source = engine.SET_SOURCE
            links.append(f"[{label}表 {guide['source_date']}]({source})")
        st.caption("別說筆記 · 社群資料　" + "　".join(links) + "。先核對遊戲版本，材料以整段升級預覽為準。")
