"""Reading-first home, shared guide index, and addressable article pages."""
from __future__ import annotations

import html
from urllib.parse import quote

import streamlit as st

import guide_content as content
import collection_preview as collections
from ui_art import TOPIC_ART, guide_icon
from ui_interactions import flight_scene_markup, article_bookmark_markup, TOPIC_LABELS
from data_engine import load_collectible_catalog
from decision_ui import page_heading
from direction_tools import resonance_gap
from tech_routes import TECH_ROUTES, next_tech_effect, recorded_tech_energy
from field_tools import elaine_pet_limit, reserve_stat, compare_runs, event_window, guild_ticket_budget


PUBLIC_URL = "https://dada-survivor-guide.streamlit.app/"


def reset_reading_position(page):
    """A long page can leave the next article scrolled past the verdict."""
    import inspect
    view = (page, st.session_state.get("article_slug"),
            st.session_state.get("home_topic", "全部") if page == "攻略首頁" else None)
    last = st.session_state.get("reading_view")
    st.session_state["reading_view"] = view
    turn_page = st.session_state.pop("catalog_turned", False)
    if last is None or (view == last and not turn_page) or "unsafe_allow_javascript" not in inspect.signature(st.html).parameters:
        return
    # Streamlit reuses identical consecutive HTML blocks. Change only a local
    # integer so that navigating twice in a row also resets the reading position.
    serial = int(st.session_state.get("reading_serial", 0)) + 1
    st.session_state["reading_serial"] = serial
    script = """<script>
        // Navigation NAV_SERIAL
        requestAnimationFrame(() => {
            const main = document.querySelector('[data-testid="stMain"]');
            const pager = TURN_PAGE && main?.querySelector('.st-key-catalog_page');
            if (pager) pager.scrollIntoView({block:'start', behavior:'instant'});
            else main?.scrollTo({top:0, behavior:'instant'});
        });
    </script>"""
    st.html(script.replace("NAV_SERIAL", str(serial)).replace("TURN_PAGE", "true" if turn_page else "false"),
            unsafe_allow_javascript=True)


def clear_article() -> None:
    st.session_state["shelf_open"] = False
    st.session_state.pop("article_slug", None)
    st.session_state.pop("article_origin", None)
    st.query_params.pop("guide", None)
    st.session_state["seen_guide_query"] = None


def sync_query() -> None:
    slug = st.query_params.get("guide")
    if slug != st.session_state.get("seen_guide_query"):
        st.session_state["seen_guide_query"] = slug
        if slug:
            # Only a local lookup is performed. The URL never controls a request/path.
            st.session_state["article_slug"] = str(slug)[:100]
            st.session_state.pop("article_origin", None)
            st.session_state["主導覽"] = "資料庫"
        else:
            st.session_state.pop("article_slug", None)


def open_guide(slug: str) -> None:
    st.session_state["shelf_open"] = False
    if not st.session_state.get("article_slug"):
        page = st.session_state.get("主導覽", "攻略首頁")
        query_key = "home_guide_search" if page == "攻略首頁" else "guide_query"
        st.session_state["article_origin"] = {
            "page": page, "query": st.session_state.get(query_key, ""),
            "slug": slug,
            "category": st.session_state.get("home_topic" if page == "攻略首頁" else "guide_topic", "全部"),
        }
        if page == "資料庫" and st.session_state.get("資料分類") == "收藏圖鑑":
            st.session_state["article_origin"]["catalog"] = {
                k: st.session_state[k] for k in ("catalog_query", "catalog_quality", "catalog_edition", "catalog_page")
                if k in st.session_state
            }
        if page=="活動":
            st.session_state["article_origin"]["activity"] = {
                k:v for k,v in st.session_state.items()
                if k=="activity_selection" or k.startswith(("winter26_", "christmas26_", "quick_gap_", "event_current_", "event_target_", "event_days_",
                    "event_free_", "event_yield_", "event_price_", "event_gems_", "event_advanced_"))
            }
    st.session_state["article_slug"] = slug
    recent = st.session_state.get("recent_guides", [])
    st.session_state["recent_guides"] = [slug, *(item for item in recent if item != slug)][:4]
    st.session_state["pending_navigation"] = "資料庫"
    st.query_params["guide"] = slug
    st.session_state["seen_guide_query"] = slug


def open_index(category: str = "全部") -> None:
    clear_article()
    st.session_state["guide_topic"] = category
    st.session_state["guide_query"] = ""
    st.session_state["資料分類"] = "本站攻略"
    st.session_state["pending_navigation"] = "資料庫"


def return_to_guides(category: str) -> None:
    origin = st.session_state.get("article_origin")
    if not origin:
        open_index(category)
        return
    clear_article()
    if origin.get("chat"):
        st.session_state["guide_chat_open"] = True
    if "catalog" in origin:
        st.session_state.update(origin["catalog"])
        st.session_state["資料分類"] = "收藏圖鑑"
        st.session_state["pending_navigation"] = "資料庫"
        return
    page = origin["page"] if origin["page"] in ("攻略首頁", "資料庫", "下一步", "我的帳號", "活動") else "資料庫"
    if page not in ("攻略首頁", "資料庫"):
        if page=="活動":
            st.session_state.update(origin.get("activity", {}))
        st.session_state["pending_navigation"] = page
        return
    query_key = "home_guide_search" if page == "攻略首頁" else "guide_query"
    st.session_state[query_key] = origin["query"]
    st.session_state["guide_topic"] = origin["category"]
    if page == "攻略首頁":
        st.session_state["home_topic"] = origin["category"]
    st.session_state["資料分類"] = "本站攻略"
    st.session_state["pending_navigation"] = page


def open_collectible_catalog(name: str = "") -> None:
    clear_article()
    clear_catalog_filters()
    st.session_state["catalog_query"] = name
    st.session_state["資料分類"] = "收藏圖鑑"
    st.session_state["pending_navigation"] = "資料庫"


def clear_catalog_filters():
    st.session_state.update(catalog_query="", catalog_quality="全部", catalog_edition="全部", catalog_page=1)


def turn_catalog_page(page=None):
    st.session_state["catalog_page"] = 1 if page is None else page
    st.session_state["catalog_turned"] = page is not None


def catalog_list_markup(items):
    rows = []
    for item in items:
        # All URLs are constructed by load_collectible_catalog from the bundled catalog.
        href, image, title, quality, edition = (
            html.escape(str(item[k])) for k in ("link", "image", "name", "quality", "edition_label")
        )
        source = "版本紀錄" if item["edition"] == 0 else "詳細資料"
        rows.append(
            f'<a href="{href}" target="_blank" rel="noopener noreferrer">'
            f'<span class="catalog-picture"><picture><source media="(max-width:760px)" srcset="{image}">'
            f'<img loading="lazy" alt="" referrerpolicy="no-referrer"></picture></span>'
            f'<span><strong>{title}</strong><small>編號 {int(item["id"])} · {quality} · {edition}</small></span>'
            f'<span class="catalog-source">{source} ↗</span></a>'
        )
    return '<section class="catalog-list" aria-label="收藏品清單">' + "".join(rows) + '</section>'


def open_tool(resource: str | None = None, activity: bool = False) -> None:
    clear_article()
    if not activity:
        if resource:
            st.session_state.pop("question_focus", None)
        st.session_state["decision_resource"] = resource or "自動排序"
        st.session_state.pop("route_selected_id", None)
    if activity:
        from activity_status import current_playbook
        from data_engine import EVENT_PLAYBOOKS
        brief=current_playbook(EVENT_PLAYBOOKS)
        if brief['state']!='unknown': st.session_state['requested_activity']=brief['guides'][0]
    st.session_state["pending_navigation"] = "活動" if activity else "下一步"


def open_activity(slug: str) -> None:
    open_tool(activity=True)
    st.session_state['requested_activity']=slug


def open_tech_guide(part: str) -> None:
    open_guide('twin-tech-milestones')
    st.session_state['requested_tech_part'] = part


def change_search(prefix: str, clear: bool = False) -> None:
    if clear:
        st.session_state['home_guide_search' if prefix == 'home_search' else 'guide_query'] = ''
    else:
        st.session_state['home_topic' if prefix == 'home_search' else 'guide_topic'] = '全部'


def article_button(guide: dict, prefix: str, label: str | None = None) -> None:
    st.button(label or guide["title"], key=f"{prefix}_{guide['slug']}", on_click=open_guide,
              args=(guide["slug"],), width="stretch", type="tertiary")


def toggle_shelf():
    st.session_state["guide_chat_open"] = False
    st.session_state["shelf_open"] = not st.session_state.get("shelf_open")


def toggle_bookmark(slug):
    saved = st.session_state.get("guide_bookmarks", [])
    st.session_state["guide_bookmarks"] = ([s for s in saved if s != slug]
                                            if slug in saved else [slug, *saved])


def render_shelf(legacy):
    # Only store public article keys in this visit. No profile or search history.
    guides = {g["slug"]: g for g in content.all_guides(legacy)}
    saved = [s for s in st.session_state.get("guide_bookmarks", []) if s in guides]
    recent = [s for s in st.session_state.get("recent_guides", []) if s in guides and s not in saved]
    with st.container(key="reading_shelf"):
        st.markdown("**我的書籤**　·　本次連線")
        if not saved:
            st.caption("在攻略上方點「加書籤」，就能從這裡重開。跨裝置請複製文章連結。")
        else:
            st.caption("在文章上方點「已加書籤」即可移除。換裝置前可複製文章連結。")
        for slug in saved:
            article_button(guides[slug], "shelf_saved")
        if recent:
            st.markdown("**最近讀過**")
            for slug in recent:
                article_button(guides[slug], "shelf_recent")
        if not (saved or recent):
            st.button("瀏覽全部攻略", key="shelf_browse", on_click=open_index, width="stretch")


def seed_home_search(query: str) -> None:
    st.session_state["home_guide_search"] = query
    st.session_state["home_topic"] = "全部"


def render_library_brief(guides: list[dict]) -> None:
    stats = content.library_stats(guides)
    st.markdown(f'''<div class="library-strip" aria-label="本站收錄範圍">
        <span><b>{stats['articles']}</b>篇詳解</span><span><b>{stats['tables']}</b>張查表</span>
        <span><b>{stats['questions']}</b>個問答</span><span>最近核對 <b>{stats['review_date']}</b></span>
        </div>''', unsafe_allow_html=True)


def render_featured(guides: list[dict]) -> None:
    st.markdown('<div class="guide-results-head"><h2>近期重點</h2><span>活動與養成更新</span></div>', unsafe_allow_html=True)
    from activity_status import current_playbook, event_phase
    from data_engine import EVENT_PLAYBOOKS
    brief=current_playbook(EVENT_PLAYBOOKS)
    version = max((g for g in guides if g['slug'].startswith('version-')), key=lambda g:g['checked'])
    first=brief['guides'][0] if brief['state']!='unknown' else version['slug']
    upcoming=next((m for m in EVENT_PLAYBOOKS if m.get('guide_slug') and m['guide_slug']!=first and event_phase(m)['state']=='upcoming'),None)
    first_item = (first, brief['label'], brief['title']+' →') if brief['state']!='unknown' else (first, '版本更新', version['title']+' →')
    if upcoming:
        third_item = (upcoming['guide_slug'], '下一檔預告', upcoming['name']+'：先看已確認內容 →')
    elif first != version['slug']:
        third_item = (version['slug'], '版本更新', version['title']+' →')
    else:
        third_item = ('elaine-build', '特工與寵物', '伊狑：先查第二寵上限 →')
    with st.container(key="featured_guides"):
        columns = st.columns(3, gap="medium")
        for column, (slug, label, heading) in zip(columns, (first_item, ("ss-material-recipes", "材料查表", "SS神鑄：不用手算材料 →"), third_item)):
            guide = content.get_guide(slug, guides)
            if guide is None:
                continue
            with column, st.container(key=f"feature_{slug}"):
                st.markdown(f'<div class="feature-label">{html.escape(label)}<span>{guide["checked"]}</span></div>', unsafe_allow_html=True)
                article_button(guide, "featured", heading)
                is_event=slug==brief['guides'][0] and brief['state']!='unknown'
                st.caption(brief['action'] if is_event else guide["summary"])
                points=[text for _,text in brief['steps'][:2]] if is_event else guide.get('takeaways',[])[:2]
                st.markdown('<ul class="feature-points">'+''.join(f'<li>{html.escape(point)}</li>' for point in points)+'</ul>',unsafe_allow_html=True)


def render_quick_queries() -> None:
    with st.container(key="quick_queries"):
        st.caption("常查問題")
        queries = (("角色之後升什麼", "下一步升級"), ("黃收藏先升哪件", "史詩收藏"),
                ("協同與連攜", "協同作戰"), ("寵物黃4／紅5", "幽暗"),
                ("雙生諧振門檻", "諧振"), ("神鑄與混沌", "混沌融合"))
        for start in range(0, len(queries), 3):
            columns = st.columns(3, gap="small")
            for offset, (label, query) in enumerate(queries[start:start + 3]):
                columns[offset].button(label, key=f"quick_query_{start + offset}", on_click=seed_home_search,
                                       args=(query,), width="stretch")


def preview(guide: dict, query: str = "") -> tuple[str, str]:
    from battle_plan import matching_tactics, LABELS
    for mode, item in matching_tactics(query):
        if guide["slug"] == item.slug:
            return LABELS[mode] + " · " + item.action, item.stop
    if guide["slug"]=="twin-tech-milestones" and (scenario := content.tech_query(query)):
        name, energy, twin = scenario
        part = next(part for part in TECH_ROUTES if part.startswith("雙生"+name))
        result = next_tech_effect(part,energy)
        prefix = part if twin else "若為"+part
        if result.get("target"):
            return (f'{prefix}，{energy:,} → {result["target"]:,}，差 {result["gap"]:,} 能量。{result["effect"]}。',
                    "只列雙生形態的下一個已收錄效果。普通配件不適用，先確認遊戲預覽。")
        return prefix+"，"+result["message"], "僅限對應雙生形態。"
    if guide["slug"]=="divine-fire-team" and "忍者龜" in query:
        return "先保留現役組合。這篇沒有逐隻忍者龜的覺醒成本與效果，無法判定都要升 R1。", "比較神火隊替換條件。"
    if phase := guide.get('phase'):
        if phase['state'] == 'active':
            return guide["verdict"], phase['action']
        return phase['action'], ""
    return content.QUICK_ANSWERS.get(guide["slug"], (guide["summary"], ""))


def guide_row(guide: dict, prefix: str, query: str = "") -> None:
    with st.container(key=f"guide_row_{prefix}_{guide['slug']}"):
        st.markdown(f'<div class="guide-meta">{html.escape(guide["category"])} <span>/ {html.escape(guide["status"])}</span></div>', unsafe_allow_html=True)
        article_button(guide, prefix)
        answer, condition = preview(guide, query)
        st.write(answer)
        if condition:
            from battle_plan import matching_tactics
            st.caption(condition if guide.get('phase') or matching_tactics(query) else "適用：" + condition)
        if query and not guide.get("reference_only") and guide.get("phase", {}).get("state", "active") == "active":
            rows = content.answer_rows(guide, query)
            if rows:
                facts = "".join(f'<li>{html.escape(" · ".join(row))}</li>' for row in rows)
                st.markdown(f'<ul class="search-facts">{facts}</ul>', unsafe_allow_html=True)
            if guide["slug"]=="upgrade-roadmap":
                st.button("直接比較收藏與寵物 →", key="compare_from_search", on_click=start_comparison, args=("compare",), width="stretch")
            if guide.get("has_calculator"):
                st.button("看活動進度與獎勵 →", key=f"event_link_{guide['slug']}", on_click=open_activity, args=(guide['slug'],), width="stretch")


def render_catalog_matches(query: str, category: str) -> int:
    if not query.strip() or category not in ("全部", "收藏典藏"):
        return 0
    matches = content.search_collectibles(load_collectible_catalog(), query)
    if matches:
        item_preview = collections.matching_item(matches, query)
        if item_preview and item_preview["name"] in collections.SUPPORTED:
            collections.render_item(item_preview, "search")
        with st.expander(f"收藏名稱／期數 · {len(matches)} 件", expanded=True):
            for item in matches[:12]:
                st.markdown(f"**{item['name']}**　{item['quality']} · {item['edition_label']} · #{item['id']}")
                st.link_button("查外部效果表 ↗", item["link"])
            if len(matches) > 12:
                st.caption("先列12件；縮小名稱或前往完整圖鑑。")
            st.button("查完整收藏圖鑑", on_click=open_collectible_catalog,
                      args=(item_preview["name"] if item_preview else "",))
            st.caption("外部效果表請對照遊戲版本，再決定是否升星。")
    return len(matches)


def _choose_collectible(search_key: str, name: str) -> None:
    st.session_state[search_key] = name


def render_collectible_suggestions(items: list[dict], query: str, search_key: str) -> bool:
    choices = content.suggested_collectibles(items, query)
    if not choices:
        return False
    st.info("找不到相符的品名。可點選相近的收藏品重新查詢。")
    for item in choices:
        st.button(f"改查「{item['name']}」", key=f"{search_key}_suggest_{item['id']}",
                  on_click=_choose_collectible, args=(search_key, item["name"]), width="stretch")
    return True


def asks_for_codes(query: str) -> bool:
    return any(term in query for term in ("兌換碼", "禮包碼", "序號", "通用碼", "兌換代碼"))


def render_results(guides: list[dict], query: str, category: str, prefix: str) -> None:
    match_codes = asks_for_codes(query)
    if match_codes:
        gift_button()
    results = content.search_guides(guides, query, category)
    core = [guide for guide in results if not guide.get("reference_only")]
    references = [guide for guide in results if guide.get("reference_only")]
    heading = "搜尋結果" if query.strip() else "攻略速覽"
    st.markdown(
        f'<div class="guide-results-head"><h2>{heading}</h2>'
        f'<span>{len(core)} 篇詳解 · {len(references)} 篇來源摘要</span></div>',
        unsafe_allow_html=True,
    )
    outside = []
    outside_catalog = 0
    if query.strip():
        if category != '全部':
            outside = [g for g in content.search_guides(guides, query) if g['category'] != category]
            if category != '收藏典藏':
                outside_catalog = len(content.search_collectibles(load_collectible_catalog(), query))
            st.caption('目前只搜尋：' + category)
        with st.container(key=f'{prefix}_search_actions'):
            if outside or outside_catalog:
                counts = '、'.join(([f'{len(outside)} 篇攻略'] if outside else []) + ([f'{outside_catalog} 件收藏'] if outside_catalog else []))
                st.button(f'搜尋所有分類（另有 {counts}）', key=f'broaden_{prefix}',
                          on_click=change_search, args=(prefix,), width='stretch')
            st.button('清除搜尋', key=f'clear_{prefix}', on_click=change_search, args=(prefix, True), type='tertiary')
    catalog_first = query.strip().isdigit() or content.normalize(query) in collections.SUPPORTED
    catalog_count = render_catalog_matches(query, category) if catalog_first else 0
    if content.asks_for_event(query) and core:
        from live_events import render_updates
        render_updates()
        if not core[0].get("phase"):
            st.info("尚無已核對的本期排程。以下是通用試算方法。")
    for guide in (core[:3] if query.strip() else core):
        guide_row(guide, prefix, query)
    if query.strip() and len(core) > 3:
        with st.expander(f"其他相關詳解（{len(core) - 3}）"):
            for guide in core[3:]:
                guide_row(guide, prefix, query)
    if not catalog_first:
        catalog_count = render_catalog_matches(query, category)
    if references:
        with st.expander(f"來源摘要與歷史資料（{len(references)}）", expanded=not core and not catalog_count):
            for guide in references:
                guide_row(guide, prefix)
    if not results and not catalog_count:
        if match_codes:
            return
        if outside or outside_catalog:
            st.info('目前分類沒有符合結果；其他分類有相符資料，可直接擴大搜尋。')
            return
        if category in ("全部", "收藏典藏") and query.strip():
            search_key = "home_guide_search" if prefix == "home_search" else "guide_query"
            if render_collectible_suggestions(load_collectible_catalog(), query, search_key):
                return
        st.info("沒有符合的結果。請改用物品名稱、別名或較短的關鍵字。")
        suggestions = content.suggested_guides(guides, query)
        if suggestions:
            st.caption("部分關鍵字相關（不是完整命中）")
            for guide in suggestions:
                article_button(guide, prefix + "_suggested")


def start_comparison(topic: str | None) -> None:
    from quick_ui import focus_questions
    focus_questions(topic)
    open_tool()


def gift_button():
    st.button("領兌換碼", key="launch_gifts",
              on_click=open_guide, args=("gift-codes",), width="stretch")


def limited_notice():
    from field_content import christmas_gift_notice
    if notice := christmas_gift_notice():
        title = "聖誕限量通用碼、登入信與個人碼" if "24小時" in notice else "聖誕通用碼與網頁個人碼"
        with st.expander(title if "限量通用碼" in notice else "聖誕派對與登入禮"):
            st.markdown(notice)
            st.button("領取步驟與截止時間", key="gift_steps", on_click=open_guide, args=("christmas-gifts-2026",))


def home_brief() -> None:
    from activity_status import current_playbook
    from data_engine import EVENT_PLAYBOOKS
    event = current_playbook(EVENT_PLAYBOOKS)
    if event["state"] == "unknown":
        from live_events import latest_cards, unlisted_cards
        cards = unlisted_cards(latest_cards(), EVENT_PLAYBOOKS)
        title = cards[0]["title"] if cards else "本期活動待核對"
        st.markdown(f'<aside class="event-strip"><div><strong>{html.escape(title)}</strong><span>規則待核對</span></div>'
                    '<p>先領已完成的任務，保留鑰匙和寶石。舊活動的試算只供參考。</p></aside>', unsafe_allow_html=True)
        st.button("查看活動資訊 →", key="start_event", on_click=open_tool, kwargs={"activity": True}, width="stretch")
        return
    model = next(m for m in EVENT_PLAYBOOKS if m.get("guide_slug")==event["guides"][0])
    if event["state"] == "active":
        text = model["verdict"]
    elif event["state"] == "exchange":
        text = "只剩兌換。用剩餘代幣補現役配置的缺口，不必再開箱或補鑽。"
    else:
        text = "先保留鑰匙和寶石，開放後再核對任務與獎勵。"
    when = {"active":"遊玩至 "+event["ends"], "exchange":"兌換至 "+event["exchange_ends"], "upcoming":"預計 "+event["starts"]+" 開始"}[event["state"]]
    st.markdown(f'<aside class="event-strip"><div><strong>{html.escape(model["name"])}</strong><span>{html.escape(when)}（臺灣）</span></div><p>{html.escape(text)}</p></aside>', unsafe_allow_html=True)
    with st.container(key="event_links"):
        read, calc = st.columns(2, gap="small")
        read.button("查看活動攻略", key="event_article", on_click=open_guide, args=(model["guide_slug"],), width="stretch")
        calc.button("本期活動 →", key="start_event",
                    on_click=open_tool, kwargs={"activity": True}, width="stretch")


def topic_picker():
    with st.container(key="flight_topics"):
        return st.radio("攻略分類", ("全部", *content.CATEGORIES), horizontal=True,
                        format_func=lambda value: TOPIC_LABELS[value], key="home_topic", width="stretch")


def open_shortcut(slug):
    if slug == "twin-tech-milestones":
        st.session_state["transfer_enabled"] = True
    open_guide(slug)


def render_saved_route(saved):
    from next_step import priority_brief
    plan = priority_brief(saved)
    step = plan["primary"]
    label = step["title"] if step else "繼續核對配置"
    with st.container(key="resume_route"):
        summary, action = st.columns([3, 1], gap="small", vertical_alignment="center")
        summary.markdown(f'<div class="resume-line"><span>{html.escape(plan["label"])}</span><strong>{html.escape(label)}</strong></div>', unsafe_allow_html=True)
        action.button("看升級路線", key="saved_route", on_click=open_tool, width="stretch")


def render_shortcuts():
    with st.container(key="fast_read"):
        st.markdown('<div class="tactic-header"><strong>常用工具</strong><span>直接查表或試算</span></div>', unsafe_allow_html=True)
        routes = (("tech", "諧振換位", "twin-tech-milestones"),
                  ("gear", "神鑄材料", "ss-material-recipes"),
                  ("collection", "典藏館升星", "collection-hall"),
                  ("pet", "收藏或寵物", "upgrade-roadmap"))
        for offset in (0, 2):
            for col, (icon, title, slug) in zip(st.columns(2, gap="small"), routes[offset:offset+2]):
                with col, st.container(key="shortcut_" + icon):
                    st.button(title, key="read_" + slug, on_click=open_shortcut, args=(slug,), width="stretch")
        box, catalog = st.columns(2, gap="small")
        box.button("自選箱怎麼選 →", key="start_box", on_click=open_guide, args=("red-choice-box",), width="stretch")
        catalog.button("收藏品圖鑑 →", key="quick_catalog", on_click=open_collectible_catalog, width="stretch")


def render_home(legacy: list[dict]) -> None:
    guides = content.all_guides(legacy)
    selected = st.session_state.get("home_topic", "全部")
    if selected not in ("全部", *content.CATEGORIES):
        selected = st.session_state["home_topic"] = "全部"
    detailed_count = sum(not guide.get("reference_only") and
                         (selected == "全部" or guide["category"] == selected) for guide in guides)
    with st.container(key="guide_search_panel"):
        searching = bool(st.session_state.get('home_guide_search', '').strip())
        with st.container(key="short_scene" if searching or selected!="全部" else "full_scene"):
            st.markdown(flight_scene_markup(selected, detailed_count), unsafe_allow_html=True)
        query = st.text_input("搜尋攻略", placeholder="搜角色、裝備、收藏品或諧振", max_chars=160,
                              key="home_guide_search", icon=":material/search:", label_visibility="collapsed")
    if searching or selected != "全部":
        category = topic_picker()
    else:
        category = selected
    if searching:
        with st.container(key="guide_search_results"):
            render_results(guides, query, category, "home_search")
        return
    if category == "全部":
        from battle_plan import render_tactics
        from screenshot_ui import launch
        from gift_ui import open_handoff, render_priority
        with st.container(key="field_actions"):
            with st.container(key="scan_and_gifts"):
                scan, gifts, catalog, mobile = st.columns(4, gap="small")
                with scan:
                    launch(compact=True)
                with gifts:
                    gift_button()
                catalog.button("收藏圖鑑", key="launch_catalog", on_click=open_collectible_catalog, width="stretch")
                mobile.button("手機接續", key="launch_handoff",
                              on_click=open_handoff, width="stretch")
            render_priority()
        if saved := st.session_state.get("player_profile"):
            render_saved_route(saved)
        with st.container(key="mission_layout"):
            play, tools = st.columns([1.35, 1], gap="small")
            with play:
                render_tactics(guides)
            with tools:
                with st.container(key="event_highlight"):
                    home_brief()
                render_shortcuts()
        st.markdown('<div class="tactic-header"><strong>按系統找攻略</strong></div>', unsafe_allow_html=True)
        topic_picker()
        from live_events import render_updates
        render_updates()
        recent = [content.get_guide(slug, guides) for slug in st.session_state.get("recent_guides", [])]
        if recent:
            with st.expander("最近讀過 · 本次連線"):
                for item in recent:
                    if item:
                        article_button(item, "recent", "再看 · " + item["title"])
        from quick_ui import decision_desk
        with st.expander('常見養成問題'):
            decision_desk("home")
            render_quick_queries()
        with st.expander('近期更新'):
            render_featured(guides)
        with st.expander('完整攻略目錄'):
            render_library_brief(guides)
            with st.container(key="flight_topic_preview"):
                render_directory(guides, category, "home")
    else:
        if category == "活動玩法":
            gift_button()
            from live_events import render_updates
            render_updates()
        with st.container(key="flight_topic_preview"):
            render_directory(guides, category, "home")


def render_directory(guides: list[dict], category: str, prefix: str) -> None:
    """Show two readable entries per shelf; the rest are a deliberate expansion."""
    core = [g for g in guides if not g.get("reference_only")]
    st.markdown('<div class="guide-results-head"><h2>攻略目錄</h2><span>按系統分類</span></div>', unsafe_allow_html=True)
    categories = content.CATEGORIES if category == "全部" else (category,)
    with st.container(key="guide_directory"):
        # Build rows in reading order: phone stacking must not reorder 1,3,5,2,4,6.
        for row_start in range(0, len(categories), 2):
            columns = st.columns(min(2, len(categories)-row_start), gap="medium")
            for offset, topic in enumerate(categories[row_start:row_start + 2]):
                index = row_start + offset
                entries = [g for g in core if g["category"] == topic]
                entries.sort(key=lambda g: {"active":0, "exchange":1, "upcoming":2, "ended":4}.get(g.get("phase",{}).get("state"),3))
                references = [g for g in guides if g.get("reference_only") and g["category"] == topic]
                with columns[offset]:
                    count = f"{len(entries)} 篇詳解" if entries else f"{len(references)} 篇來源摘要"
                    artwork, description = TOPIC_ART.get(topic, ("book", "門檻與判斷詳解"))
                    with st.container(key=f"topic_cover_{index}"):
                        st.markdown(f'<div class="topic-heading" data-ui-region="topic-{index}" data-ui-motion="true"><span class="topic-art">{guide_icon(artwork)}</span><div><h3>{html.escape(topic)}</h3><p>{html.escape(description)}</p></div><span class="topic-count">{count}</span></div>', unsafe_allow_html=True)
                        shown = entries if category != "全部" else entries[:2]
                        for guide in shown:
                            with st.container(key=f"directory_{prefix}_{guide['slug']}"):
                                article_button(guide, prefix)
                                if category != "全部":
                                    st.caption(preview(guide)[0])
                        rest = entries[len(shown):]
                        if rest or not entries:
                            with st.expander(f"瀏覽{topic} · 另{len(rest)}篇" if entries else f"瀏覽{topic}來源", expanded=not entries):
                                if not entries:
                                    st.caption("目前收錄外部來源摘要，尚無本站門檻詳解。")
                                    st.button(f"查{topic}來源 →", key=f"directory_sources_{prefix}_{topic}",
                                              on_click=open_index, args=(topic,), width="stretch")
                                for guide in rest:
                                    with st.container(key=f"directory_{prefix}_{guide['slug']}"):
                                        article_button(guide, prefix)
                                        st.caption(preview(guide)[0])
    st.caption("歷史文章、外部來源與配裝參考：攻略索引。")


def render_index(legacy: list[dict]) -> None:
    guides = content.all_guides(legacy)
    search, topic = st.columns([2, 1])
    with search:
        query = st.text_input("搜尋本站攻略", placeholder="標題、角色、裝備或內文關鍵字", max_chars=160, key="guide_query")
    with topic:
        category = st.selectbox("攻略分類", ("全部", *content.CATEGORIES), key="guide_topic")
    if not query.strip() and category == "全部":
        render_directory(guides, category, "index")
        render_library_brief(guides)
        references = [guide for guide in guides if guide.get("reference_only")]
        if references:
            with st.expander(f"來源摘要與歷史資料（{len(references)}）"):
                for guide in references:
                    guide_row(guide, "index")
    else:
        render_results(guides, query, category, "index")


def table_markup(columns: list[str], rows: list[list[str]]) -> str:
    head = "".join(f'<th scope="col">{html.escape(cell)}</th>' for cell in columns)
    stacked = len(columns) >= 4 or len(columns) == 3 and any(len(str(cell)) > 25 for row in rows for cell in row)
    def cells(row):
        for i, cell in enumerate(row):
            label = f' data-field="{html.escape(columns[i])}"' if stacked else ""
            yield f'<td{label}>{html.escape(str(cell))}</td>'
    body = "".join("<tr>" + "".join(cells(row)) + "</tr>" for row in rows)
    compact_key = len(columns) == 2 and all(len(str(row[0])) <= 7 for row in rows if row)
    layout = " reading-rows" if stacked else " short-keys" if compact_key else ""
    return f'<div class="guide-table-scroll{layout}" role="region" aria-label="攻略門檻表" tabindex="0"><table class="guide-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def render_quick_decision(guide: dict) -> None:
    decisions = guide.get("decisions", [])
    if not decisions:
        return
    selected = st.selectbox("選擇目前狀況", [decision["condition"] for decision in decisions],
                            index=None, placeholder="選擇符合目前配置的條件", key=f"guide_scenario_{guide['slug']}")
    if selected is None:
        return
    decision = next(item for item in decisions if item["condition"] == selected)
    st.markdown(f'''<section class="scenario-answer" aria-label="目前情境建議">
        <h3>{html.escape(decision['action'])}</h3><p><b>投入與效果：</b>{html.escape(decision['cost'])}</p>
        <p><b>停在這裡：</b>{html.escape(decision['stop'])}</p></section>''', unsafe_allow_html=True)


def render_guild_budget(prefix: str = "guild") -> None:
    st.markdown("### 公會買券預算")
    st.caption("先保留公會商店固定物資的成本，再算可用幣。單券價格與購買上限照本期遊戲填；寶鑽是隨機產出，不用每券固定進度的補鑽公式。")
    left, right = st.columns(2)
    with left:
        coins = st.number_input("目前公會幣", min_value=0, value=None, key=f"{prefix}_coins")
        price = st.number_input("本期每張探索券公會幣價格", min_value=1, value=None, key=f"{prefix}_price")
    with right:
        reserve = st.number_input("保留給公會商店固定物資的公會幣", min_value=0, value=None, key=f"{prefix}_reserve")
        requested = st.number_input("這次想買的探索券張數", min_value=0, value=None, key=f"{prefix}_requested")
    result = guild_ticket_budget(coins, reserve, price, requested)
    if result["state"] == "unknown":
        st.info(result["message"])
        return
    a, b = st.columns(2)
    a.metric("本次買券成本（公會幣）", f"{result['cost']:,}")
    b.metric("扣除保留額後最多可買（張）", f"{result['max_tickets']:,}")
    if result["safe"]:
        st.success("本次張數未動用保留額；是否買券仍看公會距離下一個獎勵的缺口。")
    else:
        st.warning(f"扣除保留額後還差 {result['shortfall']:,} 公會幣，先減少張數。")
    st.caption(result["message"])


def render_field_tool(slug: str) -> None:
    """Article-local checks never change player_profile or spend game resources."""
    if slug == "ss-material-recipes":
        from quick_start import ss_recipe
        with st.container(key="ss_recipe_tool"):
            st.markdown("### 直接查這一段材料")
            line=st.radio("神鑄路線",("永恆 E","破壞 V"),horizontal=True,key="ss_recipe_line")
            a,b=st.columns(2)
            current=a.selectbox("目前階級",tuple(range(5)),key="ss_recipe_current")
            target=b.selectbox("目標階級",tuple(range(current+1,6)),key=f"ss_recipe_target_{current}")
            r=ss_recipe(current,target)
            st.markdown(table_markup(["本段", "核心", "史詩材料裝備", "傳奇材料裝備", "陣營之石", "基礎素材"],
                [[f'{line} {current}→{target}',str(r['cores']),str(r['epic']),str(r['legendary']),str(r['stones']),str(r['base'])]]),unsafe_allow_html=True)
            st.caption('這是需求，不是你的剩餘庫存。材料裝備的對應種類看遊戲預覽；永恆用永恆之石，破壞用破壞之石。')
            if r['other_path_min']:st.warning('升4階前，另一線需到3階；未達前置的材料必須另外加上。')
    elif slug == "tide-haven":
        with st.popover("計算公會幣買券預算", width="stretch"):
            render_guild_budget("article_guild")
    if slug == "elaine-build":
        with st.popover("核對我的第二寵上限", width="stretch"):
            saved = st.session_state.get("player_profile", {})
            stage = st.number_input("伊狑覺醒 R", min_value=0, max_value=8,
                                    value=saved.get("awakening") if saved.get("survivor") == "伊狑" else None, key="elaine_limit_r")
            stars = st.selectbox("協同異寵實際覺醒", (None, *range(11)),
                format_func=lambda x: "尚未填寫" if x is None else "未持有" if x == 0 else
                ("黃" + str(x) if x <= 5 else "紅" + str(x - 5)), key="elaine_limit_pet")
            st.caption("依2026-09-24技能表；主寵與協同寵分開核對，不計總傷害。")
        result = elaine_pet_limit(stage, stars)
        if stage is not None:
            st.info(result["message"])
    elif slug == "mount-layout":
        with st.popover("試算後備模組屬性", width="stretch"):
            value = st.number_input("模組該項屬性（%）", min_value=0.0, max_value=10000.0,
                                    value=None, step=0.1, key="reserve_value")
            sync = st.number_input("本台後備同步率（%）", min_value=0.0, max_value=100.0,
                                   value=None, step=1.0, key="reserve_sync")
            st.caption("填遊戲數字；只計單項傳遞，不加總不同類型增傷。")
        result = reserve_stat(value, sync)
        if value is not None or sync is not None:
            st.info(result["message"])
    elif slug == "boss-testing":
        with st.popover("比較兩組同條件成績", width="stretch"):
            a = st.text_input("A配置成績（至少3場）", placeholder="100, 105, 98", max_chars=400, key="boss_a")
            b = st.text_input("B配置成績（至少3場）", placeholder="110, 102, 108", max_chars=400, key="boss_b")
            st.caption("相同首領、時間、規則與數字單位。這是描述性比較，不是統計顯著性檢定。")
        if a or b:
            try:
                result = compare_runs(a, b)
                if result["state"] == "descriptive":
                    st.markdown(table_markup(["配置", "中位數", "最低場"], [
                        ["A", f"{result['median_a']:g}", f"{result['min_a']:g}"],
                        ["B", f"{result['median_b']:g}", f"{result['min_b']:g}"]]), unsafe_allow_html=True)
                    if result["change"] is not None:
                        st.caption(f"B中位數相對A：{result['change']:+.1f}%。不是付費升級收益預測。")
                st.info(result["message"])
            except ValueError as exc:
                st.warning(str(exc))


def render_tech_tool() -> None:
    profile = st.session_state.get('player_profile', {})
    requested = st.session_state.pop('requested_tech_part', None)
    saved_parts = [part for part in TECH_ROUTES if recorded_tech_energy(profile, part) is not None]
    if requested in saved_parts:
        st.session_state['tech_route_part'] = requested
    elif 'tech_route_part' not in st.session_state and len(saved_parts) == 1:
        st.session_state['tech_route_part'] = saved_parts[0]
    with st.popover('找我的下一個諧振效果', width='stretch'):
        st.caption('只選已持有且正在使用的紅品質以上雙生形態；不套用普通配件，也不改動帳號紀錄。')
        part = st.selectbox('目前使用的雙生形態', tuple(TECH_ROUTES), index=None, placeholder='選實際形態', key='tech_route_part')
        saved_energy = recorded_tech_energy(profile, part)
        # A different part or changed account reading starts a fresh scenario.
        energy_key = f'tech_route_energy_{part}_{saved_energy}'
        if energy_key not in st.session_state or (requested == part and saved_energy is not None):
            st.session_state[energy_key] = saved_energy
        energy = st.number_input('這件目前的諧振能量', min_value=0, max_value=1000000, value=None, key=energy_key)
        unverified = next_tech_effect(part, energy)
        confirmed_key = f'tech_route_verified_{part}_{energy}_{unverified.get("target")}'
        if requested == part:
            st.session_state[confirmed_key] = False
        confirmed = st.checkbox('我已對照遊戲，下一檔效果與來源表一致', key=confirmed_key, disabled=not bool(unverified.get('target')))
    if saved_energy is not None:
        st.caption(f'本次配置：{part} {saved_energy:,} 能量。' + ('已帶入試算。' if energy == saved_energy else '目前顯示調整後的試算值。') + ' 試算不會改寫配置。')
    result = next_tech_effect(part, energy, confirmed)
    if result.get('target'):
        st.info(result['message'])
        st.markdown(f'''<section class="scenario-answer" aria-label="諧振操作目標">
            <h3>{html.escape(result['effect'])}</h3><p>{html.escape(result['action'])}</p>
            <p>{html.escape(result['stop'])}</p></section>''', unsafe_allow_html=True)
    else:
        st.caption(result['message'])


def render_article(slug: str, legacy: list[dict]) -> None:
    if slug == "gift-codes":
        from gift_ui import render_centre
        render_centre()
        return
    guides = content.all_guides(legacy)
    guide = content.get_guide(slug, guides)
    if guide is None:
        page_heading("找不到這篇攻略", "連結可能已變更，請返回攻略索引查找。")
        st.button("返回攻略索引", on_click=open_index, type="primary")
        return
    with st.container(key="article_actions"):
        back, mark, link = st.columns([3, 1, 1])
        origin = st.session_state.get("article_origin", {})
        route_back = {"下一步":"← 升級路線", "我的帳號":"← 我的配置", "活動":"← 活動步驟"}.get(origin.get("page"))
        back_label = route_back or ("← 搜尋結果" if origin.get("query") else "← 攻略首頁" if origin.get("page") == "攻略首頁" else "← 攻略索引")
        if "catalog" in origin:
            back_label = "← 收藏圖鑑"
        if origin.get("chat"):
            back_label = "← 回到對話"
        back.button(back_label, on_click=return_to_guides, args=(guide["category"],), width="stretch")
        pinned = slug in st.session_state.get("guide_bookmarks", [])
        mark.button("已加書籤" if pinned else "加書籤", key="article_mark", width="stretch",
                    type="primary" if pinned else "secondary", on_click=toggle_bookmark, args=(slug,))
        with link:
            with st.popover("文章連結", width="stretch"):
                st.caption("可收藏或複製此連結；連結不含個人帳號資料。")
                st.code(PUBLIC_URL + "?guide=" + quote(guide["slug"], safe=""), language=None, wrap_lines=True)
    st.markdown(article_bookmark_markup(guide["category"]), unsafe_allow_html=True)
    page_heading(guide["title"], "")
    if slug in ("christmas-gifts-2026", "major-snow-gift-2026"):
        gift_button()
    if slug == "twin-tech-milestones":
        from battle_plan import render_transfer
        with st.container(key="transfer_tool"):
            render_transfer()
    elif slug == "ss-material-recipes":
        render_field_tool(slug)
    date = f"來源更新：{guide['source_date']}" if guide["source_date"] else "來源未標發布日" if guide["sources"] else "本站方法說明"
    checked = f" · 本站核對：{guide['checked']}" if guide["checked"] else " · 既有摘要，待重新核對" if guide.get("reference_only") else " · 非官方規則／排行"
    if guide["audience"] != "想確認操作與下一個有效門檻的玩家":
        st.caption("適用：" + guide["audience"])
    st.markdown(f'<div class="article-dateline"><span>{html.escape(guide["category"])}</span>'
                f'<span>{html.escape(guide["status"])}</span><span>{html.escape(date + checked)}</span></div>', unsafe_allow_html=True)
    phase = guide.get("phase")
    if phase:
        (st.warning if phase['state']=='ended' else st.info)(phase['label']+' · '+phase['action'])
    if guide.get("has_calculator") and origin.get("page") != "活動":
        label = "查看本期階段與活動步驟" if slug in ("time-jigsaw", "beach-treasure") else "查看原期試算" if phase["state"]=="ended" else "看活動進度與獎勵 →"
        st.button(label, on_click=open_activity, args=(slug,), width="stretch", type="primary")
    article_query = origin.get("query", "") if origin.get("slug")==slug else ""
    if article_query:
        matches = content.answer_rows(guide, article_query)
        hits = [i for i,part in enumerate(guide["sections"],1) if any(row in matches for row in part.get("rows", []))]
        if hits:
            links = "".join(f'<a href="#guide-part-{i}" target="_self">{html.escape(guide["sections"][i-1]["title"])} ↓</a>' for i in hits)
            st.markdown(f'<nav class="search-jump" aria-label="直接看符合的表格">{links}</nav>', unsafe_allow_html=True)
    toc = "".join(f'<a href="#guide-part-{i}" target="_self">{i:02d} {html.escape(section["title"])}</a>' for i, section in enumerate(guide["sections"], 1))
    toc += '<a href="#guide-cautions" target="_self">適用限制</a>'
    if guide["faq"]:
        toc += '<a href="#guide-faq" target="_self">常見問題</a>'
    toc += '<a href="#guide-sources" target="_self">資料來源</a>'
    st.markdown(f'<details class="mobile-toc"><summary>本文目錄</summary><nav class="article-toc" aria-label="手機版本文目錄">{toc}</nav></details>', unsafe_allow_html=True)
    with st.container(key="guide_article_layout"):
        body, rail = st.columns([2.4, 1], gap="large")
        with body:
            if guide.get("takeaways"):
                items = "".join(f'<li>{html.escape(point)}</li>' for point in guide["takeaways"])
                heading='原期攻略重點' if phase and phase['state'] in ('exchange','ended') else '先看結論'
                st.markdown(f'<section class="article-keypoints" aria-label="攻略重點"><h2>{heading}</h2><ul>{items}</ul></section>', unsafe_allow_html=True)
            else:
                verdict = guide["verdict"]
                if slug=="twin-tech-milestones" and content.tech_query(article_query):
                    verdict = " ".join(preview(guide, article_query))
                st.markdown(f'<section class="guide-verdict"><h2>先看結論</h2><p>{html.escape(verdict)}</p></section>', unsafe_allow_html=True)
            if guide.get("game_entry"):
                st.markdown(f'''<div class="article-operating" aria-label="實際操作與停止點">
                    <div><span>遊戲入口</span><p>{html.escape(guide['game_entry'])}</p></div>
                    <div><span>本次停點</span><p>{html.escape(guide['stop'])}</p></div>
                    <div><span>完成後</span><p>{html.escape(guide['next_after'])}</p></div></div>''', unsafe_allow_html=True)
            render_quick_decision(guide)
            if slug != "ss-material-recipes":
                render_field_tool(guide["slug"])
            if guide.get("takeaways"):
                st.write(guide["verdict"])
            topic = {"umbral-soul":"pet", "xeno-assist":"pet", "ordinary-pet-skills":"pet",
                     "collectible-breakpoints":"collection", "upgrade-roadmap":"compare",
                     "collection-hall":"hall", "gear-forging":"weapon"}.get(slug)
            if topic:
                from quick_ui import FOCUS_TOPICS
                st.button(f"只核對{FOCUS_TOPICS[topic][0]} →", key="article_focus", on_click=start_comparison, args=(topic,), width="stretch", type="primary")
            if guide["resource"]:
                st.button("用我的配置排升級順序", on_click=open_tool, args=(guide["resource"],), width="stretch", type="primary")
            elif guide["slug"] == "epic-collectibles":
                st.button("查完整收藏圖鑑", on_click=open_collectible_catalog, width="stretch")
            elif guide["slug"] == "event-budget":
                st.button("開啟活動投入試算", on_click=open_tool, kwargs={"activity": True}, width="stretch", type="primary")
            elif guide["slug"] in ("upgrade-roadmap", "red-choice-box"):
                st.button("用我的配置找下一個門檻", on_click=start_comparison, args=(None,), width="stretch", type="primary")
            elif guide["slug"] == "resonance-planning":
                with st.popover("試算諧振差額", width="stretch"):
                    st.caption("門檻請查遊戲的對應配件效果；不預設普通或雙生。這裡不會修改帳號配置。")
                    current = st.number_input("目前諧振能量", min_value=0, max_value=1000000, value=None, key="resonance_current")
                    target = st.number_input("遊戲顯示的目標能量", min_value=1, max_value=1000000, value=None, key="resonance_target")
                    result = resonance_gap(current, target)
                    st.info(result["message"])
                st.button("查雙生無人機／雷電的實際效果", on_click=open_guide, args=("twin-tech-milestones",), width="stretch")
            elif guide["slug"] == "twin-tech-milestones":
                render_tech_tool()
            if guide.get("editorial_note"):
                st.caption(guide["editorial_note"])
            for index, section in enumerate(guide["sections"], 1):
                with st.container(key=f"article_part_{index}"):
                    st.markdown(f'<section id="guide-part-{index}" class="article-anchor"><h2 class="article-section"><span class="section-number">{index:02d}</span> {html.escape(section["title"])}</h2></section>', unsafe_allow_html=True)
                    if section.get("body"):
                        st.write(section["body"])
                    if section.get("rows"):
                        st.markdown(table_markup(section["columns"], section["rows"]), unsafe_allow_html=True)
                    if section.get("steps"):
                        steps = "".join(f'<li>{html.escape(step)}</li>' for step in section["steps"])
                        st.markdown(f'<ol class="article-steps">{steps}</ol>', unsafe_allow_html=True)
            st.markdown('<section id="guide-cautions" class="article-anchor"><h2 class="article-section">適用限制</h2></section>', unsafe_allow_html=True)
            st.warning(guide["caution"])
            if guide["faq"]:
                st.markdown('<section id="guide-faq" class="article-anchor"><h2 class="article-section">常見問題</h2></section>', unsafe_allow_html=True)
                for question, answer in guide["faq"]:
                    with st.expander(question):
                        st.write(answer)
            st.markdown('<section id="guide-sources" class="article-anchor"><h2 class="article-section">資料來源</h2></section>', unsafe_allow_html=True)
            st.caption(date + checked)
            for label, url in guide["sources"]:
                st.link_button(label + " ↗", url)
                source_detail = next((s for s in guide.get("source_details", []) if s["url"] == url), None)
                if source_detail and source_detail["date"]:
                    st.caption("此來源日期：" + source_detail["date"])
            if not guide["sources"]:
                st.caption("本文說明計算與排序方法。遊戲數值請對照相關來源及本次升級預覽。")
            else:
                st.caption("官方更新與社群攻略依連結標示；社群核對不等於官方認證。版本有差異時，以遊戲內資料為準。")
        with rail:
            with st.container(key="article_rail"):
                st.markdown(f'<nav class="article-toc" aria-label="本文目錄"><strong>本文目錄</strong>{toc}</nav>', unsafe_allow_html=True)
    related = [content.get_guide(item, guides) for item in guide["related"]]
    if related:
        st.markdown("## 接著閱讀")
        columns = st.columns(2)
        for i, item in enumerate(related):
            if item:
                with columns[i % 2]:
                    guide_row(item, "related")
    st.button(back_label, key="article_bottom_back", on_click=return_to_guides, args=(guide["category"],), width="stretch")
