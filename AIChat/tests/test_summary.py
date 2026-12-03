"""CH-A1 文件摘要測試。

驗證 build_summary_messages() 產生正確的 AI 訊息（含 20,000 字截斷與頁範圍標註），
沿用 host.ask_ai 傳輸層契約。不依賴真實網路或模型。
"""
from pathlib import Path
import sys

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

from service import build_summary_messages


class TestBuildSummaryMessages:
    def test_basic_summary(self):
        msgs = build_summary_messages("文件內容ABC")
        assert len(msgs) == 2
        assert msgs[0]["role"] == "system"
        assert msgs[1]["role"] == "user"
        assert "摘要" in msgs[0]["content"]
        assert "文件內容ABC" in msgs[1]["content"]

    def test_truncation_at_20000(self):
        from service import prepare_summary_text, SUMMARY_CHAR_LIMIT
        text = "A" * 25000
        sent, truncated = prepare_summary_text(text)
        assert len(sent) == SUMMARY_CHAR_LIMIT
        assert truncated is True
        # truncated=True 時截斷提示應出現
        msgs = build_summary_messages(sent, truncated=True)
        assert "超出" in msgs[0]["content"] and "20000" in msgs[0]["content"]

    def test_no_truncation_when_within_limit(self):
        from service import prepare_summary_text
        sent, truncated = prepare_summary_text("短文字")
        assert sent == "短文字"
        assert truncated is False

    def test_page_range_included(self):
        msgs = build_summary_messages("內容", page_range=(1, 3))
        combined = msgs[0]["content"] + msgs[1]["content"]
        assert "1" in combined and "3" in combined

    def test_no_page_range(self):
        msgs = build_summary_messages("內容")
        # 不應有頁範圍標註
        assert "頁範圍" not in msgs[0]["content"] or "第" not in msgs[0]["content"]

    def test_empty_text(self):
        msgs = build_summary_messages("")
        assert len(msgs) == 2
        assert msgs[1]["role"] == "user"

    def test_short_text_no_truncation_note(self):
        msgs = build_summary_messages("短文字")
        # 短文字不應有截斷提示
        system = msgs[0]["content"]
        assert "超出" not in system or "20000" not in system
