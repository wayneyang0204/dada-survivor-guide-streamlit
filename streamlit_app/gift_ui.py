"""Gift centre. Keep public feed caches separate from browser-only markings."""
from datetime import datetime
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


def render_list(rows, now):
    if hasattr(st.components, "v2"):
        gift_panel = st.components.v2.component(
            "gift_list", html='<section class="gifts" aria-label="兌換碼清單"></section>',
            css=(ASSETS / "gift_panel.css").read_text(encoding="utf8"),
            js=(ASSETS / "gift_panel.js").read_text(encoding="utf8"),
        )
        gift_panel(data={"rows": rows, "now": int(now.timestamp() * 1000)}, key="public_gifts")
        st.caption("官方顯示兌換成功後再標記。紀錄只存在這個瀏覽器，不會讀取遊戲帳號。")
    else:
        for group, title in (("verified", "官方已核對"), ("check", "待核對"), ("archive", "舊碼")):
            with st.expander(title, expanded=group == "verified"):
                for row in rows:
                    if row["group"] == group:
                        st.code(row["code"], language=None)
                        st.caption(row["note"] + " · " + row["source"])
                        if row["url"]:
                            st.link_button("帶碼去官方兌換", row["url"])
                        elif row["ingame"]:
                            st.caption("遊戲內輸入")


@st.fragment(run_every="15m")
def render_codes():
    with st.spinner("正在核對公開序號與期限…"):
        result = recent()
    now = datetime.now(TW)
    sources = result["sources"]
    missing = [name for name, *_ in FEEDS if sources.get(name) is None]
    if missing:
        st.warning("、".join(missing) + "暫時無法核對。仍保留本站核對過的序號，清單可能不完整。")
    render_list(build_list(sources, now), now)
    if datetime.fromisoformat(CHRISTMAS_WEB_START) <= now < datetime.fromisoformat(CHRISTMAS_WEB_END):
        st.markdown(f"**另領個人碼**　[手機開啟聖誕派對 ↗]({SOURCES['christmas_party'][1]})　捏完玩具後拆信，個人碼請勿分享。")
    stamp = result["checked"].strftime("%m/%d %H:%M")
    info, retry = st.columns([3, 1], vertical_alignment="center")
    info.caption(f"臺灣時間 {stamp} 查詢 · {len(FEEDS)-len(missing)}／{len(FEEDS)} 個來源讀取成功")
    retry.button("重新檢查", key="gift_refresh", on_click=mark_refresh, width="stretch")
    with st.expander("來源與更新方式"):
        st.markdown(f"[日版公告轉載]({SOCIAL})　·　[別說筆記]({NOTES})　·　[口袋玩家]({MAGAZINE})")
        st.write("開啟這頁時自動查詢，保持連線每 15 分鐘更新。手動重查會沿用最近 1 分鐘內的結果。")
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
    st.markdown("選「**帶碼去官方兌換**」，核對遊戲編號、填入圖片驗證碼後提交，再到遊戲信箱收獎。")
    render_codes()
