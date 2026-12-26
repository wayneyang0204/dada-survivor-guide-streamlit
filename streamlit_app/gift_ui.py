"""Gift centre. Keep public feed caches separate from browser-only markings."""
from datetime import datetime
import weekly_sources
from pathlib import Path
import streamlit as st

from gift_codes import TW, build_list, FEEDS, MAGAZINE, NOTES, SOCIAL
from field_content import CHRISTMAS_WEB_END, CHRISTMAS_WEB_START, SOURCES

ASSETS = Path(__file__).parent


def recent():
    return weekly_sources.gift_result()


def render_list(rows, now, *, brief=False):
    if hasattr(st.components, "v2"):
        gift_panel = st.components.v2.component(
            "gift_brief" if brief else "gift_list",
            html='<section class="gifts" aria-label="優先兌換"></section>' if brief else
                 '<section class="gifts" aria-label="兌換碼清單"></section>',
            css=(ASSETS / "gift_panel.css").read_text(encoding="utf8"),
            js=(ASSETS / "gift_panel.js").read_text(encoding="utf8"),
        )
        gift_panel(data={"rows": rows, "now": int(now.timestamp() * 1000), "brief": brief},
                   key="priority_gift" if brief else "public_gifts")
        if not brief:
            st.caption("自動記住已開啟的序號。只有你標記後才算已領，紀錄僅存於這個瀏覽器。")
    elif brief:
        if rows:
            st.link_button("帶碼去官方兌換 · " + rows[0]["code"], rows[0]["url"])
    else:
        for group, title in (("verified", "官方已核對"), ("check", "待核對"), ("archive", "舊碼")):
            with st.expander(title, expanded=group == "verified"):
                for row in rows:
                    if row["group"] == group:
                        st.code(row["code"], language=None)
                        st.caption(row["note"] + " · " + row["source"])
                        if row["url"] and group == "verified":
                            st.link_button("帶碼去官方兌換", row["url"])
                        elif row["ingame"]:
                            st.caption("遊戲內輸入")


def render_priority():
    result = recent()
    now = datetime.now(TW)
    rows = [r for r in build_list(result["sources"], now) if r["group"] == "verified" and r["url"]]
    if rows:
        render_list(rows, now, brief=True)


def render_codes():
    result = recent()
    now = datetime.now(TW)
    sources = result["sources"]
    missing = [name for name, *_ in FEEDS if sources.get(name) is None]
    render_list(build_list(sources, now), now)
    if datetime.fromisoformat(CHRISTMAS_WEB_START) <= now < datetime.fromisoformat(CHRISTMAS_WEB_END):
        st.markdown(f"**另領個人碼**　[手機開啟聖誕派對 ↗]({SOURCES['christmas_party'][1]})　捏完玩具後拆信，個人碼請勿分享。")
    with st.expander("來源與更新方式"):
        if missing:
            st.warning("、".join(missing) + "暫時無法核對，清單可能不完整。")
        if result["checked"]:
            stamp = result["checked"].strftime("%Y/%m/%d")
            st.caption(f"序號索引上次異動 {stamp} · 截止時間以臺灣時間顯示")
        st.markdown(f"[日版公告轉載]({SOCIAL})　·　[別說筆記]({NOTES})　·　[口袋玩家]({MAGAZINE})")
        st.write("每週一上午 9 點查核公開來源。已知期限一到就會移入舊碼，短期或限量序號可能來不及收錄。")
        st.write("別說筆記的無課攻略列出收錄日期和序號，沒有逐碼標註原始公告。即使多個網站列出相同序號，也要核對官方公告和期限才會推薦。")
        st.write("本站無法查詢遊戲帳號是否已領或還有多少名額。官方頁面要求的遊戲編號和驗證碼，請勿填在攻略站。")
        st.write("只收錄公開碼。官方期限優先，限量碼可能提前換完。圖片、專屬社群與個人信件中的序號可能無法自動收錄。")
        st.markdown(f"若官方商城沒有帶入序號，請複製後前往[官方兌換頁]({SOURCES['gift_redemption'][1]})。")


def render_centre():
    from guide_ui import clear_article, limited_notice, return_to_guides
    from decision_ui import page_heading

    def back():
        if st.session_state.get("article_origin"):
            return_to_guides("活動玩法")
        else:
            clear_article()
            st.session_state["pending_navigation"] = "攻略首頁"

    with st.container(key="event_navigation"):
        heading, previous = st.columns([3, 1], vertical_alignment="center")
        with heading:
            page_heading("兌換碼", weekly_sources.SCHEDULE + " · 臺灣時間")
        previous.button("← 返回攻略", key="gift_back", on_click=back, width="stretch")
    render_codes()
    limited_notice()
