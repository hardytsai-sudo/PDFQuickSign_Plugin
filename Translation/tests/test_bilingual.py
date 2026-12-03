"""TR-A2 雙語對照輸出測試。

驗證：
- supports_bilingual() 能力偵測（支援/不支援/未知）
- build_bilingual_pairs() 逐塊對齊原文/譯文（等長、缺塊補空、多餘塊處理）
- export_bilingual_html() 並排/上下對照報告輸出（含文字與版面結構）
- 不支援路徑回傳明確標記供 UI 顯示「此文件不支援雙語輸出」
"""
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

from service import (
    supports_bilingual, build_bilingual_pairs, export_bilingual_html,
    BILINGUAL_UNSUPPORTED_MESSAGE,
)


class TestSupportsBilingual:
    def test_supported_flag_true(self):
        assert supports_bilingual({'bilingual': True}) is True

    def test_supported_flag_false(self):
        assert supports_bilingual({'bilingual': False}) is False

    def test_missing_info_defaults_unsupported(self):
        # 未知後端能力時保守視為不支援（UI 明示而非假裝可用）。
        assert supports_bilingual({}) is False
        assert supports_bilingual(None) is False

    def test_capabilities_list(self):
        info = {'capabilities': ['translate', 'bilingual']}
        assert supports_bilingual(info) is True

    def test_capabilities_without_bilingual(self):
        info = {'capabilities': ['translate']}
        assert supports_bilingual(info) is False


class TestBuildBilingualPairs:
    def test_equal_blocks_aligned(self):
        src = ['第一段原文', '第二段原文']
        tgt = ['First paragraph', 'Second paragraph']
        pairs = build_bilingual_pairs(src, tgt)
        assert pairs == [
            {'source': '第一段原文', 'target': 'First paragraph'},
            {'source': '第二段原文', 'target': 'Second paragraph'},
        ]

    def test_target_shorter_pads_empty(self):
        pairs = build_bilingual_pairs(['甲', '乙'], ['A'])
        assert len(pairs) == 2
        assert pairs[0] == {'source': '甲', 'target': 'A'}
        assert pairs[1]['source'] == '乙'
        assert pairs[1]['target'] == ''

    def test_source_shorter_pads_empty(self):
        pairs = build_bilingual_pairs(['甲'], ['A', 'B'])
        assert len(pairs) == 2
        assert pairs[1] == {'source': '', 'target': 'B'}

    def test_empty_inputs(self):
        assert build_bilingual_pairs([], []) == []
        assert build_bilingual_pairs(None, None) == []

    def test_strings_treated_as_single_block(self):
        pairs = build_bilingual_pairs('整段原文', 'Whole text')
        assert pairs == [{'source': '整段原文', 'target': 'Whole text'}]


class TestExportBilingualHtml:
    def _pairs(self):
        return [
            {'source': '第一段原文', 'target': 'First paragraph'},
            {'source': '第二段原文', 'target': ''},
        ]

    def test_side_by_side_layout(self, tmp_path):
        out = tmp_path / 'bilingual.html'
        export_bilingual_html(self._pairs(), out, layout='side_by_side')
        html = out.read_text(encoding='utf-8')
        assert '<table' in html  # 並排以表格呈現
        assert '第一段原文' in html and 'First paragraph' in html
        assert '第二段原文' in html

    def test_stacked_layout(self, tmp_path):
        out = tmp_path / 'stacked.html'
        export_bilingual_html(self._pairs(), out, layout='stacked')
        html = out.read_text(encoding='utf-8')
        # 上下對照：不使用表格，原文與譯文以區塊堆疊
        assert '<table' not in html
        assert '第一段原文' in html and 'First paragraph' in html

    def test_escapes_html_in_content(self, tmp_path):
        out = tmp_path / 'esc.html'
        pairs = [{'source': '<script>alert(1)</script>', 'target': 'ok'}]
        export_bilingual_html(pairs, out)
        html = out.read_text(encoding='utf-8')
        assert '<script>' not in html
        assert '&lt;script&gt;' in html

    def test_invalid_layout_raises(self, tmp_path):
        import pytest
        with pytest.raises(ValueError):
            export_bilingual_html(self._pairs(), tmp_path / 'x.html', layout='diagonal')


class TestUnsupportedMessage:
    def test_message_is_user_facing(self):
        assert '不支援雙語輸出' in BILINGUAL_UNSUPPORTED_MESSAGE
