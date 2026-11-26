"""誰(段的 `agent`):抽取與句型模板成對放在一起。

- 字面:玩家字面 `AGENT_PLAYER_WORDS`、寫成描述的玩家 `DESCRIBED_PLAYERS`(「このカードの元々の持ち主」
  「手札があるプレイヤー」)與動作回指「ドローしたプレイヤー」;`AGENT_PATTERN` 給句型用。
- 抽取:`parse_agent`(玩家字面寫成預設接法時是方的字串,其他接法記 `{"side", "text"}`,
  動作回指記 `{"ref", "segment"}`);寫進段的 `agent` 一律走 `fill_agent`(同一格寫了兩處就不猜)。
- 模板:`render_agent`。預設接法 `agent_particle`(條件子句「が」、其餘「は」)兩邊共用。
"""

import re

from block_state import KIND_PROCEDURE, KIND_RESTRICTION
from segment_history import last_segment_doing
from structure_shape import REASON_CLAUSE, REASON_REF, REASON_TWICE, NoTemplate
from synonyms import ACTION_PAST
from zone_phrase import SIDE_WORDS


# 誰:玩家字面「自分/相手/お互い」與動作回指「ドローしたプレイヤー」(指回本區塊最近做過
# 那個動作的段);助詞 が/は(「お互いに」也是誰),後面可帶讀點。
PLAYER_REF_HEAD = "プレイヤー"
AGENT_PLAYER_WORDS = {"お互いのプレイヤー": "雙方各自", "相手プレイヤー": "對手",
                      "自分": "我方", "相手": "對手", "お互い": "雙方各自"}
# 寫成描述的玩家(站主 2026-11-26 定):(正規式, 方)。都記非預設字面 `{"side", "text"}`。
# 「このカードの元々の持ち主」記我方(送到對手場上時其實是對手,站主選照我方記);
# 「手札があるプレイヤー」這類「〜があるプレイヤー」是符合條件的每一方,記雙方各自。
DESCRIBED_PLAYERS = (("このカードの元々の持ち主", "我方"),
                     (f"[一-龥ァ-ヶー]+がある{PLAYER_REF_HEAD}", "雙方各自"))
_DESCRIBED_RES = tuple((re.compile(f"^(?:{pattern})$"), side)
                       for pattern, side in DESCRIBED_PLAYERS)
AGENT_PATTERN = ("|".join(AGENT_PLAYER_WORDS)
                 + "|" + "|".join(pattern for pattern, _ in DESCRIBED_PLAYERS)
                 + "|(?:" + "|".join(sorted(ACTION_PAST.values(), key=len, reverse=True))
                 + f"){PLAYER_REF_HEAD}")
_PLAYER_SIDES = {"我方": "自分", "對手": "相手", "雙方各自": "お互い"}
_AGENT_TEXT_RE = re.compile(f"^(?P<word>{AGENT_PATTERN})(?P<marker>が|は|(?<=お互い)に)、?$")


def _player_word_side(word):
    """玩家字面或描述的玩家 → 方;都不是(動作回指)回 None。"""
    if word in AGENT_PLAYER_WORDS:
        return AGENT_PLAYER_WORDS[word]
    return next((side for regex, side in _DESCRIBED_RES if regex.match(word)), None)


def agent_particle(kind):
    """誰的預設接法:條件子句是「相手が〜した時」,效果句是「自分は〜する」(全庫 66:0、31:1)。"""
    return "が" if kind in ("條件", "被代替") else "は"


def _kind_when_filled(seg):
    """段填誰的當下的類別。召喚條件區塊的召喚手續、限制是整句解析完才改寫的類別
    (`segment_extract.parse_sentence`),帶觸發形的原本是條件段:「自分が戦士族モンスターの召喚に成功した時、
    このカードを手札から特殊召喚できる」的「自分が」照條件子句的接法寫。"""
    if seg["kind"] in (KIND_PROCEDURE, KIND_RESTRICTION) and seg["trigger"]:
        return "條件"
    return seg["kind"]


def agent_side(agent):
    """agent 格 → 方(字串或玩家字面的 side);動作回指沒有靜態的方,回 None。"""
    if isinstance(agent, dict):
        return agent.get("side")
    return agent


def parse_agent(state, word, marker, pause, kind):
    """誰的字面 → (agent 格, 原因)。玩家字面寫成預設接法(條件段「相手が」、其餘「自分は」)時
    是方的字串;其他接法(「お互いに」「自分は、」)記 `{"side", "text"}`(同受方的玩家字面);
    寫成描述的玩家一律記 `{"side", "text"}`;「ドローしたプレイヤー」記 `{"ref", "segment"}`,
    接法要是預設的。"""
    text = word + marker + (pause or "")
    if word not in AGENT_PLAYER_WORDS and _player_word_side(word):
        return {"side": _player_word_side(word), "text": text}, None
    if word not in AGENT_PLAYER_WORDS:
        past = word[:-len(PLAYER_REF_HEAD)]
        action = next(a for a, p in ACTION_PAST.items() if p == past)
        seg_id = state.last_segment_of_action.get(action)
        if seg_id is None:
            return None, REASON_REF
        if marker + (pause or "") != agent_particle(kind):
            return None, REASON_CLAUSE
        return {"ref": word, "segment": seg_id}, None
    side = AGENT_PLAYER_WORDS[word]
    if text == word + agent_particle(kind) and SIDE_WORDS.get(word) == side:
        return side, None
    return {"side": side, "text": text}, None


def fill_agent(seg, state, word, marker, pause, kind):
    """誰的字面 → 寫進段的 `agent`;回傳解析不出的原因(寫好了回 None,這時段的格不動)。
    段上已經有誰(子句前文 `clause_front` 先填的)又再寫一次 → `REASON_TWICE`,不猜哪一處算數。
    簡單子句、抽牌、子句前文填誰都走這裡。"""
    if seg["agent"] is not None:
        return REASON_TWICE
    agent, reason = parse_agent(state, word, marker, pause, kind)
    if agent is None:
        return reason
    seg["agent"] = agent
    return None


def render_agent(agent, seg, card):
    """誰:方的字串寫預設接法(條件段「相手が」、其餘「自分は」);玩家字面
    `{"side", "text"}` 驗過玩家字與方一致再照字面;動作回指 `{"ref", "segment"}` 要指回這一段之前
    最後一個做過那個動作的段,接法是預設的。"""
    particle = agent_particle(_kind_when_filled(seg))
    if isinstance(agent, dict) and "ref" in agent:
        ref = agent["ref"] or ""
        past = ref[:-len(PLAYER_REF_HEAD)] if ref.endswith(PLAYER_REF_HEAD) else None
        action = next((a for a, p in ACTION_PAST.items() if p == past), None)
        if action is None or agent.get("segment") != last_segment_doing(action, seg, card):
            raise NoTemplate("誰的動作回指與先前的段不符")
        return ref + particle
    if isinstance(agent, dict):
        m = _AGENT_TEXT_RE.match(agent.get("text") or "")
        if not m or _player_word_side(m.group("word")) != agent.get("side"):
            raise NoTemplate(f"誰無模板:{agent}")
        return agent["text"]
    if agent not in _PLAYER_SIDES:
        raise NoTemplate(f"誰無模板:{agent}")
    return _PLAYER_SIDES[agent] + particle
