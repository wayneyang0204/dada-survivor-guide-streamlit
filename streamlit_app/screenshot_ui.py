"""Session-only screenshot review and build preview. No profile write until apply."""
from __future__ import annotations

from contextlib import nullcontext
from html import escape
from inspect import signature
import streamlit as st

import next_step as engine
from battle_plan import LABELS as MODE_NAMES
from screenshot_reader import recognize, MAX_COUNT, MAX_MB, TOTAL_MB, BadImage
from screenshot_facts import CATEGORIES, category, reconcile, label, shown, choices
from screenshot_plan import preview, default_reading, advice, readable

SCAN_FORMAT = 2


def close_scan():
    for key in list(st.session_state):
        if key.startswith("scan_"):
            del st.session_state[key]


def start_scan():
    close_scan()
    st.session_state["_upload_generation"] = 1 + st.session_state.get("_upload_generation",0)
    st.session_state["scan_open"] = True
    st.session_state["guide_chat_open"] = False
    mode = st.session_state.get("player_profile",{}).get("mode",engine.MODES[0])
    if st.session_state.get("主導覽")=="攻略首頁":
        mode = st.session_state.get("battle_choice",(mode,None))[0]
    st.session_state["scan_mode"] = mode


def launch(*, compact=False):
    st.button("截圖配裝" if compact else "上傳截圖配裝", key="launch_scan",
              on_click=start_scan, width="stretch")


def apply_preview(changes):
    from decision_ui import save
    from guide_ui import open_tool
    from quick_ui import focus_questions
    revision = st.session_state.get("editor_revision",0)
    save(changes, in_route_callback=True)
    if revision == st.session_state.get("editor_revision",0):
        return
    close_scan()
    focus_questions(None)
    st.session_state.pop("battle_choice",None)
    st.session_state["profile_notice"] = "截圖配置已套用。可在「我的配置」查看辨識紀錄。"
    open_tool()


def scan_batch(files):
    # Only whitelist facts survive reruns. File identifiers belong to this uploader/session.
    if len(files)>MAX_COUNT or sum(f.size for f in files)>TOTAL_MB*1024**2:
        st.warning(f"一次最多 {MAX_COUNT} 張，合計不超過 {TOTAL_MB} 百萬位元組。請移除幾張再試。")
        st.session_state.pop("scan_results",None)
        return {}
    old = st.session_state.get("scan_results",{})
    current = {}
    status = st.empty()
    for n,f in enumerate(files,1):
        if f.file_id in old:
            current[f.file_id] = old[f.file_id]
            continue
        status.progress((n-1)/len(files), text=f"正在讀取第 {n} 張，共 {len(files)} 張。首次載入需要一點時間。")
        try:
            facts = recognize(f.getvalue())
            error = "" if facts else "沒讀到可核對的名稱。請點開單件詳情，連同名稱和等級一起截圖。"
        except BadImage as exc:
            facts, error = [], str(exc)
        except Exception:
            # Do not echo OCR/library exceptions: they may contain user-controlled data.
            facts, error = [], "辨識未完成。請移除這張再試，或改用清楚的單張截圖。"
        current[f.file_id] = (facts,error)
    status.empty()
    st.session_state["scan_results"] = current
    for n,(_,error) in enumerate(current.values(),1):
        if error:
            st.warning(f"第 {n} 張　{error}")
    return reconcile([facts for facts,error in current.values()])


def choose_fact(key, candidates, default, widget):
    desc = label(key)
    if len(candidates)>1 or default is None:
        parts = [f"第 {page} 張看見{shown(key,v)}" for v,(_,page) in candidates.items()]
        if key in ("main", "active"):
            parts.append("選擇後才會更換" + ("主位" if key=="main" else "出戰寵物"))
        st.caption("，".join(parts))
    else:
        desc += f"　·　第 {candidates[default][1]} 張"
    options = choices(key)
    if len(options)>100 and default is None:
        pick = st.selectbox(desc, (None,*candidates,"自行修正"),
                            placeholder="略過",format_func=lambda val:shown(key,val),key=widget)
        if pick != "自行修正":
            return pick
        widget += "_override"
        desc = "更正"+desc
    if len(options)>100:
        return st.number_input(desc, min_value=0, max_value=options[-1], step=1, value=default,
                               placeholder="留白略過", key=widget)
    if key in ("main","active"):
        options = list(candidates)
    return st.selectbox(desc, (None,*options), index=0 if default is None else 1+options.index(default),
                        placeholder="略過", format_func=lambda val:shown(key,val), key=widget)


def recommendations(p, data):
    tips = advice(p)
    plan = engine.priority_brief(p)
    primary = plan["primary"]
    tech = plan["technology_hint"]
    zone = p["mode"] == engine.MODES[3]
    if zone:
        title,detail = "保留局外材料", "先按這一季的關卡規則選技能，局外配裝不列入這場的升級順序。"
    elif primary:
        title = readable(primary["title"]).replace(" 級 → 覺醒 ", " → ")
        detail = readable(primary.get("effect") or primary["why"])
        if primary["status"] == "先存資源":
            detail = "材料還不夠，先別升。"+(readable(primary.get("effect") or "") if primary.get("checks") else readable(primary.get("gap") or ""))
        elif primary["id"]=="pet_skills":
            detail = "先調整已解鎖的技能，確認增益能給主角或出戰寵物，再用材料。"
    elif tech:
        title,detail = tech["name"]+"距下一檔還差 "+str(tech["gap"])+" 能量", tech["effect"]
    elif tips:
        title,detail = tips.pop(0)
    else:
        title = "還不足以排出升級順序"
        detail = "再加一張主位覺醒或科技諧振詳情。只有名稱時，無法比較升級缺口。"
    status = "建議先做"
    if primary and not zone and primary["status"] not in engine.READY_STATES:
        status = {"先存資源":"先存材料，暫緩升級", "待核對材料":"先核對材料，再決定是否升級",
                  "資料未齊":"先補齊資料"}.get(primary["status"], status)
    with st.container(key="scan_verdict"):
        st.markdown(f'<div class="scan-kicker">{escape(MODE_NAMES[p["mode"]])}　·　{status}</div>'
                    f'<h3>{escape(title)}</h3><p>{escape(detail)}</p>',unsafe_allow_html=True)
        if not zone and primary:
            if primary.get("checks"):
                from quick_ui import check_rows
                st.markdown(check_rows(primary),unsafe_allow_html=True)
            st.caption("停手點　" + readable(primary["stop"]))
            following = next((step for step in plan["queue"] if step["id"]!="pet_skills"),None)
            if following:
                st.write("**下一項比較**　" + readable(following["title"]+" · "+following["status"]))
    if tips and not zone:
        st.markdown("#### 依這套配置，怎麼搭")
        for name, text in tips[:3]:
            st.markdown(f"**{name}**　{text}")
        if len(tips)>3:
            with st.expander(f"其餘 {len(tips)-3} 項搭配與諧振門檻"):
                for name,text in tips[3:]:
                    st.markdown(f"**{name}**　{text}")
    missing = [cat for cat in CATEGORIES if not any(category(k)==cat for k in data)]
    if missing:
        st.caption("這批截圖未確認的類別　"+"、".join(missing)+"。有舊配置會沿用，未知項目不當作零。")
    st.caption("依本站收錄的技能門檻排序。實際傷害請用同一首領比較，未核對的材料先保留。")


def render_scan():
    with st.container(key="scan_controls"):
        back, clear = st.columns(2, gap="small")
    back.button("← 返回", key="scan_exit", on_click=close_scan, width="stretch")
    clear.button("清除重選", key="scan_reset", on_click=start_scan, width="stretch")
    st.markdown('<h1 class="page-heading">截圖配裝</h1>', unsafe_allow_html=True)
    upload_key = f"scan_files_{st.session_state['_upload_generation']}"
    total = len(st.session_state.get(upload_key,[]))
    if not total:
        st.write("選擇有名稱和等級的遊戲詳情頁，可多選，缺少的類別稍後再補。")
        st.caption("請先遮住玩家編號、聊天與付款資料。圖片傳到本站伺服器辨識，本站不另存原圖，也不轉交外部辨識服務。")
    with (st.expander(f"增加或移除截圖 · 共 {total} 張") if total else nullcontext()), st.container(key="scan_upload"):
        limits = {"max_upload_size":MAX_MB} if "max_upload_size" in signature(st.file_uploader).parameters else {}
        files = st.file_uploader("選擇遊戲截圖", type=["png","jpg","jpeg","webp"], accept_multiple_files=True,
                                 key=upload_key, label_visibility="collapsed", **limits)
    ids = (SCAN_FORMAT, *(f.file_id for f in files))
    if st.session_state.get("scan_ids") != ids:
        if st.session_state.get("scan_ids", (None,))[:1] != (SCAN_FORMAT,):
            st.session_state.pop("scan_results", None)
        st.session_state["scan_ids"] = ids
        st.session_state["scan_revision"] = st.session_state.get("scan_revision",0)+1
    with st.expander("六類截圖怎麼拍", expanded=not files):
        for name,tip in zip(CATEGORIES,(
            "保留名字、覺醒級數與主位標記。只拍到名字時，可自行指定主位。",
            "點開身上穿的裝備。雙絕槍請保留永恆與虛空神鑄階數。",
            "點開單件，保留名稱及黃星、紅星。未解鎖的圖鑑頁先別傳。",
            "諧振詳情要有配件名、普通或雙生形態和當前能量。",
            "保留出戰標記和覺醒星色。只拍到名字時，可自行指定出戰寵物。",
            "拍載具詳情頁。目前只記錄名稱，不會判定主戰或後備。",
        )):
            st.markdown(f"**{name}**　{tip}")
        st.caption("只拍圖示、技能說明或升級預覽容易讀錯。請用原尺寸，每次最多 8 張。")
    groups = scan_batch(files)
    if not groups:
        return
    if len(groups)>55:
        st.warning("畫面中的項目太多。請分成數批，優先上傳現役主力的詳情。")
        return
    old = st.session_state.get("player_profile",{})
    found = [cat for cat in CATEGORIES if any(category(k)==cat for k in groups)]
    st.caption(f"辨識到 {len(found)} 類　"+"、".join(found))
    mounts = [label(k) for k in groups if k.startswith("mount:")]
    if mounts:
        st.caption("載具　"+"、".join(mounts)+"。只記錄名稱，不影響衣服或出戰選擇。")
    mode = st.radio("你要打哪個模式",engine.MODES,format_func=MODE_NAMES.get,horizontal=True,key="scan_mode",width="stretch")
    values = {}
    uncertain, clear_items = [], []
    for i,(key, candidates) in enumerate(groups.items()):
        default = default_reading(key,candidates,old)
        (uncertain if default is None else clear_items).append((key,candidates,default,f"scan_edit_{st.session_state['scan_revision']}_{i}"))
    if uncertain:
        st.info(f"請確認 {len(uncertain)} 項。留白就保留原設定。")
        for item in uncertain:
            values[item[0]] = choose_fact(*item)
    verdict = st.container()
    if clear_items:
        with st.expander(f"核對或改正辨識結果 · {len(clear_items)} 項"):
            for item in sorted(clear_items,key=lambda v:CATEGORIES.index(category(v[0]))):
                values[item[0]] = choose_fact(*item)
    confirmed = {k:v for k,v in values.items() if v is not None}
    if not confirmed:
        st.info("還沒有確認的項目，請選一項或換張截圖。")
        return
    p = preview(old, confirmed, mode)
    with verdict:
        summary = []
        if "main" in confirmed:
            summary.append(p["survivor"]+(f" 覺醒 {p['awakening']}" if p["awakening"] is not None else ""))
        if "weapon" in confirmed:
            summary.append(p["weapon"])
        if "active" in confirmed:
            summary.append(confirmed["active"])
        if summary:
            st.markdown("**"+" · ".join(summary)+"**")
        st.caption("按出戰與穿戴中試算。尚未變更配置。")
        recommendations(p,confirmed)
    previous = engine.clean_profile(old)
    changes = {k:v for k,v in p.items() if v!=previous[k]}
    st.button("套用配置，查看升級路線",key="scan_apply", type="primary",width="stretch",
              on_click=apply_preview,args=(changes,))
    st.caption("只更新本站配置。未拍到的資料會保留，換主位或裝備會清除不再適用的舊材料確認。")


def saved_snapshot(p):
    items = p.get("scan_inventory")
    if not items:
        return
    with st.expander("已套用的截圖紀錄"):
        st.caption("這是套用時的辨識紀錄。後續手動調整以目前配置為準。")
        for cat in CATEGORIES:
            detail = [label(k)+(" "+shown(k,v) if v!=-1 else "") for k,v in items.items() if category(k)==cat]
            if detail:
                st.write("**"+cat+"**　"+"、".join(detail))
