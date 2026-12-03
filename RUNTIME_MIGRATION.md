# 外掛 Runtime 遷移清單

更新日期：2026-12-01

目前各開發專案的 `plugin.json` 已明確標示 `runtime.mode=host`，代表現況仍是過渡版；這只保證舊功能繼續載入，不代表依賴已隔離。新增任何非標準函式庫前，必須依下表遷移並更新 HANDOFF、測試與安裝副本。

| 外掛 | 目標模式 | 遷移要求 |
| --- | --- | --- |
| AIChat | worker | AI SDK、模型路由或原生推論放入 Worker；輕量 UI 只透過正式宿主 API 取得使用者選定的文件內容。不得再呼叫主視窗私有 Chat 方法。 |
| OCR | worker | OCR 引擎、語言模型、影像／版面原生套件隨 Worker；語言包按需安裝時驗證 SHA-256。不得依賴主程式 `assets/tessdata`。 |
| Translation | worker 或 bundled | 遠端純 HTTP 客戶端可 bundled；含 Office 轉換、原生排版或模型時必須 Worker。不得再由 `host.invoke_tool('translate')` 代理完整功能。 |
| OfficeViewer | worker | Office 解析器及原生 DLL 全部隨 Worker；明確記錄 Windows x64、ABI、授權與無 Office 電腦測試。 |
| Mermaid | bundled | 現有純 Python 圖形核心可放 `runtime/python`；若改用 Node／Chromium 則改 Worker。 |
| DocumentCompare | bundled | 私有純 Python 比較套件放 `runtime/python`；OCR 或原生影像比較透過對應 Worker／服務。 |
| BatchTools | bundled | 純檔案編排可 bundled；OCR 不複製引擎，改呼叫已安裝 OCR Provider 的正式服務。 |
| SignatureAudit | host 或 bundled | 優先使用正式簽章驗證 API；若攜帶額外解析套件則 bundled，不得直接匯入主程式私有模組。 |
| SignatureManagement | host 或 bundled | 只使用簽署核心正式 API；額外報告套件放 bundled。不得修改或覆寫已簽署原件。 |

## 每個外掛的完成條件

1. `plugin.json` 改成正確 runtime 模式，並宣告 `runtime.integrity` 與對應能力。
2. 所有私人依賴都位於外掛資料夾；主程式 `lib` 不新增此外掛專用套件。
3. 執行 `Build_Plugin_Runtime.ps1` 產生完整 `runtime.sha256`。
4. 安裝 ZIP 後移除開發機的相關全域套件，仍能正常執行。
5. 竄改任一 runtime 檔案時，宿主必須在執行外掛前拒絕載入。
6. 更新及回復會連同 runtime 一起切換，使用者設定與文件不被覆寫。
7. Worker 崩潰、逾時或版本不合時，只停用該外掛，不影響 PDF 簽署核心。
8. HANDOFF 記錄檔案數、解壓大小、平台／ABI、授權、測試環境與未驗證項目。

在上述條件完成前，HANDOFF 狀態必須標示「host 過渡版」，不得宣稱已完成自帶依賴或高相容隔離。
