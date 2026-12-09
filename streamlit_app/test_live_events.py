import json
from datetime import datetime
from pathlib import Path
from live_events import parse_card, discover, unlisted_cards, BASE
from activity_status import current_playbook, event_phase
from data_engine import EVENT_PLAYBOOKS, match_event_playbook


def body(title='新的活動', kind='特別活動'):
    node=dict(title=title,kind=kind,startDate='2026-10-28T16:00:00Z',endDate='2026-11-03T16:00:00Z')
    return '<script type="application/json">'+json.dumps({'data':[node]})+'</script>'


def test_discovery_is_independent_of_editorial_articles_and_fixed_host_only():
    requests=[]
    def read(url):
        requests.append(url)
        return '<a href="?eventid=6821273114">card</a>' if url==BASE else body()
    result=discover(read)
    assert result['state']=='ok' and result['cards'][0]['title']=='新的活動'
    assert len(requests)==2 and all(u.startswith(BASE) for u in requests)
    assert unlisted_cards(result,[],datetime.fromisoformat('2026-10-29T12:00:00+08:00'))
    assert not unlisted_cards(result,[{'official_event_id':'6821273114'}],datetime.fromisoformat('2026-10-29T12:00:00+08:00'))


def test_failure_and_changed_markup_are_not_reported_as_up_to_date():
    assert discover(lambda u:'broken')['state']=='unavailable'
    def fail(u):raise OSError('offline')
    assert discover(fail)['state']=='unavailable'
    assert parse_card(body(kind='重磅更新'),'12345678') is None
    assert parse_card('<script type="application/json">bad</script>','12345678') is None


def test_castle_is_current_and_old_beach_is_not_the_default():
    now=datetime.fromisoformat('2026-10-29T12:00:00+08:00')
    brief=current_playbook(EVENT_PLAYBOOKS,now)
    assert brief['guides'][0]=='castle-cards' and brief['state']=='active'
    castle=next(m for m in EVENT_PLAYBOOKS if m['name']=='古堡卡牌')
    assert castle['target']==0 and '820' not in str(castle['steps'])
    assert event_phase(castle,datetime.fromisoformat('2026-11-03T00:00:00+08:00'))['state']=='ended'


def test_current_button_overrides_a_stale_historical_selection():
    from test_decision_ui import boot, by_label
    app=boot('攻略首頁')
    app.session_state['activity_selection']='old historical selection'
    expected = current_playbook(EVENT_PLAYBOOKS)
    app.button(key='start_event').click().run()
    selector = by_label(app.selectbox, '來源文章中的近期／歷史活動')
    assert selector.value in selector.options
    if expected['state'] != 'unknown':
        assert match_event_playbook(selector.value)['guide_slug'] == expected['guides'][0]
    assert not app.exception


def test_flower_workshop_is_official_upcoming_then_active_with_sourced_target():
    flower=next(m for m in EVENT_PLAYBOOKS if m['name']=='鮮花手作坊')
    upcoming=current_playbook([flower],datetime.fromisoformat('2026-11-09T23:30:00+08:00'))
    assert upcoming['state']=='upcoming' and not upcoming['can_spend']
    active=current_playbook(EVENT_PLAYBOOKS,datetime.fromisoformat('2026-11-10T00:00:00+08:00'))
    assert active['state']=='active' and active['guides'][0]=='flower-workshop'
    assert flower['target']==2000 and flower['official_event_id']=='6827046270'
    assert '1455' in flower['mechanic'] and '400 張商店禮券' in flower['verdict']
    assert '11/14 23:59' in flower['period'] and '360 箱' in flower['verdict'] and '540 箱' in flower['verdict']
    exchange=event_phase(flower,datetime.fromisoformat('2026-11-15T12:00:00+08:00'))
    assert exchange['state']=='exchange'
    assert event_phase(flower,datetime.fromisoformat('2026-11-16T00:00:00+08:00'))['state']=='ended'


def test_dessert_pinball_is_official_upcoming_then_active_with_sourced_target():
    dessert=next(m for m in EVENT_PLAYBOOKS if m['name']=='甜點彈珠寶藏')
    upcoming=current_playbook([dessert],datetime.fromisoformat('2026-11-03T15:30:00+08:00'))
    assert upcoming['state']=='upcoming' and not upcoming['can_spend']
    active=current_playbook([dessert],datetime.fromisoformat('2026-11-04T00:00:00+08:00'))
    assert active['state']=='active' and active['can_spend']
    assert dessert['target']==1600 and dessert['official_event_id']=='6827040277'
    assert '1380' in dessert['mechanic'] and '380 箱' in dessert['verdict']


def test_magic_stairs_hands_off_to_golden_autumn_store_on_official_boundaries():
    magic=next(m for m in EVENT_PLAYBOOKS if m['name']=='魔法階梯')
    golden=next(m for m in EVENT_PLAYBOOKS if m['name']=='金秋限時店')
    current=current_playbook(EVENT_PLAYBOOKS,datetime.fromisoformat('2026-11-21T12:00:00+08:00'))
    assert current['state']=='active' and current['guides'][0]=='magic-stairs-preview'
    upcoming=event_phase(golden,datetime.fromisoformat('2026-11-21T12:00:00+08:00'))
    assert upcoming['state']=='upcoming' and not upcoming['can_spend']
    active=current_playbook(EVENT_PLAYBOOKS,datetime.fromisoformat('2026-11-22T00:00:00+08:00'))
    assert active['state']=='active' and active['guides'][0]=='golden-autumn-store-preview'
    assert magic['official_event_id']=='6827050925' and golden['official_event_id']=='6835347656'
    assert golden['target']==220 and golden['unit']=='累計消耗金葉'
    assert '開到360箱' in golden['verdict'] and '600箱' in golden['mechanic']
    assert '不是300箱內零成本' in golden['highlights'][0][1]
    result={'state':'ok','cards':[dict(id='6835347656',title='金秋限時店開啟！',starts_at=golden['starts_at'],ends_at=golden['ends_at'],url=BASE+'?eventid=6835347656')]}
    assert not unlisted_cards(result,EVENT_PLAYBOOKS,datetime.fromisoformat('2026-11-22T12:00:00+08:00'))


def test_actual_official_snapshot_can_be_parsed_when_available():
    path=Path('work/halloween-1029.txt')
    if path.exists():
        card=parse_card(path.read_text(encoding='utf-8'),'6821273114')
        assert card and '古堡' in card['title'] and card['starts_at']=='2026-10-28T16:00:00+00:00'


def test_frozen_realm_promoted_after_goldfall_and_displays_earlier_play_cutoff():
    frozen = next(model for model in EVENT_PLAYBOOKS if model.get('official_event_id') == '6835772068')
    assert frozen['target'] == 1100
    upcoming = current_playbook(EVENT_PLAYBOOKS, datetime.fromisoformat('2026-11-27T09:00:00+08:00'))
    assert upcoming['state'] == 'upcoming' and upcoming['guides'][0] == 'frozen-realm-preview'
    active = current_playbook(EVENT_PLAYBOOKS, datetime.fromisoformat('2026-11-28T00:00:00+08:00'))
    assert active['state'] == 'active' and active['guides'][0] == 'frozen-realm-preview'
    last_minute = event_phase(frozen, datetime.fromisoformat('2026-12-02T23:59:00+08:00'))
    assert last_minute['state'] == 'active' and last_minute['basis'] == '日本官方社群'
    exchange = event_phase(frozen, datetime.fromisoformat('2026-12-03T00:00:00+08:00'))
    assert exchange['state'] == 'exchange' and exchange['exchange_basis'] == '社群表列' and not exchange['can_spend']
    assert event_phase(frozen, datetime.fromisoformat('2026-12-04T00:00:00+08:00'))['state'] == 'ended'


def test_fashion_show_follows_frozen_realm_exchange_and_uses_earlier_play_cutoff():
    fashion = match_event_playbook('時裝秀｜900檔與1,100檔怎麼選')
    assert fashion['official_event_id'] == '6835774819' and fashion['target'] == 1100
    before = current_playbook(EVENT_PLAYBOOKS, datetime.fromisoformat('2026-12-03T12:00:00+08:00'))
    assert before['state'] == 'exchange' and before['guides'][0] == 'frozen-realm-preview'
    start = current_playbook(EVENT_PLAYBOOKS, datetime.fromisoformat('2026-12-04T00:00:00+08:00'))
    assert start['state'] == 'active' and start['guides'][0] == 'fashion-show-preview'
    exchange = event_phase(fashion, datetime.fromisoformat('2026-12-09T00:00:00+08:00'))
    assert exchange['state'] == 'exchange' and exchange['exchange_basis'] == '依官方規則推算'
    assert not exchange['can_spend']
    end = event_phase(fashion, datetime.fromisoformat('2026-12-10T00:00:00+08:00'))
    assert end['state'] == 'ended' and not end['can_spend']


def test_kite_flyer_takes_over_at_end_of_fashion_exchange_and_has_no_exchange_phase():
    kite = match_event_playbook('風箏幸運棋活動開啟！')
    assert kite['official_event_id'] == '6835781294' and kite['unit'] == '累計星星'
    today = current_playbook(EVENT_PLAYBOOKS, datetime.fromisoformat('2026-12-09T09:00:00+08:00'))
    assert today['state'] == 'exchange' and today['guides'][0] == 'fashion-show-preview'
    start = current_playbook(EVENT_PLAYBOOKS, datetime.fromisoformat('2026-12-10T00:00:00+08:00'))
    assert start['state'] == 'active' and start['guides'][0] == 'kite-flyer-board-2026'
    end = event_phase(kite, datetime.fromisoformat('2026-12-15T00:00:00+08:00'))
    assert end['state'] == 'ended' and not end['can_spend']
