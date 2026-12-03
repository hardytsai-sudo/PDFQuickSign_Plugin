# -*- coding: utf-8 -*-
"""OC-A1 多語言支援測試。

驗證 detect_language_packs / available_languages / missing_languages /
format_language_status / validate_language_selection：
- 偵測 tessdata 目錄中的 .traineddata 檔案
- 已安裝/未安裝分類正確
- 語言選擇驗證（未知代碼、未安裝提示）
- 格式化狀態供 UI 顯示
"""
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

from service import (
    SUPPORTED_LANGUAGES,
    detect_language_packs,
    available_languages,
    missing_languages,
    format_language_status,
    validate_language_selection,
)


def _make_tessdata(tmp_path, codes):
    """Create a tessdata dir with the given language codes installed."""
    d = tmp_path / "tessdata"
    d.mkdir()
    for code in codes:
        (d / f"{code}.traineddata").write_bytes(b"fake")
    return [str(d)]


class TestDetectLanguagePacks:
    def test_all_installed(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["chi_tra", "eng", "jpn"])
        packs = detect_language_packs(tessdata_dirs=dirs)
        assert set(packs.keys()) == {c for c, _ in SUPPORTED_LANGUAGES}
        assert packs["chi_tra"]["installed"] is True
        assert packs["eng"]["installed"] is True
        assert packs["jpn"]["installed"] is True
        assert packs["kor"]["installed"] is False

    def test_none_installed(self, tmp_path):
        dirs = _make_tessdata(tmp_path, [])
        packs = detect_language_packs(tessdata_dirs=dirs)
        for code, info in packs.items():
            assert info["installed"] is False
            assert info["path"] is None

    def test_path_recorded(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["eng"])
        packs = detect_language_packs(tessdata_dirs=dirs)
        assert packs["eng"]["path"].endswith("eng.traineddata")

    def test_missing_dir_no_crash(self):
        packs = detect_language_packs(tessdata_dirs=["/nonexistent/path"])
        for code, info in packs.items():
            assert info["installed"] is False

    def test_multiple_dirs_first_wins(self, tmp_path):
        d1 = tmp_path / "d1"
        d2 = tmp_path / "d2"
        d1.mkdir()
        d2.mkdir()
        (d1 / "eng.traineddata").write_bytes(b"a")
        (d2 / "eng.traineddata").write_bytes(b"b")
        packs = detect_language_packs(tessdata_dirs=[str(d1), str(d2)])
        assert packs["eng"]["installed"] is True
        assert packs["eng"]["path"].endswith(str(d1 / "eng.traineddata"))

    def test_labels_match_supported(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["chi_tra"])
        packs = detect_language_packs(tessdata_dirs=dirs)
        expected_labels = dict(SUPPORTED_LANGUAGES)
        for code, info in packs.items():
            assert info["label"] == expected_labels[code]


class TestAvailableAndMissing:
    def test_available_lists_installed(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["chi_tra", "jpn"])
        avail = available_languages(tessdata_dirs=dirs)
        codes = [c for c, _ in avail]
        assert "chi_tra" in codes
        assert "jpn" in codes
        assert "kor" not in codes

    def test_missing_lists_uninstalled(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["eng"])
        miss = missing_languages(tessdata_dirs=dirs)
        codes = [c for c, _ in miss]
        assert "eng" not in codes
        assert "chi_tra" in codes
        assert "jpn" in codes

    def test_all_or_none(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["chi_tra", "chi_sim", "eng", "jpn", "kor", "vie", "tha"])
        assert len(available_languages(tessdata_dirs=dirs)) == len(SUPPORTED_LANGUAGES)
        assert missing_languages(tessdata_dirs=dirs) == []


class TestFormatLanguageStatus:
    def test_shows_installed_and_missing(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["eng"])
        text = format_language_status(tessdata_dirs=dirs)
        assert "✓" in text
        assert "✗" in text
        assert "英文" in text
        assert "繁體中文" in text

    def test_missing_hint_mentions_traineddata(self, tmp_path):
        dirs = _make_tessdata(tmp_path, [])
        text = format_language_status(tessdata_dirs=dirs)
        assert ".traineddata" in text


class TestValidateLanguageSelection:
    def test_all_valid(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["chi_tra", "eng"])
        result = validate_language_selection(["chi_tra", "eng"], tessdata_dirs=dirs)
        assert result["valid"] is True
        assert result["error"] == ""
        assert sorted(result["selected"]) == ["chi_tra", "eng"]

    def test_missing_pack_invalid(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["eng"])
        result = validate_language_selection(["eng", "jpn"], tessdata_dirs=dirs)
        assert result["valid"] is False
        assert "jpn" in str(result["missing"]) or any(c == "jpn" for c, _ in result["missing"])
        assert "未安裝" in result["error"]

    def test_unknown_code_invalid(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["eng"])
        result = validate_language_selection(["eng", "xyz"], tessdata_dirs=dirs)
        assert result["valid"] is False
        assert "不支援" in result["error"]

    def test_empty_selection_valid(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["eng"])
        result = validate_language_selection([], tessdata_dirs=dirs)
        assert result["valid"] is True
        assert result["selected"] == []

    def test_case_insensitive(self, tmp_path):
        dirs = _make_tessdata(tmp_path, ["eng"])
        result = validate_language_selection(["ENG"], tessdata_dirs=dirs)
        assert result["valid"] is True
        assert "eng" in result["selected"]
