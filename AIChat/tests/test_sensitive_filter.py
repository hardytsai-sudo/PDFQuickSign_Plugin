"""CH-A3 敏感內容過濾／本地化選項測試。

驗證兩種阻擋路徑：
1. 「僅本機模型」開關：非本機路由時拒絕發送
2. 關鍵字清單命中時阻擋該次請求
設定解讀（read_settings dict）容錯、向後相容（無設定 = 全放行）。
"""
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

from service import (
    is_local_route, check_local_only, check_keywords, evaluate_request,
)


class TestIsLocalRoute:
    def test_localhost(self):
        assert is_local_route('http://localhost:11434/v1') is True

    def test_loopback_ip(self):
        assert is_local_route('http://127.0.0.1:8080/chat/completions') is True

    def test_ipv6_loopback(self):
        assert is_local_route('http://[::1]:11434/v1') is True

    def test_public_host_not_local(self):
        assert is_local_route('https://api.openai.com/v1') is False

    def test_lan_ip_conservatively_not_local(self):
        # 保守原則：LAN IP 不視為本機（避免誤判為安全路由）。
        assert is_local_route('http://192.168.1.10:11434/v1') is False

    def test_empty_or_garbage_not_local(self):
        assert is_local_route('') is False
        assert is_local_route(None) is False


class TestCheckLocalOnly:
    def test_disabled_allows_any_route(self):
        ok, reason = check_local_only({'local_only': False}, 'https://api.openai.com/v1')
        assert ok is True and reason == ''

    def test_enabled_local_route_allowed(self):
        ok, _ = check_local_only({'local_only': True}, 'http://localhost:11434/v1')
        assert ok is True

    def test_enabled_remote_route_blocked(self):
        ok, reason = check_local_only({'local_only': True}, 'https://api.openai.com/v1')
        assert ok is False
        assert '本機' in reason  # 提示需改用本機模型

    def test_missing_settings_allows(self):
        ok, _ = check_local_only({}, 'https://api.openai.com/v1')
        assert ok is True


class TestCheckKeywords:
    def test_no_keywords_allows(self):
        blocked, matched = check_keywords('問題', '文件內容', [])
        assert blocked is False and matched == []

    def test_keyword_in_question_blocks(self):
        blocked, matched = check_keywords('請查詢密鑰', '', ['密鑰'])
        assert blocked is True and matched == ['密鑰']

    def test_keyword_in_document_blocks(self):
        blocked, matched = check_keywords('摘要', '文件含 機密資料 字樣', ['機密'])
        assert blocked is True and matched == ['機密']

    def test_multiple_keywords_reports_all(self):
        blocked, matched = check_keywords('A 與 B', '', ['A', 'B', 'C'])
        assert blocked is True and matched == ['A', 'B']

    def test_case_insensitive_for_ascii(self):
        blocked, matched = check_keywords('send SECRET now', '', ['secret'])
        assert blocked is True and matched == ['secret']

    def test_no_match_allows(self):
        blocked, matched = check_keywords('一般問題', '一般內容', ['密鑰', '機密'])
        assert blocked is False and matched == []


class TestEvaluateRequest:
    def test_clean_request_allowed(self):
        d = evaluate_request({}, 'https://api.openai.com/v1', '問題', '內容')
        assert d['allowed'] is True and d['reasons'] == []

    def test_local_only_blocks_remote(self):
        d = evaluate_request({'local_only': True}, 'https://remote.example/v1',
                             '問題', '內容')
        assert d['allowed'] is False
        assert any('本機' in r for r in d['reasons'])

    def test_keyword_blocks(self):
        d = evaluate_request({'blocked_keywords': ['機密']},
                             'http://localhost:11434/v1', '問題', '含機密')
        assert d['allowed'] is False
        assert d['matched_keywords'] == ['機密']

    def test_both_reasons_reported_together(self):
        d = evaluate_request({'local_only': True, 'blocked_keywords': ['機密']},
                             'https://remote.example/v1', '問題', '含機密')
        assert d['allowed'] is False and len(d['reasons']) == 2

    def test_settings_accept_comma_string(self):
        # write_settings 可能存成逗號字串而非 list，需容錯。
        d = evaluate_request({'blocked_keywords': '機密,密鑰'},
                             'http://localhost:1/v1', '問題', '含機密')
        assert d['allowed'] is False and d['matched_keywords'] == ['機密']

    def test_empty_keyword_entries_ignored(self):
        # 空條目與空白條目應被忽略；'機密' 命中文件文字。
        blocked, matched = check_keywords('問題', '含機密的內容', ['', '  ', '機密'])
        assert blocked is True and matched == ['機密']
