# PDFQuickSign 外掛 A/B 級作業目標提示詞

執行任何 A/B 作業前，先閱讀 `企業外掛開發提示詞.md` 與 `RUNTIME_MIGRATION.md`。新增套件、DLL、模型或外部引擎時，該作業同時包含 runtime 遷移、`runtime.sha256`、安裝／竄改／更新／回復測試；不得把依賴加入主程式封裝，也不得以開發機已安裝套件作為驗收。

> 用途：將下列提示詞逐條丟給 OpenCode 執行。每條都是獨立可交付的作業，含背景、目標、驗收標準與範圍限制。
> 評級依據：`外掛功能實用性分析.md`（2026-11-28）。S 級另案處理，本檔只列 A/B 級。

---

## batch-tools（批次工具）

### [A] BT-A1 批次合併／拆分
你是 PDFQuickSign 外掛開發工程師。請在 `D:\ViberCoding\PDFQuickSign_Plugin\BatchTools` 新增「批次合併」與「批次拆分」功能，沿用現有 API v1 結構（plugin.json + plugin.py + service.py）。

- 合併：選取多份 PDF → 依順序合併為單份；支援拖曳排序、移除特定檔。
- 拆分：單一或多份 PDF → 依頁範圍（如 1-3, 5, 8-10）或每 N 頁拆成多份。
- 輸出到指定資料夾，檔名規則可選（原檔名_合併 / 原檔名_p1-3），不覆寫既有檔案（沿用現有 O_EXCL 模式）。
- 支援合作式取消（cancel event）；逐檔進度回報沿用 `cancel.report`。
- 不得修改原檔；失敗記錄逐檔列出。
- 驗收：新增 pytest 測試（合併 3 檔、拆分頁範圍、取消中斷、檔名衝突），全部通過；更新 HANDOFF.md。

### [A] BT-A2 批次加水印
在 BatchTools 新增「批次加水印」：文字水印（內容、字型大小、位置九宮格、透明度、旋轉角度）與圖片水印（PNG、縮放比例、位置）。輸出新檔不覆寫原檔，支援合作式取消。驗收：測試驗證水印後 PDF 頁數不變、可開啟；更新 HANDOFF.md。

### [A] BT-A3 批次加密／解密
在 BatchTools 新增「批次加密」（使用者密碼 + 權限：禁止複製/列印/編輯）與「批次解密」（輸入密碼移除保護）。沿用不覆寫原檔、合作式取消、逐檔記錄模式。驗收：加密後用密碼可開啟、無密碼被拒；解密後內容完整；測試通過；更新 HANDOFF.md。

### [A] BT-A4 批次 OCR 輸出格式選擇
在 BatchTools 的既有批次 OCR 上增加輸出格式選擇：可搜尋 PDF（現行）、DOCX、XLSX、TXT。沿用主程式 `Workspace.ocr` 結果，僅改輸出組裝層。驗收：四種格式各產出有效檔案；原檔保留；更新 HANDOFF.md。

### [A] BT-A5 批次簽章狀態檢查（與 signature-audit 整合）
在 BatchTools 新增「批次簽章狀態檢查」：選取資料夾 → 對每份 PDF 呼叫 signature-audit 的 `explorer.py` 盤點邏輯（唯讀），彙總輸出 CSV + 工作頁清單（檔名、簽章數、狀態）。不得重複實作稽核邏輯，以 import 方式複用。驗收：測試資料夾含已簽/未簽 PDF，CSV 與 UI 一致；更新 HANDOFF.md。

### [B] BT-B1 批次頁面旋轉／重新排序
在 BatchTools 新增「批次頁面旋轉」（90/180/270）與「頁面重新排序」（每份可獨立設定順序）。輸出新檔、不覆寫、合作式取消。驗收：測試驗證旋轉角度與頁序正確；更新 HANDOFF.md。

### [B] BT-B2 批次移除／保留特定頁
在 BatchTools 新增「批次移除指定頁」與「批次僅保留指定頁」（頁範圍語法同拆分）。輸出新檔、不覆寫、合作式取消。驗收：測試驗證剩餘頁正確；更新 HANDOFF.md。

---

## chat-provider（AI Chat）

### [A] CH-A1 文件摘要
在 chat-provider 新增「文件摘要」動作：對目前文件或指定頁範圍產生摘要，沿用 `host.ask_ai` 傳輸層與 20,000 字上限，超出時明確提示已截斷。結果顯示於主程式既有 AI Chat 介面（不新增外掛分頁）。驗收：測試驗證摘要請求帶入文件內容與頁範圍參數；更新 HANDOFF.md。

### [A] CH-A2 多輪對話上下文記憶
在 chat-provider 支援多輪對話：同一工作頁生命週期內保留最近 N 輪（N 可設，預設 10）問答對，作為 context 傳入 `host.ask_ai`；切換文件或關閉外掛時清空。不得把文件內容當指令。驗收：測試驗證第二輪請求包含第一輪問答；切換文件後 context 清空；更新 HANDOFF.md。

### [A] CH-A3 敏感內容過濾／本地化選項
在 chat-provider 新增設定項（`host.read_settings/write_settings`）：「僅本機模型」開關與「禁止上傳指定關鍵字清單」。開啟時若目前 AI 路由非本機則拒絕發送並提示；關鍵字命中時阻擋該次請求。驗收：測試驗證兩種阻擋路徑；更新 HANDOFF.md。

### [B] CH-B1 跨文件問答
在 chat-provider 支援同時載入多份 PDF（上限 5）進行問答，各文件以檔名標註來源段落。沿用既有傳輸層。驗收：測試驗證多文件內容皆帶入請求；更新 HANDOFF.md。

### [B] CH-B2 答案複製／匯出／插入註解
在 chat-provider 為 AI 答案提供「複製」、「存為 TXT」與「插入為 PDF 註解」（呼叫主程式既有註解 API）三個動作。驗收：測試驗證三動作路徑存在且呼叫正確；更新 HANDOFF.md。

---

## document-compare（PDF 文件比較）

### [A] DC-A1 視覺差異疊圖
在 document-compare 新增「視覺 diff」模式：將兩版同頁渲染為圖片做像素級差異，以紅色高亮差異區域；支援滑桿對比（左原右新、中間滑桿）。沿用 betteroffice/PyMuPDF 既有渲染能力。驗收：測試驗證差異區域座標輸出正確；更新 HANDOFF.md。

### [A] DC-A2 變更統計摘要
在 document-compare 結果上方新增統計列：新增字數、刪除字數、未變字數、相似度 %、有變更頁數/總頁數。沿用現有 diff 引擎計算。驗收：測試以已知差異文件驗證數字正確；更新 HANDOFF.md。

### [A] DC-A3 報告匯出（PDF/HTML）
在 document-compare 新增「匯出報告」：將比較結果（統計 + 逐頁差異清單 + 視覺 diff 截圖）組裝為 PDF 或 HTML 檔案，檔名含兩原檔名與時間戳。沿用 ReportLab（BSD）。驗收：測試驗證產出檔案可開啟且含統計數字；更新 HANDOFF.md。

### [A] DC-A4 掃描件 OCR 後比較
在 document-compare 新增選項「先 OCR 再比較」：偵測無文字層頁面時呼叫 ocr-provider 的 Tesseract 流程（import 複用），完成後再執行既有文字 diff。驗收：測試以圖片型 PDF 驗證可產出 diff；更新 HANDOFF.md。

### [A] DC-A5 簽章狀態比較
在 document-compare 新增「簽章狀態比較」區塊：對兩版文件各呼叫 signature-audit 盤點，列出簽章數、簽署者、時間戳差異。僅讀取不驗證密碼學有效性（沿用既有區分原則）。驗收：測試驗證兩版簽章資訊正確呈現；更新 HANDOFF.md。

### [B] DC-B1 變更導航
在 document-compare 新增「上一處/下一處」按鈕與 minimap（每頁以色塊標示有無變更，點按跳頁）。驗收：測試驗證導覽序列與 diff 清單一致；更新 HANDOFF.md。

### [B] DC-B2 跨格式比較
在 document-compare 支援 PDF vs DOCX/PPTX/XLSX：非 PDF 端先經 OfficeViewer 的 betteroffice 渲染轉為 PDF 再比較，UI 明示「已轉換後比較」。驗收：測試驗證轉換路徑與 diff 結果；更新 HANDOFF.md。

---

## ocr-provider（OCR）

### [A] OC-A1 多語言支援
在 ocr-provider 擴充 Tesseract 語言包選擇：日、韓、越、泰（需先確認 `assets/tessdata` 可取得對應 .traineddata；不可得時 UI 明示該語言未安裝）。UI 提供語言複選。驗收：至少一種新增語言實測辨識成功；更新 HANDOFF.md。

### [A] OC-A2 版面區塊標註
在 ocr-provider 利用 MinerU 既有版面輔助結果，輸出區塊清單（標題/段落/圖表區域 + 座標），在工作頁以可選框呈現；選取區塊可單獨複製文字或匯出。驗收：測試驗證區塊座標與 MinerU 輸出一致；更新 HANDOFF.md。

### [A] OC-A3 可搜尋 PDF + DOCX/XLSX 雙輸出
在 ocr-provider 完成後提供「另存為」選單：可搜尋 PDF（現行）、DOCX、XLSX。沿用主程式既有轉換能力，不新增相依。驗收：三種輸出各驗證有效；更新 HANDOFF.md。

### [B] OC-B1 OCR 品質評分／信心度顯示
在 ocr-provider 以 Tesseract conf 值計算每頁平均信心度，在工作頁以顏色標示（高/中/低），低於閾值的頁提示「建議人工核對」。驗收：測試驗證信心度計算與標示；更新 HANDOFF.md。

### [B] OC-B2 手寫文字辨識
評估並實作手寫辨識路由（優先 PaddleOCR handwriting 或 AI PC 既有模型）；若環境不可用，UI 明示「手寫辨識未啟用」而非假裝可用。驗收：有環境時實測一段手寫；無環境時驗證正確顯示未啟用狀態；更新 HANDOFF.md。

---

## signature-audit（簽章狀態盤點）

### [A] SA-A1 批次盤點結果彙總介面
在 signature-audit 新增彙總工作頁：資料夾掃描後以表格呈現（檔名、簽章數、各簽章狀態圖示、失敗原因），支援排序、篩選（僅顯示有問題）、匯出 CSV。沿用 `explorer.py` 既有邏輯，僅加 UI 層。驗收：測試驗證彙總數字與逐檔結果一致；更新 HANDOFF.md。

### [A] SA-A2 簽章狀態圖示整合到文件列表
在 signature-audit 提供 API（供主程式工作區呼叫）：傳入 PDF 路徑回傳狀態碼（未簽署/有效/有問題/無法驗證），主程式分頁列可顯示對應圖示。此為跨外掛介面，需在 HANDOFF.md 記載契約。驗收：測試驗證四種狀態碼回傳正確；更新 HANDOFF.md。

### [A] SA-A3 長期有效性（LTV）檢查
在 signature-audit 新增 LTV 檢查項：偵測簽章是否嵌入撤銷資訊（CRL/OCSP）與可信時間戳，輸出「可長期驗證 / 需外部資源 / 無法判斷」三態。不得因未嵌入而判定簽章無效（僅標註限制）。驗收：測試以含/不含 LTV 資訊的樣本驗證；更新 HANDOFF.md。

### [B] SA-B1 自我簽章／不受信任憑證警示
在 signature-audit 偵測自簽憑證與不在信任清單的 CA，於盤點結果加警示列（「此憑證未受信任，需人工確認」）。不得自動加入信任清單。驗收：測試以自簽樣本驗證警示出現；更新 HANDOFF.md。

---

## signature-management（簽署文件整合管理）

### [A] SM-A1 可視化有效性報告
在 signature-management 新增「有效性報告」工作頁：逐簽章狀態卡（簽署者、時間、完整性、信任鏈、撤銷狀態），未驗證項以灰色標註「未驗證」而非隱藏。資料來源為既有稽核/盤點結果，不重新實作驗證邏輯。驗收：測試驗證各狀態呈現正確且無偽造「已驗證」；更新 HANDOFF.md。

### [A] SM-A2 與 document-compare 整合（回收件內容比對）
在 signature-management 新增「回收件比對原稿」動作：選取原稿 + 回收件 → 呼叫 document-compare 的 `compare()`（import 複用），結果顯示於工作頁；偵測到內容差異時標註「簽後疑似改動，需人工確認」。驗收：測試驗證無差異/有差異兩路徑；更新 HANDOFF.md。

### [B] SM-B1 保留政策／歸檔標記
在 signature-management 新增檔案級標記（本機 JSON 記錄）：「保留中/可歸檔/已歸檔」+ 備註 + 時間戳，純記錄不改動 PDF。提供清單檢視與匯出 CSV。驗收：測試驗證標記持久化與匯出；更新 HANDOFF.md。

---

## translation-provider（翻譯）

### [A] TR-A1 術語表／詞彙表
在 translation-provider 新增術語表管理（本機 JSON，`host.read_settings/write_settings`）：使用者可維護「原詞→譯詞」清單，提交翻譯時隨請求帶入。UI 提供增刪查改。驗收：測試驗證術語表內容正確帶入提交參數；更新 HANDOFF.md。

### [A] TR-A2 雙語對照輸出
在 translation-provider 新增「雙語對照」選項：輸出 PDF 以原文/譯文並排或上下對照呈現（版面保留前提下）。若後端無法支援，UI 明示「此文件不支援雙語輸出」。驗收：測試驗證對照版面與文字正確；更新 HANDOFF.md。

### [A] TR-A3 掃描件 OCR 後翻譯
在 translation-provider 新增選項「含掃描頁」：偵測無文字層頁面時先呼叫 ocr-provider 流程再提交翻譯，UI 明示已執行 OCR。驗收：測試以圖片型 PDF 驗證端到端路徑；更新 HANDOFF.md。

### [B] TR-B1 批次翻譯
在 translation-provider 支援一次選取多份文件（上限 10）與多目標語言（每檔可獨立指定），逐檔進度 + 合作式取消。驗收：測試驗證多檔提交與進度；更新 HANDOFF.md。

### [B] TR-B2 編輯模式
在 translation-provider 新增譯文審校介面：逐段顯示原文/譯文，可修改譯文後「以修改版重新組裝 PDF」。僅支援文字層文件；掃描件明示不支援。驗收：測試驗證修改後輸出反映變更；更新 HANDOFF.md。

---

## mermaid-studio（Mermaid Studio）

### [A] MS-A1 匯入既有 .mmd / draw.io
在 mermaid-studio 的「開啟」流程擴充：.mmd 沿用現有 parse_mermaid；.drawio（XML）解析為 Graph 模型（節點/邊/基本樣式），無法對應的元素以註記保留。匯入失敗時顯示原因，不覆蓋現有圖。驗收：測試以 .mmd 與 .drawio 樣本驗證節點/邊數量正確；更新 HANDOFF.md。

### [A] MS-A2 更多圖型
在 mermaid-studio parser 擴充 classDiagram、stateDiagram、erDiagram 三種圖型（token-based，沿用現有架構）+ CanvasEditor 對應渲染。gantt/sequence/flowchart 不受影響。驗收：各新增圖型 ≥10 項 parser 測試 + SVG 匯出測試通過；更新 HANDOFF.md。

### [A] MS-A3 匯出 PNG/EMF
在 mermaid-studio 的 SVG export 之上增加 PNG（指定 DPI）與 EMF 匯出（供 Word/PPT 嵌入）。PNG 可用現有渲染管線；EMF 若無純 Python 方案，以「SVG→圖片」替代並明示格式。驗收：測試驗證 PNG 尺寸/DPI 正確、檔案可開啟；更新 HANDOFF.md。

### [B] MS-B1 貼上圖片/SVG 作為節點
在 mermaid-studio 支援將剪貼簿圖片或本機 SVG 插入為節點圖示（sidecar 記錄檔名/位址，不嵌入二進位於 .mmd）。驗收：測試驗證貼入後渲染顯示；更新 HANDOFF.md。

### [B] MS-B2 節點樣式庫／主題預設
在 mermaid-studio 新增 3-5 組內建主題預設（顏色/字型/邊樣式一鍵套用），與主程式佈景主題獨立。驗收：測試驗證套用後 SVG 輸出反映主題；更新 HANDOFF.md。

---

## OfficeViewer（Office 預覽）

### [A] OV-A1 XLSX 多工作表切換 UI
在 OfficeViewer 為 XLSX 新增工作表選擇列（下拉或 tab），沿用 `render_sheet(sheet_name)` API，lazy-render 保留。驗收：測試驗證切換 sheet 後渲染正確；更新 HANDOFF.md。

### [A] OV-A2 文字搜尋
在 OfficeViewer 新增「搜尋」框：對已載入文件逐頁 lazy 搜尋（docx/pptx 以 betteroffice 文字擷取、xlsx 以儲存格值），結果清單點按跳頁/定位。驗收：測試驗證命中清單與跳轉正確；更新 HANDOFF.md。

### [A] OV-A3 匯出可編輯 Word/Excel
在 OfficeViewer 新增「另存為 DOCX/XLSX」：直接複製原檔（非渲染結果）到目標路徑，UI 明示「保留原始格式的可編輯副本」。不覆寫既有檔案。驗收：測試驗證輸出與原檔 byte-identical；更新 HANDOFF.md。

### [B] OV-B1 PPTX 投影片縮圖導覽列
在 OfficeViewer 為 PPTX 新增左側縮圖欄（lazy-render，沿用現有管線），點按跳轉投影片。驗收：測試驗證縮圖與頁碼對應；更新 HANDOFF.md。

### [B] OV-B2 大檔效能優化（縮圖快取）
在 OfficeViewer 為已渲染頁面建立本機縮圖快取（暫存目錄，關閉時清理），重複開啟同檔時直接載入快取。驗收：測試驗證二次開啟速度與快取清理；更新 HANDOFF.md。

---

## 執行順序建議

1. 先做各外掛的 A 級中「純 UI/整合層」項目（BT-A5、SA-A1/A2、SM-A1/A2、DC-A2），成本低且可立即驗收。
2. 再做涉及新渲染/轉換管線的 A 級（DC-A1、MS-A3、OV-A2）。
3. B 級依使用者實際需求排程，不主動擴大範圍。

## 共通限制（每條作業都適用）

- 不得修改原檔；輸出一律不覆寫既有檔案。
- 合作式取消必須支援；背景工作不得在外掛關閉後殘留。
- 不得把模擬測試宣稱為實機驗收；AI PC / CA / Adobe 環境相關項目無環境時標註「待實測」。
- 每完成一條：執行該外掛全部既有測試 + 新增測試 → 更新開發版與安裝版 HANDOFF.md（內容一致）→ 同步安裝目錄。
