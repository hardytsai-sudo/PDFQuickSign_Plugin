"""CH-A2 多輪對話上下文記憶測試。

驗證 ConversationMemory：
- 第二輪請求包含第一輪問答（user + assistant）
- 超過 max_turns 時淘汰最舊
- reset() 清空 context（切換文件／關閉外掛）
- 空 history 時只回傳 [system?, user]
"""
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

from service import ConversationMemory, DEFAULT_CONTEXT_TURNS


class TestConversationMemory:
    def test_second_turn_includes_first(self):
        mem = ConversationMemory(max_turns=10)
        mem.add_turn("文件主旨是什麼？", "主旨是合約條款。")
        msgs = mem.build_messages("那期限呢？", system_prompt="sys")
        roles = [m["role"] for m in msgs]
        assert roles == ["system", "user", "assistant", "user"]
        assert msgs[1]["content"] == "文件主旨是什麼？"
        assert msgs[2]["content"] == "主旨是合約條款。"
        assert msgs[3]["content"] == "那期限呢？"

    def test_empty_context_only_user(self):
        mem = ConversationMemory(max_turns=10)
        msgs = mem.build_messages("第一個問題")
        roles = [m["role"] for m in msgs]
        assert roles == ["user"]
        assert msgs[0]["content"] == "第一個問題"

    def test_empty_context_with_system(self):
        mem = ConversationMemory(max_turns=10)
        msgs = mem.build_messages("第一個問題", system_prompt="sys")
        roles = [m["role"] for m in msgs]
        assert roles == ["system", "user"]

    def test_evicts_oldest_beyond_max(self):
        mem = ConversationMemory(max_turns=2)
        mem.add_turn("Q1", "A1")
        mem.add_turn("Q2", "A2")
        mem.add_turn("Q3", "A3")  # 應淘汰 Q1/A1
        assert mem.turn_count() == 2
        msgs = mem.build_messages("Q4")
        contents = [m["content"] for m in msgs]
        assert "Q1" not in contents
        assert "A1" not in contents
        assert "Q3" in contents

    def test_reset_clears_all(self):
        mem = ConversationMemory(max_turns=10)
        mem.add_turn("Q1", "A1")
        mem.add_turn("Q2", "A2")
        mem.reset()
        assert mem.turn_count() == 0
        msgs = mem.build_messages("新问题")
        roles = [m["role"] for m in msgs]
        assert roles == ["user"]

    def test_default_max_turns_is_10(self):
        mem = ConversationMemory()
        assert mem.max_turns == DEFAULT_CONTEXT_TURNS == 10

    def test_add_turn_ignores_empty(self):
        mem = ConversationMemory(max_turns=5)
        mem.add_turn("", "A")
        mem.add_turn("Q", "")
        mem.add_turn(None, None)
        assert mem.turn_count() == 0

    def test_multiple_turns_ordered_correctly(self):
        mem = ConversationMemory(max_turns=10)
        mem.add_turn("第一輪", "第一輪答")
        mem.add_turn("第二輪", "第二輪答")
        msgs = mem.build_messages("第三輪問題")
        # 順序：user(1), assistant(1), user(2), assistant(2), user(3)
        assert msgs[0]["content"] == "第一輪"
        assert msgs[1]["content"] == "第一輪答"
        assert msgs[2]["content"] == "第二輪"
        assert msgs[3]["content"] == "第二輪答"
        assert msgs[4]["content"] == "第三輪問題"

    def test_context_only_qa_pairs_no_document_content(self):
        """context 中只應有問答對，不混入文件內容。"""
        mem = ConversationMemory(max_turns=5)
        mem.add_turn("請摘要", "這是摘要結果")
        msgs = mem.build_messages("補充問題")
        for m in msgs:
            assert m["role"] in ("user", "assistant")


class TestAskWithMemory:
    """ask() 整合 ConversationMemory：第二輪請求帶入第一輪問答。"""

    def _capture(self, memory):
        captured = {}

        def fake_request_json(method, url, payload, **kw):
            captured['payload'] = payload
            return {'choices': [{'message': {'content': '回答內容'}}]}

        from service import ask
        ans = ask('http://x/v1', 'm', '第二輪問題', '文件文字', False,
                  fake_request_json, RuntimeError, memory=memory)
        assert ans == '回答內容'
        return captured['payload']

    def test_second_turn_payload_includes_first(self):
        mem = ConversationMemory(max_turns=10)
        mem.add_turn('第一輪問題', '第一輪回答')
        payload = self._capture(mem)
        roles = [m['role'] for m in payload['messages']]
        assert roles == ['system', 'user', 'assistant', 'user']
        assert '第一輪問題' in payload['messages'][1]['content']
        assert '第一輪回答' in payload['messages'][2]['content']
        assert '第二輪問題' in payload['messages'][3]['content']

    def test_no_memory_backward_compatible(self):
        """不傳 memory 時行為與原 ask() 完全相同（system + user）。"""
        captured = {}

        def fake_request_json(method, url, payload, **kw):
            captured['payload'] = payload
            return {'choices': [{'message': {'content': 'ok'}}]}

        from service import ask
        ask('http://x/v1', 'm', '問題', '文件文字', False,
            fake_request_json, RuntimeError)
        roles = [m['role'] for m in captured['payload']['messages']]
        assert roles == ['system', 'user']

    def test_empty_memory_same_as_no_memory(self):
        mem = ConversationMemory()  # 無任何輪次
        payload = self._capture(mem)
        roles = [m['role'] for m in payload['messages']]
        assert roles == ['system', 'user']
