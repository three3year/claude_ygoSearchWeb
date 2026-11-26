"""抽取錯連帶規則推得的方錯(收尾摘要「抽取問題連帶的方錯」):

- 「フィールドのX と 自分の墓地のY を対象として」:寫在物件前的從只屬於前面的物件;後面的物件自己寫了
  位置時,它的從是自己的位置(`simple_clause.fill_clause`)。
- 「〜の数まで、相手は自身の墓地から〜」:子句前文認不得、但讀點後正好是誰的字面時,誰照樣填,
  自身與推得的到跟著那一方(`clause_front.fill_front`);段照舊標「物件前的字面認不得」。
- 「その効果は「相手は自身の〜」となる」:內嵌效果的段照綁定對調後存,誰是我方本來就對(守住慣例)。

走接縫一(建置出的結構)與接縫二(反向檢查);官方文本逐字寫在測試裡(`data/sources/` 不入版控)。
"""
import unittest

from card_structure import build_structures
from reverse_check import check_card
from structure_shape import iter_segments
from test_golden import card, faq

DAIDA_MONDO = 73898890  # 大儺主水
DAIDA_MONDO_TEXT = (
    "①：このカードが特殊召喚した場合、フィールドのカード１枚と自分の墓地の儀式モンスター１体を"
    "対象として発動できる。その２枚をデッキに戻す。")
JUNK_COLLECTOR = 58242947  # ジャンク・コレクター
JUNK_COLLECTOR_TEXT = (
    "フィールド上に表側表示で存在するこのカードと自分の墓地に存在する通常罠カード１枚を"
    "ゲームから除外して発動する。")
FINAL_LIGHT = 17956906  # 終幕の光
FINAL_LIGHT_TEXT = (
    "①：１０００の倍数のLPを払い、払ったLP１０００につき１体、自分の墓地の「ワルキューレ」"
    "モンスターを対象として発動できる（同名カードは１枚まで）。そのモンスターを特殊召喚する。"
    "その後、この効果で特殊召喚したモンスターの数まで、相手は自身の墓地から攻撃力２０００以下の"
    "モンスターを選んで特殊召喚できる。")
DECK_DESTRUCTION_VIRUS = 85555787  # 悪のデッキ破壊ウイルス
DECK_DESTRUCTION_VIRUS_TEXT = (
    "①：自分フィールドの攻撃力３０００以下の闇属性モンスター１体をリリースして発動できる。"
    "そのモンスターの攻撃力５００につき１枚、相手は自身の手札・デッキからカードを選んで破壊する。")
GRAPHA = 39552584  # 暗黒界の龍神王 グラファ
GRAPHA_TEXT = (
    "①：相手がモンスターの効果・通常魔法・通常罠カードを発動した時に発動できる。"
    "その効果は「相手は自身の手札を１枚選んで捨てる」となる。")


def build(cid, name_ja, text, **kw):
    structures, _ = build_structures([card(cid, name_ja=name_ja, **kw)],
                                     [faq(cid, name_ja, text)])
    return structures[0]


def segments(structure):
    return [seg for block in structure["blocks"] for _, seg in iter_segments(block)]


def segment_with(structure, literal):
    return next(seg for seg in segments(structure) if literal in seg["text"])


def zones(pos):
    return [(z["zone"], z["side"], z["side_source"]) for z in pos["zones"]] if pos else None


class SharedFrontFromTest(unittest.TestCase):
    """寫在物件前的從只屬於前面的物件;後面的物件自己寫了位置時,從是它自己的位置。"""

    def test_later_object_with_its_own_zone_is_taken_from_there(self):
        structure = build(DAIDA_MONDO, "大儺主水", DAIDA_MONDO_TEXT)
        seg = segment_with(structure, "対象として")
        self.assertEqual([zones(line["from"]) for line in seg["lines"]],
                         [[("場上", "任一方", "規則")], [("墓地", "我方", "規則")]])
        self.assertEqual([line["from"]["source"] for line in seg["lines"]], ["明寫", "繼承"])

    def test_old_style_front_from_belongs_to_this_card_only(self):
        structure = build(JUNK_COLLECTOR, "ジャンク・コレクター", JUNK_COLLECTOR_TEXT)
        seg = segment_with(structure, "ゲームから除外して")
        self.assertEqual([zones(line["from"]) for line in seg["lines"]],
                         [[("場上", "任一方", "規則")], [("墓地", "我方", "規則")]])

    def test_later_object_without_its_own_zone_still_shares_the_front_from(self):
        structure = build(1, "テスト", "①：自分フィールドの魔法カード１枚と罠カード１枚を対象として"
                                      "発動できる。そのカードを破壊する。")
        seg = segment_with(structure, "対象として")
        self.assertEqual([zones(line["from"]) for line in seg["lines"]],
                         [[("場上", "我方", "明寫")], [("場上", "我方", "明寫")]])

    def test_later_object_on_the_other_side_of_the_same_zone(self):
        structure = build(1, "テスト", "①：自分の墓地のアンデット族モンスター１体と相手の墓地のモンスター"
                                      "１体を対象として発動できる。")
        seg = segment_with(structure, "対象として")
        self.assertEqual([zones(line["from"]) for line in seg["lines"]],
                         [[("墓地", "我方", "明寫")], [("墓地", "對手", "規則")]])

    def test_later_object_on_either_side_of_the_field(self):
        structure = build(1, "テスト", "①：自分フィールドの魔法・罠カード１枚とフィールドのモンスター"
                                      "１体を対象として発動できる。")
        seg = segment_with(structure, "対象として")
        self.assertEqual([zones(line["from"]) for line in seg["lines"]],
                         [[("場上", "我方", "明寫")], [("場上", "任一方", "規則")]])

    def test_later_object_in_the_same_zone_keeps_the_shared_from(self):
        structure = build(1, "テスト", "①：手札のこのカードと手札のチューナー１体を相手に見せて発動できる。")
        seg = segment_with(structure, "相手に見せて")
        self.assertEqual([zones(line["from"]) for line in seg["lines"]],
                         [[("手牌", "我方", "預設")], [("手牌", "我方", "預設")]])
        self.assertEqual([line["from"]["source"] for line in seg["lines"]], ["明寫", "明寫"])

    def test_reversed_template_still_matches_the_text(self):
        for cid, name, text, literal in (
                (DAIDA_MONDO, "大儺主水", DAIDA_MONDO_TEXT, "対象として"),
                (JUNK_COLLECTOR, "ジャンク・コレクター", JUNK_COLLECTOR_TEXT, "ゲームから除外して"),
                (1, "テスト", "①：自分の墓地のモンスター１体とフィールドのカード１枚を"
                             "対象として発動できる。そのカードを破壊する。", "対象として")):
            structure = build(cid, name, text)
            seg_id = segment_with(structure, literal)["id"]
            self.assertEqual([f for f in check_card(structure) if f["segment"] == seg_id], [],
                             text)

    def test_front_from_does_not_spread_onto_a_later_field_object(self):
        structure = build(1, "テスト", "①：自分の墓地のモンスター１体とフィールドのカード１枚を"
                                      "対象として発動できる。そのカードを破壊する。")
        seg = segment_with(structure, "対象として")
        self.assertEqual([zones(line["from"]) for line in seg["lines"]],
                         [[("墓地", "我方", "明寫")], [("場上", "任一方", "規則")]])


class AgentAfterUnreadFrontTest(unittest.TestCase):
    """前文認不得、讀點後是誰的字面:誰照樣填,自身與推得的到跟著它;段照舊解析不出。"""

    def test_opponent_special_summons_from_own_graveyard_to_own_field(self):
        structure = build(FINAL_LIGHT, "終幕の光", FINAL_LIGHT_TEXT, type=0x2)
        seg = segment_with(structure, "相手は自身の墓地から")
        self.assertEqual(seg["agent"], "對手")
        self.assertEqual(zones(seg["lines"][0]["from"]), [("墓地", "對手", "規則")])
        self.assertEqual(zones(seg["lines"][0]["to"]), [("場上", "對手", "預設")])
        self.assertEqual(seg["unparsed"], {"reason": "物件前的字面認不得"})

    def test_opponent_destroys_from_own_hand_and_deck(self):
        structure = build(DECK_DESTRUCTION_VIRUS, "悪のデッキ破壊ウイルス",
                          DECK_DESTRUCTION_VIRUS_TEXT, type=0x4)
        seg = segment_with(structure, "相手は自身の手札・デッキから")
        self.assertEqual(seg["agent"], "對手")
        self.assertEqual(zones(seg["lines"][0]["from"]),
                         [("手牌", "對手", "規則"), ("牌組", "對手", "規則")])
        self.assertEqual(seg["unparsed"], {"reason": "物件前的字面認不得"})

    def test_front_without_agent_after_the_pause_fills_nothing(self):
        structure = build(1, "テスト", "①：そのモンスターの元々の持ち主は、自身のデッキから"
                                      "魔法カード１枚を手札に加える。")
        seg = segment_with(structure, "自身のデッキから")
        self.assertIsNone(seg["agent"])
        self.assertEqual(seg["unparsed"], {"reason": "物件前的字面認不得"})


class DescribedPlayerAgentTest(unittest.TestCase):
    """寫成描述的玩家:「このカードの元々の持ち主は」記我方(站主 2026-11-26 選 a)、
    「手札があるプレイヤーは」記雙方各自;都是非預設字面 `{"side", "text"}`,自身照它推。"""

    def test_original_owner_of_this_card_is_own_side(self):
        structure = build(1, "テスト", "①：このカードの元々の持ち主は、自身のデッキから"
                                      "魔法カード１枚を手札に加える。")
        seg = segment_with(structure, "自身のデッキから")
        self.assertEqual(seg["agent"], {"side": "我方", "text": "このカードの元々の持ち主は、"})
        self.assertEqual(zones(seg["lines"][0]["from"]), [("牌組", "我方", "規則")])
        self.assertIsNone(seg["unparsed"])

    def test_original_owner_without_pause(self):
        structure = build(1, "テスト", "①：このカードの元々の持ち主は自身のデッキから"
                                      "魔法カード１枚を手札に加える。")
        seg = segment_with(structure, "自身のデッキから")
        self.assertEqual(seg["agent"], {"side": "我方", "text": "このカードの元々の持ち主は"})

    def test_player_with_cards_in_hand_is_each_player(self):
        structure = build(1, "テスト", "①：手札があるプレイヤーは自身の手札を１枚選んで捨てる。")
        seg = segment_with(structure, "自身の手札")
        self.assertEqual(seg["agent"], {"side": "雙方各自", "text": "手札があるプレイヤーは"})
        # 誰是雙方各自時自身推成任一方(規則推得的方第四條,既有規則)。
        self.assertEqual(zones(seg["lines"][0]["from"]), [("手牌", "任一方", "規則")])
        self.assertIsNone(seg["unparsed"])

    def test_player_with_cards_in_hand_after_a_pause(self):
        structure = build(1, "テスト", "①：手札があるプレイヤーは、その手札を全て捨てる。")
        seg = segment_with(structure, "その手札を全て捨てる")
        self.assertEqual(seg["agent"], {"side": "雙方各自", "text": "手札があるプレイヤーは、"})

    def test_described_players_pass_reverse_check(self):
        for text in ("①：このカードの元々の持ち主は、自身のデッキから魔法カード１枚を手札に加える。",
                     "①：手札があるプレイヤーは自身の手札を１枚選んで捨てる。"):
            self.assertEqual(check_card(build(1, "テスト", text)), [], text)


class ChangedEffectAgentTest(unittest.TestCase):
    """「その効果は「相手は〜」となる」:換掉後的效果仍是對手的效果,裡面的「相手」是這張卡這一方。"""

    def test_opponent_in_changed_effect_is_this_cards_side(self):
        structure = build(GRAPHA, "暗黒界の龍神王 グラファ", GRAPHA_TEXT)
        seg = segment_with(structure, "相手は自身の手札")
        self.assertEqual(seg["agent"], "我方")
        self.assertEqual(zones(seg["lines"][0]["from"]), [("手牌", "我方", "規則")])


if __name__ == "__main__":
    unittest.main()
