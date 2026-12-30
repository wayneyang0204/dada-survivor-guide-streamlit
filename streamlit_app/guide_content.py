"""Source-labelled editorial guides, separate from personalized upgrade rules."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import datetime, timezone
from direction_content import DIRECTION_GUIDES, DIRECTION_ANSWERS
from tech_routes import TECH_GUIDE
from field_content import (FIELD_GUIDES, FIELD_ANSWERS, CHRISTMAS_LOGIN_END, CHRISTMAS_LOGIN_START,
                           CHRISTMAS_CODE_START, CHRISTMAS_CODE, MAJOR_SNOW_CODE_END)


CATEGORIES = ("特工養成", "裝備神鑄", "收藏典藏", "科技配件", "活動玩法", "寵物與關卡", "載具與模組")
CHECKED = "2026-09-08"
GUIDES = [
    {
        "slug": "collection-hall", "category": "收藏典藏", "title": "自訂典藏館：先開槽，還是先升星？",
        "summary": "分清普通與進階欄位，核對第二套 80 星門檻，避免開了格卻拿不到效果。",
        "audience": "已解鎖自訂典藏館的玩家", "resource": "高級收藏之心",
        "verdict": "先把已有收藏放進可用欄位。進階前同時核對已開格數與放入收藏的星數；只開滿第二套，不代表已啟動菁英／BOSS效果。",
        "source_date": "2026-03-08", "checked": CHECKED, "status": "機制參考",
        "sources": [("別說筆記｜自定典藏館", "https://notalknote.xyz/custom-collection/")],
        "sections": [
            {"title": "普通與進階欄位的材料", "body": "普通欄位與進階欄位使用不同材料。已有收藏可放入時，先填滿空槽；需購買欄位時，同時核對價格與效果條件。",
             "columns": ["系統", "使用資源", "投入前核對"], "rows": [
                 ["普通欄位", "收藏之心", "是否已有可放入的不同傳奇收藏"],
                 ["進階欄位", "高級收藏之心", "開格與傳奇星數是否一起達標"]]},
            {"title": "第二套第 8 格與 80 星條件", "body": "來源效果表在累計 80 傳奇星列出對菁英／BOSS增傷 20%。這是屬性效果，不是保證總傷害提升 20%。本站路線會同時核對第二套第 8 格與 80 星。",
             "columns": ["放入配置", "總星數", "80 星條件"], "rows": [
                 ["8 件黃五星傳奇收藏", "40 星", "未達"], ["8 件紅五星傳奇收藏", "80 星", "達到星數；仍須核對格數"]]},
            {"title": "實際投入順序", "steps": ["先補滿已開欄位；同一件收藏不能重複放在兩套。", "檢查已進階位置能否換入這套已持有的高星收藏。", "星數不足，先補收藏；星數足夠，再查下一格的遊戲顯示價格。", "只花到當次有效門檻，重新比較其他資源的升級路線。"]},
        ],
        "caution": "來源的部分開格價格敘述不夠明確，本站不把它拼成固定總成本。請逐格使用遊戲顯示價格。",
        "faq": [("一定先把第二套升完？", "只有當收藏星數與材料能支持目標效果時，才有比較意義。第一套、第二套與免費調整需要按現況判斷。"),
                ("黃品質收藏升到紅星，算傳奇嗎？", "不算。原生品質與升星顏色是不同維度，不能把史詩紅星填成傳奇收藏。")],
        "related": ["collectible-breakpoints", "event-budget"], "keywords": "自定典藏館 高級收藏之心 第二套 菁英 boss 80星 紅五星",
    },
    {
        "slug": "survivor-awakening", "category": "特工養成", "title": "維納托 R6 之後：R7 材料、塔洛莎 R4 與連攜順序",
        "summary": "主位維納托 R6、塔洛莎已 R4：下一個主位目標是 R7，需要 30 核心與 550 角色碎片；無人機裂傷尚未補齊時，先看塔洛莎 R4。",
        "audience": "準備覺醒或調整主位、連攜的玩家", "resource": "覺醒核心",
        "verdict": "維納托主位、塔洛莎已 R4 時，存 R7 的 30 核心、550 碎片與量子材料。無人機還缺裂傷時，把塔洛莎 R4 列為補齊目標；兩條路的材料成熟度不同，就先完成已具備材料的有效門檻。R7 後停下重排，R8 另需 30 核心及 600 碎片。",
        "source_date": "2026-06-05", "checked": "2026-09-17", "status": "技能與材料已核對",
        "sources": [("別說筆記｜覺醒材料表", "https://notalknote.xyz/survivor-awakening/"),
                    ("別說筆記｜維托爾（本站稱維納托）技能", "https://notalknote.xyz/venato/"),
                    ("別說筆記｜塔洛西婭（本站稱塔洛莎）技能", "https://notalknote.xyz/taloxa/")],
        "decisions": [
            {"condition": "維納托 R6，塔洛莎已 R4", "action": "主位下一個目標：維納托 R7。保留塔洛莎 R4 連攜。", "cost": "30 覺醒核心＋550 角色碎片＋遊戲預覽量子碎片", "stop": "升到 R7 先停；R8 是另外一筆 30 核心＋600 碎片。"},
            {"condition": "維納托 R6，塔洛莎未 R4，主力是無人機", "action": "把塔洛莎 R4 戰術協議連攜列為優先補齊目標。", "cost": "合計目前等級到 R4 的材料。兩條路材料皆足時先補裂傷；若只有主位 R7 材料已足，可先完成主位門檻。", "stop": "塔洛莎 R4，且無人機裂傷已實際生效就停。"},
            {"condition": "維納托 R7，塔洛莎已 R4", "action": "主位下一個門檻：維納托 R8。", "cost": "30 覺醒核心＋600 角色碎片＋遊戲預覽量子碎片", "stop": "到 R8 停；保留現有連攜，另行比較其他系統。"},
        ],
        "sections": [
            {"title": "R6、R7、R8 各拿到什麼", "columns": ["門檻", "新增效果", "從前一階升級"], "rows": [
                ["維納托 R6", "背水一戰最大層數＋5；多一個連攜被動槽", "已達標者先檢查槽位是否裝滿"],
                ["維納托 R7", "猩紅蝙蝠傷害＋50%；對菁英／首領傷害＋60%", "30 核心＋550 角色碎片；另計量子"],
                ["維納托 R8", "背水一戰每層暴擊傷害＋6%", "30 核心＋600 角色碎片；另計量子"],
                ["塔洛莎 R4 連攜", "無人機命中附加 5 秒裂傷；該階列對裂傷傷害＋25%", "先合計目前等級至 R4；須裝入連攜"]]},
            {"title": "只有 20 核心時怎麼做", "body": "假設維納托 R6、塔洛莎 R4：核心離 R7 還差 10 顆；如果角色碎片只有 400，還差 150 碎片。先補這兩個確定缺口。不要只因核心到 30 就按完成，也不要為補這 10 顆直接重置仍在使用的連攜。這是示例，工具會按你填入的實際數量計算。"},
            {"title": "先辨認你看到的星等", "columns": ["名稱", "代表什麼", "不要混淆"], "rows": [
                ["普通 6 星", "角色升星的階段", "不等於覺醒 R6"],
                ["覺醒 R1～R8", "覺醒後的星等記法", "材料與技能按角色核對"],
                ["連攜槽", "可配置連攜技能的位置", "不同角色的開槽等級不一定相同"]]},
            {"title": "升級前要備齊的材料", "body": "來源記載至少一名角色達普通六星後開放覺醒；材料涉及角色碎片、量子碎片與覺醒核心。普通角色從一星升至六星合計 610 碎片，S 級為 840，均不含角色解鎖成本。",
             "steps": ["記錄角色名稱、目前覺醒等級與目標等級。", "核對每階核心、角色碎片及量子碎片；跨多階要合計整段。", "檢查目標技能與連攜條件是否真的解鎖。", "先保留目前配置；如果要重置，先核對返還內容與轉換後缺口。"]},
            {"title": "主位和連攜，要分開比較", "body": "主位的輸出、連攜技能是否生效、同場戰鬥長度，是不同條件。不要只因為看到別人用某一名特工，就直接重置自己的高覺醒角色。比較時固定模式和其他配置，再測試角色互換。"},
        ],
        "caution": "上述順序適用維納托主位，屬本站依技能門檻做的路線建議。塔洛莎主位、不同同調配置或短時間戰鬥需另比較；R7 的技能百分比不能直接視為整場總傷害提升。",
        "faq": [("全部角色都要普通六星嗎？", "不用把系統開放條件當成全角色投資順序。先確認你實際會用到哪位角色的覺醒或全體效果。"),
                ("金 R3 一定要重置換楊大師？", "不能只比較名稱或覺醒數字。要先確認主位、可用連攜槽、對應技能與重置後的完整材料。")],
        "related": ["gear-forging", "collection-hall"], "keywords": "維納托 維托爾 塔洛莎 塔洛西婭 楊大師 金 R6 R7 R8 R4 重置 同調 協同 連攜 特工覺醒 普通六星",
    },
    {
        "slug": "gear-forging", "category": "裝備神鑄", "title": "SS 裝備神鑄：核心成本與升級前檢查",
        "summary": "把 E／V 神鑄單階成本、累計需求與其他材料分開，不只看核心夠不夠。",
        "audience": "持有 SS 裝備、正在安排神器核心的玩家", "resource": "神器核心",
        "verdict": "先選一個對目前模式有用的效果，再算到那一階的完整成本。核心足夠，不代表 S 裝、陣營材料與前置條件都已備齊。",
        "source_date": "2025-04-14", "checked": CHECKED, "status": "版本需核對",
        "sources": [("別說筆記｜神鑄消耗", "https://notalknote.xyz/%E3%80%90%E5%99%A0%E5%99%A0%E7%89%B9%E6%94%BB%E3%80%91%E7%A5%9E%E9%91%84%E6%B6%88%E8%80%97/")],
        "sections": [
            {"title": "E／V 單路線核心速查", "body": "以下為來源所載 SS 永恆／破壞神鑄的各階核心數；累計欄由單階相加。不是六件裝備總成本，也不涵蓋混沌融合或異界轉化。",
             "columns": ["神鑄階數", "這一階核心", "從 0 到此階累計"], "rows": [
                 ["1", "1", "1"], ["2", "2", "3"], ["3", "3", "6"], ["4", "5", "11"], ["5", "8", "19"]]},
            {"title": "核心以外，也要核對", "steps": ["目標神鑄是否要求對應陣營與品質的裝備。", "永恆／破壞之石與基礎科技素材的數量。", "升高階時，另一條路線是否達到前置等級。", "雙絕槍 E1 只是本站收錄的起步節點，不是終局武器上限。"]},
            {"title": "六件裝備怎麼比較", "body": "先記下武器、衣服、項鍊、手套、腰帶和鞋子的實際神鑄。用同一個模式比較本次投入能解鎖的效果；不要為了單件升一階，忽略拆掉現役裝備造成的損失。"},
        ],
        "caution": "成本表來自較早版本，升級前以遊戲預覽為準。不能把 E／V 成本當成混沌或異星系統成本。",
        "faq": [("高階能照固定順序一直升嗎？", "不宜。主位、暴擊率、戰鬥時間及其他五件裝備都可能改變順序。本站不以一件武器推算整套最優解。"),
                ("現在有 6 顆核心，就能直接 E3？", "只代表所列單路線 0→3 的核心數足夠；其他材料、現有等級與前置仍要逐項核對。")],
        "related": ["collectible-breakpoints", "survivor-awakening"], "keywords": "雙絕槍 雙生槍 E1 E3 V3 永恆 虛空 破壞 神器核心 異星 異界",
    },
    {
        "slug": "collectible-breakpoints", "category": "收藏典藏", "title": "收藏品升星：記憶編輯器與暗物質傀儡",
        "summary": "按實際裝備與主力技能挑收藏，不把每個增傷數字當成總輸出提升。",
        "audience": "使用破壞者徽記或無人機系統的玩家", "resource": "傳奇收藏自選",
        "verdict": "穿破壞者徽記才核對記憶編輯器的裝備效果；用無人機才核對暗物質傀儡的技能收益。先找下一個有效星級，再確認自選箱能否選到對應期數。",
        "source_date": "2026-03-07", "checked": "2026-09-17", "status": "門檻效果已核對",
        "sources": [("別說筆記｜收藏品效果表", "https://notalknote.xyz/survivorio-collection-hall/"), ("別說筆記｜第9期暗物質效果", "https://notalknote.xyz/collectible-edition-9/")],
        "sections": [
            {"title": "常用門檻速查", "columns": ["收藏品", "星級", "來源所載效果重點"], "rows": [
                ["記憶編輯器", "黃3／黃5", "各階提高破壞者徽記低血量暴率上限"],
                ["記憶編輯器", "紅3／紅5", "暴擊傷害／徽記低血量增傷上限"],
                ["暗物質傀儡", "黃3", "普通／雙生無人機飛彈單發傷害＋5%"],
                ["暗物質傀儡", "黃5", "該階列飛彈單發傷害＋10%"],
                ["暗物質傀儡", "紅3", "暴擊傷害＋10%"],
                ["暗物質傀儡", "紅5", "該階列飛彈單發傷害＋15%"]]},
            {"title": "自選箱的品質、期數與碎片量", "steps": ["確認是傳奇還是史詩收藏自選，不用星星顏色判斷原生品質。", "逐箱核對期數與碎片量，不能只加總箱數。", "合計從目前星級到目標門檻的整段需求。", "同時比較套裝與典藏館是否缺一件即可生效，再決定本次投入。"]},
            {"title": "到達門檻後為何要先停？", "body": "飛彈單發傷害、暴擊傷害與條件式暴率，是不同屬性。實際收益還受無人機輸出占比、戰鬥時間與效果觸發影響；達到一個門檻後，應重新檢查其他可解鎖的效果。"},
        ],
        "caution": "這兩件是傳奇收藏的條件式路線，不是全部黃色品質收藏的通用榜單。角色面板暴率也不能直接代替戰鬥內有效暴率。",
        "faq": [("黃三星收藏，就是黃色品質嗎？", "不是。黃星是升星階段；原生品質是另一項資料。傳奇收藏也會經過黃星。"),
                ("暗物質傀儡一定比其他收藏先升？", "不一定。先確認有使用相關技能，再比較同一批可用自選資源能跨過哪些門檻。")],
        "related": ["collectible-sets", "epic-collectibles", "collection-hall", "twin-drone"], "keywords": "傳奇收藏 紅收藏 黃3 黃5 紅3 紅5 暴擊 爆擊 記憶編輯器 暗物質魁儡 自選箱",
    },
    {
        "slug": "twin-drone", "category": "科技配件", "title": "雙生無人機：合成條件與材料確認",
        "summary": "分清雙生功能解鎖與指定配方，合成前先檢查現役配件。",
        "audience": "準備從紅科技配件進入雙生系統的玩家", "resource": "科技配件",
        "verdict": "有一件紅配件可以開啟雙生功能，但不代表任意兩件都能合成。無人機與力場使用指定配對，先確認完整配方再投入。",
        "source_date": "2026-04-12", "checked": CHECKED, "status": "機制參考",
        "sources": [("別說筆記｜雙生配件", "https://notalknote.xyz/twinborn-parts/")],
        "sections": [
            {"title": "功能解鎖與指定配方", "columns": ["檢查項目", "要確認的內容"], "rows": [
                ["系統解鎖", "是否已有紅色科技配件"],
                ["指定配對", "精確制導系統＋能量收集器"],
                ["合成結果", "能量制導系統，包含無人機態／力場態"],
                ["遊戲入口", "科技配件 → 配件合成 → 雙生配件 → 雙生合體"]]},
            {"title": "合成前的三個檢查", "steps": ["確認無人機與力場材料的實際品質，以及當次合成預覽的所有要求。", "確認投入後是否會拆掉仍在使用的配件或影響諧振配置。", "完成後再檢查暗物質傀儡等對應收藏；不要把合成、諧振與收藏當成同一筆資源。"]},
            {"title": "諧振門檻要如何看", "body": "諧振附加效果可能有距離、持續時間或敵人狀態限制。比較時要看你是否能維持觸發，不可把多個百分比相加，直接當成整場總傷害的提升。"},
        ],
        "caution": "來源總覽仍留有早期只開放部分組合的描述；本文使用後文配方，不將舊開放範圍當成現況。",
        "faq": [("紅力場可以直接省略嗎？", "不能把解鎖系統所需的一件紅配件，當成已滿足無人機配方。請按遊戲顯示逐件核對。"),
                ("合成後一定全面變強嗎？", "仍要比較模式、現役配件損失、諧振與技能占比。不要只看配件面板。")],
        "related": ["collectible-breakpoints", "gear-forging"], "keywords": "紅無人機 紅力場 精確導引 精確制導 能量制導 雙生 諧振 共振",
    },
    {
        "slug": "event-budget", "category": "活動玩法", "title": "活動投入怎麼算？免費進度、補鑽與停手線",
        "summary": "先算免費可達位置，再估目標缺口；歷史攻略不能直接當成今天的活動。",
        "audience": "想控制寶石與開箱投入的玩家", "resource": None,
        "verdict": "先扣掉活動結束前仍可取得的免費進度，只為確定需要的里程碑補差額。商店與任務若不同，歷史活動的固定開箱數就不能直接沿用。",
        "source_date": None, "checked": None, "status": "本站試算說明",
        "sources": [], "editorial_note": "本文說明本站計算方式，並非官方活動規則或當期獎勵公告。",
        "sections": [
            {"title": "先算免費期末進度", "body": "目前進度＋剩餘天數×每日可得免費進度＝免費期末估計。每日免費欄需包含你確定會完成的登入、任務與其他免費來源，不能重複計入已領取進度。",
             "columns": ["示例條件", "數字"], "rows": [["目前進度", "500"], ["剩 3 天，每天 80", "+240"], ["免費期末估計", "740"], ["假設目標為 800", "仍缺 60"]]},
            {"title": "再算補鑽，不先預設要補", "body": "缺口÷每次付費進度，向上取整後乘以單次寶石成本，就是試算補鑽需求。這是確定單次進度下的估算；有隨機返還或概率時，不是保證值。",
             "steps": ["核對遊戲內活動名稱、截止時間與本期獎勵表。", "選定對帳號有用的下一個里程碑，不把所有獎勵都列為目標。", "保留後續活動用的寶石，再判斷差額是否值得。", "最後一天用實際免費所得重算，達標後停手。"]},
            {"title": "歷史活動怎麼參考", "body": "舊攻略可用來理解任務與玩法；固定票數、返還率、箱數和商店排序，都需重新核對。本站活動頁會標示來源與模型名稱，不代表它已確認為本期活動。"},
        ],
        "caution": "示例數字是計算演示，不是正在開放的活動。本站獎勵價值上限是估算條件，不是官方定價。",
        "faq": [("免費就能達標，還需要花寶石嗎？", "為了這個里程碑不需要。若想追下一檔，請重新評估新增獎勵與新增成本。"),
                ("攻略說開 300 箱，就照開嗎？", "先確認任務表與你目前進度。活動改版、庫存和免費來源不同，都會改變合理投入。")],
        "related": ["collection-hall", "collectible-breakpoints"], "keywords": "音樂圓盤 寶箱 免費票 補鑽 開箱 商店 兌換 寶石 停損",
    },
    {
        "slug": "epic-collectibles", "category": "收藏典藏", "title": "黃色（史詩）收藏先升哪些？暴擊與無人機清單",
        "summary": "缺暴擊率：從已接近紅3的史詩收藏補起；使用普通無人機時，水動推力腳蹼可兼顧黃3、黃5技能效果。",
        "audience": "分配黃色品質收藏自選箱與碎片的玩家", "resource": None,
        "verdict": "暴擊率不足時，先挑已接近紅3、且自選箱能選到的史詩收藏，每件紅3提供 5% 暴擊率。普通無人機主力可先看水動推力腳蹼的黃3→黃5→紅3。暴擊已足且沒有溢出轉換收益時，改補正在使用的技能／裝備效果。",
        "source_date": "2026-03-07", "checked": "2026-09-17", "status": "效果表已核對",
        "sources": [("別說筆記｜史詩收藏效果表", "https://notalknote.xyz/survivorio-collection-hall/"), ("別說筆記｜第9期火元素之珠", "https://notalknote.xyz/collectible-edition-9/")],
        "decisions": [
            {"condition": "缺暴擊率，想選下一件史詩收藏", "action": "在下表的紅3暴率收藏中，先補離紅3最近的一件。", "cost": "同為＋5%暴擊率時，比較距紅3尚缺的碎片；以你可選的期數為範圍。", "stop": "紅3先停，再算暴擊缺口，不為暴率直接追紅5。"},
            {"condition": "普通無人機是主力，腳蹼還沒到黃5", "action": "水動推力腳蹼：先黃3，再黃5。", "cost": "黃3增加飛彈單發傷害3%；黃5增加飛彈數量3%。", "stop": "黃5先比較缺口；還缺暴擊率才把紅3列為下一階。"},
            {"condition": "暴擊已足，且沒有溢出暴擊轉換收益", "action": "先補目前主力技能／裝備對應的黃3、黃5，或有用的紅3暴傷。", "cost": "不要為了已不需要的＋5%暴率，硬把另一件從零升到紅3。", "stop": "跨過一個實際生效門檻就停；未使用的專屬裝備收藏先不追加。"},
        ],
        "sections": [
            {"title": "紅3可補暴擊率的史詩收藏", "catalog_star": "紅3", "body": "這些都是黃色原生品質；紅3表示升星位置。下列不是固定總排行：同樣提供5%暴率時，先完成已接近門檻的收藏通常更省同類碎片。",
             "columns": ["收藏名稱", "期數", "紅3效果", "優先理由"], "rows": [
                 ["水動推力腳蹼（水力推動腳蹼）", "第5期", "暴擊率＋5%", "普通無人機還可利用黃3、黃5效果"],
                 ["超人類藥片", "第5期", "暴擊率＋5%", "接近紅3時可補；中間技能效果對應追光者"],
                 ["克萊因瓶", "第6期", "暴擊率＋5%", "接近紅3時可補；裝備效果對應永恆戰衣"],
                 ["宇宙羅盤", "第7期", "暴擊率＋5%", "接近紅3時可補；技能效果對應力場"],
                 ["星軌乘客卡", "第8期", "暴擊率＋5%", "接近紅3時可補；裝備效果對應永恆項鍊"],
                 ["攜帶式機甲箱", "第8期", "暴擊率＋5%", "接近紅3時可補；裝備效果對應破壞者手甲"],
                 ["火元素之珠", "第9期", "暴擊率＋5%", "普通／雙生榴槤主力兼顧黃3、黃5"]]},
            {"title": "腳蹼實際要停哪裡", "catalog_item": "水動推力腳蹼", "columns": ["星級", "效果", "何時值得追"], "rows": [
                ["黃3", "普通無人機飛彈單發傷害＋3%", "普通無人機主力，且還沒跨此門檻"],
                ["黃5", "普通無人機飛彈數量＋3%", "已黃3，仍用普通無人機"],
                ["紅3", "暴擊率＋5%", "帳號仍有有效暴擊缺口"],
                ["紅5", "飛彈數量＋5%、單發傷害＋5%", "前三個門檻完成後再比較，不自動一路升滿"]]},
            {"title": "兩件都想升時，怎麼選", "body": "假設你只缺5%暴率：腳蹼還在黃3，但克萊因瓶已紅2；先算兩者到紅3所缺的碎片，能用同一批自選箱時，優先完成成本較低的一件。若你正在用普通無人機，也把腳蹼沿途的技能效果納入比較。先完成一件，再重新算暴率。"},
            {"title": "用榴槤：火元素之珠", "catalog_item": "火元素之珠", "columns": ["星級", "該階效果", "適用"], "rows": [
                ["黃3", "技能傷害＋10%", "榴槤／鐵蒺藜及雙生形態"], ["黃5", "技能傷害＋13%", "同上；使用該技能再投入"],
                ["紅3", "暴擊率＋5%", "帳號有有效暴擊缺口"]]},
            {"title": "史詩與傳奇自選分開花", "body": "星際躍遷矩陣圖紙、暗物質傀儡與記憶編輯器屬傳奇收藏。它們不能取代黃色自選箱的候選；先看箱子原生品質與可選期數，再看升星顏色。"},
        ],
        "caution": "腳蹼來源欄位對應普通無人機；雙生形態是否繼承須看遊戲內效果。使用暴擊溢出轉換的裝備時，100%不一定是停止線。",
        "faq": [("為什麼黃收藏也推薦紅3？", "黃色是收藏原生品質，紅3是升星等級；這裡仍使用史詩收藏碎片。"),
                ("每件都升紅3才算完成嗎？", "不用。先補到你的暴擊需求，剩餘資源轉向主力技能、裝備或套裝缺口。")],
        "related": ["collectible-breakpoints", "collection-hall", "twin-drone"],
        "keywords": "黃色收藏 黃收藏 史詩收藏 黃自選 水動推力腳蹼 水力推動腳蹼 暴擊 暴擊率 紅3 黃3 黃5 順序",
    },
]


# Short answers are displayed before the article; detailed tables stay in one place.
QUICK_ANSWERS = {
    "collection-hall": ("第二套先看 80 星，不是只開滿 8 格。", "進階第二套；8 件傳奇紅5＝80星，8件黃5只有40星。"),
    "survivor-awakening": ("維納托 R6 → R7：30 核心＋550 碎片，另計量子。", "維納托主位、塔洛莎已 R4；未補無人機裂傷先比較塔洛莎 R4。"),
    "gear-forging": ("SS 單路線 0→3 共 6 核心；0→5 共 19 核心。", "只算 E／V 核心；不是混沌或異星成本，其他材料另計。"),
    "collectible-breakpoints": ("無人機主力：暗物質傀儡先黃3，再看黃5。", "普通／雙生無人機適用；記憶編輯器另看破壞者徽記。"),
    "twin-drone": ("指定配對：精確制導系統＋能量收集器。", "一件紅配件只解鎖功能；完整合成品質、材料仍看遊戲預覽。"),
    "event-budget": ("先扣未領的免費進度，只補目標差額。", "免費可達標就不補鑽；隨機返還只作估計。"),
    "epic-collectibles": ("缺暴率：選離紅3最近的＋5%暴率史詩收藏。", "普通無人機另看腳蹼黃3→黃5；不同期數自選箱不能混算。"),
}

GUIDES.extend([
    {
        "slug": "collectible-sets", "category": "收藏典藏", "title": "SS 鞋與雙絕槍套裝：四件名單、黃3門檻",
        "summary": "安全場地與召喚替身各要哪四件；缺一件時先補哪裡。",
        "audience": "使用 SS 鞋永恆神鑄或雙絕槍混沌融合的玩家", "resource": None,
        "verdict": "四件都到黃3才亮套裝效果。先補最後一件黃3，不要把其他三件先升黃5；尚未使用對應裝備技能就不急著湊套。",
        "source_date": "2025-11-16", "checked": "2026-09-17", "status": "套裝表已核對",
        "sources": [("別說筆記｜第9期收藏", "https://notalknote.xyz/collectible-edition-9/")],
        "sections": [
            {"title": "在安全的場地進行試驗 · 第7期", "columns": ["成員", "最低目標"], "rows": [
                ["賽博圖騰柱", "黃3"], ["複製寶鏡", "黃3"], ["夢境拼圖", "黃3"], ["基因編輯器", "黃3"]],
             "body": "四件各黃3：冰霜戰靴永恆神鑄的冰甲效果，每層冰霜血脈增加10%護盾增傷。需對應技能生效。"},
            {"title": "召喚替身！ · 第9期", "columns": ["成員", "最低目標"], "rows": [
                ["暗物質傀儡", "黃3"], ["時間線魔術方塊（時間軸魔術方）", "黃3"], ["百變共生體", "黃3"], ["預言塔羅牌", "黃3"]],
             "body": "四件各黃3：雙絕槍混沌融合的隕星易傷效果額外增加30%。需已解鎖對應混沌技能。"},
            {"title": "缺件時如何投入", "steps": ["四件星級列出來，先補最低的一件到黃3。", "若是黃3、黃3、黃3、黃2，下一筆給最後一件；前三件升黃5不會代替缺口。", "兩套都差很多時，可先完成無人機主力的暗物質黃3，再按可用期數補套。"]},
        ],
        "caution": "套裝效果不是整場總傷害增幅；兩套用不同期數收藏，不應視為能任意互換的資源。",
        "faq": [("只升暗物質黃3就有召喚替身？", "沒有。暗物質的單件效果與四件套效果分開，另外三件也要黃3。")],
        "related": ["collectible-breakpoints", "epic-collectibles", "collection-hall"],
        "keywords": "SS鞋 冰霜戰靴 冰川戰靴 安全場地 安全的場地 召喚替身 套裝 成員 名單 雙絕槍 黃三星 黃3",
    },
    {
        "slug": "link-passives", "category": "特工養成", "title": "連攜帶誰？塔洛莎 R4、楊大師 R1、金 R3 比較",
        "summary": "分清連攜被動與主動技能，不因覺醒數字高就替換。",
        "audience": "已有連攜槽，正在選擇覺醒被動的玩家", "resource": "覺醒核心",
        "verdict": "無人機需要裂傷時先保留塔洛莎 R4；缺穩定暴率可看楊大師 R1。金 R3 的回血屬主動強化，不是多一條連攜增傷，不能只以 R3 高於 R1 決定。",
        "source_date": "2026-01-24", "checked": "2026-09-17", "status": "技能表已核對",
        "sources": [("別說筆記｜覺醒被動效果", "https://notalknote.xyz/survivor-awakening/")],
        "sections": [
            {"title": "三個常問選項", "columns": ["角色／門檻", "連攜被動重點", "何時使用"], "rows": [
                ["塔洛莎 R4", "無人機命中可施加5秒裂傷", "無人機主力，缺少裂傷來源"],
                ["楊大師 R1", "暴率＋5%、暴傷＋5%", "需要不靠暴擊次數觸發的基礎增益"],
                ["金 R3", "沿用R2痛打：300次暴擊觸發燃燒圈，附5%易傷", "能累積觸發次數，且敵人被燃燒圈覆蓋"]]},
            {"title": "金 R3 要不要重置", "body": "先不重置。R3新增的無敵期間暴擊回血是主動技能強化；比較連攜應看痛打，而不是R3數字。若已有楊大師R1，固定相同首領、時間與裝備，先替換測試再決定。若需要重置才能取得楊大師，先算碎片、量子與重置返還後是否完整達標。"},
            {"title": "主位與協同別混用", "body": "本文比較可放入連攜槽的覺醒被動，不代表同調協同位的完整排名。技能必須真的裝入可用槽；主動技能與專屬武器效果不能假設全部共享。"},
        ],
        "caution": "這是三個已收錄選項的條件比較，不是含所有新特工的終局排行榜。短場與長場觸發覆蓋率不同。",
        "faq": [("塔洛莎 R4 就一定勝過主位升R7？", "不同材料成熟度與裂傷覆蓋率會改變順序；不要只按角色名字排序。"),
                ("楊大師R1一定比金R3強？", "不是。楊提供暴率／暴傷；金提供有觸發條件的易傷，不能把兩者百分比直接相加比較。")],
        "related": ["survivor-awakening", "crit-overflow"], "keywords": "連攜 協同作戰 帶誰 維納托 維托爾 塔洛莎 楊大師 金 R3 R1 R4 重置 被動",
    },
    {
        "slug": "crit-overflow", "category": "裝備神鑄", "title": "暴擊率超過100%還要升嗎？先看溢出轉換",
        "summary": "普通暴擊與 SS 手套超暴擊分開算。",
        "audience": "暴擊接近滿值、正在分配收藏與手套材料的玩家", "resource": None,
        "verdict": "沒有溢出轉換時，100%之上不再增加一般暴擊發生機率。有SS手套對應超暴擊技能則可能有收益，先對照已解鎖門檻，不把所有帳號都停在100%。",
        "source_date": "2025-02-05", "checked": "2026-09-17", "status": "舊版機制參考",
        "sources": [("別說筆記｜暴擊率試算", "https://notalknote.xyz/【噠噠特攻】暴擊率試算表/")],
        "sections": [
            {"title": "先判斷是哪一種", "columns": ["條件", "下一步"], "rows": [
                ["有效暴率不足100%", "先補穩定暴率，別把未觸發的條件暴率算常駐"],
                ["已100%，無溢出收益", "停止只為暴率升收藏，轉看主力技能或暴傷"],
                ["SS手套有對應超暴擊", "按遊戲目前門檻補差額；舊表列超過100／130／150%"]]},
            {"title": "實際暴率怎麼記", "steps": ["分開記常駐暴率、戰鬥技能、血量／敵人條件及短時間效果。", "假設常駐95%、條件10%但未觸發，不能當成全程105%。", "到下一個已解鎖門檻就停；尚未解鎖的裝備效果不先計入收益。"]},
        ],
        "caution": "來源是舊版機制，不是最新SS手套完整數值表；是否為超過或至少、各階效果，按現有遊戲技能文字。",
        "faq": [("面板100%就一定不用暴率收藏？", "不一定。先確認戰鬥內有效暴率，以及裝備是否能把超過門檻的暴率轉成收益。")],
        "related": ["epic-collectibles", "link-passives"], "keywords": "爆擊率 暴擊率 超過100 100% 130% 150% 溢出 超暴擊 SS手套 月殤護手 月痕護腕",
    },
])
QUICK_ANSWERS.update({
    "collectible-sets": ("SS鞋／召喚替身：各自四件都要黃3。", "須使用對應裝備技能；一件黃5不能代替另一件未黃3。"),
    "link-passives": ("無人機裂傷看塔洛莎 R4；穩定暴率看楊大師 R1。", "金 R3 不是直接多一條連攜增傷；需看痛打觸發覆蓋。"),
    "crit-overflow": ("100%以上是否有用，取決於有沒有溢出轉換技能。", "沒有轉換就別只追暴率；SS手套按已解鎖超暴擊門檻。"),
})


GUIDES.extend(DIRECTION_GUIDES)
GUIDES.append(TECH_GUIDE)
GUIDES.extend(FIELD_GUIDES)
QUICK_ANSWERS.update(FIELD_ANSWERS)
QUICK_ANSWERS.update(DIRECTION_ANSWERS)
QUICK_ANSWERS["twin-tech-milestones"] = ("雙生雷電1600→1650：差50能量，該檔列技能傷害＋30%。", "先確認雷電態與遊戲效果；不要為補50而拆掉無人機3000的現役門檻。")
QUICK_ANSWERS.update({
    "survivor-stars": ("只為五星全體加成的特工，拿到效果就停在五星。", "主位或要覺醒的連攜特工才另算六星材料。"),
    "collection-hall": ("先把手上的紅收藏放進空槽，再看第二套 8 格、80 傳奇星。", "8 件黃5共 40 星，8 件紅5才有 80 星。開滿格仍要核對星數。"),
})

# Targeted read-back additions; older article-wide check dates are not relabelled.
next(g for g in GUIDES if g["slug"] == "collection-hall")["sections"].append({
    "title": "缺收藏之心：實際去哪裡補", "columns": ["缺什麼", "可以做", "不能混用"],
    "rows": [
        ["普通收藏之心", "查看試煉之路排名戰目前獎勵；來源另列滿等收藏的多餘碎片可分解", "先確認滿等與多餘，不分解尚需升星的碎片"],
        ["高級收藏之心", "在本期遊戲獎勵／兌換清單找完整名稱；未提供就保留資源等待", "普通收藏之心不能直接算成高級庫存"],
    ],
    "body": "本節於2026-10-02讀取典藏館來源補入；未確認固定每週產量或高級之心通用兌換比例。只為一個可亮起的目標格補差額。"})
next(g for g in GUIDES if g["slug"] == "survivor-awakening")["sections"].append({
    "title": "覺醒材料的取得與選擇", "columns": ["缺口", "取得方式", "注意條件"],
    "rows": [
        ["覺醒核心", "本期活動若提供核心，先算免費可達進度，再選與缺額相符的里程碑／兌換", "覺醒核心不是神器核心；不為未確認的本期規則直接補鑽"],
        ["主位S特工碎片", "打開獎勵自選清單，確認可選主位角色或可用S碎片", "普通特工碎片取得途徑不能當作S特工碎片保證來源"],
        ["量子碎片", "查看本次升級預覽與分解頁返還，先保留主位及現役連攜仍需的碎片", "未核對就分解，可能補了量子卻造成角色碎片新缺口"],
    ],
    "body": "2026-10-02重新讀取覺醒材料頁：來源載量子可由特工碎片分解，但本文不沿用歷史活動固定300次等兌換數，也不承諾本期有指定S角色。"})


def normalize(text: str) -> str:
    value = unicodedata.normalize("NFKC", text).casefold()
    for old, new in (("自定", "自訂"), ("爆擊", "暴擊"), ("魁儡", "傀儡"), ("维纳托", "維納托"),
                     ("黃色收藏", "史詩收藏"), ("黃收藏", "史詩收藏"), ("水力推動腳蹼", "水動推力腳蹼"),
                     ("維托爾", "維納托"), ("塔洛西婭", "塔洛莎"), ("時間軸魔術方", "時間線魔術方塊"),
                     ("攜帶式機甲箱", "便攜式機甲箱"), ("金三星", "黃3"), ("異星神練", "異星神煉")):
        value = value.replace(old, new)
    value = re.sub(r"([黃紅])\s*([一二三四五1-5])\s*星", lambda m: m[1] + (m[2] if m[2].isdigit() else str("一二三四五".index(m[2]) + 1)), value)
    value = re.sub(r"\b([rev])\s+([0-8])\b", r"\1\2", value)
    return re.sub(r"\s+", " ", value).strip()


def dated_guides(guides: list[dict], now=None) -> list[dict]:
    """Use the same play and exchange windows in articles, search and calculator."""
    from activity_status import event_phase
    from data_engine import EVENT_PLAYBOOKS
    now = now or datetime.now(timezone.utc)
    events = {m["guide_slug"]: m for m in EVENT_PLAYBOOKS if m.get("guide_slug")}
    result = []
    for guide in guides:
        model = events.get(guide["slug"])
        if model or guide.get("starts_at"):
            phase = event_phase(model or guide, now)
            if guide["slug"] == "christmas-gifts-2026" and phase["state"] == "active":
                login = datetime.fromisoformat(CHRISTMAS_LOGIN_START) <= now < datetime.fromisoformat(CHRISTMAS_LOGIN_END)
                code = now >= datetime.fromisoformat(CHRISTMAS_CODE_START)
                extra = f"限量通用碼 {CHRISTMAS_CODE} 每人一次，可能提前換完。" if code else ""
                phase = dict(phase, label="登入禮與網頁活動進行中" if login else "網頁活動進行中",
                             action=extra+"官方聖誕派對至臺灣時間12月31日23:59，每個玩家編號限兌換一次。", can_spend=False)
                if not login:
                    guide = dict(guide, verdict=extra+"用手機到官方聖誕派對捏完一款玩具，拆信後依提示兌換個人碼。")
                elif not code:
                    guide = dict(guide, verdict="每天登入後先收遊戲信，網頁捏捏派對另有個人碼。")
            elif guide["slug"] == "christmas-gifts-2026" and phase["state"] == "ended":
                guide = dict(guide, verdict="本期通用碼、登入禮及網頁活動已截止。請勿把未領的獎勵算進庫存。")
            guide = dict(guide, phase=phase, status=phase["label"], has_calculator=bool(model))
        elif guide["slug"] == "major-snow-gift-2026" and now >= datetime.fromisoformat(MAJOR_SNOW_CODE_END):
            guide = dict(guide, status="序號已截止", phase=dict(state="ended", label="序號已截止", action="限時序號已過期。"))
        result.append(guide)
    return result


def all_guides(legacy: list[dict] | None = None) -> list[dict]:
    result = dated_guides(GUIDES)
    sources = {url.casefold() for g in result for _, url in g["sources"]}
    mapping = {"收藏系統": "收藏典藏", "裝備養成": "裝備神鑄", "科技配件": "科技配件", "關卡活動": "活動玩法", "載具養成": "載具與模組"}
    for item in legacy or []:
        if item["來源"].casefold() in sources:
            continue
        category = mapping.get(item["分類"], "寵物與關卡")
        if item["分類"] == "關卡活動" and not any(word in item["標題"] for word in ("活動", "圓盤", "慶典", "派對")):
            category = "寵物與關卡"
        if item["分類"] == "特工寵物" and not any(word in item["標題"] for word in ("寵", "幽暗")):
            category = "特工養成"
        result.append({"slug": "ref-" + hashlib.sha256(item["來源"].encode()).hexdigest()[:12],
            "category": category, "title": item["標題"], "summary": item["摘要"],
            "verdict": item["摘要"], "audience": "查閱既有攻略的玩家", "resource": None,
            "source_date": item["日期"].replace("/", "-"), "checked": None,
            "status": "歷史活動" if "歷史" in item["狀態"] else "摘要索引 · 待重核",
            "sources": [("原始攻略", item["來源"])], "sections": [{"title": "既有整理重點", "steps": item["行動"]}],
            "caution": "這是既有文章的摘要索引，本次未重新核實全文；舊版配置與數值請回原文並對照遊戲確認。",
            "faq": [], "related": [], "keywords": item["分類"], "reference_only": True})
    return result


def query_terms(query: str) -> list[str]:
    normalized = normalize(query)[:160]
    normalized = re.sub(r"^我(?:現在|目前)?是(?=金|維納托|塔洛莎|楊大師)", "", normalized)
    normalized = re.sub(r"(?:要升到|升到|要到|到)?覺醒\s*([零一二三四五六七八0-8])星?",
                        lambda m: " r" + (m[1] if m[1].isdigit() else str("零一二三四五六七八".index(m[1]))) + " ", normalized)
    normalized = re.sub(r"(?:要升到|先升到|升到|要到|到)(?:黃|紅)?幾星", " ", normalized)
    normalized = re.sub(r"協同作戰(?:要)?帶誰", "協同作戰", normalized)
    normalized = re.sub(r"(收藏品?和寵物|寵物和收藏品?)哪個(?:優先|先升)", lambda m: m[1].replace("和","還是"), normalized)
    if re.fullmatch(r"(?:(?:我|角色|特工)(?:現在|之後|接下來)?)?(?:應該|該)?(?:要)?(?:優?先)?升級?(?:什麼|哪個|哪一項)[?嗎]*", normalized):
        return ["下一步升級"]
    normalized = re.sub(r"史詩收藏品", "史詩收藏", normalized)
    normalized = re.sub(r"(史詩收藏|典藏館|自訂收藏館)(?:該|要|應該)?(?:怎麼|如何)?(?:優先|先)?升級", r"\1", normalized)
    normalized = normalized.replace("自訂收藏館", "自訂典藏館")
    if "特工" in normalized:
        normalized = re.sub(r"(?<!\d)(?:一般|普通)?([56])星", lambda m: "五星" if m[1]=="5" else "六星", normalized)
    normalized = re.sub(r"(所有特工|全部特工)(?:都)?(?:要)?(?:升到)?(?:一般|普通)?(?=[五六]星)", "所有特工 ", normalized)
    normalized = re.sub(r"([五六]星)(?:嗎)?[?, ]*還是([五六]星)(?:就好)?", r"\1 \2", normalized)
    normalized = re.sub(r"(?:之後|接下來)(?:的)?下一步|重置換成|[、；]", lambda m: " 重置 " if m[0]=="重置換成" else " ", normalized)
    if re.fullmatch(r"(?:(?:主位|角色|特工)(?:已經)?升完(?:後|了)?[, ]*)?(?:接著)?(?:該|要)?(?:優?先)?升?(?:收藏品?還是寵物|寵物還是收藏品?)(?:先升|優先|先|比較好)?[?嗎]*", normalized):
        return ["下一步升級"]
    if re.fullmatch(r"(?:主位|角色|特工)(?:已經)?升完(?:後|了)?[, ]*(?:接著|該|要|先)?升什麼[?嗎]*", normalized):
        return ["下一步升級"]
    for sentence, term in (("伊羚", "伊狑"), ("伊狑值得換嗎", "伊狑"),
            ("寵物怎麼升", "寵物"), ("寵物要怎麼升", "寵物"),
            ("協同帶誰", "協同作戰"), ("協同要帶誰", "協同作戰"),
            ("哪吒和洛基", "神火"), ("載具怎麼升", "載具 升星"),
            ("滿星可以分解", "滿星 分解"), ("釣魚怎麼玩", "釣魚"),
            ("打王傷害不夠", "傷害不足"), ("六星還是五星", "所有特工")):
        normalized = normalized.replace(normalize(sentence), normalize(term))
    # Remove only known question wording; unknown effects still constrain the search.
    normalized = re.sub(r"(無人機|雷電)\s*(?:已經|目前|現在)?\s*(\d+)(?:了)?", r"\1 \2 ", normalized)
    searchable = re.sub(r"([rev]\s*[0-8]|[黃紅][1-5])", r" \1 ", normalized)
    searchable = re.sub(r"請問|幫我|我現在|我想|應該|之後|要先|先升|要升|升到|達到|程度|選擇|有哪些|哪些|多少|什麼|怎麼|如何|還有用嗎|有用嗎|還有區別|還要|要不要|[要嗎？?，,。！!]", " ", searchable)
    # Split recognized game terms inside a Chinese sentence without discarding unknown words.
    vocabulary = ("史詩收藏", "暗物質傀儡", "安全場地", "召喚替身", "第二套", "80星", "暴擊率", "超過", "SS鞋", "連攜", "協同作戰",
                  "幽暗之靈", "潮汐祕境", "潮汐秘境", "打叉", "載具", "模組", "同調", "神火", "伊狑", "楊大師", "塔洛莎", "維納托",
                  "諧振", "雙生無人機", "雙生雷電", "無人機", "雷電", "雙絕槍", "異星神煉")
    pattern = "|".join(re.escape(normalize(word)) for word in sorted(vocabulary, key=len, reverse=True))
    searchable = re.sub(pattern, lambda hit: " " + hit[0] + " ", searchable)
    terms = searchable.split()
    return terms


def asks_for_event(query: str) -> bool:
    return bool(re.fullmatch(r"(?:請問)?(?:目前|最近|現在|本期|這期|這次|當期|新|最新|今天)?的?活動(?:攻略|怎麼做|怎麼玩|要做什麼|是什麼|怎麼開箱|獎勵)?[?嗎]*", normalize(query).replace(" ", "")))


def tech_query(query: str):
    """A typed energy reading is a scenario only. It never becomes saved inventory."""
    match = re.fullmatch(r"(雙生)?(雷電|無人機)(?:諧振)?(?:能量)?(?:已經|目前|現在)?([0-9]{1,7})(?:了)?(?:還要升|下一檔|怎麼升|要升到多少)?[嗎?]*",
                         normalize(query).replace(" ", ""))
    if not match or int(match[3]) > 1_000_000:
        return None
    return match[2], int(match[3]), bool(match[1])


def search_guides(guides: list[dict], query: str = "", category: str = "全部", *, now=None) -> list[dict]:
    from battle_plan import matching_tactics
    if matches := matching_tactics(query):
        slugs = dict.fromkeys(item.slug for _, item in matches)
        return [g for slug in slugs for g in guides if g["slug"] == slug and category in ("全部", g["category"])]
    if asks_for_event(query):
        from activity_status import current_playbook
        from data_engine import EVENT_PLAYBOOKS
        brief = current_playbook(EVENT_PLAYBOOKS, now)
        return [g for slug in brief["guides"] for g in guides
                if g["slug"] == slug and category in ("全部", g["category"])]
    if tech_query(query):
        return [g for g in guides if g["slug"]=="twin-tech-milestones" and category in ("全部",g["category"])]
    terms = query_terms(query)
    if normalize(query) and not terms:
        return []
    result = []
    for guide in guides:
        if category != "全部" and guide["category"] != category:
            continue
        haystack = normalize(" ".join(str(guide.get(k, "")) for k in ("title", "summary", "keywords", "sections", "faq", "decisions", "verdict", "takeaways", "game_entry", "stop", "next_after")))
        if all(term in haystack for term in terms):
            result.append(guide)
    if terms:
        result.sort(key=lambda guide: sum((4 if term in normalize(guide["title"]) else 0) +
                    (2 if term in normalize(guide["summary"]) else 0) for term in terms), reverse=True)
    return result


def library_stats(guides: list[dict]) -> dict:
    core = [g for g in guides if not g.get("reference_only")]
    tables = [s for g in core for s in g["sections"] if s.get("rows")]
    return {"articles": len(core), "tables": len(tables),
            "facts": sum(len(s["rows"]) for s in tables),
            "questions": sum(len(g["faq"]) for g in core),
            "sources": len({url for g in core for _, url in g["sources"]}),
            "review_date": max((g["checked"] for g in core if g["checked"]), default=None)}


def suggested_guides(guides: list[dict], query: str) -> list[dict]:
    """Relax only for labelled suggestions; never report them as exact matches."""
    terms = query_terms(query)
    scored = []
    for guide in guides:
        if guide.get("reference_only"):
            continue
        haystack = normalize(guide["title"] + " " + guide.get("keywords", ""))
        hits = sum(term in haystack for term in terms)
        if hits:
            scored.append((hits, guide))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [guide for _, guide in scored[:3]]


def answer_rows(guide: dict, query: str = "") -> list[list[str]]:
    """Return the most relevant existing table rows, not a generated answer."""
    rows = [(section["title"], row) for section in guide["sections"] for row in section.get("rows", [])]
    terms = query_terms(query)
    if terms:
        rows = [entry for entry in rows if all(term in normalize(entry[0] + " " + " ".join(entry[1])) for term in terms)]
        rows.sort(key=lambda entry: sum(3 * (term in normalize(" ".join(entry[1]))) +
                                       (term in normalize(entry[0])) for term in terms), reverse=True)
    return [row for _, row in rows[:4]]


def search_collectibles(items: list[dict], query: str) -> list[dict]:
    terms = query_terms(query)
    if not terms:
        return []
    if len(terms)==1 and terms[0].isdigit():
        return [item for item in items if str(item['id']) == terms[0]]
    return [item for item in items if all(term in normalize(f"{item['name']} {item['id']} {item['quality']}收藏 {item['edition_label']}") for term in terms)]


def _one_name_edit(a: str, b: str) -> bool:
    """One missing, extra, substituted or transposed character in a name."""
    if len(a) > len(b):
        a, b = b, a
    if len(b) - len(a) > 1 or a == b:
        return False
    at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), len(a))
    if len(a) < len(b):
        return a[at:] == b[at + 1:]
    return (a[at + 1:] == b[at + 1:] or
            (a[at:at + 2] == b[at:at + 2][::-1] and a[at + 2:] == b[at + 2:]))


def suggested_collectibles(items: list[dict], query: str) -> list[dict]:
    """Suggest only catalogue names, without relaxing the user's actual search."""
    text = normalize(query).replace(" ", "")
    match = re.fullmatch(r"(?:請問)?(?:收藏品)?([\u4e00-\u9fff]{3,12})[?!。]?", text)
    if not match or re.search(r"帳號|賬號|密碼|編號|兌換|禮包碼|序號|代碼|通用碼|[黃紅]星|星級", text):
        return []
    name = match[1]
    number = re.compile("[零〇一二三四五六七八九十百千萬兩]")
    digits = number.findall(name)
    choices = []
    for item in items:
        title = normalize(item["name"])
        if name in title:
            return []
        if len(title) >= 3 and _one_name_edit(name, title) and digits == number.findall(title):
            choices.append(item)
    choices.sort(key=lambda item: abs(len(name) - len(item["name"])))
    return choices[:3]


def get_guide(slug: str, guides: list[dict]) -> dict | None:
    return next((guide for guide in guides if guide["slug"] == slug), None)
