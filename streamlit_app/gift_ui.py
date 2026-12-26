"""Published gift list with the publisher's form isolated from guide state."""
from datetime import datetime
from pathlib import Path
import streamlit as st

import weekly_sources
from gift_codes import TW, build_list, FEEDS, MAGAZINE, NOTES, SOCIAL
from field_content import CHRISTMAS_WEB_END, CHRISTMAS_WEB_START, SOURCES

ASSETS = Path(__file__).parent


def recent():
    return weekly_sources.gift_result()


def open_redemption():
    # The component sends a navigation signal only. Account fields belong to
    # local browser and the store form, outside of Streamlit widget state.
    from guide_ui import open_guide
    open_guide("gift-codes")


def open_handoff():
    st.session_state["gift_handoff_start"] = "auto"
    open_redemption()


def handoff_start():
    # Only the requested screen travels in the public link. Consume it once
    # so returning to the regular code list never reopens a transfer.
    start = st.session_state.pop("gift_handoff_start", "")
    if st.query_params.get("handoff") == "receive":
        st.query_params.pop("handoff")
        return "receive"
    return start


def panel_source(brief=False):
    # Components v2 loads a single ES module. Keep the QR codec off the homepage.
    names = ["gift_panel.js"] if brief else ["vendor/qr.mjs", "gift_transfer.mjs", "gift_panel.js"]
    return "\n".join((ASSETS / name).read_text(encoding="utf8") for name in names)


def render_list(rows, now, *, brief=False):
    if hasattr(st.components, "v2"):
        gift_panel = st.components.v2.component(
            "gift_brief" if brief else "gift_list",
            html='<section class="gifts" aria-label="優先兌換"></section>' if brief else
                 '<section class="gifts" aria-label="兌換碼清單"></section>',
            css=(ASSETS / "gift_panel.css").read_text(encoding="utf8"),
            js=panel_source(brief),
        )
        gift_panel(data={"rows": rows, "now": int(now.timestamp() * 1000), "brief": brief,
                         "handoff": "" if brief else handoff_start()},
                   key="priority_gift" if brief else "public_gifts",
                   **({"on_redeem_change": open_redemption} if brief else {}))
        if not brief:
            st.caption("帳號與已領紀錄保存在此瀏覽器。換裝置請用「手機接續」，訪客紀錄不會轉移。實際發放以官方回覆為準。")
    elif brief:
        if rows:
            st.button("立即兌換 · " + rows[0]["code"], on_click=open_redemption)
    else:
        for group, title in (("verified", "官方已核對"), ("check", "待核對"), ("archive", "舊碼")):
            with st.expander(title, expanded=group == "verified"):
                for row in rows:
                    if row["group"] == group:
                        st.code(row["code"], language=None)
                        st.caption(row["note"] + " · " + row["source"])
                        if row["url"] and group == "verified":
                            from streamlit.components.v1 import iframe
                            st.caption("在官方表單填入遊戲編號與驗證碼，再按提交。")
                            iframe(row["url"], height=556, scrolling=True)
                            st.link_button("另開官方頁", row["url"])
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
        st.write("「新增帳號」只在此瀏覽器儲存暱稱與遊戲編號，不會上傳到攻略站。共用裝置請使用訪客。清除網站資料會一併刪除這些紀錄。")
        st.write("從首頁按「手機接續」。電腦有帳號時，掃開站條碼就能在手機接收。再拍下移轉碼並輸入解鎖碼，預覽後決定只匯入或接著兌換。請分開保管移轉資料和解鎖碼。兩台裝置之後的變更不會自動同步。")
        st.write("每週核實的新碼會在開啟頁面時配對已存帳號。按「連續兌換」會依截止時間排好待領項目，略過的項目仍保留待領。只有按下確認才記錄已領。")
        st.write("切換帳號後，請重新複製並核對官方表單內的編號。圖片驗證碼只填在官方表單。網站無法確認是否入帳，請在官方顯示成功後再按「標記已領」。")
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
            page_heading("兌換碼", weekly_sources.SCHEDULE)
        previous.button("← 返回攻略", key="gift_back", on_click=back, width="stretch")
    render_codes()
    limited_notice()
