"""TR-A3 掃描件 OCR 後翻譯測試。

驗證純編排層（注入 mock，不需真實 Tesseract/翻譯後端）：
- detect_scanned_pages() 偵測無文字層頁面（1-based 頁碼；輸入為逐頁文字清單）
- prepare_translation() 端到端：有掃描頁且 include_scanned 時先 OCR 再回傳待提交路徑、結果含 ocr_applied/scanned_pages
- 全數位化文件不觸發 OCR（ocr_applied=False）
- OCR 失敗時拋明確錯誤且不回傳提交路徑
- include_scanned=False 時僅報告掃描頁、不執行 OCR
- format_ocr_note() UI 提示正確區分有/無 OCR
"""
import sys
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

import service  # noqa: E402


class TestDetectScannedPages:
    def test_mixed_pages(self):
        pages = service.detect_scanned_pages(['有文字', '   ', '', '另一頁文字'])
        assert pages == [2, 3]  # 1-based

    def test_all_digital(self):
        assert service.detect_scanned_pages(['a', 'b']) == []

    def test_all_scanned(self):
        assert service.detect_scanned_pages(['', '   ']) == [1, 2]

    def test_whitespace_only_is_scanned(self):
        assert service.detect_scanned_pages(['\n\t  ']) == [1]

    def test_empty_document(self):
        assert service.detect_scanned_pages([]) == []

    def test_none_input(self):
        assert service.detect_scanned_pages(None) == []


class TestPrepareTranslation:
    def test_ocr_applied_for_scanned_doc(self):
        calls = {'ocr': 0}

        def ocr_fn(path):
            calls['ocr'] += 1
            return str(Path(path).with_suffix('.ocr.pdf'))

        result = service.prepare_translation(
            'scan.pdf', 'eng',
            page_text_fn=lambda p: ['', '有文字'],
            ocr_fn=ocr_fn, include_scanned=True)
        assert result['ocr_applied'] is True
        assert result['scanned_pages'] == [1]
        assert result['total_pages'] == 2
        assert result['path'].endswith('.ocr.pdf')
        assert calls['ocr'] == 1

    def test_no_ocr_for_digital_doc(self):
        def ocr_fn(path):
            pytest.fail('全數位化文件不應呼叫 OCR')

        result = service.prepare_translation(
            'digital.pdf', 'eng',
            page_text_fn=lambda p: ['有文字'],
            ocr_fn=ocr_fn, include_scanned=True)
        assert result['ocr_applied'] is False
        assert result['scanned_pages'] == []
        assert result['path'] == 'digital.pdf'

    def test_include_scanned_false_reports_only(self):
        def ocr_fn(path):
            pytest.fail('include_scanned=False 不應呼叫 OCR')

        result = service.prepare_translation(
            'scan.pdf', 'eng',
            page_text_fn=lambda p: ['', ''],
            ocr_fn=ocr_fn, include_scanned=False)
        assert result['ocr_applied'] is False
        assert result['scanned_pages'] == [1, 2]
        assert result['path'] == 'scan.pdf'

    def test_ocr_failure_propagates(self):
        def ocr_fn(path):
            raise RuntimeError('Tesseract 不可用')

        with pytest.raises(RuntimeError, match='Tesseract'):
            service.prepare_translation(
                'scan.pdf', 'eng',
                page_text_fn=lambda p: [''],
                ocr_fn=ocr_fn, include_scanned=True)

    def test_include_scanned_without_ocr_fn_raises(self):
        with pytest.raises(ValueError, match='ocr_fn'):
            service.prepare_translation(
                'scan.pdf', 'eng',
                page_text_fn=lambda p: [''],
                ocr_fn=None, include_scanned=True)

    def test_empty_document_raises(self):
        with pytest.raises(ValueError, match='沒有頁面'):
            service.prepare_translation(
                'empty.pdf', 'eng',
                page_text_fn=lambda p: [],
                ocr_fn=lambda p: p, include_scanned=True)


class TestFormatOcrNote:
    def test_note_mentions_ocr_when_applied(self):
        result = {'ocr_applied': True, 'scanned_pages': [1, 3], 'total_pages': 5}
        note = service.format_ocr_note(result)
        assert 'OCR' in note
        assert '1' in note and '3' in note

    def test_note_no_ocr_for_digital(self):
        result = {'ocr_applied': False, 'scanned_pages': [], 'total_pages': 2}
        note = service.format_ocr_note(result)
        assert 'OCR' not in note

    def test_invalid_result_blank(self):
        assert service.format_ocr_note(None) == ''
        assert service.format_ocr_note({}) == ''


class TestRealPdfDetection:
    def test_image_only_pdf_detected(self, tmp_path):
        """以真實圖片型 PDF（純圖形、無文字層）驗證偵測。"""
        import pymupdf

        path = tmp_path / 'img.pdf'
        with pymupdf.open() as doc:
            page = doc.new_page(width=100, height=100)
            page.draw_rect(pymupdf.Rect(10, 10, 90, 90), color=(0, 0, 0))
            doc.save(str(path))

        result = service.prepare_translation(
            str(path), 'eng', ocr_fn=lambda p: p, include_scanned=True)
        assert result['scanned_pages'] == [1]
        assert result['ocr_applied'] is True

    def test_text_pdf_not_detected(self, tmp_path):
        import pymupdf

        path = tmp_path / 'txt.pdf'
        with pymupdf.open() as doc:
            page = doc.new_page(width=200, height=100)
            page.insert_text((20, 50), 'hello', fontsize=12)
            doc.save(str(path))

        result = service.prepare_translation(
            str(path), 'eng', ocr_fn=lambda p: pytest.fail('不應呼叫'),
            include_scanned=True)
        assert result['scanned_pages'] == []
        assert result['ocr_applied'] is False
