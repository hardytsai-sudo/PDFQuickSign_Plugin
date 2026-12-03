"""OC-B1 OCR 品質評分／信心度顯示測試。

驗證 score_page / score_document / format_quality_report：
- 每頁平均信心度計算正確
- 高/中/低分級與顏色標示
- -1（Tesseract rejected）與非數值排除出平均、計入 rejected
- 低於閾值的頁標記 needs_review（建議人工核對）
- 無資料頁的保守處理
純邏輯層，不需 pytesseract。
"""
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

from service import (
    score_page, score_document, format_quality_report,
    TIERS, DEFAULT_LOW_THRESHOLD,
)


class TestScorePage:
    def test_high_confidence(self):
        r = score_page([95, 92, 88, 90])
        assert r['avg'] == 91.2
        assert r['tier'] == 'high'
        assert r['label'] == '高'
        assert r['needs_review'] is False

    def test_medium_confidence(self):
        r = score_page([75, 70, 68])
        assert r['avg'] == 71.0
        assert r['tier'] == 'medium'
        assert r['label'] == '中'
        assert r['needs_review'] is False

    def test_low_confidence_needs_review(self):
        r = score_page([40, 50, 30])
        assert r['avg'] == 40.0
        assert r['tier'] == 'low'
        assert r['label'] == '低'
        assert r['needs_review'] is True

    def test_boundary_high(self):
        # avg 恰好 85 → high（min_inclusive）
        r = score_page([85, 85])
        assert r['tier'] == 'high'

    def test_boundary_medium(self):
        # avg 恰好 60 → medium
        r = score_page([60, 60])
        assert r['tier'] == 'medium'
        assert r['needs_review'] is False  # 60 不低於閾值

    def test_just_below_threshold_needs_review(self):
        r = score_page([59, 59])
        assert r['avg'] == 59.0
        assert r['tier'] == 'low'
        assert r['needs_review'] is True

    def test_rejected_minus_one_excluded(self):
        # -1 是 Tesseract rejected，不計入平均但計入 rejected
        r = score_page([90, -1, 80, -1])
        assert r['avg'] == 85.0
        assert r['usable'] == 2
        assert r['rejected'] == 2

    def test_non_numeric_excluded(self):
        r = score_page([90, None, 'x', 70])
        assert r['avg'] == 80.0
        assert r['usable'] == 2
        assert r['rejected'] == 2

    def test_all_rejected_no_data(self):
        r = score_page([-1, -1])
        assert r['avg'] is None
        assert r['tier'] is None
        assert r['label'] == '無資料'
        assert r['needs_review'] is True  # 無資料也建議人工核對

    def test_empty_page_no_data(self):
        r = score_page([])
        assert r['avg'] is None
        assert r['usable'] == 0
        assert r['rejected'] == 0
        assert r['needs_review'] is True

    def test_conf_above_100_clamped(self):
        r = score_page([150, 100])
        assert r['avg'] == 100.0
        assert r['tier'] == 'high'


class TestScoreDocument:
    def test_multi_page_summary(self):
        result = score_document([[95, 90], [50, 40], []])
        assert result['summary']['total_pages'] == 3
        assert result['summary']['scored_pages'] == 2  # 空頁不計入平均
        assert result['summary']['overall_avg'] == round((92.5 + 45.0) / 2, 1)
        assert result['summary']['needs_review_pages'] == 2  # 低頁 + 無資料頁

    def test_pages_list_order_preserved(self):
        result = score_document([[95], [30]])
        assert len(result['pages']) == 2
        assert result['pages'][0]['tier'] == 'high'
        assert result['pages'][1]['tier'] == 'low'

    def test_empty_document(self):
        result = score_document([])
        assert result['summary']['total_pages'] == 0
        assert result['summary']['overall_avg'] is None


class TestFormatQualityReport:
    def test_renders_per_page_and_summary(self):
        result = score_document([[95, 90], [40, 30]])
        text = format_quality_report(result)
        assert 'OCR 品質評分' in text
        assert '第 1 頁' in text and '第 2 頁' in text
        assert '建議人工核對' in text  # 低分頁

    def test_invalid_result_returns_blank(self):
        assert format_quality_report(None) == ''
        assert format_quality_report({}) == ''


class TestTiers:
    def test_tiers_ordered_descending(self):
        floors = [t[0] for t in TIERS]
        assert floors == sorted(floors, reverse=True)

    def test_tier_keys_complete(self):
        keys = {t[1] for t in TIERS}
        assert keys == {'high', 'medium', 'low'}
