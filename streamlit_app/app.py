from __future__ import annotations

import html
import importlib
from datetime import datetime
from inspect import signature
from zoneinfo import ZoneInfo

import streamlit as st

# Refresh leaf helpers before importing/reloading their consumers. Cloud updates
# can leave the previous helpers cached while loading a new UI import surface.
import direction_tools as _direction_tools
import tech_routes as _tech_routes
import direction_content as _direction_content
import field_content as _field_content
import field_tools as _field_tools
import ui_art as _ui_art
import motion_theme as _motion_theme
import quick_start as _quick_start
import activity_status as _activity_status

_direction_tools = importlib.reload(_direction_tools)
_tech_routes = importlib.reload(_tech_routes)
_direction_content = importlib.reload(_direction_content)
_field_content = importlib.reload(_field_content)
_field_tools = importlib.reload(_field_tools)
_ui_art = importlib.reload(_ui_art)
_motion_theme = importlib.reload(_motion_theme)
_quick_start = importlib.reload(_quick_start)
_activity_status = importlib.reload(_activity_status)

import ui_interactions as _ui_interactions
_ui_interactions = importlib.reload(_ui_interactions)

import data_engine as _data_engine
import weekly_sources
import screenshot_facts as _screenshot_facts
if not hasattr(_screenshot_facts, "MOUNTS"):
    importlib.reload(_screenshot_facts)
import next_step as _next_step
import battle_plan as _battle_plan
import decision_ui as _decision_ui
import ui_theme as _ui_theme
import guide_content as _guide_content

_next_step = importlib.reload(_next_step)
_battle_plan = importlib.reload(_battle_plan)
import priority_intake as _priority_intake
_priority_intake = importlib.reload(_priority_intake)
import quick_ui as _quick_ui
_quick_ui = importlib.reload(_quick_ui)
_decision_ui = importlib.reload(_decision_ui)
_ui_theme = importlib.reload(_ui_theme)
_guide_content = importlib.reload(_guide_content)
import collection_preview as _collection_preview
_collection_preview = importlib.reload(_collection_preview)
import guide_ui as _guide_ui
# A running Cloud worker can keep both old shortcuts after guide_ui changes.
# Refresh stale modules before rendering either the home page or a direct link.
import gift_ui as _gift_ui
import screenshot_ui as _screenshot_ui
if not hasattr(_gift_ui, "open_handoff"):
    importlib.reload(_gift_ui)
if not hasattr(_screenshot_ui, "SCAN_FORMAT"):
    # Upgrade the scan pipeline once, keeping the OCR model cached on reruns.
    import screenshot_reader as _screenshot_reader
    import screenshot_plan as _screenshot_plan
    importlib.reload(_screenshot_reader)
    importlib.reload(_screenshot_plan)
    importlib.reload(_screenshot_ui)
elif "compact" not in signature(_screenshot_ui.launch).parameters or not hasattr(_screenshot_ui, "change_summary"):
    importlib.reload(_screenshot_ui)

_guide_ui = importlib.reload(_guide_ui)


# Streamlit Cloud can hot-reload app.py before a changed helper module. Reloading
# the helper explicitly prevents a stale module cache from hiding newly deployed
# functions during that short deployment window.
_data_engine = importlib.reload(_data_engine)
import guide_chat as _guide_chat
_guide_chat = importlib.reload(_guide_chat)
assess_event_plan = _data_engine.assess_event_plan
diagnose_account = _data_engine.diagnose_account
load_collectible_catalog = _data_engine.load_collectible_catalog
match_event_playbook = _data_engine.match_event_playbook
optimize_player_plan = _data_engine.optimize_player_plan
rank_rewards = _data_engine.rank_rewards


來源分類網址 = _data_engine.SOURCE_CATEGORY_URL

攻略資料 = [
    {"分類":"關卡活動", "標題":"凜冬海域狂歡｜釣魚、圖鑑與兌換", "日期":"2026/12/28",
     "狀態":"5.5.1｜臺灣商店活動卡與日本官方公告", "摘要":"臺灣時間12月28日至1月1日釣魚，1月2日只兌換。",
     "行動":["先領魚餌，依累計重量開海域並補魚種", "釣魚積分和魚王之證分開算，不用重量估可換份數"],
     "來源":"https://x.com/Survivor_ioJP/status/2136779069283016951"},
    {"分類":"載具養成", "標題":"載具極限提升與通用零件模組", "日期":"2026/12/28",
     "狀態":"5.5.1｜日本官方公告", "摘要":"傳奇載具滿星後解鎖極限提升，通用區依持有載具能量解鎖。",
     "行動":["先留同款碎片，極限提升完成後才分解多餘部分", "查看下一個能量節點，開啟通用區後記得裝零件"],
     "來源":"https://x.com/Survivor_ioJP/status/2137141447014945031"},
    {"分類":"關卡活動", "標題":"聖誕幸運加倍｜開箱停點與兩種票券", "日期":"2026/12/23",
     "狀態":"5.5.1｜原期已結束", "摘要":"12月27日兌換已結束。以下為別說筆記與第三方原期試算，復刻時重新核對。",
     "行動":["非開箱全滿加400箱共838隻，可達825檔核心自選箱", "520箱共998隻，另領的初始手套只算一次", "超值助力券幫人砍價，超值折價券只用於自己的付費禮包"],
     "來源":"https://apps.apple.com/tw/app/survivor-io/id1528941310?eventid=6848920481"},
    {"分類":"最新系統", "標題":"5.5.1｜戰令商店與區域行動", "日期":"2026/12/20",
     "狀態":"兩家商店已上架｜日本官方公告", "摘要":"臺灣時間12月17日00:00起，三類戰令各有代幣，區域行動特別獎勵隨賽季更新。",
     "行動":["先領區域首領獎勵，再算矩陣能量缺口", "分別核對特工、科技配件和裝備戰令的解鎖、等級與代幣", "遊戲內已購買或啟用任一當季戰令，無法使用全戰令組合包"],
     "來源":"https://x.com/Survivor_ioJP/status/2132792792556753046"},
    {"分類":"關卡活動", "標題":"多彩紐扣派對｜原期收藏兌換紀錄", "日期":"2026/12/22",
     "狀態":"5.5.1｜原期已結束", "摘要":"遊玩與兌換均已結束。",
     "行動":["第三方原期資料列每份8,400個紙袋，限換4份", "復刻時重新核對價格與限量"],
     "來源":"https://apps.apple.com/tw/app/survivor-io/id1528941310?eventid=6835351837"},
    {"分類":"最新系統", "標題":"5.5.0 更新攻略｜新章節、典藏與特工輪換", "日期":"2026/12/13",
     "狀態":"5.5.0｜版本回顧", "摘要":"5.5.1沿用5.5.0更新說明。商店列出主線361～365章、對應挑戰與自定典藏館新套裝。逃離行動賽季特工輪換另待開放。",
     "行動":["先在裝置商店更新，進遊戲後查新章節及典藏館套裝門檻", "逃離行動待當季名單公布再選養成對象", "日本官方預告12月28日載具極限提升與載具通用零件模組，完整配方以遊戲內為準"],
     "來源":"https://apps.apple.com/tw/app/survivor-io/id1528941310"},
    {"分類":"裝備養成", "標題":"冰霜戰靴異星神煉｜8星解鎖與升級停點", "日期":"2026/12/10",
     "狀態":"5.4.1｜已開放，官方門檻與社群首日數值", "摘要":"日本官方確認永恆與破壞神鑄合計至少8星可解鎖。材料為神煉核心、永恆或破壞核心及基礎科技材料。",
     "行動":["先到冰霜戰靴神鑄頁核對星數和完整配方", "日本玩家整理的5、10、13級神煉核心累計為10、36、60個", "按現役隊伍可維持的目標狀態選效果，固定其他配置測傷害"],
     "來源":"https://www.sotwe.com/Survivor_ioJP?lang=en"},
    {"分類":"關卡活動", "標題":"風箏幸運棋｜先用免費骰子，再決定追哪檔", "日期":"2026/12/09",
     "狀態":"5.4.1｜原期已結束", "摘要":"臺灣時間12月14日23:59已截止遊玩，原期骰子與星數數值供復刻核對。",
     "行動":["登入與任務先領骰子，再依走格實得星數核對累計獎勵", "第三方表列非開箱126顆加初始2顆骰子，星數受落格影響", "按帳號缺口查看150星載具碎片、220星神器核心自選及520星神煉核心"],
     "來源":"https://apps.apple.com/tw/app/survivor-io/id1528941310?eventid=6835781294"},
    {"分類":"關卡活動", "標題":"大雪禮包碼｜已截止", "日期":"2026/12/22",
     "狀態":"已截止", "摘要":"臺灣時間12月21日23:59已截止。",
     "行動":["只將已領到的寶石與鑰匙計入預算"],
     "來源":"https://gift.survivorio.com/"},
    {"分類":"特工寵物", "標題":"異寵化形｜首批三種造型與材料門檻", "日期":"2026/12/04",
     "狀態":"5.4.1｜官方確認開放，材料採本期社群實測", "摘要":"警長咕咕雞、玩偶裝卡皮、海軍噗噗豚已開放。對應異寵覺醒5星能進入化形頁，出戰或助戰才發動效果。",
     "行動":["核對現役異寵與覺醒星級", "社群實測列解鎖40片，升滿含解鎖共240片及10個異獸核心", "時裝秀換到碎片自選箱可先保留，選定投入對象再開"],
     "來源":"https://apps.apple.com/tw/app/survivor-io/id1528941310?eventid=6841823365"},
    {"分類":"關卡活動", "標題":"時裝秀｜徽章兌換與原期開箱停點", "日期":"2026/12/10",
     "狀態":"歷史活動｜遊玩與表列兌換已結束", "摘要":"時裝秀原期遊玩與表列兌換均已結束，數值供復刻時核對。",
     "行動":["復刻時先核對新一期商店倒數和可領品項", "第三方原期表列一般區15顆覺醒水晶需1,050枚高級徽章，復刻時重新比價", "已領取的化形碎片自選箱可留到選定投入對象"],
     "來源":"https://notalknote.xyz/survivor-io-fashion-show-event-pet-transmog-guide/"},
    {"分類":"關卡活動", "標題":"金秋格子鋪：220檔需開360箱，320檔需開滿600箱", "日期":"2026/11/27",
     "狀態":"歷史活動｜表列遊玩期結束", "摘要":"原期第三方表列320張金葉，其中197張綁定開到600箱。220檔需開到360箱，320檔需開滿600箱，供復刻時核對。",
     "行動":["若遊戲仍有兌換入口，按商店倒數處理剩餘玉米", "復刻時重新核對任務與里程碑，再決定箱數"],
     "來源":"https://notalknote.xyz/survivor-io-goldfall-grid-event-guide-2026/"},
    {"分類":"關卡活動", "標題":"冰雪世界探險｜原期獎勵與開箱試算", "日期":"2026/12/04",
     "狀態":"歷史活動｜表列遊玩與兌換已結束", "摘要":"原期箱數與雪花品項僅供復刻核對。",
     "行動":["復刻時先查當期遊玩與兌換倒數", "依帳號缺口比較商店品項", "用本期任務表重算開箱停點"],
     "來源":"https://notalknote.xyz/survivor-io-frozen-realm-adventure-event-guide-2026/"},
    {"分類":"載具養成", "標題":"毀滅戰甲怎麼準備｜易傷持續時間與載具換位", "日期":"2026/12/07",
     "狀態":"5.4.1查核｜官方技能與第三方成本參考", "摘要":"日本官方列破壞彈命中造成30%易傷、持續5秒，完成第2列連線可延長至10秒。別說筆記列80碎片解鎖與24個零件，請核對帳號內預覽。",
     "行動":["先核對自選箱品項、解鎖碎片與零件格", "確認現有模組可完成的連線與下一星成本", "已持有時，用相同配置與同一頭目比較易傷覆蓋與總傷害"],
     "來源":"https://www.sotwe.com/Survivor_ioJP?lang=en"},
    {"分類":"關卡活動", "標題":"魔法階梯：11月16日起先拿每日登入硬幣", "日期":"2026/11/15",
     "狀態":"官方活動預告｜完整數值待遊戲內核對", "摘要":"官方活動卡顯示台灣時間11月16日00:00至11月22日00:00，並確認每日登入可累積魔法硬幣、尋找寶藏；任務總量、里程碑與兌換表尚未公開。",
     "行動":["11月16日起每日登入，先領魔法硬幣", "看到遊戲內任務、里程碑與兌換表後再計算自然進度", "完整數值未公開前，不提前開箱、買硬幣或花寶石"],
     "來源":"https://apps.apple.com/tw/app/survivor-io/id1528941310?eventid=6827050925"},
    {"分類":"最新系統", "標題":"5.4.1｜日本官方十二月行事曆", "日期":"2026/12/02",
     "狀態":"日本官方預告｜遊戲內開放與消耗待核對", "摘要":"12月4日異寵化形與時裝秀，12月10日冰霜戰靴異星神煉，12月17日戰令換季及調整獎勵，12月28日新增載具強化及通用模組。",
     "行動":["異寵化形先看適用對象與材料", "冰霜戰靴先核對異星路線效果與完整成本", "等新戰令獎勵及載具強化成本顯示後，再決定投入"],
     "來源":"https://pbs.twimg.com/media/HYb0p3mbUAAbQ4m.jpg"},
    {"分類":"關卡活動", "標題":"鮮花手作坊：商店400張禮券與新停點", "日期":"2026/11/11",
     "狀態":"進行中｜官方時段與第三方本期數值分列", "摘要":"商店可用40,000好感度換回400張禮券。完成非開箱任務、拿預設券並換滿商店禮券後有1,211張；五個實用停點改為50、140、250、360、540箱。",
     "行動":["先拿完801張非開箱任務券並換滿商店400張", "鏡盾停50或140箱；軍備自選停250箱；高階收藏／諧振自選停360箱", "只有需要解構機才開到540箱；2,666張不是零成本免費量"],
     "來源":"https://apps.apple.com/tw/app/survivor-io/id1528941310?eventid=6827046270"},
    {"分類":"關卡活動", "標題":"甜點彈珠：1,600 神器核心自選與開箱停損", "日期":"2026/11/05",
     "狀態":"進行中｜官方時段與第三方數值分列", "摘要":"本期任務表列 2,250 張甜點券，但 1,380 張綁定開到 600 箱；不開箱只有 870 張。1,600 票是神器核心自選，2,200 票需開滿 600 箱才能超過。",
     "行動":["先領 870 張非開箱任務券", "只算預設 5 張時，開到 380 箱才超過 1,600", "不需要神器核心就不為攻略標題強追開箱"],
     "來源":"https://notalknote.xyz/survivor-io-snack-pinball-treasure-event-guide-2026/"},
    {"分類":"關卡活動", "標題":"古堡卡牌：五個里程碑與開箱停損", "日期":"2026/10/30",
     "狀態":"本期活動｜官方時段與第三方數值分列", "摘要":"第三方表列500／600票夸克刀、700票高階軍備自選、800票核心自選、950票異獸靈藥；1085張任務票中有629張綁定開到600箱。",
     "行動":["先用456張不開箱任務票估自然進度", "到500、600、700、800與950前逐檔重算", "社群稱免費不等於零成本，不直接開滿600箱"],
     "來源":"https://notalknote.xyz/survivor-io-castle-cards-event-guide-2026/"},
    {
        "分類":"關卡活動", "標題":"沙灘尋寶：820高級自選與1000解構機怎麼停", "日期":"2026/10/23",
        "狀態":"原期已結束｜復刻前重新核對",
        "摘要":"本期遊玩期已結束；原期680、820與1000鏟獎勵，以及840任務鏟、盤面返鏟率與免費達標估算，只供復刻時重新核對。",
        "行動":["現在不要再依原期里程碑投入寶石或開箱", "復刻時先核對倒數、任務表、里程碑與盤面規則", "確認規則相同後，再用自己的庫存與前段回收率計算停損"],
        "來源":"https://notalknote.xyz/survivor-io-beach-treasure-hunt-event-guide/",
    },
    {
        "分類": "關卡活動", "標題": "時光拼圖：700裝備、850核心與1000外觀停點", "日期": "2026/10/17",
        "狀態": "10月17日本期社群表｜遊戲倒數優先",
        "摘要": "長按自動消耗影集，右上道具箱可中途領；850影集表列神器核心自選。返還率是估計，開箱任務有鑰匙成本，盤面隨機核心不是第二顆保底。",
        "行動": ["領已完成任務，長按自動並中途領右上道具箱", "依缺口選700裝備或850核心；1000是外觀候選", "最後一天才核對差額，不為隨機核心強補1100～1200"],
        "來源": "https://notalknote.xyz/survivor-io-time-jigsaw-puzzle-event-guide/",
    },
    {
        "分類": "最新系統",
        "標題": "矩陣小隊官方卡已標示功能上線",
        "日期": "2026/10/29",
        "狀態": "官方卡已更新｜解鎖與成本待遊戲內核對",
        "摘要": "10月29日官方活動卡已將矩陣小隊標示為功能上線；官方沒有公開解鎖門檻、固定寶石預算或完整核心消耗。",
        "行動": ["更新後先確認矩陣小隊入口與解鎖條件", "查看完整升級預覽後，只投入到能實測收益的第一個門檻", "固定五萬寶石與推測的核心消耗不是官方需求"],
        "來源": "https://apps.apple.com/tw/app/survivor-io/id1528941310?eventid=6827054794",
    },
    {
        "分類": "關卡活動",
        "標題": "秋日海底探險原期資料：復刻前先重新核對",
        "日期": "2026/10/16",
        "狀態": "歷史活動｜已於 10/16 結束",
        "摘要": "本期已於 10 月 16 日 00:00 結束。原期任務表合計六百零八隻水母，其中三百零二隻綁定開到四百六十箱；里程碑與下潛路線只供復刻時重新核對。",
        "行動": ["現在不要再依原期里程碑投入寶石或開箱", "復刻時先核對活動倒數、任務表與獎勵是否改動", "確認規則相同後，再用自己的前段下潛效率計算停損"],
        "來源": "https://notalknote.xyz/survivor-io-autumn-sea-exploration-guide/",
    },
    {
        "分類": "關卡活動",
        "標題": "戲院盛典原期資料：復刻前先重新核對",
        "日期": "2026/10/10",
        "狀態": "歷史活動｜已於10/10結束",
        "摘要": "本期已於 10 月 10 日 00:00 結束。原期九宮格翻牌、一百八十／二百四十／三百一十五抽里程碑，以及三百一十六張任務票中一百九十三張綁定開到六百箱的成本資料，只供復刻時重新核對。",
        "行動": ["現在不要再依原期里程碑安排資源", "復刻時先核對獎勵表、任務表與返票規則是否改動", "確認規則相同後，再依帳號缺口決定是否追二百四十或三百一十五抽"],
        "來源": "https://notalknote.xyz/survivorio-theater-gala-event-guide/",
    },
    {
        "分類": "關卡活動",
        "標題": "潮汐祕境：公會反向踩地雷與補券判斷",
        "日期": "2026/10/02",
        "狀態": "官方玩法＋社群數值｜5.2.0 現行",
        "摘要": "官方合作發布確認潮汐祕境已開放：公會成員以公會幣兌換探索券，雙擊格子消耗一券；數字代表周圍八格的秘境寶鑽數。10 月 1 日社群實測記錄每期兩週、公會一千二百顆寶鑽為滿額、每人五張免費券與每券三千公會幣；精確數值需以遊戲內當期畫面覆核。",
        "行動": ["先用免費券，優先翻百分之百確定有寶鑽的格子；確定沒有寶鑽才打叉", "個人先找到至少三顆寶鑽取得週榜資格，不為前十名消耗大量公會幣", "先保留公會商店固定核心物資；只有能幫全會跨過下一個高價值門檻時才補探索券"],
        "來源": "https://notalknote.xyz/survivorio-tidemyst-haven-clan-event-guide/",
    },
    {
        "分類": "關卡活動",
        "標題": "雲中塔原期資料：復刻前先重新核對",
        "日期": "2026/10/04",
        "狀態": "歷史活動｜已於10/3結束",
        "摘要": "本期已於 10 月 3 日 23:59 結束。原期二千三百五十扇窗的神器核心自選箱、四百八十四個任務吊鉤及開箱成本資料，只供復刻時重新核對。",
        "行動": ["現在不要再依原期資料安排資源", "復刻時先確認二千三百五十扇窗獎勵與任務表是否改動", "確認規則相同後，再用自己的吊鉤平均窗戶數估算缺口"],
        "來源": "https://notalknote.xyz/survivorio-cloud-tower-event-guide/",
    },
    {
        "分類": "最新系統",
        "標題": "5.2.0：洛基、伊狑與主線 350 章更新判斷",
        "日期": "2026/10/18",
        "狀態": "上一版本｜5.2.0",
        "摘要": "5.2.0 曾新增 346～350 章、神火特工洛基與高階特工伊狑；台灣與美國蘋果商店目前皆已進入 5.3.1。公會活動「潮汐祕境」與角色實測仍可作機制參考，但版本狀態須另看最新公告。",
        "行動": ["挑戰 346～350 章前先更新到商店目前提供的最新版本", "洛基先依哪吒覺醒與寶石存量判斷，不直接取代主位", "伊狑先看雙異獸與覺醒5門檻，未成形前不重置現有主位"],
        "來源": "https://apps.apple.com/us/app/survivor-io/id1528941310",
    },
    {
        "分類": "特工寵物",
        "標題": "伊狑實測：雙異獸與月礦主位門檻",
        "日期": "2026/09/26",
        "狀態": "玩家實測｜5.2.0 現行",
        "摘要": "「別說筆記」彙整玩家測試：伊狑覺醒1開第二隻不同種類異寵；協同同步率記為100%。覺醒5透過切換保留20秒增益，但協同寵技能上限仍紅1；覺醒8才到紅5。先在月礦遠征固定配置比較，不直接取代成熟維納托。",
        "行動": ["異寵未成形：維持現有主位並保留碎片", "伊狑R5先按協同紅1上限核對，不計完整雙紅5技能", "短場與長場分開測試，再算下一個覺醒的完整材料"],
        "來源": "https://notalknote.xyz/survivorio-elaine-wild-wolf-girl-guide/",
    },
    {
        "分類": "特工寵物",
        "標題": "洛基實測：哪吒覺醒6後才值得補完整神火鏈",
        "日期": "2026/09/17",
        "狀態": "玩家實測｜5.2.0 現行",
        "摘要": "「別說筆記」彙整上線後玩家實測：洛基偏向協同支援，單獨連攜時不能自行產生神火；哪吒覺醒6搭配洛基覺醒4，才可用神火與餘燼銜接持續覆蓋。本結論取代 9 月 15 日上線前推測。",
        "行動": ["先確認哪吒神火來源與連攜槽數", "已有哪吒覺醒6：比較洛基覺醒4接力條件與實戰覆蓋", "原輪盤三百抽與免費票已屬歷史成本，不能當作現在可抽"],
        "來源": "https://notalknote.xyz/survivorio-divine-fire-3-sp-loki-guide/",
    },
    {
        "分類": "關卡活動",
        "標題": "金秋海岸狂歡：先拿魚餌，積分停損待核對",
        "日期": "2026/09/22",
        "狀態": "歷史活動｜已於9/29結束",
        "摘要": "官方蘋果商店活動卡顯示本期已於 9 月 29 日凌晨結束。原期玩法是任務取得魚餌、解鎖釣魚圖鑑，再以釣魚積分兌獎；以下只供復刻時重新核對。",
        "行動": ["復刻時先核對魚餌任務、積分門檻與活動倒數", "不要直接沿用原期的魚餌取得量或兌換表", "確認目標獎勵與所需積分後，再用活動試算判斷是否補資源"],
        "來源": "https://apps.apple.com/tw/app/survivor-io/id1528941310?eventid=6806954050",
    },
    {
        "分類": "關卡活動",
        "標題": "鉛筆王國秘寶：五千二百五十積分停損",
        "日期": "2026/09/17",
        "狀態": "歷史活動｜已於9/21結束",
        "摘要": "「別說筆記」記錄的本期活動已於 9 月 21 日結束；五千二百五十積分與重置玩法僅供復刻時重新核對。五百八十五張任務票包含開到六百個寶箱，並非完全免費。",
        "行動": ["復刻時先核對獎勵表與重置成本", "原期以五千二百五十積分為停損", "不要直接沿用原期的免費票總量與開箱需求"],
        "來源": "https://notalknote.xyz/survivorio-pencil-kingdom-treasure-guide/",
    },
    {
        "分類": "關卡活動",
        "標題": "水上樂園大亂鬥：三百三十水槍拿神器核心",
        "日期": "2026/09/11",
        "狀態": "歷史活動｜已於9/15結束",
        "摘要": "本期已於 9 月 15 日結束。保留三百三十累計水槍與開箱成本，只供復刻時重新核對，不能直接當成現行活動。",
        "行動": ["復刻時先核對獎勵表與水槍返還率", "原期停損為累計消耗三百三十水槍", "不直接沿用原期的免費量與寶石缺口"],
        "來源": "https://notalknote.xyz/survivorio-water-park-brawl-guide/",
    },
    {
        "分類": "關卡活動",
        "標題": "煲湯廚房：先守二十四點，再選二百二十或三百湯勺",
        "日期": "2026/09/05",
        "狀態": "歷史活動｜已於9/9結束",
        "摘要": "本期活動已於 9 月 9 日結束。保留單鍋二十四點上限、二百二十湯勺停損與開箱成本，只供復刻時重新核對。",
        "行動": ["每輪至少煲三次，多數鍋在十八至二十一點時立即出鍋", "二百二十湯勺約需開三百八十至四百箱，鑰匙不足就不要硬追", "三百湯勺只適合可開約五百六十箱且確定需要異世靈藥的帳號"],
        "來源": "https://notalknote.xyz/survivorio-soup-kitchen-event-guide/",
    },
    {
        "分類": "關卡活動",
        "標題": "音樂圓盤大作戰：九百八十進度停損線",
        "日期": "2026/08/30",
        "狀態": "歷史活動｜已於9/3結束",
        "摘要": "本期已於 9 月 3 日結束。來源記錄約九百張免費麥克風，盤面返還可增加累計進度，建議目標為九百八十；票數與獎勵需在復刻時重新核對。",
        "行動": ["先完成登入、每日任務與免費麥克風", "寶箱先開二百至三百箱，最後一天再補差額", "商店先換傳奇收藏品自選箱、萬能神火特工碎片與高級收藏之心"],
        "來源": "https://notalknote.xyz/survivor-io-music-disc-clash-guide/",
    },
    {
        "分類": "最新系統",
        "標題": "第53季區域一｜黑洞領主與矩陣能量",
        "日期": "2026/12/20",
        "狀態": "5.5.1｜別說筆記區域一實測",
        "摘要": "黑洞領主結算顯示3顆矩陣能量。其他區的數量尚待核對。",
        "行動": ["先試首領，缺強化再打重返地球與迷陣突圍", "科萌開盾保命，首領戰試量子球和殲滅光線", "確認未打小關獎勵是否補發"],
        "來源": "https://notalknote.xyz/survivor-io-zone-operation-reward-upgrade-matrix-energy-guide/",
    },
    {
        "分類": "特工寵物",
        "標題": "幽暗之靈：終局主戰寵物判斷",
        "日期": "2026/08/22",
        "狀態": "現行",
        "摘要": "核心是增傷效果與主人輸出，不要只比較寵物自己的面板傷害。",
        "行動": ["確認核心數量", "比較整體輸出", "轉換前保留回復配置"],
        "來源": "https://notalknote.xyz/survivor-io-umbral-soul-pet-guide-2026/",
    },
    {
        "分類": "收藏系統",
        "標題": "至寶收藏品：先確認入口，再決定是否追自選包",
        "日期": "2026/11/11",
        "狀態": "官方功能已上線｜門檻與數值採第三方核對",
        "摘要": "官方卡已宣布至寶收藏品上線；第三方資料列出失重奇點與終極無限源，社群所述18件傳奇收藏品解鎖門檻仍需以帳號畫面覆核。",
        "行動": ["先確認收藏館底部是否有至寶入口", "未解鎖就不追3,650禮券自選包", "主用雙生槍才優先評估終極無限源"],
        "來源": "https://apps.apple.com/tw/app/survivor-io/id1528941310?eventid=6832413409",
    },
    {
        "分類": "收藏系統",
        "標題": "第十期收藏品：升星與選擇箱順序",
        "日期": "2026/03/07",
        "狀態": "現行",
        "摘要": "選擇箱應先補套裝啟動缺口，再補高價值三星收藏，最後追主力技能五星。",
        "行動": ["先啟動套裝", "再補三星效果", "最後集中主力技能"],
        "來源": "https://notalknote.xyz/10th-edition-collectibles/",
    },
    {
        "分類": "收藏系統",
        "標題": "傳奇收藏解構機：重置前檢查",
        "日期": "2026/04/08",
        "狀態": "現行",
        "摘要": "解構是重新分配稀缺資源的工具，使用前必須核對套裝、共鳴與自訂典藏館。",
        "行動": ["盤點目前套裝", "算出目標斷點", "確認收益後再解構"],
        "來源": "https://notalknote.xyz/survivor-io-legend-deconstructor-explained/",
    },
    {
        "分類": "收藏系統",
        "標題": "自訂典藏館：槽位、星數與終局收益",
        "日期": "2026/03/08",
        "狀態": "現行",
        "摘要": "傳奇收藏可提供暴擊傷害、技能傷害與異常增傷；先開有效槽位再追高星。",
        "行動": ["至少放入可計分收藏", "優先傳奇星數斷點", "不要為提早開槽大量分解"],
        "來源": "https://notalknote.xyz/custom-collection/",
    },
    {
        "分類": "收藏系統",
        "標題": "收藏套裝：先看下一個效果",
        "日期": "2025/05/23",
        "狀態": "常駐",
        "摘要": "選擇箱應投給最接近啟動下一個高價值套裝效果的收藏，而不是只看稀有度。",
        "行動": ["標出未啟動套裝", "計算差幾件", "優先最近的有效斷點"],
        "來源": "https://notalknote.xyz/collectible-sets/",
    },
    {
        "分類": "科技配件",
        "標題": "科技配件總覽：三攻三防與升級路線",
        "日期": "2025/02/21",
        "狀態": "常駐",
        "摘要": "一次配置三個攻擊與三個防禦配件，資源應集中在主力配件與下一個合成斷點。",
        "行動": ["攻擊欄服務主輸出", "防禦欄補生存缺口", "不要平均升級"],
        "來源": "https://notalknote.xyz/techparts/",
    },
    {
        "分類": "科技配件",
        "標題": "科技諧振：主配件與輔助配件",
        "日期": "2024/10/31",
        "狀態": "需版本核對",
        "摘要": "保留主配件搭配低稀有度輔助配件的機制，但實際開放順序需以目前遊戲為準。",
        "行動": ["確認已開啟諧振", "輔助配件先看諧振量", "逐一比較實戰傷害"],
        "來源": "https://notalknote.xyz/tech-parts-resonance/",
    },
    {
        "分類": "科技配件",
        "標題": "雙生配件：合成前先決定模式",
        "日期": "2025/02/21",
        "狀態": "常駐",
        "摘要": "傳奇配件可進入雙生系統，合成前先確定首領、清怪或生存用途。",
        "行動": ["先選主要模式", "確認不會拆掉現役配件", "同步調整收藏與套裝"],
        "來源": "https://notalknote.xyz/twinborn-parts/",
    },
    {
        "分類": "載具養成",
        "標題": "載具與模組｜主戰、備用同步率怎麼算",
        "日期": "2026/12/07",
        "狀態": "5.4.1查核｜現行",
        "摘要": "日本官方社群說明主戰同步率上限100%，備用最高200%。備用換成主戰時會套用100%上限。",
        "行動": ["主戰看適合關卡的技能與能完成的連線", "備用用單件模組按同步率補屬性", "換車及升星前先比較兩個位置的面板與可用孔位"],
        "來源": "https://www.sotwe.com/Survivor_ioJP?lang=en",
    },
    {
        "分類": "裝備養成",
        "標題": "星鑄腰帶與扭曲腰帶：何時更換",
        "日期": "2026/03/09",
        "狀態": "現行",
        "摘要": "裝備價值取決於核心與模式；新腰帶未達斷點時，成熟舊腰帶可能更穩定。",
        "行動": ["按核心數比較", "分開測首領與區域", "達斷點前保留舊裝"],
        "來源": "https://notalknote.xyz/survivor-io-twisting-belt-vs-ss-belt-meta-guide/",
    },
    {
        "分類": "裝備養成",
        "標題": "混沌融合：終局裝備資源分配",
        "日期": "2025/04/13",
        "狀態": "常駐",
        "摘要": "把融合材料集中在能立刻跨過斷點的核心裝備，不要平均分配。",
        "行動": ["列出下一斷點", "優先主模式裝備", "保留轉換材料"],
        "來源": "https://notalknote.xyz/chaos-fusion/",
    },
    {
        "分類": "裝備養成",
        "標題": "星鑄消耗：升級前材料清單",
        "日期": "2025/04/13",
        "狀態": "常駐",
        "摘要": "先列出每階核心與材料來源，只投資能直接取得實戰效果的節點。",
        "行動": ["盤點核心存量", "記錄下一個有效節點", "保留自選箱與回退資源"],
        "來源": "https://notalknote.xyz/%e3%80%90%e5%99%a0%e5%99%a0%e7%89%b9%e6%94%bb%e3%80%91%e7%a5%9e%e9%91%84%e6%b6%88%e8%80%97/",
    },
    {
        "分類": "特工寵物",
        "標題": "特工覺醒：核心、碎片與連攜技能",
        "日期": "2026/01/24",
        "狀態": "常駐",
        "摘要": "覺醒需要角色碎片、量子碎片與覺醒核心，先完成主力再補連攜角色。",
        "行動": ["先覺醒主力", "第二順位看連攜收益", "不要把核心平均分散"],
        "來源": "https://notalknote.xyz/survivor-awakening/",
    },
    {
        "分類": "特工寵物",
        "標題": "特工同調與協同作戰",
        "日期": "2025/08/01",
        "狀態": "需版本核對",
        "摘要": "同調會統一部分基礎等級並開放協同位，解鎖條件與配置需依現行版本核對。",
        "行動": ["確認同調門檻", "按被動技能選協同", "升級前盤點精華與核心"],
        "來源": "https://notalknote.xyz/survivor-synergy-system/",
    },
    {
        "分類": "特工寵物",
        "標題": "寵物技能、覺醒與助戰配置",
        "日期": "2025/08/20",
        "狀態": "需版本核對",
        "摘要": "舊寵物排行只能當過渡參考，終局需重新比較主人增傷、助戰與新寵物。",
        "行動": ["分清主戰與助戰", "助戰技能服務主寵", "用整體傷害決定"],
        "來源": "https://notalknote.xyz/survivoriopet-system/",
    },
    {
        "分類": "特工寵物",
        "標題": "全部角色能力與取得方式",
        "日期": "2026/01/24",
        "狀態": "需版本核對",
        "摘要": "角色強度會隨覺醒與同調改變，舊排行只適合查取得與技能，不直接當終局答案。",
        "行動": ["查取得與碎片", "再看覺醒及同調", "以現行模式實測"],
        "來源": "https://notalknote.xyz/%e5%99%a0%e5%99%a0%e7%89%b9%e6%94%bb%e6%96%b0%e8%a7%92%e8%89%b2/",
    },
    {
        "分類": "關卡活動",
        "標題": "技能等級與突破合成速查",
        "日期": "2024/08/20",
        "狀態": "需版本核對",
        "摘要": "用來查主動與被動技能的突破組合；新技能仍要以當期版本確認。",
        "行動": ["開局前記住主力被動", "保留一格給必要輔助", "新技能以當期圖鑑為準"],
        "來源": "https://notalknote.xyz/%e3%80%90%e5%99%a0%e5%99%a0%e7%89%b9%e6%94%bb%e3%80%91%e6%8a%80%e8%83%bd%e7%ad%89%e7%b4%9a%e5%8f%8a%e7%aa%81%e7%a0%b4%e5%90%88%e6%88%90%e8%a1%a8/",
    },
    {
        "分類": "關卡活動",
        "標題": "第一百二十六關以後的關卡入口",
        "日期": "2024/05/18",
        "狀態": "需版本核對",
        "摘要": "舊文章適合查特定關卡地圖與怪物，裝備及技能建議應套用現行系統。",
        "行動": ["先按關卡編號搜尋", "只採地圖與怪物資訊", "配裝使用目前終局配置"],
        "來源": "https://notalknote.xyz/%e3%80%90%e5%99%a0%e5%99%a0%e7%89%b9%e6%94%bb%e3%80%91%e9%80%9a%e9%97%9c%e6%94%bb%e7%95%a5%e7%ac%ac126%e9%97%9c/",
    },
]

終局配置 = [
    {
        "名稱": "短時首領配裝範例",
        "適用": "末世反響／公會遠征／短場首領",
        "角色": "維納托覺醒7～8主位｜塔洛莎覺醒4協同保留裂傷觸發｜梅塔莉亞／楊大師覺醒1協同｜哪吒／伏爾坎支援以 R4 有效門檻核對",
        "寵物": "幽冥之魂覺醒5｜共鳴增益＋共鳴傷害",
        "武器": "雙生之槍｜永恆4、虛空4、混沌2以上、異界轉化1起",
        "裝備": ["武器｜雙生槍永恆4＋虛空4，神器核心堆混沌36", "項鍊｜現在穿破壞者徽記神鑄3，不要先換成審判項鍊", "手套｜月痕護腕雙生階，暴率沒70%才暫留虛空手套", "腰帶｜星塵腰帶雙生階，幽冥覺醒5後才點永恆3", "鞋子｜冰川戰靴雙生階，排最後", "衣服｜永虛戰甲雙生階永恆3起，短場不要穿亡者風衣"],
        "技能": ["雙生槍", "雙生無人機", "燃燒瓶", "足球", "鑽頭", "雷電"],
        "核心": "短場用 E4 起手等級與異界轉化壓縮進化；不要再用永恆1或苦無當武器終點。",
        "斷點": "雙生槍 E4V4＋異界轉化、混沌之力27切月鐮刀、基礎暴率70%以上才用月痕護腕。",
        "評分": {"清怪": 84, "首領": 100, "生存": 82},
    },
    {
        "名稱": "長場疊層配裝範例",
        "適用": "長線首領／完整疊層場景",
        "角色": "維納托覺醒7～8主位｜塔洛莎覺醒4＋梅塔莉亞／楊大師覺醒1協同",
        "寵物": "幽冥之魂覺醒5｜保護＋共鳴增益＋共鳴傷害",
        "武器": "雙生之槍｜永恆4、虛空4、異界轉化；混沌之力27／36／45",
        "裝備": ["武器｜雙生槍永恆4＋虛空4＋異界轉化", "項鍊｜現在穿破壞者徽記神鑄3，混沌36後才 A/B 審判項鍊", "手套｜月痕護腕雙生階，不要退回虛空手套", "腰帶｜星塵腰帶永恆3後才 A/B 扭曲腰帶", "鞋子｜冰川戰靴排最後", "衣服｜永虛戰甲永恆3／虛空2／混沌2"],
        "技能": ["雙生槍", "雙生無人機", "燃油桶", "量子球", "永恆鑽頭", "超級雷暴"],
        "核心": "讓混沌27、寵物共鳴與裂傷／虛弱完整疊滿；不要用短場永恆1配置硬套。",
        "斷點": "混沌27切月鐮刀起跳；18只是神罰之斧。永虛甲至少永恆3，星塵腰帶永恆3後再 A/B 腰帶。",
        "評分": {"清怪": 88, "首領": 99, "生存": 90},
    },
    {
        "名稱": "新版區域行動參考路線",
        "適用": "第53季區域一｜別說筆記5.5.1實測",
        "角色標籤": "帶入規則",
        "角色": "局外裝備與科技配件不帶入。科萌遇險時開啟電子保護。",
        "寵物標籤": "操作核心",
        "寵物": "先試黑洞領主。打不過時再打重返地球和迷陣突圍補強化。",
        "武器標籤": "主動優先",
        "武器": "普通關試足球和雷射發射器。首領戰優先選量子球、殲滅光線。",
        "裝備標籤": "被動／路線",
        "裝備": ["重返地球先跑四角再回中央", "迷陣突圍沿同一側牆找出口", "生存不足可補能量飲、浪人鎧甲或健身指南", "有餘力可從植物收集補強化"],
        "技能": ["量子球", "殲滅光線", "能量飲", "浪人鎧甲", "健身指南"],
        "核心": "首領結算先查3顆矩陣能量和1份核心自選寶箱精華。",
        "斷點": "確認普通關卡的獎勵是否補發。其他區另查當期預覽。",
        "評分": {"清怪": 94, "首領": 92, "生存": 100},
    },
]

收藏優先順序 = [
    "自選箱／收藏之心先把星際躍遷矩陣圖紙點到紅3就停",
    "接著把水動推力腳蹼點到紅3就停",
    "第三件才是暗物質傀儡，點到黃5就停",
    "追光者、混亂之劍、平均升星、先開空欄位硬塞，全部先不要",
]


def 取得完整文章庫() -> tuple[list[dict], bool]:
    rows = weekly_sources.articles()
    return rows, bool(rows)


@st.cache_data(show_spinner=False)
def 取得收藏圖鑑() -> list[dict]:
    return load_collectible_catalog()


官方版本資訊 = {
    "版本": "5.5.1",
    "查核": "2026/12/28",
    "標題": "5.5.1｜凜冬海域狂歡、載具極限提升與通用零件模組",
    "重點": [
        "凜冬海域狂歡換算臺灣時間12月28日起，1月1日23:59前用完魚餌，1月2日只兌換。重量解鎖海域，換獎看釣魚積分與魚王之證",
        "傳奇載具滿星才開極限提升。同款碎片先留給同步率提升，完成極限提升後才分解多餘碎片",
        "通用零件模組看持有載具能量。先查下一節點的差額，開啟新區後裝入零件",
        "日本官方公布限量通用碼 ChristmasSur26，臺灣時間12月31日23:59截止，每人限換一次。寶石200顆、特別行動券10張、S級軍備鑰匙5把和能量精華3,000份以實領為準",
        "日本官方公告換算臺灣時間，12月24日至28日連續登入最多五份聖誕禮。每封遊戲信件有效24小時，收到就領",
        "官方聖誕派對網頁至12月31日23:59。用手機完成一款玩具後拆信領個人碼，每個玩家編號限兌換一次",
        "聖誕幸運加倍抽獎及星星樹兌換都已結束。聖誕通用碼與網頁活動另有期限",
        "別說筆記第53季區域一實測，先試黑洞領主。首領結算顯示3顆矩陣能量，請按實領計算戰令商店差額",
        "臺灣蘋果商店12月15日上架5.5.1，安卓商店亦列5.5.1。商店更新說明沿用5.5.0",
        "商店更新說明列主線361～365章、對應挑戰及自定典藏館新套裝。先在遊戲內確認新套裝和啟用門檻",
        "逃離行動預計加入特工隨賽季輪換。確認當季可用名單後再決定養成對象",
        "日本官方確認冰霜戰靴永恆與破壞神鑄合計至少8星可開異星神煉。先看可穩定觸發的條件與完整配方",
        "12月10日日本玩家整理的5、10、13級神煉核心累計為10、36、60個，其他核心及基礎材料以遊戲內配方為準",
        "風箏幸運棋原期已於臺灣時間12月14日23:59結束，活動卡展示到12月16日00:00。骰子與星數獎勵保留在往期攻略",
        "大雪禮包碼與多彩紐扣派對兌換均已截止",
        "本期商店單買15顆覺醒水晶需1,050枚高級徽章。若頂部1,250枚自選箱預覽為同樣的15顆，單買可省200枚",
        "異寵化形首批為警長咕咕雞、玩偶裝卡皮、海軍噗噗豚。對應異寵覺醒5星可進化形頁，能力會在出戰或助戰時生效",
        "社群實測列化形解鎖40片，升滿含解鎖共240片及10個異獸核心。已領取的化形碎片自選箱可等選定異寵再開",
        "時裝秀原期遊玩及表列兌換均已結束，開箱與商店數字供復刻核對",
        "任務表列320張金葉，其中197張綁定開到600箱；不開箱任務只有123張",
        "加預設3張與文章所述免費禮包1張後，220檔需開到360箱，320檔需開滿600箱",
        "420檔至少再補96張、28,800寶石；沒有領到免費禮包則差97張、29,100寶石",
        "別說筆記所述220檔不用開滿300箱與逐列任務表不符，本站採360箱重算結果",
        "新增356～360章與挑戰章節，區域行動增加新副本",
        "毀滅戰甲官方卡已標示登場並確認武器會自動鎖定目標，展示至台灣時間12月23日00:00。取得期限以遊戲內為準",
        "日本官方公布破壞彈命中造成30%易傷、持續5秒，第2列連線再延長5秒。別說筆記列80碎片與24個零件，投入前看遊戲內預覽",
        "日本官方社群說明主戰同步率上限100%，備用最高200%。備用切到主戰時套用100%上限",
        "日本官方公告臺灣時間12月17日00:00推出戰令商店及區域行動賽季特別獎勵",
        "月礦遠征增加巔峰王者分組；分組條件與獎勵差異未公開",
        "金秋格子鋪的表列遊玩期已結束；若遊戲仍有兌換入口，按商店倒數處理剩餘玉米",
        "冰雪世界探險遊玩與表列雪花兌換均已結束，原期資料可供復刻核對",
        "魔法階梯官方展示窗為11月16日00:00至11月22日00:00，先拿每日登入硬幣",
        "魔法階梯任務、里程碑與兌換表尚未公開，不先估免費量或付費停點",
    ],
}
for item in 攻略資料:
    if item['分類']=='最新系統' and '5.3.1' in item['標題']:
        item.update(標題='5.3.1：矩陣小隊官方活動卡已標示現已登場',日期='2026/10/29',
            狀態='上一版本功能｜解鎖與成本待遊戲內核對',摘要='矩陣小隊仍是現行功能；先核對遊戲入口、解鎖與升級預覽，不把它誤標成5.4.0新增。',
            行動=['查看矩陣小隊入口','核對完整升級成本','固定寶石預算不是官方需求'])


def 切換主頁面(主要: str, 次要: str | None = None) -> None:
    st.session_state["主導覽"] = 主要
    if 主要 == "養成" and 次要:
        st.session_state["養成分類"] = 次要
    if 主要 == "資料庫" and 次要:
        st.session_state["資料分類"] = 次要


def 顯示攻略卡片(item: dict) -> None:
    狀態色 = {"現行": "#176446", "常駐": "#2449d8", "需版本核對": "#805510"}.get(item["狀態"], "#606873")
    st.markdown(
        f"""
        <div class="攻略卡">
          <div class="卡片頂列">
            <span class="分類">{item['分類']}</span>
            <span class="狀態" style="color:{狀態色}">{item['狀態']}</span>
          </div>
          <h3>{item['標題']}</h3>
          <p>{item['摘要']}</p>
          <div class="更新日">資料更新：{item['日期']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.expander("查看這篇攻略的重點"):
        for action in item["行動"]:
            st.markdown(f"- {action}")
        st.link_button("核對原始文章", item["來源"], width="stretch")


def 取得活動重點(活動模型: dict) -> list[tuple[str, str]]:
    if 活動模型.get("highlights"):
        return [(str(label), str(content)) for label, content in 活動模型["highlights"]]

    目標 = int(活動模型.get("target", 0))
    單位 = str(活動模型.get("unit", "活動進度"))
    推薦進度 = f"先以 {目標:,} {單位}作為主要停損點，達標後先停手。" if 目標 > 0 else "先做完免費任務，最後一天再依獎勵價值決定是否補差額。"
    步驟 = [str(step) for step in 活動模型.get("steps", [])]
    操作順序 = " → ".join(步驟[:2]) if 步驟 else "先拿免費資源，再比較目標缺口。"
    收尾策略 = 步驟[-1] if 步驟 else str(活動模型.get("avoid", "達標後停手。"))
    return [
        ("免費資源", str(活動模型.get("free_hint", "先完成所有免費任務。"))),
        ("推薦進度", 推薦進度),
        ("操作順序", 操作順序),
        ("收尾策略", 收尾策略),
    ]


def 取得活動重點區塊(活動模型: dict) -> list[dict]:
    if 活動模型.get("summary_sections"):
        return list(活動模型["summary_sections"])
    return [
        {"title": label, "items": [("重點", content)]}
        for label, content in 取得活動重點(活動模型)
    ]


def 顯示活動重點(標題: str, 日期: str, 活動模型: dict, 狀態: str = "活動重點") -> None:
    重點區塊 = ""
    for index, section in enumerate(取得活動重點區塊(活動模型), 1):
        條目 = "".join(
            f'<li><b>{html.escape(str(label))}：</b>{html.escape(str(content))}</li>'
            for label, content in section["items"]
        )
        重點區塊 += (
            f'<article class="速覽區塊"><div class="速覽區塊標題"><span class="速覽號">{index}</span>'
            f'<strong>{html.escape(str(section["title"]))}</strong></div><ul>{條目}</ul></article>'
        )
    標籤列 = "".join(f"<span>{html.escape(str(tag))}</span>" for tag in 活動模型.get("tags", []))
    時間文字 = f"活動時間：{活動模型['period']}" if 活動模型.get("period") else f"攻略更新：{日期}"
    結論 = str(
        活動模型.get("verdict")
        or (f"先把免費進度跑完，只補到 {int(活動模型['target']):,} {活動模型['unit']}。" if int(活動模型.get("target", 0)) > 0 else "先做完免費任務，最後一天再決定是否投入。")
    )
    st.markdown(
        f"""
        <section class="重點速覽">
          <div class="速覽頂列"><span class="速覽徽章">{html.escape(狀態)}</span><span>{html.escape(時間文字)}</span></div>
          <h3>{html.escape(標題)}</h3>
          <div class="速覽標籤列">{標籤列}</div>
          <p class="速覽結論"><b>結論</b>{html.escape(結論)}</p>
          <div class="速覽清單">{重點區塊}</div>
          <p class="速覽停損"><b>停損提醒</b>{html.escape(str(活動模型['avoid']))}</p>
        </section>
        """,
        unsafe_allow_html=True,
    )


標題攻略 = _guide_content.get_guide(st.query_params.get("guide", ""), _guide_content.all_guides(攻略資料))
st.set_page_config(
    page_title=f"{標題攻略['title']}｜噠噠攻略站" if 標題攻略 else "噠噠特攻攻略站 · 養成與活動攻略",
    page_icon="🦅",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(_ui_theme.STYLE, unsafe_allow_html=True)

_guide_ui.sync_query()
st.session_state.setdefault("主導覽", "攻略首頁")
# Migrate older navigation state without carrying its conflicting recommendation pages.
if st.session_state.get("主導覽") in ("首頁", "養成"):
    st.session_state["主導覽"] = "下一步"
if pending := st.session_state.pop("pending_navigation", None):
    st.session_state["主導覽"] = pending
if st.session_state.get("資料分類") == "終局配裝":
    st.session_state["資料分類"] = "配裝參考"

with st.container(key="site_header"):
    brand, shelf, ask = st.columns([5, 1, 1], gap="small", vertical_alignment="center")
    shelf.button("收起" if st.session_state.get("shelf_open") else "書籤",
                 key="show_shelf", width="stretch", on_click=_guide_ui.toggle_shelf,
                 disabled=bool(st.session_state.get("scan_open")))
    ask.button("收起對話" if st.session_state.get("guide_chat_open") else "問攻略",
               key="ask_guide", width="stretch", on_click=_guide_chat.toggle)
brand.markdown(
    f"""
    <div class="masthead">
      <div class="masthead-brand">
        <span class="brand-mark" aria-hidden="true">{_ui_interactions.kite_markup("brand")}</span>
        <div><span class="brand-title">噠噠攻略站</span></div>
      </div>
      <div class="masthead-edition">版本 {官方版本資訊['版本']}　·　{weekly_sources.SCHEDULE}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.container(key="main_nav"):
    主頁面 = st.radio(
        "選擇功能",
        ["攻略首頁", "下一步", "我的帳號", "活動", "資料庫"],
        horizontal=True,
        label_visibility="collapsed",
        key="主導覽",
        format_func=lambda value: {"下一步": "升級路線", "我的帳號": "我的配置", "活動": "活動試算", "資料庫": "攻略索引"}.get(value, value),
        on_change=_guide_chat.change_page,
    )

_ui_interactions.render_motion()

if st.session_state.get("guide_chat_open"):
    _guide_chat.render()
elif st.session_state.get("shelf_open"):
    _guide_ui.render_shelf(攻略資料)

if st.session_state.get("scan_open"):
    頁面 = "截圖配裝"
elif 主頁面 == "活動":
    頁面 = "活動最佳解"
elif 主頁面 == "資料庫":
    if st.session_state.get("article_slug"):
        頁面 = "閱讀攻略"
    else:
        with st.container(key="index_navigation"):
            heading, section = st.columns([1, 1], vertical_alignment="center")
            with heading:
                _decision_ui.page_heading("攻略索引", "")
            頁面 = section.selectbox("要查什麼", ["本站攻略", "完整攻略庫", "收藏圖鑑", "最新文章", "配裝參考"],
                                  key="資料分類", label_visibility="collapsed")
        with st.container(key="index_shortcuts"):
            left, right = st.columns(2, gap="small")
            if 頁面 == "收藏圖鑑":
                left.button("← 攻略目錄", key="catalog_index", on_click=_guide_ui.open_index, width="stretch")
            else:
                left.button("收藏品圖鑑", key="index_catalog", on_click=_guide_ui.open_collectible_catalog, width="stretch")
            right.link_button("舊版角色圖鑑", "https://dada-survivor-guide.wayne111wrtfc.chatgpt.site/?classic=1#characters", width="stretch")
    if 頁面 == "配裝參考":
        頁面 = "終局配裝"
else:
    頁面 = 主頁面

_guide_ui.reset_reading_position(頁面)
if 頁面 == "截圖配裝":
    from screenshot_ui import render_scan
    render_scan()
elif 頁面 == "攻略首頁":
    _guide_ui.render_home(攻略資料)
elif 頁面 == "本站攻略":
    _guide_ui.render_index(攻略資料)
elif 頁面 == "閱讀攻略":
    _guide_ui.render_article(st.session_state["article_slug"], 攻略資料)
elif 頁面 == "下一步":
    _decision_ui.render_home()
elif 頁面 == "我的帳號":
    _decision_ui.render_profile()
elif 頁面 == "活動最佳解":
    with st.container(key="event_navigation"):
        heading, rewards = st.columns([3, 1], vertical_alignment="center")
        with heading:
            _decision_ui.page_heading("活動試算", "")
        with rewards:
            _guide_ui.gift_button()
    from live_events import render_updates, latest_cards, unlisted_cards
    活動判斷 = st.empty()
    render_updates()
    if unlisted_cards(latest_cards(), _data_engine.EVENT_PLAYBOOKS):
        if not st.toggle('查看已收錄活動／歷史試算', key='show_registered_events'):
            st.info('新活動的完整數值尚待收錄；先看上方官方卡，避免把下方舊活動當成新一期。')
            st.stop()
    if _activity_status.current_playbook(_data_engine.EVENT_PLAYBOOKS)['state']=='unknown':
        st.info('目前沒有已核對的遊玩或兌換時段。下方資料僅供歷史與復刻比對。')
    # The calculator must not wait for an external editorial feed to render.
    # Weekly source browsing remains under the explicit latest-articles view.
    全部文章 = [{"title": item["標題"], "date": item["日期"], "excerpt": item["摘要"],
                "link": item["來源"], "category": "活動攻略" if item["分類"] == "關卡活動" else item["分類"],
                "freshness": item["狀態"]} for item in 攻略資料]
    活動備援文章 = [
        {
            "title": "秋日海底探險歷史活動",
            "date": "2026/10/16",
            "excerpt": "本期已於 10 月 16 日 00:00 結束；原期任務、里程碑與下潛路線只供復刻時重新核對。",
            "link": "https://notalknote.xyz/survivor-io-autumn-sea-exploration-guide/",
            "category": "活動攻略",
            "freshness": "歷史活動｜來源備援",
        },
        {
            "title": "戲院盛典活動",
            "date": "2026/10/05",
            "excerpt": "官方確認活動為 10 月 5 日 00:00 至 10 月 10 日 00:00；完成任務取得觀演票並兌換折扇，再用折扇取得稀有道具。",
            "link": "https://apps.apple.com/tw/app/survivor-io/id1528941310?eventid=6815200823",
            "category": "活動攻略",
            "freshness": "歷史活動｜來源備援",
        },
        {
            "title": "潮汐祕境公會活動",
            "date": "2026/10/02",
            "excerpt": "官方合作資料確認反向踩地雷玩法；精確票價、免費券與一千二百顆滿額屬社群實測，需以遊戲內本期畫面覆核。",
            "link": "https://www.gaoshouyou.com/zhuanqu/987980.html",
            "category": "活動攻略",
            "freshness": "官方玩法＋社群數值｜來源備援",
        },
        {
            "title": "雲中塔活動",
            "date": "2026/10/04",
            "excerpt": "本期已於 10 月 3 日 23:59 結束；原期任務、吊鉤與窗戶資料只供復刻時重新核對。",
            "link": "https://www.facebook.com/SurvivorHabbyTW/posts/pfbid0MZYbN8wxTDBqQC9nqXZXJXj8spCn65aAdoMLZiiCcHyc53BipMvdExCbg9YK6jX4l",
            "category": "活動攻略",
            "freshness": "歷史活動｜來源備援",
        },
    ]
    活動文章 = [item for item in 全部文章
            if item["category"] == "活動攻略" and item["link"] != "https://gift.survivorio.com/"]
    for 備援 in reversed(活動備援文章):
        if not any(match_event_playbook(item["title"])["name"] == match_event_playbook(備援["title"])["name"] for item in 活動文章):
            活動文章.insert(0, 備援)
    if 活動文章:
        預設活動索引 = _activity_status.preferred_event([match_event_playbook(item["title"]) for item in 活動文章]) or 0
        活動選項 = [f"{item['title'].split('｜')[0]}　·　{item['date']}" for item in 活動文章[:40]]
        if len(set(活動選項)) != len(活動選項):
            活動選項 = [f"{item['title']}　·　{item['date']}" for item in 活動文章[:40]]
        if requested:=st.session_state.pop('requested_activity',None):
            choice=next((label for label,item in zip(活動選項,活動文章) if match_event_playbook(item['title']).get('guide_slug')==requested),None)
            if choice:st.session_state['activity_selection']=choice
        with st.expander("切換活動或查看歷史試算"):
            活動標籤 = st.selectbox("來源文章中的近期／歷史活動", 活動選項, index=min(預設活動索引, len(活動選項) - 1),key='activity_selection')
        已選活動 = 活動文章[活動選項.index(活動標籤)]
    else:
        已選活動 = {
            "title": "目前活動（手動輸入）",
            "date": datetime.now(ZoneInfo("Asia/Taipei")).strftime("%Y/%m/%d"),
            "excerpt": "來源暫時無法連線，仍可使用下方通用試算。",
            "link": 來源分類網址,
            "freshness": "待核對",
        }
    活動模型 = match_event_playbook(已選活動["title"])
    活動階段 = _activity_status.event_phase(活動模型)
    原期排程 = _field_tools.event_window(活動模型.get("starts_at"), 活動模型.get("ends_at"),source=活動模型.get("schedule_source","official"))
    歷史試算已確認 = True
    if 活動階段['state'] != 'exchange' and (原期排程["state"] == "ended" or "歷史活動" in 活動模型.get("tags", [])):
        st.warning(原期排程["label"] if 原期排程["state"] == "ended" else "原期已結束，以下數字只供復刻核對或歷史試算。")
        歷史試算已確認 = st.checkbox("我正在核對復刻或做歷史試算，不是依原期排程投入", key=f"historical_event_confirmed_{活動模型['name']}")
    活動欄位範圍 = 已選活動['date']+'|'+已選活動['title']+'|'+活動模型.get('starts_at','undated')
    獎勵節點 = dict(活動模型.get("milestones", ()))
    快查開啟 = False
    活動結論 = 活動階段['action'] if 活動階段['state'] in ('ended','exchange','upcoming') else str(活動模型.get("verdict") or "先做完免費任務，最後一天再決定是否投入。")
    階段標題 = 活動模型['name']+' · '+活動階段['label']
    if 活動階段['state']=='active':
        階段標題 = 活動模型['name']+' · 至 '+活動階段['ends']+'（台灣）'
    活動判斷.markdown(f'<div class="event-verdict"><strong>{html.escape(階段標題)}</strong><p>{html.escape(活動結論)}</p></div>', unsafe_allow_html=True)
    if 獎勵節點 and 活動階段['state']=='active':
        快查開啟 = st.toggle("只填星數，看各檔還差多少", key=f"quick_gap_{活動欄位範圍}")
        if 快查開啟:
            目前進度 = st.number_input("目前活動進度", min_value=0, value=None, step=1, key=f"event_current_{活動欄位範圍}", placeholder="填已入帳的星數，非骰子數")
            if 目前進度 is not None:
                下個節點 = next((n for n in 獎勵節點 if n>目前進度), None)
                st.write(f"下一個已收錄獎勵是{獎勵節點[下個節點]}，還差 **{下個節點-目前進度} 星**。" if 下個節點 else "已達本站列出的最高檔，先領完獎勵。")
            st.markdown(_guide_ui.table_markup(["星數", "獎勵", "進度"], [[str(n), prize, "待填" if 目前進度 is None else "已達標" if 目前進度>=n else f"差 {n-目前進度} 星"] for n,prize in 獎勵節點.items()]), unsafe_allow_html=True)
            st.caption("第三方表列重點檔位。落格決定星數，不能直接換算成固定骰子或開箱數。")
    if (活動模型.get("guide_slug") == "christmas-lucky-2026"
            and 活動階段["state"] == "active"
            and st.toggle("試算開局星數、直開與開箱差額", key="christmas26_toggle")):
        st.caption("只查抽數就填開局星數。查開箱停點時，先領已完成的任務，再填已用量和背包餘額，包含實際領到的初始手套。")
        星欄, 用量欄, 餘額欄 = st.columns(3)
        星數 = 星欄.number_input("開局星數", min_value=0, value=None, step=1, key="christmas26_stars")
        已用 = 用量欄.number_input("累計消耗手套", min_value=0, value=None, step=1, key="christmas26_used")
        剩餘 = 餘額欄.number_input("剩餘手套", min_value=0, value=None, step=1, key="christmas26_left")
        結果 = _data_engine.christmas_draws(星數, 已用, 剩餘)
        if 星數 is not None:
            st.write(f"本輪結束後可抽 **{結果['draws']} 次**。" if 結果["draws"] else "開局未滿3顆星，這輪不觸發額外抽獎。")
        if 已用 is not None and 剩餘 is not None:
            if 結果["unlock_gap"]:
                st.write(f"還要消耗 {結果['unlock_gap']} 隻手套才解鎖直開，解鎖後另需15隻。")
            elif 結果["direct_gap"]:
                st.write(f"直開已解鎖，手上還差 {結果['direct_gap']} 隻手套才能直開10抽。")
            else:
                st.write(f"已可另付15隻手套直開10抽，直開一次後剩 {剩餘 - 15} 隻。")
            已開 = st.number_input("任務認列的開箱次數", min_value=0, value=None, step=1, key="christmas26_chests")
            目標檔 = st.selectbox("手套消耗目標", list(_data_engine.CHRISTMAS_REWARDS), index=None,
                               format_func=lambda n: f"{n:,} 隻｜{_data_engine.CHRISTMAS_REWARDS[n]}", key="christmas26_reward")
            if 已開 is not None and 目標檔 is not None:
                方案 = _data_engine.christmas_target(已用, 剩餘, 已開, 目標檔)
                if not 方案["gap"]:
                    st.write("已達標，先領獎。" if 已用 >= 目標檔 else f"手上已足夠，再用 {目標檔 - 已用} 隻即可領獎，無須加開寶箱。")
                else:
                    st.write(f"用完現有手套還差 **{方案['gap']:,} 隻**。若全靠加購，表列成本為 {方案['gems']:,} 寶石。")
                    if 方案["stop"] is not None:
                        st.write(f"只靠開箱任務，還要開 {方案['stop'] - 已開} 箱，累計到 {方案['stop']} 箱。")
                    else:
                        st.write(f"即使領完剩下的開箱任務，仍差 {方案['after_max']:,} 隻。先查還有哪些免費任務。")
            st.caption("依5.5.1第三方任務表估算。每隻80寶石，未計未來免費任務、額外贈送與開箱成本。領到新手套後重算。")
    if (活動模型.get("guide_slug") == "christmas-lucky-2026"
            and 活動階段["state"] in ("active", "exchange")
            and st.toggle("試算星星樹兌換", key="christmas26_shop")):
        st.caption("依5.5.1第三方商店表、別說筆記與日本玩家實測。只填還要換的份數，先確認剩餘限量。")
        st.write("**幫別人砍價抽輪盤**用超值助力券。每天登入送2張，先用已領的，有人求助再換。")
        計畫購買 = st.checkbox("我打算購買自己的特賣禮包，試算超值折價券", key="christmas26_paid")
        if 計畫購買:
            st.caption("先看好友助力後還缺幾張。若差2張，換2張共需1,100棵。更換禮包前請留意助力會重置。")
        else:
            st.caption("已略過付費禮包專用的超值折價券。")
        持有樹 = st.number_input("持有星星樹", min_value=0, value=None, step=1, key="christmas26_trees")
        總價 = 0
        for 項目, (單價, 限量) in _data_engine.CHRISTMAS_SHOP.items():
            if 項目 == "超值折價券" and not 計畫購買:
                continue
            份數 = st.number_input(f"{項目}｜每份 {單價:,} 棵，限 {限量} 份", min_value=0, max_value=限量,
                                  value=0, step=1, key=f"christmas26_qty_{項目}")
            總價 += 單價 * 份數
        st.write(f"所選合計 **{總價:,} 棵**。")
        if 持有樹 is not None and 總價:
            st.write(f"還差 **{總價 - 持有樹:,} 棵**。" if 持有樹 < 總價 else f"兌換後可剩 **{持有樹 - 總價:,} 棵**。")
    if (活動模型.get("guide_slug") == "winter-fishing-2026"
            and 活動階段["state"] in ("active", "exchange")
            and st.toggle("算釣魚積分或魚王之證還差多少", key="winter26_shop")):
        st.caption("看兌換頁的代幣圖示和剩餘限量。請填可用餘額，不填累計重量。")
        for 代幣, 前綴 in (("釣魚積分", "winter26_points"), ("魚王之證", "winter26_tokens")):
            st.markdown(f"**{代幣}**")
            餘額欄, 單價欄, 份數欄 = st.columns(3)
            餘額 = 餘額欄.number_input("剩餘" + 代幣, min_value=0, value=None, step=1, key=前綴+"_left")
            單價 = 單價欄.number_input("每份所需", min_value=1, value=None, step=1, key=前綴+"_price")
            份數 = 份數欄.number_input("想換幾份", min_value=1, value=1, step=1, key=前綴+"_count")
            if 餘額 is not None and 單價 is not None:
                差額 = 單價 * 份數 - 餘額
                if 差額 > 0:
                    st.write(f"{代幣}還差 **{差額:,}**，按餘額最多換 **{餘額 // 單價:,} 份**。")
                else:
                    st.write(f"換完 {份數:,} 份，{代幣}剩 **{-差額:,}**。")
    if 活動模型.get('guide_slug'):
        連結標題 = "查時光拼圖完整里程碑與兌換表 →" if 活動模型["name"]=="時光拼圖" else "查原期攻略 →" if 活動階段["state"]=="ended" else "查本期完整重點 →"
        st.button(連結標題, on_click=_guide_ui.open_guide, args=(活動模型['guide_slug'],), width="stretch")
    st.markdown("### 現在照這個順序做")
    if 活動階段["state"] not in ("ended", "unknown"):
        本期行動 = _activity_status.current_playbook([活動模型]) if 活動模型.get('guide_slug') else None
        for index, step in enumerate([text for _,text in 本期行動['steps']] if 本期行動 else 活動模型['steps'],1):
            st.markdown(f"{index}. {step}")
    else:
        st.caption("先核對遊戲內活動名稱、倒數與本期獎勵。以下僅供歷史或復刻比對。")
    if 活動階段["state"]=="active":
        st.caption(活動階段["action"])
    with st.expander("活動規則與獎勵重點"):
        顯示活動重點(
            str(已選活動["title"]),
            str(已選活動["date"]),
            活動模型,
            f"{已選活動.get('freshness', '待核對')} · 參考攻略",
        )
        st.link_button("核對活動來源 ↗", 已選活動["link"])

    with st.expander("展開詳細玩法與判斷依據"):
        st.markdown(f"**核心機制：** {活動模型['mechanic']}")
        for index, step in enumerate(活動模型["steps"], 1):
            st.markdown(f"{index}. {step}")
        st.markdown(f"**免費資源依據：** {活動模型['free_hint']}")
        st.markdown(f"**停損提醒：** {活動模型['avoid']}")

    if 活動模型["name"] == "潮汐祕境":
        _guide_ui.render_guild_budget("activity_guild")
        st.stop()

    if 活動階段['state'] in ('exchange','upcoming','ended'):
        if not st.toggle("進行歷史／假設試算",key=f"event_simulation_{活動模型['name']}"):
            st.caption("本階段不提供現行補鑽建議；需核對復刻或做假設比較時才展開。")
            st.stop()
        if 活動階段['state'] in ('exchange','upcoming'):
            歷史試算已確認 = st.checkbox("我正在核對復刻或做歷史試算，不是依原期排程投入",key=f"historical_event_confirmed_{活動模型['name']}")

    if not st.toggle("展開寶石成本試算",key=f"event_advanced_{活動欄位範圍}"):
        st.caption("只查玩法不需要填資料。要估補鑽成本時，再展開試算。")
        st.stop()

    if 活動模型["name"] == "秋日海底探險":
        st.info("歷史試算全部用『下潛公尺』：目前進度填原期已達深度，每日免費進度填原期預計增加的深度；一次付費進度填原期實測的一隻水母平均下潛公尺。復刻時需重新核對售價與產量。")
    elif 活動模型["name"] == "凜冬海域狂歡":
        st.info("成本試算只用釣魚積分。魚重、魚餌和魚王之證不能當作積分。每餌產量有波動，估算不保證能達標。")
    elif 活動模型["name"] == "聖誕幸運加倍":
        st.info("試算手套累計獎勵時，各欄都填手套數量。星星樹要看實際入帳，請分開記。")
    elif 活動模型["name"] == "風箏幸運棋":
        st.info("進度欄一律填星數。免費骰子先實際走格，再用實得星數估算後續進度。落格與獎勵有變動，請以當局結果重算。")

    st.markdown('<div class="workflow-strip" aria-label="活動試算流程"><span class="active">1 選目標</span><span>2 填進度</span><span>3 看補鑽成本</span></div>', unsafe_allow_html=True)
    st.markdown("### 01 / 活動目標")
    a1, a2, a3 = st.columns(3)
    with a1:
        帳號目標 = st.selectbox(
            "帳號最大缺口",
            ["不確定，幫我排", "神器核心", "異世寵物", "科技配件", "收藏品", "SP特工／覺醒", "S裝備", "載具"],
        )
    with a2:
        帳號階段 = st.selectbox("帳號階段", ["尚未紅裝成套", "紅裝成套、神器核心不足", "主要裝備斷點已完成", "接近滿配"])
    with a3:
        消費風格 = st.selectbox("消費風格", ["無課／只用免費資源", "微課／可小補寶石", "課金／只看效率"])

    獎勵排序 = rank_rewards(帳號目標, 帳號階段)
    if not 獎勵節點:
        目標獎勵名稱 = st.selectbox("想追的里程碑獎勵", [item["name"] for item in 獎勵排序])
        目標獎勵 = next(item for item in 獎勵排序 if item["name"] == 目標獎勵名稱)

    模型目標 = int(活動模型["target"])
    預設目標 = 模型目標 if 0 < 模型目標 <= 10000 else None
    if 活動模型.get("guide_slug") == "christmas-lucky-2026":
        st.caption("核心自選箱填825，異獸靈藥填1,000。先扣除可領的任務手套，再查加購價。")
    elif 模型目標 == 0:
        st.warning("本活動門檻與產量尚未核對。請填遊戲內數字；留白不當作0，也不預填假設產量。")
    st.markdown("### 02 / 免費進度")
    if 快查開啟:
        st.caption(f"沿用上方星數：{目前進度} 星" if 目前進度 is not None else "請先在上方填寫目前星數。")
        p2,p3,p4 = st.columns(3)
    else:
        p1, p2, p3, p4 = st.columns(4)
        with p1:
            目前進度 = st.number_input("目前活動進度", min_value=0, value=None, step=1,key=f"event_current_{活動欄位範圍}")
    with p2:
        剩餘天數 = st.number_input("剩餘天數", min_value=0, max_value=30, value=None, step=1,key=f"event_days_{活動欄位範圍}")
    with p3:
        每日免費進度 = st.number_input("每天還可拿的免費進度", min_value=0, value=None, step=1,key=f"event_free_{活動欄位範圍}")
    with p4:
        目標進度 = st.number_input("目標里程碑", min_value=1, value=預設目標, step=1,key=f"event_target_{活動欄位範圍}")
    if 獎勵節點:
        名稱 = 獎勵節點.get(目標進度, "未收錄的獎勵")
        目標獎勵 = next((item for item in 獎勵排序 if item["name"] == 名稱), {"name":名稱})
        st.caption(f"{目標進度} 星 · {名稱}。擲骰結果有隨機性，估算不保證達標。")

    st.markdown("### 03 / 寶石成本")
    c1, c2, c3 = st.columns(3)
    with c1:
        每次付費進度 = st.number_input("一次票券／抽取增加進度", min_value=0.01, value=None, step=0.1,key=f"event_yield_{活動欄位範圍}")
    with c2:
        每次寶石成本 = st.number_input("一次票券／抽取寶石成本", min_value=0, value=None, step=10,key=f"event_price_{活動欄位範圍}")
    with c3:
        現有寶石 = st.number_input("目前寶石", min_value=0, value=None, step=500,key=f"event_gems_{活動欄位範圍}")

    with st.expander("這些數字怎麼填？"):
        st.write("免費進度包含剩餘登入、每日任務、廣告、免費票與預計開箱任務；付費進度只填需要用寶石補的部分。若遊戲顯示每次十連抽，請把進度與成本都換算成單次或都用十連，兩邊單位一致即可。")

    試算輸入 = dict(
        current_progress=目前進度, days_remaining=剩餘天數,
        free_progress_per_day=每日免費進度, target_progress=目標進度,
        progress_per_paid_action=每次付費進度, gems_per_paid_action=每次寶石成本,
        gems_owned=現有寶石, spending_style=消費風格, target_reward=目標獎勵,
    )
    試算識別 = {"event": 已選活動["title"], "inputs": 試算輸入}
    資料已齊 = 歷史試算已確認 and all(試算輸入[key] is not None for key in ("current_progress", "days_remaining", "free_progress_per_day",
        "target_progress", "progress_per_paid_action", "gems_per_paid_action", "gems_owned"))
    if not 資料已齊:
        st.caption("填完本期目標、免費進度與票價才可計算；明確沒有剩餘免費進度時可填0。")
    if st.button("計算補鑽成本", type="primary", width="stretch", disabled=not 資料已齊):
        st.session_state["event_plan"] = {"identity": 試算識別, "result": assess_event_plan(**試算輸入)}
    已存試算 = st.session_state.get("event_plan")
    if 資料已齊 and 已存試算 and 已存試算["identity"] == 試算識別:
        判斷 = 已存試算["result"]
        st.markdown("### 試算結果")
        getattr(st, 判斷["tone"])(f"{判斷['verdict']}｜{判斷['reason']}")
        r1, r2, r3, r4 = st.columns(4)
        r1.metric("免費期末進度", f"{判斷['projected_free']:,}")
        r2.metric("仍缺進度", f"{判斷['gap']:,}")
        r3.metric("估計補鑽", f"{判斷['gem_need']:,}")
        r4.metric("每天至少要拿", f"{判斷['daily_needed']:,}")
        免費達成率 = min(1.0, 判斷["projected_free"] / max(目標進度, 1))
        st.progress(免費達成率, text=f"免費進度可完成目標的 {免費達成率 * 100:.0f}%")
        if 消費風格=="無課／只用免費資源":
            st.caption("補鑽欄只列估計成本。這次的寶石支出目標為 0。")
        elif 判斷["value_cap"]:
            st.write(f"預留 **{判斷['reserve']:,}** 寶石，扣除預留後可用 **{判斷['spendable']:,}**。估算補鑽上限 **{判斷['value_cap']:,}**。")
            st.caption("上限按帳號缺口與稀缺度估算。實際機率與期限請對照遊戲公告。")
    elif 已存試算:
        st.caption("活動或輸入已變更，請重新按「計算補鑽成本」。")

    if 獎勵節點:
        st.stop()
    累計獎勵活動 = 活動模型.get("has_exchange_shop") is False
    st.markdown("### 累計獎勵優先項" if 累計獎勵活動 else "### 兌換優先項")
    st.write(f"**{獎勵排序[0]['name']}**")
    st.caption("依帳號缺口排出的參考順位，先對照本期星數獎勵。" if 累計獎勵活動 else "依上方帳號缺口排出的參考順位；先確認這次商店確實有提供。")
    獎勵卡片 = "".join(
        f'<div class="獎勵項"><span class="獎勵序">{index:02d}</span>'
        f'<span class="獎勵名稱">{html.escape(str(reward["name"]))}</span>'
        f'<span class="獎勵數據">試算上限 {reward["adjusted_gem_value"]:,} 鑽</span></div>'
        for index, reward in enumerate(獎勵排序[:8], 1)
    )
    with st.expander("比較其他獎勵與試算上限"):
        st.markdown(f'<div class="獎勵格">{獎勵卡片}</div>', unsafe_allow_html=True)

elif 頁面 == "終局配裝":
    st.subheader("配裝參考")
    st.warning("以下為舊版配裝範例，並非個人升級順位。請核對名稱、神鑄與版本；個人目標見「升級路線」，高階六件配置可使用下方計算器比較。")
    st.link_button("開啟完整傷害配置比較", "https://sio-tools.exp0.dev/")
    選擇配置名稱 = st.selectbox("展開完整配置", [build["名稱"] for build in 終局配置])
    選擇配置 = next(build for build in 終局配置 if build["名稱"] == 選擇配置名稱)
    詳情左, 詳情右 = st.columns(2)
    with 詳情左:
        角色標籤 = 選擇配置.get("角色標籤", "角色")
        寵物標籤 = 選擇配置.get("寵物標籤", "異獸")
        武器標籤 = 選擇配置.get("武器標籤", "武器")
        st.markdown(
            f'<div class="配置詳情"><p><b>{角色標籤}：</b>{選擇配置["角色"]}</p><p><b>{寵物標籤}：</b>{選擇配置["寵物"]}</p>'
            f'<p><b>{武器標籤}：</b>{選擇配置["武器"]}</p><p><b>關鍵斷點：</b>{選擇配置["斷點"]}</p></div>',
            unsafe_allow_html=True,
        )
    with 詳情右:
        裝備清單 = "".join(f"<li>{html.escape(item)}</li>" for item in 選擇配置["裝備"])
        技能文字 = "、".join(選擇配置["技能"])
        裝備標籤 = 選擇配置.get("裝備標籤", "裝備")
        st.markdown(
            f'<div class="配置詳情"><p><b>{裝備標籤}：</b></p><ul>{裝備清單}</ul><p><b>技能：</b>{技能文字}</p></div>',
            unsafe_allow_html=True,
        )
    if 選擇配置.get("角色標籤") == "帶入規則":
        st.info("第53季區域一不帶入局外裝備。換區後先核對技能與獎勵，無人機能否追蹤依局內效果判斷。")
    else:
        st.warning("縮寫 E／V／C 分別代表永恆／虛空／混沌神鑄。不要用同一套配置同時評估短場與長場；跨過門檻後仍需固定場景 A/B 實測。")

elif 頁面 == "完整攻略庫":
    精選頁, 全部頁 = st.tabs(["主題摘要", "來源文章"])
    with 精選頁:
        c1, c2 = st.columns([1.35, 1])
        with c1:
            查詢 = st.text_input("搜尋精選攻略", placeholder="搜尋科技配件、收藏、寵物、覺醒……", key="curated_search")
        with c2:
            分類 = st.selectbox("精選分類", ["全部", "最新系統", "科技配件", "收藏系統", "特工寵物", "載具養成", "裝備養成", "關卡活動"], key="curated_category")

        結果 = [
            item
            for item in 攻略資料
            if (分類 == "全部" or item["分類"] == 分類)
            and (not 查詢 or 查詢.lower() in " ".join([item["標題"], item["摘要"], *item["行動"]]).lower())
        ]
        st.caption(f"找到 {len(結果)} 個參考主題；請留意各篇資料日期。")
        精選頁數 = max(1, (len(結果) + 5) // 6)
        精選頁碼 = st.selectbox("主題頁碼", range(1, 精選頁數 + 1), key=f"curated_page_{分類}_{查詢}")
        當頁精選 = 結果[(精選頁碼 - 1)*6:精選頁碼*6]
        for item in 當頁精選:
            顯示攻略卡片(item)
        if not 結果:
            st.info("沒有符合的主題。請切換到「來源文章」搜尋。")

    with 全部頁:
        全部文章, 已收錄 = 取得完整文章庫()
        if not 已收錄:
            st.warning("本週暫無文章索引，仍可使用精選決策卡與收藏圖鑑。")
        else:
            m1, m2, m3 = st.columns(3)
            m1.metric("來源文章", len(全部文章))
            m2.metric("活動攻略", sum(1 for item in 全部文章 if item["category"] == "活動攻略"))
            m3.metric("資料分類", len({item["category"] for item in 全部文章}))
            f1, f2 = st.columns([1.4, 1])
            with f1:
                全文查詢 = st.text_input("搜尋全部文章", placeholder="輸入活動、角色、裝備、配件或資源名稱", key="live_search")
            with f2:
                全部分類 = st.selectbox("文章分類", ["全部", *sorted({item["category"] for item in 全部文章})], key="live_category")
            全文結果 = [
                item
                for item in 全部文章
                if (全部分類 == "全部" or item["category"] == 全部分類)
                and (not 全文查詢 or 全文查詢.lower() in f"{item['title']} {item['excerpt']}".lower())
            ]
            每頁數量 = 12
            總頁數 = max(1, (len(全文結果) + 每頁數量 - 1) // 每頁數量)
            頁碼 = st.selectbox("文章頁碼", list(range(1, 總頁數 + 1)), key=f"article_page_{len(全文結果)}")
            st.caption(f"找到 {len(全文結果)} 篇｜第 {頁碼}/{總頁數} 頁")
            當頁 = 全文結果[(頁碼 - 1) * 每頁數量 : 頁碼 * 每頁數量]
            for index, item in enumerate(當頁):
                with st.container(key=f"source_article_{index}"):
                    st.caption(f"{item['category']} / {item['freshness']} / {item['date']}")
                    st.markdown(f"### {item['title']}")
                    if item["excerpt"]:
                        st.caption("相關主題　" + item["excerpt"])
                    st.link_button("閱讀原文", item["link"])

elif 頁面 == "收藏圖鑑":
    st.subheader("收藏品圖鑑")
    收藏圖鑑 = 取得收藏圖鑑()
    可試算件數 = sum(item["name"] in _collection_preview.SUPPORTED for item in 收藏圖鑑)
    st.caption(f"收錄 {len(收藏圖鑑)} 件，已有 {可試算件數} 件可查單件效果或套裝進度。")
    收藏查詢 = st.text_input("搜尋收藏品", placeholder="輸入名稱或編號", key="catalog_query", max_chars=80,
                          icon=":material/search:", label_visibility="collapsed", on_change=_guide_ui.turn_catalog_page)
    with st.expander("篩選品質與期數"):
        q2, q3 = st.columns(2)
        with q2:
            收藏品質 = st.selectbox("品質", ["全部", "至寶", "傳奇", "史詩", "優秀", "精良", "普通"],
                                  key="catalog_quality", on_change=_guide_ui.turn_catalog_page)
        with q3:
            收藏期數 = st.selectbox("分類", ["全部", "至寶收藏", *[f"第{i}期" for i in range(1, 11)]],
                                  key="catalog_edition", on_change=_guide_ui.turn_catalog_page)
    收藏範圍 = [
        item
        for item in 收藏圖鑑
        if (收藏品質 == "全部" or item["quality"] == 收藏品質)
        and (收藏期數 == "全部" or item["edition_label"] == 收藏期數)
    ]
    收藏關鍵字 = _guide_content.normalize(收藏查詢)
    if 收藏品質 != "全部" or 收藏期數 != "全部":
        st.caption(f"目前篩選　品質 {收藏品質} · 分類 {收藏期數}")
    if 收藏關鍵字 or 收藏品質 != "全部" or 收藏期數 != "全部":
        st.button("清除搜尋與篩選", key="catalog_reset", width="stretch", on_click=_guide_ui.clear_catalog_filters)
    if 收藏關鍵字.isdigit():
        收藏結果 = [item for item in 收藏範圍 if str(item["id"]) == 收藏關鍵字]
    else:
        收藏結果 = [item for item in 收藏範圍 if 收藏關鍵字 in _guide_content.normalize(f"{item['id']} {item['name']}")]
    收藏目標 = _collection_preview.matching_item(收藏結果, 收藏查詢) if 收藏關鍵字 else None
    if 收藏目標 is None:
        可試算 = {item["name"]:item for item in 收藏結果 if item["name"] in _collection_preview.SUPPORTED}
        if 可試算:
            試算品名 = st.selectbox("快速查升星效果", list(可試算), index=None, placeholder="直接選收藏品，不用輸入名稱")
            收藏目標 = 可試算.get(試算品名)
    if 收藏目標:
        _collection_preview.render_item(收藏目標, "catalog")
    if 收藏關鍵字 and not 收藏結果:
        if not _guide_ui.render_collectible_suggestions(收藏範圍, 收藏查詢, "catalog_query"):
            st.info("找不到符合條件的收藏品，請核對名稱、編號或放寬品質與期數。")
    收藏每頁 = 25
    收藏總頁 = max(1, (len(收藏結果) + 收藏每頁 - 1) // 收藏每頁)
    收藏頁碼 = st.selectbox("圖鑑頁碼", list(range(1, 收藏總頁 + 1)), key="catalog_page",
                           format_func=lambda n: f"第 {n} / {收藏總頁} 頁　·　共 {len(收藏結果)} 件",
                           label_visibility="collapsed") if 收藏總頁 > 1 else 1
    收藏當頁 = 收藏結果[(收藏頁碼 - 1) * 收藏每頁 : 收藏頁碼 * 收藏每頁]
    if 收藏總頁 == 1:
        st.caption(f"找到 {len(收藏結果)} 件")
    if 收藏當頁:
        st.markdown(_guide_ui.catalog_list_markup(收藏當頁), unsafe_allow_html=True)
    st.container(key="catalog_table").dataframe(
        [
            {
                "圖片": item["image"],
                "編號": item["id"],
                "名稱": item["name"],
                "品質": item["quality"],
                "分類": item["edition_label"],
                "詳細資料": item["link"],
            }
            for item in 收藏當頁
        ],
        hide_index=True,
        width="stretch",
        column_config={
            "圖片": st.column_config.ImageColumn("圖示", width="small"),
            "詳細資料": st.column_config.LinkColumn("詳細資料", display_text="開啟"),
        },
    )
    if 收藏總頁 > 1:
        with st.container(key="catalog_paging"):
            上頁, 下頁 = st.columns(2, gap="small")
            上頁.button("← 上一頁", key="catalog_prev", disabled=收藏頁碼 == 1, width="stretch",
                       on_click=_guide_ui.turn_catalog_page, args=(收藏頁碼 - 1,))
            下頁.button("下一頁 →", key="catalog_next", disabled=收藏頁碼 == 收藏總頁, width="stretch",
                       on_click=_guide_ui.turn_catalog_page, args=(收藏頁碼 + 1,))

elif 頁面 == "最新文章":
    全部文章, 已收錄 = 取得完整文章庫()
    st.subheader("別說筆記 · 近期文章")
    st.caption(f"{weekly_sources.SCHEDULE} · 已收錄 {len(全部文章)} 篇。社群文章請對照遊戲版本與當期規則。")
    for index, item in enumerate(全部文章[:15]):
        with st.container(key=f"latest_article_{index}"):
            st.caption(f"{item['date']}　·　{item['category']}　·　{item['freshness']}")
            st.markdown(f"**{item['title']}**")
            st.link_button("閱讀原始文章", item["link"])
    st.link_button("查看完整文章分類", 來源分類網址)

st.markdown('<div class="site-footer">噠噠攻略站 · 非官方玩家指南<br>資料查核日期見各篇攻略。版本變動以遊戲內公告為準；本站不登入或操作遊戲。</div>', unsafe_allow_html=True)
