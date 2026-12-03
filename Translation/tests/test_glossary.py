"""TR-A1 術語表／詞彙表測試。

驗證 glossary 資料層：載入/儲存（經 host.read_settings/write_settings 抽象為
load_fn/save_fn 注入）、增刪查改、格式驗證，以及提交翻譯時術語表正確帶入
fields（glossary JSON 字串）。不依賴真實宿主或網路。
"""
import json
from pathlib import Path
import sys

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT))

from service import (
    load_glossary, save_glossary, add_entry, remove_entry, update_entry,
    find_entry, validate_entry, build_submit_fields,
)


class FakeHost:
    """模擬 host.read_settings / write_settings（本機 JSON dict）。"""

    def __init__(self):
        self._settings = {}

    def read_settings(self):
        return dict(self._settings)

    def write_settings(self, data):
        self._settings = dict(data)


def _host_with(entries):
    host = FakeHost()
    host.write_settings({"glossary": entries})
    return host


class TestLoadSave:
    def test_load_empty_when_absent(self):
        assert load_glossary(FakeHost()) == []

    def test_load_returns_list(self):
        host = _host_with([{"source": "甲", "target": "A"}])
        entries = load_glossary(host)
        assert entries == [{"source": "甲", "target": "A"}]

    def test_load_invalid_shape_returns_empty(self):
        host = FakeHost()
        host.write_settings({"glossary": {"not": "a list"}})
        assert load_glossary(host) == []

    def test_save_roundtrip(self):
        host = FakeHost()
        save_glossary(host, [{"source": "甲", "target": "A"}])
        assert host.read_settings()["glossary"] == [{"source": "甲", "target": "A"}]

    def test_save_preserves_other_keys(self):
        host = FakeHost()
        host.write_settings({"other": 1})
        save_glossary(host, [{"source": "乙", "target": "B"}])
        settings = host.read_settings()
        assert settings["other"] == 1
        assert settings["glossary"] == [{"source": "乙", "target": "B"}]


class TestValidateEntry:
    def test_valid_entry(self):
        assert validate_entry({"source": "甲", "target": "A"}) is None

    def test_missing_source(self):
        err = validate_entry({"target": "A"})
        assert err and "原詞" in err

    def test_missing_target(self):
        err = validate_entry({"source": "甲"})
        assert err and "譯詞" in err

    def test_empty_strings_rejected(self):
        assert validate_entry({"source": "", "target": ""}) is not None

    def test_non_string_rejected(self):
        assert validate_entry({"source": 1, "target": 2}) is not None


class TestCrud:
    def _host(self):
        return _host_with([{"source": "甲", "target": "A"},
                           {"source": "乙", "target": "B"}])

    def test_add_entry_appends(self):
        host = self._host()
        add_entry(host, {"source": "丙", "target": "C"})
        entries = load_glossary(host)
        assert len(entries) == 3
        assert entries[-1] == {"source": "丙", "target": "C"}

    def test_add_duplicate_source_rejected(self):
        host = self._host()
        try:
            add_entry(host, {"source": "甲", "target": "X"})
            assert False, "應拋出 ValueError"
        except ValueError as e:
            assert "已存在" in str(e)

    def test_add_invalid_rejected(self):
        host = self._host()
        try:
            add_entry(host, {"source": "", "target": ""})
            assert False, "應拋出 ValueError"
        except ValueError:
            pass

    def test_remove_entry(self):
        host = self._host()
        remove_entry(host, 0)
        entries = load_glossary(host)
        assert len(entries) == 1
        assert entries[0]["source"] == "乙"

    def test_remove_out_of_range_rejected(self):
        host = self._host()
        try:
            remove_entry(host, 99)
            assert False, "應拋出 ValueError"
        except ValueError:
            pass

    def test_update_entry(self):
        host = self._host()
        update_entry(host, 0, {"source": "甲", "target": "A2"})
        entries = load_glossary(host)
        assert entries[0]["target"] == "A2"

    def test_find_entry(self):
        host = self._host()
        idx = find_entry(host, "乙")
        assert idx == 1
        assert find_entry(host, "不存在") is None


class TestBuildSubmitFields:
    def test_fields_without_glossary(self):
        fields = build_submit_fields(
            name="doc.pdf", source="zh-TW", target="en",
            mode="layout", bilingual=False, glossary=None)
        assert fields["paths"] == "doc.pdf"
        assert fields["source"] == "zh-TW"
        assert fields["target"] == "en"
        assert "glossary" not in fields

    def test_fields_with_glossary_json(self):
        glossary = [{"source": "甲", "target": "A"}, {"source": "乙", "target": "B"}]
        fields = build_submit_fields(
            name="doc.pdf", source="zh-TW", target="en",
            mode="layout", bilingual=True, glossary=glossary)
        assert fields["bilingual"] == "true"
        payload = json.loads(fields["glossary"])
        assert payload == glossary

    def test_fields_with_empty_glist_omitted(self):
        fields = build_submit_fields(
            name="doc.pdf", source="zh-TW", target="en",
            mode="layout", bilingual=False, glossary=[])
        assert "glossary" not in fields
