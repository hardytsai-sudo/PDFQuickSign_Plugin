# PDF 文件比較外掛交接

- 狀態：初版已安裝到 `D:\ViberCoding\PDFQuickSign\plugins\document-compare`。以原生工作頁選擇兩份 PDF，逐頁比較可擷取文字；輸出含新增／刪除行，支援合作式取消，不修改原檔。
- 測試：`tests/test_new_feature_plugins.py`、`test_new_feature_plugins_gui.py`。已測文字變更、空白頁提示、取消與主程式工作區啟動。
- 限制：目前沒有視覺差異疊圖、文字座標、跨頁重排分析或簽章有效性判定；掃描頁需要先 OCR。輸出上限 200 頁、文字合計 200 萬字元，每頁顯示最多 500 行差異。
- 下一步：依使用者需求增加左右同步預覽、視覺比較與定位、版本參照與報告匯出；檢查敏感資料處理及大文件效能。
- 2026-11-28 盤點：plugin.py 與 service.py 開發版 vs 安裝版 byte-identical；plugin.json v0.1.0 SYNCED；load/close 驗證 OK（UI 型）；核心測試通過。Tcl/Tk 批次測試環境限制見 `BLOCKED_ITEMS.md`。

- 2026-11-28 主程式整合測試：以安裝版外掛暫存副本、兩份測試 PDF 和實際主視窗，驗證分頁選取後立即開啟外掛時來源為所選文件；實際背景文字比較成功，兩份磁碟原檔 SHA-256 不變。
- 待外掛開發端處理：目前外掛直接依路徑讀磁碟檔案，不代表主程式記憶體中未儲存的編輯；介面應清楚提示或改用宿主多文件快照及版本檢查，並驗證來源變更／文件切換時的處理。此測試不代表視覺、簽章或未儲存內容比較已完成。

## 2026-11-30 本輪修改（DC-A2 變更統計摘要）

- 最後檢查日期：2026-11-30。
- 修改檔案：`service.py`（compare() 新增可選 `stats` dict 參數，成功完成時填入 added_chars / removed_chars / unchanged_chars / similarity_pct / pages_changed / total_pages；不傳 stats 時回傳值仍為原始報告字串，完全向後相容）、`plugin.py`（結果上方顯示統計列 + 獨立的 ttk.Label 統計欄）。
- 新增 `tests/test_compare_stats.py`：6/6 通過（無 stats 參數回傳字串、取消回傳 None、已知差異統計數字正確、相同文件相似度 100%、format_stats 渲染與空值處理）。
- 主程式既有測試 `D:\ViberCoding\PDFQuickSign\tests\test_new_feature_plugins.py::test_compare_reports_changes_and_image_only_page` 通過（確認向後相容未破壞）。
- 限制：統計僅針對可擷取文字；掃描頁、圖像與排版變動不在統計範圍。視覺 diff（DC-A1）仍未實作。

## 2026-11-30 DC-A3 報告匯出（PDF/HTML）

- `service.py` 新增：
  - `_safe_name(name)`：檔名淨化（移除 `\/:*?"<>|`，截斷 40 字元）。
  - `build_report_filename(left, right, fmt='html')`：產出 `<left>__vs__<right>_<YYYYMMDD_HHMMSS>.<fmt>`。
  - `export_report_html(report, stats, left, right, output_path)`：純字串組裝獨立 HTML（含統計區塊 + diff 全文，HTML escape）。
  - `export_report_pdf(report, stats, left, right, output_path)`：ReportLab SimpleDocTemplate + CID 字型 STSong-Light（繁中支援，無需外部 TTF）；ReportLab 未安裝時拋出明確錯誤提示改用 HTML。
  - `export_report(report, stats, left, right, output_path)`：統一入口，依副檔名分派 .html / .pdf，其他格式拋 ValueError。
- 新增 `tests/test_export_report.py`：9/9 通過（檔名含兩原檔名+時間戳、unsafe 字元淨化、HTML 含統計數字與 diff 文字、HTML escape、無 stats 時省略區塊、PDF 以 pymupdf 開啟確認可讀且含統計數字、統一入口分派與錯誤格式拒絕）。
- 全外掛測試 **15/15 pass**（含 DC-A2 6 項無回歸）；主程式 `test_new_feature_plugins.py` 2/2 pass。
- 已同步至安裝目錄 `D:\ViberCoding\PDFQuickSign\plugins\document-compare\service.py`（同步前確認安裝版為舊版、無獨立修改）。
- `plugin.py` UI 整合：比較結果區下方新增「匯出報告…」按鈕 + 狀態標籤；`completed()` 記錄 `self._last_report/_last_left/_last_right`；`export()` 以 filedialog 選擇 .html/.pdf 後呼叫 `export_report()`，成功顯示完整路徑、失敗顯示錯誤。
- UI load/close 冒煙驗證通過（mock host + 真 Tk）；已同步 plugin.py 至安裝目錄。
- 限制：PDF 匯出使用 CID 字型 STSong-Light（簡中字形庫，繁中顯示以相容字形呈現）；視覺 diff 截圖尚未納入報告（DC-A1 完成後可加入）。UI 僅通過 mock host 冒煙測試，未於真實宿主 EXE 實機驗收。

## 2026-11-30 DC-A5 簽章狀態比較

- `service.py` 新增：
  - `_load_signature_explorer()`：跨外掛載入 SignatureAudit/explorer.py（`PDFQUICKSIGN_PLUGIN_DIR` env 優先、同層目錄 fallback；`spec_from_file_location` + sys.modules 快取），複用 `inspect_file`，不重複實作稽核邏輯。
  - `_signature_summary(info)`：將 inspect_file 結果縮減為 `{name, count, signers, signed_at, status}`。
  - `compare_signatures(left, right, inspect_fn=None)`：對兩版文件各盤點一次（唯讀），輸出 `{left, right, differences, note}`；差異偵測三項：簽章數、簽署者、簽署時間。`inspect_fn` 可注入供測試 mock。
  - `format_signature_compare(result)`：報告文字組裝（含「兩版簽章狀態相同（無差異）」空差異顯示）。
- **區分原則**：僅比對簽章存在性與欄位資訊，note 明確標註「未驗證密碼學有效性或憑證信任鏈」；沿用 signature-audit 的未驗證狀態語彙。
- 測試：`tests/test_signature_compare.py` 10/10 pass（相同無差異、count/signers/時間戳差異各情境、雙未簽署、note 不宣稱有效、左右檔名呈現、格式化輸出）；全外掛 **24/24 pass**（含 DC-A2/A3 無回歸）。
- 已同步至安裝目錄 `D:\ViberCoding\PDFQuickSign\plugins\document-compare\service.py`（同步前確認安裝版為舊版、無獨立修改）；主程式 2/2 pass。
- 限制：實際載入 explorer 需 signature-audit 外掛存在（`_load_signature_explorer` 找不到時拋明確錯誤）；本輪以注入 mock 驗證邏輯，跨外掛真實載入需在安裝兩外掛的環境實測。plugin.py UI「簽章狀態比較」區塊尚未加入（service 層已就緒）。

## 2026-11-30 DC-A1 視覺差異疊圖

- `service.py` 新增純邏輯層（numpy，不依賴後端）：
  - `diff_arrays(a, b, threshold=30)`：兩張渲染頁圖片的像素級差異遮罩；灰階 (H,W) 或 RGB (H,W,3)，任一通道的絕對差 > threshold 視為變更；尺寸不一致拋 ValueError。
  - `find_change_regions(mask, min_area=4)`：4-連通 BFS 標記連通區域，回傳 `[{'x0','y0','x1','y1','area'}]`（x1/y1 exclusive，掃描順序）；小於 min_area 的雜訊忽略。
  - `highlight_diff(image, mask, color=(255,0,0))`：複製 RGB 陣列並將差異像素塗紅（不修改原陣列）；形狀不符拋 ValueError。
  - `render_page_image(pdf_path, page_index=0, zoom=2.0)`：PyMuPDF 渲染單頁為 RGB numpy 陣列。
  - `visual_diff(left, right, page_index=0, zoom=2.0, threshold=30, min_area=4, renderer=None)`：端到端入口——渲染兩版同頁 → diff → 區域座標；`renderer(page_index) -> (a, b)` 可注入供測試。回傳 `{page, width, height, zoom, regions, region_count}`。
- **座標契約**：regions 為渲染像素座標（非 PDF points）；除以 `zoom` 換算 PDF points。純視覺比較，不宣稱文字語意或簽章有效性差異。
- 測試：`tests/test_visual_diff.py` **15/15 pass**（diff 遮罩灰階/RGB/threshold/形狀錯誤、已知矩形座標精確、雙區域、對角不連通、min_area 過濾、highlight 塗紅與形狀檢查、兩份真實 pymupdf PDF 端到端：相同頁零區域／改字偵測到區域且在頁面範圍內、renderer 注入）；全外掛 **39/39 pass**（含 DC-A2/A3/A5 無回歸）。
- 已同步至安裝目錄 `D:\ViberCoding\PDFQuickSign\plugins\document-compare\service.py`（同步前確認安裝版為舊版、無獨立修改）；主程式 2/2 pass。
- 限制：BFS 純 Python 實作，超大圖（>4000px 寬）效能有限，建議 zoom ≤ 2；滑桿對比 UI（左原右新、中間滑桿）屬主程式端後續工作，本輪提供 service API + 高亮圖供整合。
# Runtime 遷移（2026-12-01）

## 判定：`bundled` 模式（已完成）

**理由**：service.py 使用第三方純 Python 套件 `pymupdf`、`numpy`、`pillow`（PIL）、`reportlab`，非標準函式庫，須自帶 runtime。全部為純 Python／輪子套件，無原生 DLL 封裝需求（pymupdf/numpy/pillow 的 C 擴充已含於各自 wheel），故採 `bundled` 而非 `worker`。

**plugin.json**：
```json
{"id":"document-compare","name":"PDF 文件比較","version":"0.1.0","api_version":1,
 "entry":"plugin.py",
 "runtime":{"mode":"bundled","python_paths":["runtime/python"],"integrity":"runtime.sha256"},
 "requires_capabilities":["runtime.integrity","runtime.bundled"]}
```

**runtime/python 內容**（pip install --target，已清理多餘依賴）：
- `pymupdf` / `fitz`（PDF 開啟、逐頁 get_text、get_pixmap 渲染）
- `numpy` + `numpy.libs`（像素 diff、連通區域標記）
- `pillow` / `PIL`（pixmap → RGB 陣列）
- `reportlab` + `charset_normalizer`（PDF 報告匯出，CID 字型 STSong-Light）

**完整性清單**：`runtime.sha256`（2257 檔），由 `Build_Plugin_Runtime.ps1 -PluginPath DocumentCompare` 產生。

**私有宿主依賴檢查**：
- service.py 無 `document_workspace`／主視窗私有方法匯入。
- `compare_with_ocr` 已用注入式 `ocr_fn`（可選），未提供且偵測到掃描頁時拋明確 ValueError；docstring 提及 Workspace.ocr 僅為說明，非實際匯入。
- DC-A5 `_load_signature_explorer()` 跨外掛動態載入 SignatureAudit/explorer.py（唯讀複用 inspect_file），找不到時拋明確錯誤——屬正式跨外掛協定，非私有宿主依賴。

**plugin.py 修正**：移除重複定義的 `export` 方法（原 line 64-80 的第二個定義會覆蓋第一個且引用未初始化的 `self._last_left/_last_right`）；保留 line 49-61 的正確版本。相對匯入 `.service` 維持不變。

**測試**：完整套件 **75/75 pass**（0.75s）。
- 修復兩項既有缺陷：
  1. `service.py` ChangeNavigator.next()/prev() 邊界且無 wrap 時原回傳 `self.current`（truthy dict）而非 None，與 docstring 契約不符；已改為回傳 None。
  2. `tests/test_change_nav.py::test_wrap_around_next` 的 `while nav.next() is not None:` 在 wrap=True 時為無限循環（wrap 模式 next() 永不回傳 None）；已改為有界迭代（恰好 len(changes) 次到末端，再驗證繞回 index 1）。
- 新增 `tests/conftest.py`：將 `runtime/python` 加入 sys.path 供測試匯入 bundled 依賴。

**同步**：已 robocopy 至 `D:\ViberCoding\PDFQuickSign\plugins\document-compare`，plugin.json SHA-256 SYNCED（含 runtime/、runtime.sha256、修正後 plugin.py/service.py）。

**限制**：
- 文字比較僅針對可擷取文字層；掃描頁需先 OCR（compare_with_ocr 的 ocr_fn 須由宿主注入正式 OCR 服務，目前宿主無正式批次 OCR 服務 API，見 BatchTools HANDOFF 同項契約提案）。
- PDF 報告匯出使用 CID 字型 STSong-Light（簡中字形庫，繁中以相容字形呈現）。
- BFS 純 Python 實作，超大圖（>4000px 寬）效能有限，建議 zoom ≤ 2。

