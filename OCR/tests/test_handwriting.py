# -*- coding: utf-8 -*-
"""OC-B2 手寫文字辨識能力偵測測試。

驗證 detect_handwriting_capability()：
- PaddleOCR handwriting 模組存在 → available
- Gateway 宣告手寫支援 → available
- 兩者皆不可用 → unavailable（UI 顯示「手寫辨識未啟用」）
- 偵測發生例外 → unknown（保守，不假裝可用）
- format_handwriting_status() 正確渲染狀態列
"""
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

from service import (
    HW_AVAILABLE,
    HW_UNAVAILABLE,
    HW_UNKNOWN,
    HW_LABELS,
    detect_handwriting_capability,
    format_handwriting_status,
)


class TestDetectHandwritingCapability:
    def test_paddle_available(self):
        result = detect_handwriting_capability(
            paddle_check=lambda: True, gateway_check=lambda: False)
        assert result['state'] == HW_AVAILABLE
        assert result['paddle'] is True
        assert result['gateway'] is False

    def test_gateway_available(self):
        result = detect_handwriting_capability(
            paddle_check=lambda: False, gateway_check=lambda: True)
        assert result['state'] == HW_AVAILABLE
        assert result['paddle'] is False
        assert result['gateway'] is True

    def test_both_available(self):
        result = detect_handwriting_capability(
            paddle_check=lambda: True, gateway_check=lambda: True)
        assert result['state'] == HW_AVAILABLE
        assert result['paddle'] is True
        assert result['gateway'] is True

    def test_none_available(self):
        result = detect_handwriting_capability(
            paddle_check=lambda: False, gateway_check=lambda: False)
        assert result['state'] == HW_UNAVAILABLE
        assert result['paddle'] is False
        assert result['gateway'] is False

    def test_paddle_check_exception_gives_unknown(self):
        def bad_paddle():
            raise RuntimeError('import failed')
        result = detect_handwriting_capability(
            paddle_check=bad_paddle, gateway_check=lambda: False)
        assert result['state'] == HW_UNKNOWN

    def test_gateway_check_exception_gives_unknown(self):
        def bad_gateway():
            raise ConnectionError('gateway unreachable')
        result = detect_handwriting_capability(
            paddle_check=lambda: False, gateway_check=bad_gateway)
        assert result['state'] == HW_UNKNOWN

    def test_both_exceptions_give_unknown(self):
        def bad1():
            raise RuntimeError('a')
        def bad2():
            raise RuntimeError('b')
        result = detect_handwriting_capability(
            paddle_check=bad1, gateway_check=bad2)
        assert result['state'] == HW_UNKNOWN

    def test_label_matches_state(self):
        for state in (HW_AVAILABLE, HW_UNAVAILABLE, HW_UNKNOWN):
            assert state in HW_LABELS


class TestFormatHandwritingStatus:
    def test_available(self):
        result = detect_handwriting_capability(
            paddle_check=lambda: True, gateway_check=lambda: False)
        text = format_handwriting_status(result)
        assert HW_LABELS[HW_AVAILABLE] in text

    def test_unavailable_shows_disabled(self):
        result = detect_handwriting_capability(
            paddle_check=lambda: False, gateway_check=lambda: False)
        text = format_handwriting_status(result)
        assert HW_LABELS[HW_UNAVAILABLE] in text
        # 不得假裝可用
        assert '未啟用' in text or '不可用' in text

    def test_unknown(self):
        def bad():
            raise RuntimeError('x')
        result = detect_handwriting_capability(
            paddle_check=bad, gateway_check=lambda: False)
        text = format_handwriting_status(result)
        assert HW_LABELS[HW_UNKNOWN] in text

    def test_non_dict_returns_unknown_label(self):
        assert format_handwriting_status(None) == HW_LABELS[HW_UNKNOWN]
        assert format_handwriting_status('garbage') == HW_LABELS[HW_UNKNOWN]
