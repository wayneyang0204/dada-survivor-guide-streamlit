from data_engine import (
    assess_event_plan,
    classify_article,
    diagnose_account,
    match_event_playbook,
    optimize_player_plan,
    rank_rewards,
    strip_html,
)


def test_strip_html_and_classification() -> None:
    assert strip_html("<p>音樂&nbsp;圓盤</p>") == "音樂 圓盤"
    assert classify_article("音樂圓盤大作戰攻略") == "活動攻略"
    assert classify_article("水上樂園大亂鬥水槍攻略") == "活動攻略"
    assert classify_article("鉛筆王國秘寶攻略") == "活動攻略"
    assert classify_article("金秋海岸釣魚攻略") == "活動攻略"
    assert classify_article("雲中塔建築吊鉤攻略") == "活動攻略"
    assert classify_article("戲院盛典觀演票折扇攻略") == "活動攻略"
    assert classify_article("劇院盛典賓果攻略") == "活動攻略"
    assert classify_article("秋日海底探險電光水母攻略") == "活動攻略"
    assert classify_article("魔法階梯硬幣怎麼拿") == "活動攻略"
    assert classify_article("5.3.0版本更新：矩陣小隊與伊狑萬聖造型") == "角色特工"
    assert classify_article("載具與模組同步率攻略") == "載具養成"
    assert classify_article("毀滅戰甲怎麼升") == "載具養成"
    assert classify_article("異寵化形功能") == "寵物系統"
    assert classify_article("新版區域行動攻略") == "關卡模式"


def test_music_event_has_complete_professional_summary() -> None:
    playbook = match_event_playbook("音樂圓盤大作戰｜麥克風與音符攻略")
    assert playbook["name"] == "音樂圓盤大作戰"
    assert playbook["target"] == 980
    assert len(playbook["summary_sections"]) == 4
    assert sum(len(section["items"]) for section in playbook["summary_sections"]) == 16


def test_soup_kitchen_uses_current_stop_line() -> None:
    playbook = match_event_playbook("煲湯廚房｜湯勺與砂鍋攻略")
    assert playbook["name"] == "煲湯廚房"
    assert playbook["target"] == 220
    assert "二十四點" in playbook["mechanic"]
    assert len(playbook["summary_sections"]) == 3


def test_water_park_uses_current_community_stop_line() -> None:
    playbook = match_event_playbook("水上樂園大亂鬥｜水槍活動")
    assert playbook["name"] == "水上樂園大亂鬥"
    assert playbook["target"] == 330
    assert "已於 9 月 15 日結束" in playbook["verdict"]
    assert "六百箱" in playbook["avoid"]
    assert "開寶箱任務" in playbook["free_hint"]


def test_pencil_kingdom_uses_current_stop_line_and_cost_caveat() -> None:
    playbook = match_event_playbook("鉛筆王國秘寶攻略")
    assert playbook["name"] == "鉛筆王國秘寶"
    assert playbook["target"] == 5250
    assert "已於 9 月 21 日結束" in playbook["verdict"]
    assert "六百個寶箱" in playbook["free_hint"]
    assert "六千六百" in playbook["avoid"]
    assert "每日排名" in playbook["avoid"]


def test_autumn_coast_has_no_unverified_target() -> None:
    playbook = match_event_playbook("金秋海岸狂歡")
    assert playbook["target"] == 0
    assert "免費魚餌總量" in playbook["free_hint"]
    assert "9/29 00:00" in playbook["period"]
    assert "已於 9 月 29 日" in playbook["verdict"]


def test_cloud_tower_uses_verified_target_and_cost_caveat() -> None:
    playbook = match_event_playbook("雲中塔活動全攻略")
    assert playbook["name"] == "雲中塔"
    assert playbook["target"] == 2350
    assert "四百八十四" in playbook["free_hint"]
    assert "開寶箱任務" in playbook["free_hint"]
    assert "10/3 23:59" in playbook["period"]
    assert "神器核心" in playbook["verdict"]
    assert "已於 10 月 3 日" in playbook["verdict"]
    assert "歷史活動" in playbook["tags"]
    assert "復刻" in playbook["steps"][0]


def test_theater_festival_separates_milestones_from_chest_cost() -> None:
    playbook = match_event_playbook("劇院盛典觀演票與折扇攻略")
    assert playbook["name"] == "戲院盛典"
    assert playbook["target"] == 240
    assert "10/5 00:00" in playbook["period"]
    assert "10/10 00:00" in playbook["period"]
    assert "歷史活動" in playbook["tags"]
    assert "三百一十六" in playbook["free_hint"]
    assert "一百九十三" in playbook["free_hint"]
    assert "六百個寶箱" in playbook["free_hint"]
    assert "已於 10 月 10 日" in playbook["verdict"]
    assert "本期已結束" in playbook["avoid"]


def test_autumn_seabed_separates_official_and_third_party_data() -> None:
    playbook = match_event_playbook("秋日海底探險電光水母攻略")
    assert playbook["name"] == "秋日海底探險"
    assert playbook["target"] == 1200
    assert "10/11 00:00" in playbook["period"]
    assert "10/16 00:00" in playbook["period"]
    assert "歷史活動" in playbook["tags"]
    assert "六百零八" in playbook["free_hint"]
    assert "三百零二" in playbook["free_hint"]
    assert "四百六十箱" in playbook["free_hint"]
    assert "已於 10 月 16 日" in playbook["verdict"]
    assert "本期已結束" in playbook["avoid"]


def test_tidemyst_haven_separates_verified_rules_from_social_numbers() -> None:
    assert classify_article("潮汐秘境全攻略") == "活動攻略"
    playbook = match_event_playbook("潮汐秘境全攻略")
    assert playbook["name"] == "潮汐祕境"
    assert playbook["target"] == 1200
    assert "雙擊" in playbook["mechanic"]
    assert "三顆" in playbook["verdict"]
    assert "遊戲內" in playbook["free_hint"]
    assert "盲目清空公會幣" in playbook["avoid"]


def test_loki_playbook_uses_post_launch_player_testing() -> None:
    playbook = match_event_playbook("神火特攻第三彈：洛基實測攻略")
    assert playbook["name"] == "神火特攻"
    assert playbook["target"] == 300
    assert "哪吒覺醒6" in playbook["verdict"]
    assert "洛基覺醒4" in playbook["verdict"]
    assert "上線前" in playbook["avoid"]


def test_reward_ranking_respects_account_stage() -> None:
    early = rank_rewards("不確定，幫我排", "尚未紅裝成套")
    assert early[0]["name"] == "S 級裝備自選箱"
    endgame = rank_rewards("神器核心", "紅裝成套、神器核心不足")
    assert endgame[0]["name"] == "神器核心自選箱"


def test_event_assessment_covers_free_and_stop_cases() -> None:
    reward = {"gem_value": 18000, "adjusted_gem_value": 18000}
    free = assess_event_plan(
        current_progress=700,
        days_remaining=3,
        free_progress_per_day=100,
        target_progress=980,
        progress_per_paid_action=1,
        gems_per_paid_action=100,
        gems_owned=50000,
        spending_style="無課／只用免費資源",
        target_reward=reward,
    )
    assert free["verdict"] == "值得追，但不用花寶石"

    reached = assess_event_plan(
        current_progress=980,
        days_remaining=3,
        free_progress_per_day=0,
        target_progress=980,
        progress_per_paid_action=1,
        gems_per_paid_action=100,
        gems_owned=50000,
        spending_style="無課／只用免費資源",
        target_reward=reward,
    )
    assert reached["verdict"] == "已達標，立刻停手"


def test_account_diagnosis_returns_mode_specific_plan() -> None:
    result = diagnose_account(
        main_stage="塔洛莎覺醒5＋暴率70%",
        chaos_stage="混沌之力9～17",
        play_mode="長場首領",
        divine_stage="只有哪吒",
    )
    assert result["phase"] == "現在先存，不要轉"
    assert result["build"] == "長場疊層配裝範例"
    assert result["next_breakpoint"] == "混沌18"
    assert len(result["priorities"]) == 3

    zone = diagnose_account(
        main_stage="塔洛莎覺醒5＋暴率70%",
        chaos_stage="混沌之力9～17",
        play_mode="區域行動",
        divine_stage="哪吒R4＋伏爾坎R4支援鏈",
    )
    assert zone["build"] == "新版區域行動參考路線"
    assert "不帶入局外裝備" in zone["mode_instruction"]


def test_account_diagnosis_covers_post_a7_character_plan() -> None:
    result = diagnose_account(
        main_stage="維納托覺醒7以上",
        chaos_stage="混沌之力18以上",
        play_mode="短場首領",
        divine_stage="哪吒R4＋伏爾坎R4支援鏈",
    )
    assert result["phase"] == "現在只做三件事"
    assert result["priorities"][0]["title"] == "覺醒核心全部拿去點維納托覺醒8"
    assert result["priorities"][0]["stop"] == "維納托覺醒8"
    assert "覺醒8" in result["priorities"][0]["detail"]
    assert "梅塔莉亞" in result["priorities"][0]["detail"]
    assert result["priorities"][1]["title"] == "神器核心全部拿去堆混沌27"
    assert "切月鐮刀" in result["priorities"][1]["detail"]
    assert result["priorities"][2]["title"] == "異世核心全部拿去點幽冥之魂覺醒5"
    assert "苦無" not in result["priorities"][1]["title"]
    assert "存到能一次完成" not in result["priorities"][0]["detail"]
    assert result["readiness"] == 100


def test_account_diagnosis_covers_late_weapon_and_systems() -> None:
    result = diagnose_account(
        main_stage="維納托覺醒7以上",
        chaos_stage="混沌之力27以上",
        play_mode="短場首領",
        divine_stage="哪吒R4＋伏爾坎R4支援鏈",
        weapon_stage="雙生槍E4V4＋異界轉化",
    )
    assert result["next_breakpoint"] == "混沌36"
    assert result["priorities"][1]["stop"] == "混沌36"
    assert result["priorities"][2]["stop"] == "幽冥之魂覺醒5"
    assert "手套" in result["priorities"][2]["detail"]
    assert "覺醒5" in result["priorities"][2]["detail"]
    assert result["gear"][0]["slot"] == "武器"
    assert result["gear"][1]["wear"].startswith("破壞者徽記")
    assert len(result["gear"]) == 6
    assert result["collectibles"][0]["name"] == "星際躍遷矩陣圖紙"
    assert result["collectibles"][0]["stop"] == "紅3"


def _optimize(**overrides):
    values = {
        "goal": "長期帳號成長",
        "account_stage": "紅裝成套、神器核心不足",
        "play_mode": "長場首領",
        "spending_style": "無課／只用免費資源",
        "risk_style": "平衡收益",
        "horizon_days": 30,
        "gems": 50000,
        "relic_cores": 4,
        "resonance_chips": 0,
        "xeno_cores": 0,
        "awakening_cores": 0,
        "daily_minutes": 30,
    }
    values.update(overrides)
    return optimize_player_plan(**values)


def test_optimizer_prefers_relic_breakpoint_for_core_limited_boss_account() -> None:
    result = _optimize()
    assert result["best"]["id"] == "relic_breakpoint"
    assert result["best"]["feasible"] is True
    assert result["spendable_gems"] == 20000


def test_optimizer_changes_to_new_zone_route_for_zone_goal() -> None:
    result = _optimize(
        goal="區域行動穩定",
        account_stage="主要裝備斷點已完成",
        play_mode="區域行動",
        horizon_days=7,
        gems=30000,
        relic_cores=0,
        daily_minutes=25,
        risk_style="穩定優先",
    )
    assert result["best"]["id"] == "zone_stability"
    assert "局內" in result["best"]["summary"] or "區域" in result["best"]["name"]
    assert "局外面板" in result["mode_protocol"]["title"]
    assert "污染必須為 0" in result["mode_protocol"]["finish"]
    assert "黑洞領主" in result["mode_protocol"]["opening"]
    assert "量子球" in result["mode_protocol"]["mid"]
    assert "3顆矩陣能量" in result["mode_protocol"]["finish"]


def test_optimizer_protects_low_resource_account_with_reserve_route() -> None:
    result = _optimize(
        goal="不確定，自動判斷",
        account_stage="尚未紅裝成套",
        play_mode="綜合養成",
        gems=10000,
        relic_cores=0,
        daily_minutes=15,
        risk_style="穩定優先",
    )
    assert result["best"]["id"] == "reserve"
    assert result["spendable_gems"] == 0


def test_optimizer_uses_ab_testing_for_near_max_account() -> None:
    result = _optimize(
        goal="不確定，自動判斷",
        account_stage="接近滿配",
        play_mode="長場首領",
        spending_style="課金／只看效率",
        gems=100000,
        relic_cores=50,
        resonance_chips=30,
        xeno_cores=30,
        awakening_cores=20,
        daily_minutes=45,
    )
    assert result["best"]["id"] == "ab_test"
    assert result["confidence"] < 80


def test_optimizer_schedule_never_exceeds_daily_budget() -> None:
    for minutes in (4, 15, 30, 60):
        result = _optimize(daily_minutes=minutes)
        assert result["schedule"]["minutes_used"] <= minutes
        assert result["schedule"]["tasks"]
        assert all(0 <= item["score"] <= 97 for item in result["ranked"])
