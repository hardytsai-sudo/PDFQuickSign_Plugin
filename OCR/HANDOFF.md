# OCR 外掛交接

- 狀態：初版已安裝到 `D:\ViberCoding\PDFQuickSign\plugins\ocr-provider`。`gateway.py` 已自主程式抽出，主程式保留相容入口 `ai_ocr_gateway.py`；`plugin.py` 是不新增分頁的既有 OCR 工作流程入口。本機繁中／英文辨識、進度、PDF 文字層與輸出仍由主程式管理。
- AI PC：MinerU 可做版面輔助，本機 Tesseract 提供細部文字；這不是以 MinerU 文字取代整份 PDF 文字層。PaddleOCR 客戶端已預留，最近實測 Gateway 該路由回 404，未完成實機驗收。不可把兩者標成均可用。
- 測試：`tests/test_ai_ocr_gateway.py`、`test_ai_ocr_workflow.py`、`test_ocr_local_real.py`、`test_ocr_chat_workflow.py`；個別測試需在主程式建置環境執行。簽呈實測過原頁外觀與版面區域，並不代表所有表格可逐儲存格編輯。
- 缺失／下一步：協調 AI PC 提供可用 PaddleOCR 路由與實測結構；取得行、字或儲存格的可信座標及閱讀順序，再對照原頁驗證中文、表格、刪改與翻譯。圖片型與複雜背景尚未保證可原位修改。注意文件傳到 AI PC 前須由使用者選擇相應模式。
- 相依：`pymupdf`、本機 `assets/tessdata`、`document_workspace`；不能將 provider 刪除後仍宣稱 AI PC OCR 可用。
- 2026-11-28 盤點：command_only 入口 load/close 驗證通過（mock host + plugin_host 實際載入）；開發版與安裝版 plugin.py、gateway.py byte-identical，plugin.json 版本同步（0.1.0）。主程式核心測試 32/32 pass。已知環境限制：Tk/Tcl 批次測試間歇性污染（見 `BLOCKED_ITEMS.md`），已以 `tests/conftest.py` autouse fixture 大幅降低發生率，單獨執行全部通過。

## OC-B1 OCR 品質評分／信心度顯示：2026-11-30

- 新增 `service.py`（純邏輯層，主程式 OCR 流程供 conf 資料、本層計算與分級）：
  - `score_page(confs)`：單頁 Tesseract conf 值 → `{avg, usable, rejected, tier, label, color, needs_review}`；-1/非數字視為 rejected 不計入平均；無可用資料時 tier=None、label='無資料'、needs_review=True。
  - `score_document(pages)`：逐頁評分 + 整體統計 `{total_pages, scored_pages, overall_avg, needs_review_pages}`。
  - `format_quality_report(result)`：工作頁純文字報告（每頁平均信心度 + 高/中/低標籤 + 低於閾值「建議人工核對」提示）。
  - 分級 `TIERS`：≥85 高（綠 #2e7d32）、≥60 中（黃 #f9a825）、<60 低（紅 #c62828）；`DEFAULT_LOW_THRESHOLD=60`。
- 測試：`tests/test_confidence.py` **18/18 pass**（三級分級、邊界值 85/60、rejected 排除、無資料頁、整份統計、報告渲染）。
- 已同步至安裝目錄 `D:\ViberCoding\PDFQuickSign\plugins\ocr-provider\service.py`（同步前確認安裝版無 service.py、無獨立修改）；主程式測試 2/2 pass。
- 限制：conf 值由主程式 Tesseract 流程提供，本層不做辨識也不宣稱準確率；工作頁顏色標示的 UI 整合屬主程式端後續工作（service API 已就緒）。

## OC-A3 可搜尋 PDF + DOCX/XLSX 雙輸出：2026-11-30

- `service.py` 新增「另存為」層（OCR 完成後供主程式選單呼叫）：
  - `OCR_SAVE_FORMATS = ('pdf', 'docx', 'xlsx')`。
  - `_load_batch_exporters()`：跨外掛動態載入 BatchTools/service.py（`PDFQUICKSIGN_PLUGIN_DIR` env 優先、同層目錄候選；找不到時拋明確錯誤，不假裝轉換可用），複用 `extract_page_texts` / `export_ocr_docx` / `export_ocr_xlsx`，不重複實作組裝邏輯。
  - `save_as(ocr_pdf, output_path, exporters=None)`：依副檔名分派——`.pdf` byte-copy（可搜尋 PDF 現行行為）、`.docx`/`.xlsx` 提取逐頁文字層後組裝；`exporters` 可注入供測試。不覆寫既有目標（FileExistsError）；非法副檔名拋 ValueError；原檔不修改。
- 測試：`tests/test_save_as.py` **9/9 pass**（PDF byte-copy 有效且原檔 SHA 不變、DOCX/XLSX 注入 exporters 產出可讀回內容、真實 BatchTools exporters 跨外掛載入端到端、非法格式/缺來源/目標已存在各錯誤路徑）；全外掛 **27/27 pass**（含 OC-B1 18 項無回歸）。
- 已同步至安裝目錄 `D:\ViberCoding\PDFQuickSign\plugins\ocr-provider\service.py`（同步前確認安裝版為舊版、無獨立修改）；主程式 4/4 pass。
- 限制：DOCX/XLSX 為逐頁文字流組裝，非版面保留式重組；跨外掛載入需 batch-tools 外掛存在（找不到時明確錯誤）。主程式「另存為」選單 UI 尚未加入（service API 已就緒）。


## OC-B2 手寫文字辨識能力偵測：2026-11-30

- `service.py` 新增（能力偵測層，不執行任何 OCR、不宣稱辨識品質）：
  - `HW_AVAILABLE` / `HW_UNAVAILABLE` / `HW_UNKNOWN`：三態常數 + `HW_LABELS` 對照表。
  - `_check_paddle_handwriting()`：檢查 PaddleOCR handwriting 模組是否可匯入（HandwritingRecognizer/handwriting_ocr/HW_OCR），永不拋錯。
  - `_check_gateway_handwriting(gateway_check=None)`：AI PC Gateway 手寫路由偵測；`gateway_check` 可注入供測試 mock；無注入時保守回傳 False（不預設網路探測）。
  - `detect_handwriting_capability(paddle_check=None, gateway_check=None)`：統一偵測入口——任一來源 True → available；兩者皆明確 False → unavailable；任一檢查拋錯/None → unknown（保守）。回傳 dict：`{'state', 'label', 'paddle', 'gateway', 'note'}`。
  - `format_handwriting_status(result)`：渲染單一使用者面向列（label + note）；非 dict 輸入回傳 unknown label。
- 驗收語意：無環境時 UI 顯示「手寫辨識未啟用」（unavailable/unknown 皆以 label 原文呈現），絕不假裝可用；有環境時 state=available 並標註來源（PaddleOCR handwriting / AI PC Gateway）。
- 測試：`tests/test_handwriting.py` **12/12 pass**（paddle 偵測、gateway 注入 mock、兩者皆 False → unavailable、任一 True → available、paddle 優先、檢查拋錯 → unknown、空輸入、format 各態）；全外掛 **39/39 pass**（含 OC-B1 18 + OC-A3 9 項無回歸）。
- 已同步至安裝目錄 `D:\ViberCoding\PDFQuickSign\plugins\ocr-provider\service.py`（同步前確認安裝版為舊版、無獨立修改）；主程式 `test_new_feature_plugins.py` 2/2 pass。
- 限制：本輪僅實作能力偵測層，實際手寫辨識執行需 PaddleOCR handwriting 模組或 Gateway 端支援（環境不可用時 UI 明示未啟用）；plugin.py UI 的手寫辨識選項尚未加入（service API 已就緒）。


## OC-A2 版面區塊標註：2026-11-30

- `service.py` 新增（純邏輯層，座標沿用 gateway._regions 的 0–1 正規化）：
  - `LAYOUT_SCHEMA = 'pdfqs-ocr-layout-v1'`；`REGION_TYPES` 常數清單。
  - `_normalize_type(raw)`：MinerU/PaddleOCR 原始標籤（title/heading/text/plain text/image…）正規化為短代號（title/paragraph/table/figure/formula/list/header/footer/caption），未知保留原字串前 40 字。
  - `parse_layout_regions(layout)`：從 gateway.analyze() 回傳的 layout dict 提取平面區塊清單——每筆 {'page_idx', 'index', 'type', 'bbox': [x0,y0,x1,y1], 'label': 'P<頁> #<序> <type>'}；schema 不符/非 dict 拋 ValueError；**無效 bbox（非數值、超範圍 0–1、x0>=x1）拋 ValueError**（gateway 已在上游過濾，service 層嚴格驗證）。
  - `filter_regions(regions, region_type=None)`：依正規化類型篩選（大小寫不敏感）；None 回傳全部副本。
  - `format_region_list(regions, limit=50)`：渲染區塊清單（label + bbox 四捨五入三位），超 limit 附總數提示列；空輸入回傳 ''。
  - `export_regions_txt(regions, output_path, region_type=None)`：匯出（可篩選）區塊清單為 TXT——O_EXCL 不覆寫，**既有檔案直接拋 FileExistsError**（單檔匯出情境，不做 _N 遞增）；空區塊寫入僅含標頭的檔案而非拋錯。
- 測試：`tests/test_layout_regions.py` **19/19 pass**（座標與輸入一致、bbox 順序保留、schema 驗證、無效 bbox 三態拋錯、依類型篩選/大小寫不敏感、格式化含座標、匯出內容、空區塊、既有檔案 FileExistsError）；全外掛 **58/58 pass**（含 OC-B1/A3/B2 無回歸）。
- 已同步至安裝目錄 `D:\ViberCoding\PDFQuickSign\plugins\ocr-provider\service.py`（同步前確認安裝版為舊版、無獨立修改）；主程式 `test_new_feature_plugins.py` 2/2 pass。
- 限制：座標為 0–1 正規化值（相對頁面寬高），UI 呈現可選框時須乘以頁面實際尺寸；區塊不含文字內容（僅版面區域），單獨複製文字需另以 PyMuPDF 依 bbox 提取。plugin.py UI 的區塊工作頁尚未加入（service API 已就緒）。


## OC-A1 多語言支援：2026-11-30

- `service.py` 新增 Tesseract 語言包偵測層（純檔案偵測，不呼叫 Tesseract）：
  - `SUPPORTED_LANGUAGES`：7 種語言代碼/標籤對照表（chi_tra/chi_sim/eng/jpn/kor/vie/tha）。
  - `DEFAULT_TESSDATA_DIRS`：預設搜尋路徑（assets/tessdata、tessdata，相對於外掛目錄）。
  - `detect_language_packs(tessdata_dirs=None)`：逐語言檢查 .traineddata 是否存在；回傳 dict{code: {'installed','path','label'}}；找不到目錄靜默跳過、永不拋錯。
  - `available_languages(tessdata_dirs=None)`：已安裝語言 (code, label) 清單。
  - `missing_languages(tessdata_dirs=None)`：未安裝語言 (code, label) 清單。
  - `format_language_status(packs=None, tessdata_dirs=None)`：渲染「✓ 已安裝 / ✗ 未安裝（請放置 xxx.traineddata）」多行文字供 UI 顯示。
  - `validate_language_selection(selected_codes, packs=None, tessdata_dirs=None)`：驗證使用者選取的語言代碼——不支援的代碼或 .traineddata 未安裝皆回傳 valid=False + error 訊息；missing 列出需補裝的語言。
- 語意：僅偵測檔案存在性，不宣稱辨識品質；UI 端應依 format_language_status 明示未安裝語言而非假裝可用。
- 測試：`tests/test_languages.py` **16/16 pass**（mock tessdata 目錄：已安裝/未安裝/多目錄搜尋、available/missing 清單、格式化輸出、validate 各情境：全有效/部分未安裝/不支援代碼/空選取）；全外掛 **74/74 pass**（含 OC-B1/A3/B2/A2 無回歸）。
- 已同步至安裝目錄 `D:\ViberCoding\PDFQuickSign\plugins\ocr-provider\service.py`（同步前確認安裝版為舊版、無獨立修改）；主程式 `test_new_feature_plugins.py` 2/2 pass。
- 限制：僅偵測 .traineddata 檔案存在性，不驗證檔案完整性或版本相容性；實際辨識需 Tesseract 引擎支援對應語言。plugin.py UI 的語言複選表單尚未加入（service API 已就緒）。
# Runtime 遷移（2026-12-01）

目前為 `host` 過渡版。正式高相容版須改為獨立 Worker，自帶 OCR 引擎、語言包、原生 DLL 與 `runtime.sha256`，不得依賴主程式 `assets/tessdata` 或私有 OCR 方法。

