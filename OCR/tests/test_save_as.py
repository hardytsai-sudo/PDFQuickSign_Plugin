"""OC-A3 可搜尋 PDF + DOCX/XLSX 雙輸出（另存為）測試。

驗證 save_as() 三種輸出：
- .pdf：byte copy，pymupdf 可開啟且文字層保留
- .docx / .xlsx：經 BatchTools 組裝層產出有效檔案、內容可讀回
- 不覆寫既有目標（FileExistsError）；原檔不被修改
- 非法副檔名拋 ValueError；找不到來源 PDF 拋 ValueError
- exporters 可注入（mock），不需真實 batch-tools 安裝
"""
import sys
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

import service  # noqa: E402


def _make_ocr_pdf(tmp_path, name='ocr.pdf'):
    """建立含文字層的小型 PDF（模擬 OCR 完成後的結果）。"""
    import pymupdf
    path = tmp_path / name
    with pymupdf.open() as doc:
        page = doc.new_page(width=200, height=100)
        page.insert_text((20, 50), 'hello ocr world', fontsize=12)
        doc.save(str(path))
    return path


class _MockExporters:
    """模擬 BatchTools/service.py 的組裝層（記錄呼叫、寫入最小有效檔）。"""

    def __init__(self, pages_text=None):
        self.pages_text = pages_text if pages_text is not None else ['hello ocr world']
        self.calls = []

    def extract_page_texts(self, pdf_path):
        self.calls.append(('extract', str(pdf_path)))
        return self.pages_text

    def export_ocr_docx(self, pages_text, output_path):
        self.calls.append(('docx', list(pages_text), str(output_path)))
        # 寫入一個可被 python-docx 開啟的最小檔（真實驗證由 BT-A4 負責）
        from docx import Document
        doc = Document()
        for t in pages_text:
            doc.add_paragraph(str(t))
        doc.save(str(output_path))

    def export_ocr_xlsx(self, pages_text, output_path):
        self.calls.append(('xlsx', list(pages_text), str(output_path)))
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        for i, t in enumerate(pages_text, start=1):
            ws.append([i, str(t)])
        wb.save(str(output_path))


class TestSaveAsPdf:
    def test_byte_copy_valid(self, tmp_path):
        src = _make_ocr_pdf(tmp_path)
        out = service.save_as(src, tmp_path / 'out.pdf')
        assert Path(out).exists()
        import pymupdf
        with pymupdf.open(str(out)) as doc:
            assert len(doc) == 1
            assert 'hello ocr world' in doc[0].get_text()

    def test_source_unmodified(self, tmp_path):
        src = _make_ocr_pdf(tmp_path)
        before = src.read_bytes()
        service.save_as(src, tmp_path / 'out.pdf')
        assert src.read_bytes() == before


class TestSaveAsDocxXlsx:
    def test_docx_via_injected_exporters(self, tmp_path):
        src = _make_ocr_pdf(tmp_path)
        mock = _MockExporters()
        out = service.save_as(src, tmp_path / 'out.docx', exporters=mock)
        assert Path(out).exists()
        assert ('extract', str(src)) in mock.calls
        from docx import Document
        text = '\n'.join(p.text for p in Document(str(out)).paragraphs)
        assert 'hello ocr world' in text

    def test_xlsx_via_injected_exporters(self, tmp_path):
        src = _make_ocr_pdf(tmp_path)
        mock = _MockExporters()
        out = service.save_as(src, tmp_path / 'out.xlsx', exporters=mock)
        assert Path(out).exists()
        from openpyxl import load_workbook
        ws = load_workbook(str(out)).active
        values = [str(c.value) for row in ws.iter_rows() for c in row]
        assert 'hello ocr world' in values

    def test_real_batch_tools_exporters(self, tmp_path):
        """跨外掛真實載入：BatchTools 與 OCR 同層（開發版結構）。"""
        src = _make_ocr_pdf(tmp_path)
        out = service.save_as(src, tmp_path / 'out.docx')  # 自動載入
        assert Path(out).exists()
        from docx import Document
        text = '\n'.join(p.text for p in Document(str(out)).paragraphs)
        assert 'hello ocr world' in text


class TestSaveAsErrors:
    def test_invalid_extension_rejected(self, tmp_path):
        src = _make_ocr_pdf(tmp_path)
        with pytest.raises(ValueError, match='不支援的輸出格式'):
            service.save_as(src, tmp_path / 'out.odt')

    def test_missing_source_rejected(self, tmp_path):
        with pytest.raises(ValueError, match='找不到 OCR 結果 PDF'):
            service.save_as(tmp_path / 'nope.pdf', tmp_path / 'out.pdf')

    def test_existing_target_not_overwritten(self, tmp_path):
        src = _make_ocr_pdf(tmp_path)
        target = tmp_path / 'out.pdf'
        target.write_bytes(b'existing')
        with pytest.raises(FileExistsError, match='檔案已存在'):
            service.save_as(src, target)
        assert target.read_bytes() == b'existing'

    def test_formats_tuple_complete(self):
        assert set(service.OCR_SAVE_FORMATS) == {'pdf', 'docx', 'xlsx'}
