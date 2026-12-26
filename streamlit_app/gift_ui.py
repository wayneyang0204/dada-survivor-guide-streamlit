"""Gift centre. Keep public feed caches separate from browser-only markings."""
from datetime import datetime
from inspect import signature
from pathlib import Path
import streamlit as st

from gift_codes import TW, build_list, discover, FEEDS, MAGAZINE, NOTES, SOCIAL
from field_content import CHRISTMAS_WEB_END, CHRISTMAS_WEB_START, SOURCES

ASSETS = Path(__file__).parent


@st.cache_data(ttl=60, show_spinner=False)
def fetch_once():
    return discover()


@st.cache_data(ttl=890, show_spinner=False)
def recent():
    return fetch_once()


def mark_refresh():
    recent.clear()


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


@st.fragment(run_every="15m", **({"parallel": True} if "parallel" in signature(st.fragment).parameters else {}))
def render_priority():
    # The home page and centre share one public feed cache, never player state.
    result = recent()
    now = datetime.now(TW)
    rows = [r for r in build_list(result["sources"], now) if r["group"] == "verified" and r["url"]]
    if rows:
        render_list(rows, now, brief=True)


@st.fragment(run_every="15m")
def render_codes():
    with st.spinner("正在核對公開序號與期限…"):
        result = recent()
    now = datetime.now(TW)
    sources = result["sources"]
    missing = [name for name, *_ in FEEDS if sources.get(name) is None]
    if missing:
        st.warning("、".join(missing) + "暫時無法核對，清單可能不完整。")
    render_list(build_list(sources, now), now)
    if datetime.fromisoformat(CHRISTMAS_WEB_START) <= now < datetime.fromisoformat(CHRISTMAS_WEB_END):
        st.markdown(f"**另領個人碼**　[手機開啟聖誕派對 ↗]({SOURCES['christmas_party'][1]})　捏完玩具後拆信，個人碼請勿分享。")
    stamp = result["checked"].strftime("%m/%d %H:%M")
    info, retry = st.columns([3, 1], vertical_alignment="center")
    info.caption(f"臺灣時間 {stamp} 查詢 · {len(FEEDS)-len(missing)}／{len(FEEDS)} 個來源讀取成功")
    retry.button("重新檢查", key="gift_refresh", on_click=mark_refresh, width="stretch")
    with st.expander("來源與更新方式"):
        st.markdown(f"[日版公告轉載]({SOCIAL})　·　[別說筆記]({NOTES})　·　[口袋玩家]({MAGAZINE})")
        st.write("首頁與這頁共用查詢結果，保持連線每 15 分鐘更新。手動重查會沿用最近 1 分鐘內的結果。")
        st.write("別說筆記的無課攻略列出收錄日期和序號，沒有逐碼標註原始公告。即使多個網站列出相同序號，也要核對官方公告和期限才會推薦。")
        st.write("本站無法查詢遊戲帳號是否已領或還有多少名額。官方頁面要求的遊戲編號和驗證碼，請勿填在攻略站。")
        st.write("只收錄公開碼。官方期限優先，限量碼可能提前換完。圖片、專屬社群與個人信件中的序號可能無法自動收錄。")
        st.markdown(f"若官方商城沒有帶入序號，請複製後前往[官方兌換頁]({SOURCES['gift_redemption'][1]})。")


def render_centre():
    from guide_ui import clear_article, return_to_guides
    from decision_ui import page_heading

    def back():
        if st.session_state.get("article_origin"):
            return_to_guides("活動玩法")
        else:
            clear_article()
            st.session_state["pending_navigation"] = "攻略首頁"

    st.button("← 返回攻略", key="gift_back", on_click=back)
    page_heading("兌換碼", "")
    st.markdown("已按截止時間排序。序號會自動帶入官方頁面，仍需在該頁完成驗證。")
    render_codes()
