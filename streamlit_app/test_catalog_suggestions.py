"""A missed name may offer a new search, never a silent correction."""
import pytest

import guide_content as content
from data_engine import load_collectible_catalog
from test_decision_ui import boot, by_label


CATALOG = load_collectible_catalog()


@pytest.mark.parametrize("typo", [
    "暗物貭傀儡", "暗物傀儡", "暗物質傀傀儡", "暗物質儡傀", "請問收藏品暗物貭傀儡？",
])
def test_near_names_are_separate_from_actual_matches(typo):
    assert not content.search_collectibles(CATALOG, typo)
    assert not content.search_guides(content.GUIDES, typo)
    assert [i["name"] for i in content.suggested_collectibles(CATALOG, typo)] == ["暗物質傀儡"]


@pytest.mark.parametrize("query", [
    "", "暗物", "暗物質", "暗物質魁儡", "水元素之珠", "時間軸魔術方", "231", "暗物質傀儡２",
    "暗物質傀儡黃五星", "三號化合物", "暗物質傀儡A", "兌換碼", "帳號", "暗物質傀儡序號", "暗物之花",
])
def test_exact_partial_alias_protected_and_unrelated_inputs_are_not_corrected(query):
    assert content.suggested_collectibles(CATALOG, query) == []


def test_suggestions_respect_scope_and_limit():
    subset = [i for i in CATALOG if i["name"] == "風元素之珠"]
    assert content.suggested_collectibles(subset, "元元素之珠") == subset
    assert len(content.suggested_collectibles(CATALOG, "元元素之珠")) == 3


@pytest.mark.parametrize("page, field, category_widget", [
    ("攻略首頁", "搜尋攻略", "radio"),
    ("資料庫", "搜尋本站攻略", "selectbox"),
])
def test_user_chooses_a_retry_and_keeps_the_current_category(page, field, category_widget):
    app = boot(page)
    by_label(app.text_input, field).set_value("暗物貭傀儡").run()
    by_label(getattr(app, category_widget), "攻略分類").set_value("收藏典藏").run()
    assert by_label(app.text_input, field).value == "暗物貭傀儡"
    assert not any("收藏名稱" in e.label for e in app.expander)
    by_label(app.button, "改查「暗物質傀儡」").click().run()
    assert not app.exception and "guide" not in app.query_params
    assert by_label(app.text_input, field).value == "暗物質傀儡"
    assert by_label(getattr(app, category_widget), "攻略分類").value == "收藏典藏"
    assert any("收藏名稱" in e.label for e in app.expander)
    assert not any(b.label.startswith("改查「") for b in app.button)


def test_alias_returns_directly_and_non_collection_category_does_not_suggest_names():
    app = boot("攻略首頁")
    by_label(app.text_input, "搜尋攻略").set_value("時間軸魔術方").run()
    assert any("時間線魔術方塊" in m.value for m in app.markdown)
    assert not any(b.label.startswith("改查「") for b in app.button)
    by_label(app.radio, "攻略分類").set_value("裝備神鑄")
    by_label(app.text_input, "搜尋攻略").set_value("暗物貭傀儡").run()
    assert not app.exception and not any(b.label.startswith("改查「") for b in app.button)


def test_full_catalog_retry_respects_quality_and_edition_filters():
    app = boot("資料庫")
    app.button(key="index_catalog").click().run()
    by_label(app.selectbox, "品質").set_value("史詩")
    by_label(app.selectbox, "分類").set_value("第9期")
    by_label(app.text_input, "搜尋收藏品").set_value("暗物貭傀儡").run()
    assert not app.exception and not any(b.label.startswith("改查「") for b in app.button)
    by_label(app.selectbox, "品質").set_value("傳奇").run()
    assert by_label(app.text_input, "搜尋收藏品").value == "暗物貭傀儡"
    by_label(app.button, "改查「暗物質傀儡」").click().run()
    assert not app.exception and by_label(app.text_input, "搜尋收藏品").value == "暗物質傀儡"
    assert by_label(app.selectbox, "品質").value == "傳奇"
    assert by_label(app.selectbox, "分類").value == "第9期"
    assert app.dataframe[-1].value["編號"].tolist() == [231]
    by_label(app.text_input, "搜尋收藏品").set_value("時間軸魔術方").run()
    assert not any(b.label.startswith("改查「") for b in app.button)
    assert app.dataframe[-1].value["編號"].tolist() == [232]


def test_treasure_search_uses_actual_category_not_edition_zero():
    assert not content.search_collectibles(CATALOG, "第0期")
    assert len(content.search_collectibles(CATALOG, "至寶收藏")) == 2
    app = boot("攻略首頁")
    by_label(app.text_input, "搜尋攻略").set_value("294").run()
    card = next(m.value for m in app.markdown if "#294" in m.value)
    assert "至寶收藏" in card and "第0期" not in card
