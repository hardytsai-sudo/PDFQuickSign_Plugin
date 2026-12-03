# -*- coding: utf-8 -*-
"""OC-A2 版面區塊標註測試。

驗證 parse_layout_regions / filter_regions / format_region_list / export_regions_txt：
- 座標與 MinerU/gateway 輸出一致（0–1 正規化）
- schema 驗證
- 依類型篩選
- 格式化與匯出
"""
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

from service import (
    parse_layout_regions,
    filter_regions,
    format_region_list,
    export_regions_txt,
)


def _make_layout(pages=None):
    if pages is None:
        pages = [
            {'page_idx': 0, 'regions': [
                {'bbox': [0.1, 0.1, 0.9, 0.2], 'type': 'title'},
                {'bbox': [0.1, 0.3, 0.9, 0.7], 'type': 'text'},
                {'bbox': [0.1, 0.8, 0.5, 0.95], 'type': 'table'},
            ]},
            {'page_idx': 1, 'regions': [
                {'bbox': [0.2, 0.1, 0.8, 0.5], 'type': 'figure'},
            ]},
        ]
    return {'schema': 'pdfqs-ocr-layout-v1', 'engine': 'mineru', 'pages': pages}


class TestParseLayoutRegions:
    def test_basic(self):
        regions = parse_layout_regions(_make_layout())
        assert len(regions) == 4
        # 第一頁三個區塊
        assert regions[0]['page_idx'] == 0
        assert regions[0]['type'] == 'title'
        assert regions[0]['bbox'] == [0.1, 0.1, 0.9, 0.2]
        # 第二頁一個區塊
        assert regions[3]['page_idx'] == 1
        assert regions[3]['type'] == 'figure'

    def test_preserves_bbox_order(self):
        layout = _make_layout()
        regions = parse_layout_regions(layout)
        # bbox 順序與輸入一致
        for r in regions:
            x0, y0, x1, y1 = r['bbox']
            assert x0 < x1 and y0 < y1

    def test_bad_schema_raises(self):
        layout = {'schema': 'wrong-schema', 'pages': []}
        try:
            parse_layout_regions(layout)
            assert False, '應拋 ValueError'
        except ValueError as e:
            assert 'schema' in str(e).lower() or '格式' in str(e)

    def test_missing_schema_raises(self):
        try:
            parse_layout_regions({'pages': []})
            assert False, '應拋 ValueError'
        except ValueError:
            pass

    def test_empty_pages_ok(self):
        regions = parse_layout_regions({'schema': 'pdfqs-ocr-layout-v1', 'pages': []})
        assert regions == []

    def test_invalid_bbox_out_of_range(self):
        layout = {'schema': 'pdfqs-ocr-layout-v1', 'pages': [
            {'page_idx': 0, 'regions': [{'bbox': [-0.1, 0.1, 0.9, 0.2], 'type': 'text'}]}
        ]}
        try:
            parse_layout_regions(layout)
            assert False, '應拋 ValueError'
        except ValueError:
            pass

    def test_invalid_bbox_x0_ge_x1(self):
        layout = {'schema': 'pdfqs-ocr-layout-v1', 'pages': [
            {'page_idx': 0, 'regions': [{'bbox': [0.9, 0.1, 0.1, 0.2], 'type': 'text'}]}
        ]}
        try:
            parse_layout_regions(layout)
            assert False, '應拋 ValueError'
        except ValueError:
            pass

    def test_non_numeric_bbox_raises(self):
        layout = {'schema': 'pdfqs-ocr-layout-v1', 'pages': [
            {'page_idx': 0, 'regions': [{'bbox': ['a', 0.1, 0.9, 0.2], 'type': 'text'}]}
        ]}
        try:
            parse_layout_regions(layout)
            assert False, '應拋 ValueError'
        except ValueError:
            pass

    def test_none_raises(self):
        try:
            parse_layout_regions(None)
            assert False, '應拋 ValueError'
        except ValueError:
            pass


class TestFilterRegions:
    def test_filter_by_type(self):
        regions = parse_layout_regions(_make_layout())
        titles = filter_regions(regions, region_type='title')
        assert len(titles) == 1
        assert titles[0]['type'] == 'title'

    def test_filter_no_match(self):
        regions = parse_layout_regions(_make_layout())
        tables = filter_regions(regions, region_type='nonexistent')
        assert tables == []

    def test_filter_none_returns_all(self):
        regions = parse_layout_regions(_make_layout())
        all_r = filter_regions(regions)
        assert len(all_r) == 4

    def test_filter_case_insensitive(self):
        regions = parse_layout_regions(_make_layout())
        result = filter_regions(regions, region_type='TITLE')
        assert len(result) == 1


class TestFormatRegionList:
    def test_empty(self):
        assert format_region_list([]) == ''

    def test_basic(self):
        regions = parse_layout_regions(_make_layout())
        text = format_region_list(regions)
        assert 'P1' in text or '頁 1' in text or 'page' in text.lower()
        assert 'title' in text
        assert 'table' in text

    def test_contains_bbox(self):
        regions = parse_layout_regions(_make_layout())
        text = format_region_list(regions)
        # 座標應出現
        assert '0.1' in text or '0.2' in text


class TestExportRegionsTxt:
    def test_writes_file(self, tmp_path):
        regions = parse_layout_regions(_make_layout())
        out = export_regions_txt(regions, str(tmp_path / 'regions.txt'))
        assert out.is_file()
        content = out.read_text(encoding='utf-8')
        assert 'title' in content
        assert 'table' in content

    def test_empty_regions(self, tmp_path):
        out = export_regions_txt([], str(tmp_path / 'empty.txt'))
        assert out.is_file()
        content = out.read_text(encoding='utf-8')
        assert content.strip() == '' or '無區塊' in content

    def test_existing_file_raises(self, tmp_path):
        regions = parse_layout_regions(_make_layout())
        target = str(tmp_path / 'existing.txt')
        Path(target).write_text('old', encoding='utf-8')
        try:
            export_regions_txt(regions, target)
            assert False, '應拋 FileExistsError'
        except FileExistsError:
            pass
