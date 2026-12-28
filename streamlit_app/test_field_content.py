import re
from collections import Counter
from datetime import date

import pytest
import guide_content as content
from field_content import FIELD_GUIDES, REVIEW_DATE
from test_decision_ui import APP, by_label
from streamlit.testing.v1 import AppTest


def test_christmas_gift_windows_are_separate_from_mitten_draws():
    from datetime import datetime
    from field_content import christmas_gift_notice
    def notice(stamp):
        return christmas_gift_notice(datetime.fromisoformat(stamp))
    assert not notice("2026-12-22T23:59:59+08:00")
    assert "24小時" not in notice("2026-12-23T23:59:59+08:00")
    assert "24小時" in notice("2026-12-23T16:00:00+00:00")
    assert "24小時" in notice("2026-12-28T23:59:59+08:00")
    assert "24小時" not in notice("2026-12-29T00:00:00+08:00")
    assert "https://activity.survivorio.com/christmas2027/index.html" in notice("2026-12-31T23:59:59+08:00")
    assert not notice("2026-12-31T16:00:00+00:00")
    guide = content.get_guide("christmas-gifts-2026", content.GUIDES)
    for stamp, state in [("2026-12-29T00:00:00+08:00", "active"), ("2027-01-01T00:00:00+08:00", "ended")]:
        article, = content.dated_guides([guide], datetime.fromisoformat(stamp))
        assert article["phase"]["state"] == state and not article["has_calculator"]
        if state == "active":
            assert "先領遊戲信箱" not in article["verdict"] and not article["phase"]["can_spend"]


def test_christmas_public_code_is_limited_and_uses_the_taiwan_cutoff():
    from datetime import datetime
    from field_content import christmas_gift_notice
    code = "ChristmasSur26"
    assert code not in christmas_gift_notice(datetime.fromisoformat("2026-12-24T19:00:03+08:00"))
    active = christmas_gift_notice(datetime.fromisoformat("2026-12-25T09:02:00+08:00"))
    assert all(t in active for t in (code, "https://gift.survivorio.com/", "每人一次", "200顆", "10張", "5把", "3,000份", "24小時"))
    guide = content.get_guide("christmas-gifts-2026", content.GUIDES)
    assert guide["checked"] == "2026-12-25"
    assert any(s["url"].endswith("2136054296664055974") for s in guide["source_details"])
    for stamp in ("2026-12-29T00:00:00+08:00","2026-12-31T15:59:59+00:00"):
        now = datetime.fromisoformat(stamp)
        article, = content.dated_guides([guide],now)
        assert code in article["verdict"] and "24小時" not in christmas_gift_notice(now)
        assert not article["has_calculator"] and not article["phase"]["can_spend"]
        for query in (code, "聖誕通用碼", "聖誕兌換碼", "聖誕禮包碼"):
            assert content.search_guides(content.GUIDES,query,now=now)[0]["slug"] == guide["slug"]
    cutoff = datetime.fromisoformat("2026-12-31T16:00:00+00:00")
    assert not christmas_gift_notice(cutoff)
    assert "已截止" in content.dated_guides([guide],cutoff)[0]["verdict"]


def test_season_53_first_zone_separates_reward_from_projection():
    guide = content.get_guide("regional-action", content.GUIDES)
    assert guide["checked"] >= "2026-12-20"
    assert any(s["url"].endswith("zone-operation-reward-upgrade-matrix-energy-guide/") for s in guide["source_details"])
    assert any("矩陣能量3顆" in row[1] for section in guide["sections"] for row in section.get("rows", []))
    assert any("四區都給3顆" in answer and "12顆" in answer for _, answer in guide["faq"])


def test_expanded_catalog_has_real_articles_in_every_system():
    counts = Counter(g['category'] for g in content.GUIDES)
    assert len(FIELD_GUIDES) >= 18
    assert set(counts) == set(content.CATEGORIES)
    assert all(count >= 2 for count in counts.values())
    stats = content.library_stats(content.GUIDES)
    assert stats['articles'] == len(content.GUIDES) and stats['tables'] >= 60
    assert stats['questions'] >= 40 and stats['review_date'] == max(g['checked'] for g in content.GUIDES if g.get('checked'))
    refs = [{'reference_only': True}]
    assert content.library_stats(content.GUIDES + refs) == stats


@pytest.mark.parametrize('guide', FIELD_GUIDES, ids=lambda g:g['slug'])
def test_new_articles_are_actionable_and_evidence_is_not_faked(guide):
    assert all(guide[key] for key in ('game_entry','stop','next_after','caution','faq','related'))
    assert len(guide['takeaways']) == 3 and len(guide['sections']) >= 3
    for related in guide['related']:
        assert content.get_guide(related, content.GUIDES), related
    for section in guide['sections']:
        assert section['title'] and (section.get('rows') or section.get('steps') or section.get('body'))
        if section.get('rows'):
            assert all(len(row) == len(section['columns']) for row in section['rows'])
    for source in guide['source_details']:
        assert source['url'] in ('https://x.com/Survivor_ioJP/status/2136779069283016951',
            'https://pbs.twimg.com/media/HaRgBcnaQAArU8U.jpg', 'https://x.com/Survivor_ioJP/status/2137141447014945031',
            'https://x.com/Survivor_ioJP/status/2136054296664055974', 'https://pbs.twimg.com/media/HaNVqEMbIAAtVeJ.jpg', 'https://activity.survivorio.com/christmas2027/index.html', 'https://x.com/Survivor_ioJP/status/2135695689132937452', 'https://x.com/Survivor_ioJP/status/2132792792556753046', 'https://x.com/Survivor_ioJP/status/2134604747428737521') or source['url'].startswith(('https://notalknote.xyz/','https://apps.apple.com/','https://play.google.com/','https://garrytools.com/','https://www.facebook.com/','https://sio-tools.exp0.dev/','https://www.sotwe.com/Survivor_ioJP?lang=en','https://pbs.twimg.com/media/HYb0p3mbUAAbQ4m.jpg','https://www.senilog.com/12851/','https://www.senilog.com/12722/','https://pbs.twimg.com/media/HY6pHVgaMAAWRnK.jpg','https://gift.survivorio.com/','https://pbs.twimg.com/media/HZEWC0caMAE0PfE.jpg','https://www.senilog.com/12737/','https://pbs.twimg.com/media/HZJiWYIboAAnjL3.jpg','https://pbs.twimg.com/media/HZJiZaObUAARewc.jpg'))
        if source['date']:
            assert date.fromisoformat(source['date']) <= date.fromisoformat(guide['checked'])
        else:
            assert source['url'].startswith('https://apps.apple.com/') or (
                source['url'] == 'https://sio-tools.exp0.dev/releases'
                and source['label'].startswith('第三方發行日曆')
            ) or (
                source['url'] in ('https://pbs.twimg.com/media/HYb0p3mbUAAbQ4m.jpg', 'https://www.sotwe.com/Survivor_ioJP?lang=en')
                and source['label'].startswith('日本官方社群')
            )
    if not guide['sources']:
        assert guide['checked'] is None and guide['status'] == '本站操作方法'


def test_new_content_is_traditional_chinese_except_search_aliases():
    for guide in FIELD_GUIDES:
        rendered = ' '.join(str(guide[k]) for k in ('title','summary','verdict','sections','takeaways','stop','next_after','faq','caution'))
        assert not re.search('协同|确认|实际|满|装齊|暂|来源|连续|决定|维持|该|与', rendered), guide['slug']


@pytest.mark.parametrize('query,slug', [
    ('金秋限時店要先做什麼','golden-autumn-store-preview'),
    ('魔法階梯要先做什麼','magic-stairs-preview'),
    ('毀滅戰甲怎麼準備','ruinous-warskitter-checklist'),
    ('矩陣小隊怎麼準備','matrix-squad-preview'),
    ('伊狑值得換嗎','elaine-build'), ('伊羚','elaine-build'),
    ('協同帶誰','synergy-vs-link'), ('哪吒和洛基','divine-fire-team'),
    ('六星還是五星','survivor-stars'), ('幽暗黃4','umbral-soul'),
    ('載具怎麼升','mount-layout'), ('模組怎麼擺','mount-modules'),
    ('載具滿星可以分解嗎','vehicle-energy-551'), ('通用零件模組','vehicle-energy-551'),
    ('釣魚怎麼玩','winter-fishing-2026'), ('魚王之證','winter-fishing-2026'),
    ('潮汐祕境打叉','tide-haven'), ('解構機','legend-deconstructor'),
    ('混沌融合之力','chaos-fusion-check'), ('打王傷害不夠','boss-testing'),
])
def test_concrete_player_questions_return_relevant_article(query, slug):
    results = content.search_guides(content.GUIDES, query)
    assert results and results[0]['slug'] == slug


def test_partial_suggestions_do_not_relabel_unknown_term_as_exact_match():
    query = '幽暗 外星不存在項目'
    assert not content.search_guides(content.GUIDES, query)
    assert any(g['slug']=='umbral-soul' for g in content.suggested_guides(content.GUIDES, query))


def test_matrix_squad_separates_store_release_from_feature_activation():
    guide = content.get_guide('matrix-squad-preview', content.GUIDES)
    assert '10月29日官方矩陣小隊活動卡已標示現已登場' in guide['summary']
    assert '成本仍須遊戲內核對' in guide['caution']
    assert any('eventid=6827054794' in url for _,url in guide['sources'])


def test_version_541_keeps_prior_release_notes_and_feature_status():
    guide = content.get_guide('version-5-4-0', content.GUIDES)
    rendered = str(guide)
    for term in ('356～360', '毀滅戰甲', '異寵化形', '冰霜戰靴', '區域行動', '月礦遠征'):
        assert term in rendered
    assert '5.4.1當時沿用5.4.0' in rendered
    assert '即將上線' in rendered and '即將開啟' in rendered
    assert any('apps.apple.com/tw/app/survivor-io/id1528941310' in url for _, url in guide['sources'])
    assert all(term in guide['caution'] for term in ('精確效果', '解鎖條件', '材料消耗'))
    schedule_rows = next(section['rows'] for section in guide['sections'] if section['title'] == '日本官方十二月行事曆')
    schedule = {feature: status for feature, status, _ in schedule_rows}
    assert schedule['異寵化形與時裝秀'] == '12月4日'
    assert schedule['冰霜戰靴異星神煉、風箏幸運棋'] == '12月10日'
    assert schedule['戰令換季及調整獎勵'] == '12月17日'
    assert schedule['聖誕幸運加倍'] == '12月22日'
    assert schedule['載具極限提升、載具通用零件模組與凜冬海域狂歡'] == '12月28日'
    assert any(url == 'https://pbs.twimg.com/media/HYb0p3mbUAAbQ4m.jpg' for _, url in guide['sources'])


def test_version_550_keeps_device_rollout_and_feature_activation_separate():
    guide = content.get_guide('version-5-5-0', content.GUIDES)
    platforms, features, _ = guide['sections']
    assert {platform: version for platform, version, _ in platforms['rows']} == {
        '安卓': '5.5.0',
        '蘋果': '5.5.0',
    }
    assert any('play.google.com/store/apps/details' in url for _, url in guide['sources'])
    assert any('apps.apple.com/tw/app/survivor-io/id1528941310' in url for _, url in guide['sources'])
    feature_status = {name: status for name, status, _ in features['rows']}
    assert feature_status['主線361～365章與對應挑戰'] == '列入5.5.0內容'
    assert '開放待確認' in feature_status['自定典藏館新套裝']
    assert '名單待公布' in feature_status['逃離行動特工輪換']
    assert '12月28日' in feature_status['載具極限提升與載具通用零件模組']
    assert '12月22日、12月28日' in feature_status['聖誕幸運加倍、凜冬海域狂歡']


def test_frozen_realm_keeps_display_window_and_play_deadline_separate():
    guide = content.get_guide('frozen-realm-preview', content.GUIDES)
    assert '官方活動卡' in guide['status']
    assert '11月28日00:00至12月4日00:00' in guide['summary']
    assert '日本官方公告換算臺灣時間12月2日23:59截止遊玩' in guide['summary']
    assert any(url.endswith('eventid=6835772068') for _, url in guide['sources'])
    budget = next(s for s in guide['sections'] if s['title'] == '本期冰鎬任務暫列')
    amounts = dict(budget['rows'])
    assert sum(int(amounts[k]) for k in ('登入', '主線', '快速巡邏', '特別行動')) == int(amounts['非開箱任務小計']) == 644
    assert int(amounts['開箱任務（開到600箱）']) + 644 == int(amounts['任務合計'].replace(',', ''))
    assert any(url.endswith('/event/missions/26426226') for _, url in guide['sources'])
    assert any('notalknote.xyz/survivor-io-frozen-realm-adventure' in url for _, url in guide['sources'])
    breakpoints = next(s['rows'] for s in guide['sections'] if s['title'].startswith('開箱試算'))
    by_chests = {row[0]: row[1:] for row in breakpoints}
    assert by_chests['380箱'][:3] == ['436', '1,085', '1,088']
    assert by_chests['400箱'][:3] == ['456', '1,105', '1,108']


def test_fashion_show_keeps_card_window_separate_from_play_and_budget():
    guide = content.get_guide('fashion-show-preview', content.GUIDES)
    dates, _, milestones, shop, _ = guide['sections']
    intervals = {name: (window, source) for name, window, source in dates['rows']}
    assert intervals['活動卡展示'][0].endswith('12月10日00:00')
    assert intervals['遊玩'] == ('12月4日00:00至12月8日23:59', '日本官方公告換算')
    assert '推算至12月10日00:00前' in intervals['徽章兌換'][0]
    totals = {chests: int(count.replace(',', '')) for chests, count, _ in milestones['rows']}
    assert totals['200箱'] == 903 and totals['400箱'] == 1103
    assert (1100 - totals['380箱']) * 60 == 1020
    assert totals['520箱'] == 1328
    assert any('3次免費換裝' in item for item in guide['takeaways'])
    offers = {name: (cost, limit) for name, cost, limit in shop['rows']}
    assert offers['覺醒水晶（一般區）'][0] == '70枚高級徽章／顆'
    assert '1,050枚' in offers['覺醒水晶（一般區）'][1]
    assert offers['覺醒水晶自選箱（頂部）'][0] == '1,250枚高級徽章／箱'
    assert '若預覽為同樣15顆' in offers['覺醒水晶自選箱（頂部）'][1]
    assert offers['寵物箱／收藏品箱鑰匙'][0] == '320枚普通徽章／把'


def test_kite_flyer_separates_dice_and_stars_from_apple_card_display():
    guide = content.get_guide('kite-flyer-board-2026', content.GUIDES)
    dates, dice, stars, _ = guide['sections']
    assert dates['rows'][0][1] == '12月10日00:00至12月16日00:00'
    assert dates['rows'][1][1] == '12月10日00:00至12月14日23:59'
    counts = dict(dice['rows'])
    assert sum(int(counts[x]) for x in ('每日登入', '主線任務', '快速巡邏', '特別行動')) == int(counts['非開箱任務合計']) == 126
    assert int(counts['非開箱任務合計']) + int(counts['初始骰子']) + int(counts['開滿600箱額外']) == 322
    assert dict(stars['rows'])['220'] == '1個神器核心自選箱'


def test_major_snow_gift_has_taiwan_end_time_and_official_redemption_link():
    guide = content.get_guide('major-snow-gift-2026', content.GUIDES)
    conditions, rewards, _ = guide['sections']
    assert dict(conditions['rows'])['序號'] == 'majorsnow26'
    assert dict(conditions['rows'])['臺灣時間'] == '2026年12月21日23:59截止'
    assert dict(rewards['rows'])['S級軍備鑰匙'] == '1'
    assert ('官方禮包兌換入口｜12月8日查核', 'https://gift.survivorio.com/') in guide['sources']


def test_xeno_form_separates_official_requirements_from_community_costs():
    guide = content.get_guide('xeno-form', content.GUIDES)
    rules, costs, effects, _ = guide['sections']
    assert '覺醒5星' in dict(rules['rows'])['開啟入口']
    assert '同種只計一隻' in dict(rules['rows'])['編隊生效']
    assert costs['rows'][-1] == ['8級', '240', '10']
    assert '本期社群實測' in costs['title']
    assert {row[0] for row in effects['rows']} == {'警長咕咕雞', '玩偶裝卡皮', '海軍噗噗豚'}
    assert any(url.endswith('eventid=6841823365') for _, url in guide['sources'])


def test_ruinous_warskitter_distinguishes_official_skill_and_community_costs():
    guide = content.get_guide('ruinous-warskitter-checklist', content.GUIDES)
    rendered = str(guide)
    for term in ('80個傳奇載具碎片', '24個零件', '30%易傷', '第三方客戶端／社群資料'):
        assert term in rendered
    _, skills, costs, _, _ = guide['sections']
    assert '日本官方公告數值' in str(skills)
    assert '30%易傷、持續5秒' in skills['rows'][0][1]
    assert '合計10秒' in skills['rows'][1][1]
    assert '第三方文章數值' in str(costs)
    assert '80個傳奇載具碎片' in costs['rows'][0][1]
    assert '武器會自動鎖定目標' in guide['summary']
    assert '12月23日00:00為卡片展示期間' in rendered
    assert any('eventid=6833864700' in url for _, url in guide['sources'])
    assert '日本官方十二月行事曆' in rendered
    assert any('notalknote.xyz/survivor-io-5-4-0-ruinous-warskitter' in url for _, url in guide['sources'])


def test_mount_layout_applies_the_active_sync_cap_after_switching():
    guide = content.get_guide('mount-layout', content.GUIDES)
    _, comparison, _ = guide['sections']
    assert comparison['rows'][0] == ['同步率上限', '100%', '最高200%，轉到主戰時套用100%上限']
    assert any('日本官方社群' in label for label, _ in guide['sources'])


def test_magic_stairs_only_uses_officially_visible_schedule_and_actions():
    guide = content.get_guide('magic-stairs-preview', content.GUIDES)
    rendered = str(guide)
    assert '11月16日00:00' in rendered and '11月22日00:00' in rendered
    assert '每日登入' in rendered and '魔法硬幣' in rendered and '尋找寶藏' in rendered
    assert '任務總量、里程碑、兌換商店、硬幣價格或獎勵數量' in guide['caution']
    assert any('eventid=6827050925' in url for _, url in guide['sources'])


def test_golden_autumn_store_recomputes_chest_breakpoints_from_mission_rows():
    guide = content.get_guide('golden-autumn-store-preview', content.GUIDES)
    rendered = str(guide)
    assert '11月22日00:00' in rendered and '11月27日00:00' in rendered
    for term in ('123', '197', '320', '360箱', '600箱', '28,800'):
        assert term in rendered
    assert '220檔不用開滿300箱與逐列任務表不符' in guide['caution']
    assert any('eventid=6835347656' in url for _, url in guide['sources'])
    assert any('garrytools.com/event/missions/14563787' in url for _, url in guide['sources'])
    assert any('notalknote.xyz/survivor-io-goldfall-grid' in url for _, url in guide['sources'])


def test_boots_guide_does_not_reuse_old_routes_as_alien_forge_data():
    guide = content.get_guide('ss-boots-check', content.GUIDES)
    official, triggers, costs, older, *_ = guide['sections']
    assert '5.4.1已開放' in guide['summary']
    assert dict(official['rows'])['解鎖門檻'] == '永恆與破壞神鑄合計至少8星'
    assert '官方' in official['title'] and '社群' in triggers['title']
    assert [row[1] for row in costs['rows'] if row[0] in ('5級', '10級', '13級')] == ['10個', '36個', '60個']
    assert '舊E／V效果' in older['title']
    assert '12級' in str(costs) and '200%' in str(costs) and '80%' in str(costs)


def test_castle_cards_separates_no_chest_tickets_from_chest_costs():
    guide = content.get_guide('castle-cards', content.GUIDES)
    rendered = str(guide)
    assert '456' in rendered and '629' in rendered and '1085' in rendered
    assert '500／600／700／800／950逐檔重算' in rendered
    assert '不是官方保證' in guide['caution']


def test_flower_workshop_separates_free_tasks_from_chest_costs():
    guide = content.get_guide('flower-workshop', content.GUIDES)
    rendered = str(guide)
    assert '11月10日00:00' in rendered and '11月16日00:00' in rendered
    assert '6827046270' in rendered and '2256' in rendered
    assert '801' in rendered and '1455' in rendered
    assert '400張' in rendered and '1211' in rendered and '2666' in rendered
    assert '50箱' in rendered and '140箱' in rendered and '250箱' in rendered and '360箱' in rendered and '540箱' in rendered
    assert '705／795／1065' in rendered
    assert 'garrytools.com/event/details/42508884' in rendered
    assert 'notalknote.xyz/survivor-io-flower-workshop' in rendered
    assert '花束出現率與約1%花束狂歡不是官方保底' in guide['caution']


def test_supreme_collectibles_keep_official_launch_separate_from_community_thresholds():
    guide = content.get_guide('supreme-collectibles', content.GUIDES)
    rendered = str(guide)
    assert '6832413409' in rendered and '官方活動卡' in rendered
    assert '失重奇點' in rendered and '終極無限源' in rendered
    assert '18件傳奇收藏品' in rendered and '第三方' in guide['caution']
    assert '3650' in rendered and '39360' in rendered


def test_dessert_pinball_separates_no_chest_tickets_from_chest_costs():
    guide = content.get_guide('dessert-pinball', content.GUIDES)
    rendered = str(guide)
    assert '11月4日00:00' in rendered and '11月10日00:00' in rendered
    assert '6827040277' in rendered and '2250' in rendered
    assert '870' in rendered and '1380' in rendered and '380箱' in rendered
    assert '1600' in rendered and '2200' in rendered and '3100' in rendered
    assert 'garrytools.com/event/details/72537364' in rendered
    assert '不把2250張任務券全算成零成本免費量' in guide['caution']


def test_home_quick_search_callback_does_not_mutate_profile():
    app = AppTest.from_file(APP).run()
    raw = {'survivor':'維納托','awakening':6,'awakening_cores':20}
    app.session_state['player_profile'] = raw.copy()
    app.button(key='quick_query_2').click().run()
    assert not app.exception and by_label(app.text_input,'搜尋攻略').value == '協同作戰'
    assert app.button(key='home_search_synergy-vs-link')
    assert app.session_state['player_profile'] == raw


def test_article_body_is_visible_and_does_not_require_section_expansion():
    app = AppTest.from_file(APP)
    app.query_params['guide'] = 'elaine-build'
    app.run()
    text='\n'.join(m.value for m in app.markdown)
    assert '<ol class="article-steps">' in text and 'R2／R3' in text
    assert '實際操作與停止點' in text
    titles={s['title'] for s in content.get_guide('elaine-build',content.GUIDES)['sections']}
    assert not any(e.label in titles for e in app.expander)
