"""CH-B2 答案複製／存為 TXT／插入 PDF 註解測試。

驗證三動作的 service 層：
- prepare_copy_text()：回傳乾淨字串供 UI 貼上剪貼簿；空答案拋 ValueError
- build_answer_txt() / save_answer_txt()：O_EXCL 不覆寫、_N 遞增、來源文件標頭
- build_annotation_payload() / insert_annotation()：產生主程式 chat_apply_note()
  所需的 payload（preview + page），並正確呼叫 host API
"""
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

from service import (
    prepare_copy_text,
    build_answer_txt,
    save_answer_txt,
    build_annotation_payload,
    insert_annotation,
)


class TestPrepareCopyText:
    def test_returns_stripped_plain_text(self):
        text = prepare_copy_text("  答案內容\n\n")
        assert text == "答案內容"

    def test_empty_raises(self):
        for bad in ("", "   ", None):
            try:
                prepare_copy_text(bad)
                raise AssertionError(f"應拋 ValueError（{bad!r}）")
            except ValueError:
                pass

    def test_preserves_internal_newlines(self):
        text = prepare_copy_text("第一段\n第二段")
        assert "第一段\n第二段" in text


class TestBuildAnswerTxt:
    def test_content_includes_answer(self):
        content = build_answer_txt("答案ABC")
        assert "答案ABC" in content

    def test_source_name_header(self):
        content = build_answer_txt("答案", source_name="合約.pdf")
        assert "合約.pdf" in content.splitlines()[0]
        assert "答案" in content

    def test_no_source_name_no_header(self):
        content = build_answer_txt("答案")
        assert not content.startswith("來源文件：")

    def test_empty_raises(self):
        try:
            build_answer_txt("")
            raise AssertionError("應拋 ValueError")
        except ValueError:
            pass


class TestSaveAnswerTxt:
    def test_writes_file_with_answer_content(self, tmp_path):
        out = save_answer_txt("答案XYZ", str(tmp_path), filename="ans")
        assert out.exists()
        assert out.suffix == ".txt"
        data = out.read_text(encoding="utf-8")
        assert "答案XYZ" in data

    def test_existing_target_gets_numeric_suffix(self, tmp_path):
        first = save_answer_txt("甲", str(tmp_path), filename="same.txt")
        second = save_answer_txt("乙", str(tmp_path), filename="same.txt")
        third = save_answer_txt("丙", str(tmp_path), filename="same.txt")
        assert first.name == "same.txt"
        assert second.name == "same_2.txt"
        assert third.name == "same_3.txt"
        # 原檔不被覆寫
        assert "甲" in first.read_text(encoding="utf-8")

    def test_default_filename(self, tmp_path):
        out = save_answer_txt("內容", str(tmp_path))
        assert out.exists()
        assert out.name.startswith("AI答案")

    def test_empty_dir_raises(self, tmp_path):
        try:
            save_answer_txt("x", "  ")
            raise AssertionError("應拋 ValueError")
        except ValueError:
            pass

    def test_source_name_in_saved_file(self, tmp_path):
        out = save_answer_txt("答案", str(tmp_path), filename="s.txt",
                              source_name="文件A.pdf")
        data = out.read_text(encoding="utf-8")
        assert "文件A.pdf" in data


class _MockHost:
    """模擬 document_workspace 的 chat_preview + chat_apply_note(page)。"""

    def __init__(self, page_count=3):
        self.chat_preview = None
        self.page_count = page_count
        self.calls = []

    def chat_apply_note(self, page=1):
        self.calls.append(page)
        if not 1 <= int(page) <= self.page_count:
            raise RuntimeError("頁碼超出範圍")
        return {"applied": True, "page": int(page),
                "preview": self.chat_preview}


class TestBuildAnnotationPayload:
    def test_payload_contains_page_and_content(self):
        payload = build_annotation_payload("註解內容", page=2)
        assert payload["preview"] == "註解內容"
        assert payload["page"] == 2

    def test_default_page_is_1(self):
        payload = build_annotation_payload("x")
        assert payload["page"] == 1

    def test_empty_answer_raises(self):
        try:
            build_annotation_payload("")
            raise AssertionError("應拋 ValueError")
        except ValueError:
            pass

    def test_invalid_page_raises(self):
        for bad in (0, -1, "abc", None):
            try:
                build_annotation_payload("x", page=bad)
                raise AssertionError(f"應拋 ValueError（page={bad!r}）")
            except ValueError:
                pass


class TestInsertAnnotation:
    def test_calls_host_api_with_preview_and_page(self):
        host = _MockHost(page_count=3)
        result = insert_annotation(host, "AI 註解", page=2)
        assert host.chat_preview == "AI 註解"
        assert host.calls == [2]
        assert result["applied"] is True
        assert result["page"] == 2

    def test_default_page(self):
        host = _MockHost(page_count=1)
        insert_annotation(host, "註")
        assert host.calls == [1]

    def test_empty_answer_raises_before_host_call(self):
        host = _MockHost()
        try:
            insert_annotation(host, "")
            raise AssertionError("應拋 ValueError")
        except ValueError:
            pass
        assert host.calls == []

    def test_host_without_api_propagates_attribute_error(self):
        class NoApi:
            pass
        try:
            insert_annotation(NoApi(), "x")
            raise AssertionError("應拋 AttributeError")
        except AttributeError:
            pass

    def test_host_rejection_propagates(self):
        host = _MockHost(page_count=1)
        try:
            insert_annotation(host, "x", page=99)
            raise AssertionError("應拋 RuntimeError（host 拒絕）")
        except RuntimeError:
            pass
