"""CH-B1 跨文件問答測試。

驗證多文件內容組裝層：
- 每份文件以【檔案：<檔名>】標註來源段落
- 上限 5 份（MAX_MULTI_DOCS）
- 各文件截斷至 per-file limit（預設 SUMMARY_CHAR_LIMIT），notes 回報截斷/無文字
- build_multi_doc_messages() 產生正確訊息結構（含 memory 多輪上下文）
- ask_multi() 沿用既有傳輸層（mock request_json）
"""
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

from service import (
    MAX_MULTI_DOCS,
    SUMMARY_CHAR_LIMIT,
    build_multi_doc_context,
    build_multi_doc_messages,
    ask_multi,
    ConversationMemory,
)


def _mock_request_json(captured):
    def fake(method, url, body, timeout=None, headers=None):
        captured.append({'method': method, 'url': url, 'body': body,
                         'timeout': timeout, 'headers': headers})
        return {'choices': [{'message': {'content': '跨文件答案'}}]}
    return fake


class TestBuildMultiDocContext:
    def test_single_doc_labeled_with_filename(self):
        combined, notes = build_multi_doc_context([('合約A.pdf', '內容甲')])
        assert '【檔案：合約A.pdf】' in combined
        assert '內容甲' in combined
        assert notes == []

    def test_multiple_docs_all_present_and_labeled_in_order(self):
        docs = [('文件1.pdf', '段落一'), ('文件2.pdf', '段落二'),
                ('文件3.pdf', '段落三')]
        combined, notes = build_multi_doc_context(docs)
        for name, text in docs:
            assert f'【檔案：{name}】' in combined
            assert text in combined
        # 檔名順序保留
        assert combined.index('文件1.pdf') < combined.index('文件2.pdf') \
            < combined.index('文件3.pdf')

    def test_max_5_files_enforced(self):
        docs = [(f'f{i}.pdf', f'text{i}') for i in range(6)]
        try:
            build_multi_doc_context(docs)
            assert False, '應拋 ValueError'
        except ValueError as e:
            assert str(MAX_MULTI_DOCS) in str(e)

    def test_exactly_5_files_ok(self):
        docs = [(f'f{i}.pdf', f'text{i}') for i in range(5)]
        combined, notes = build_multi_doc_context(docs)
        assert len(notes) == 0
        for i in range(5):
            assert f'【檔案：f{i}.pdf】' in combined

    def test_empty_filename_raises(self):
        try:
            build_multi_doc_context([('', '內容')])
            assert False, '應拋 ValueError'
        except ValueError:
            pass

    def test_none_filename_raises(self):
        try:
            build_multi_doc_context([(None, '內容')])
            assert False, '應拋 ValueError'
        except ValueError:
            pass

    def test_per_file_truncation_and_note(self):
        long_text = 'X' * (SUMMARY_CHAR_LIMIT + 100)
        combined, notes = build_multi_doc_context([('長文.pdf', long_text)])
        assert len(notes) == 1
        assert '長文.pdf' in notes[0]
        # 截斷後內容不超過 per-file limit（標註文字另計）
        assert 'X' * SUMMARY_CHAR_LIMIT in combined
        assert 'X' * (SUMMARY_CHAR_LIMIT + 100) not in combined

    def test_custom_per_doc_limit(self):
        combined, notes = build_multi_doc_context([('a.pdf', 'ABCDEF')],
                                                  per_doc_limit=3)
        assert len(notes) == 1
        assert 'ABC' in combined
        assert 'DEF' not in combined

    def test_empty_text_marked_and_noted(self):
        combined, notes = build_multi_doc_context([('a.pdf', ''), ('b.pdf', None)])
        assert '【檔案：a.pdf】' in combined and '【檔案：b.pdf】' in combined
        assert len(notes) == 2
        assert any('a.pdf' in n for n in notes)
        assert any('b.pdf' in n for n in notes)

    def test_short_docs_no_notes(self):
        docs = [(f'a{i}.pdf', '短') for i in range(5)]
        combined, notes = build_multi_doc_context(docs)
        assert notes == []


class TestBuildMultiDocMessages:
    def test_structure(self):
        docs = [('甲.pdf', '甲內容'), ('乙.pdf', '乙內容')]
        msgs = build_multi_doc_messages('兩份文件的差異？', docs)
        assert len(msgs) == 2
        assert msgs[0]['role'] == 'system'
        assert msgs[1]['role'] == 'user'
        # 系統提示強調多文件與檔名標註
        assert '多份' in msgs[0]['content'] or '多文件' in msgs[0]['content']
        assert '【檔案：' in msgs[0]['content']
        # user 內容含兩份檔名、文字與問題
        for name, text in docs:
            assert f'【檔案：{name}】' in msgs[1]['content']
            assert text in msgs[1]['content']
        assert '兩份文件的差異？' in msgs[1]['content']

    def test_truncation_note_in_system(self):
        fill = 'Z' * (SUMMARY_CHAR_LIMIT + 50)
        docs = [('長.pdf', fill)]
        msgs = build_multi_doc_messages('問題', docs)
        assert '超出' in msgs[0]['content']

    def test_no_truncation_note(self):
        msgs = build_multi_doc_messages('問題', [('a.pdf', '短')])
        assert '超出' not in msgs[0]['content']

    def test_empty_question_raises(self):
        try:
            build_multi_doc_messages('  ', [('a.pdf', 't')])
            assert False, '應拋 ValueError'
        except ValueError:
            pass

    def test_memory_inserts_prior_turns(self):
        mem = ConversationMemory(max_turns=5)
        mem.add_turn('上一問', '上一答')
        msgs = build_multi_doc_messages('新問題', [('a.pdf', 't')], memory=mem)
        roles = [m['role'] for m in msgs]
        assert roles == ['system', 'user', 'assistant', 'user']
        assert msgs[1]['content'] == '上一問'
        assert msgs[2]['content'] == '上一答'
        assert '新問題' in msgs[3]['content']


class TestAskMulti:
    def test_sends_all_docs_and_returns_answer(self):
        captured = []
        docs = [('甲.pdf', '甲內容'), ('乙.pdf', '乙內容')]
        answer = ask_multi('http://127.0.0.1:8000/v1', 'model-x',
                           '問題？', docs, request_json=_mock_request_json(captured))
        assert answer == '跨文件答案'
        assert len(captured) == 1
        req = captured[0]
        assert req['method'] == 'POST'
        assert req['url'].endswith('/chat/completions')
        body = req['body']
        assert body['model'] == 'model-x'
        # 兩份文件內容皆帶入請求（驗收標準）
        user_content = body['messages'][1]['content']
        assert '甲.pdf' in user_content and '甲內容' in user_content
        assert '乙.pdf' in user_content and '乙內容' in user_content

    def test_base_url_without_path(self):
        captured = []
        ask_multi('http://localhost:9090', 'm', 'q', [('a.pdf', 't')],
                  request_json=_mock_request_json(captured))
        assert captured[0]['url'] == 'http://localhost:9090/chat/completions'

    def test_base_url_already_has_completions(self):
        captured = []
        ask_multi('http://localhost:9090/v1/chat/completions', 'm', 'q',
                  [('a.pdf', 't')], request_json=_mock_request_json(captured))
        assert captured[0]['url'] == 'http://localhost:9090/v1/chat/completions'

    def test_missing_request_json_raises(self):
        try:
            ask_multi('http://x', 'm', 'q', [('a.pdf', 't')])
            assert False, '應拋 ValueError'
        except ValueError:
            pass

    def test_bad_response_raises_error_type(self):
        def bad(method, url, body, timeout=None, headers=None):
            return {'choices': []}
        try:
            ask_multi('http://x', 'm', 'q', [('a.pdf', 't')],
                      request_json=bad, error_type=ValueError)
            assert False, '應拋 ValueError'
        except ValueError as e:
            assert '格式異常' in str(e)

    def test_empty_answer_raises(self):
        def empty(method, url, body, timeout=None, headers=None):
            return {'choices': [{'message': {'content': '  '}}]}
        try:
            ask_multi('http://x', 'm', 'q', [('a.pdf', 't')],
                      request_json=empty, error_type=ValueError)
            assert False, '應拋 ValueError'
        except ValueError as e:
            assert '空內容' in str(e)

    def test_constants(self):
        assert MAX_MULTI_DOCS == 5
