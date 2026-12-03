# PDFQuickSign 原生外掛開發與整合指引

本文件給 `D:\ViberCoding\PDFQuickSign_Plugin` 下的外掛開發者及開發 AI 使用。目標是做出可安裝到現有 PDFQuickSign，並在同一主視窗內使用、操作體驗接近內建功能的外掛。

**先區分現狀與目標：**主程式已提供外掛安裝、工作頁、命令、文件身分、事件、設定、合作式背景工作，以及自帶 runtime 的複製、SHA-256 完整性驗證、更新與回復。`bundled` 仍在宿主程序內，真正原生依賴隔離須採 `worker`；通用 Worker RPC 尚未提供。以 `D:\ViberCoding\PDFQuickSign\PLUGIN_API.md` 的現有介面為準；不可僅憑安裝成功或模擬宿主測試宣稱完整整合。

## 1. 路徑與責任

### 開發分工與翻譯整合交接（2026-11-28）

- OpenCode 負責 `PDFQuickSign_Plugin` 內各外掛的功能、相依套件、測試與交付；Codex 負責 PDFQuickSign 主程式、宿主框架、整合介面與主程式封裝。涉及宿主新能力時，先在外掛的 `HANDOFF.md` 寫明需求與介面，交由主程式端實作，勿假設既有 API 已支援。
- 翻譯應整合主程式工具列、文件工具選單及目前文件，不要求使用者手動輸入目標語言；宿主目前提供繁體中文、英文、日文、法文、簡體中文的選取入口。選取後沿用現有翻譯處理中分頁與結果流程，不另建常駐翻譯工作分頁。
- 目前 `host.invoke_tool('translate')` 呼叫宿主翻譯語言選單；`translation-provider/service.py` 僅提供既有工作提交，並非完整獨立翻譯外掛。若 OpenCode 重構，應保持宿主選單及使用者流程相容，與宿主協調正式服務介面、依賴、取消與錯誤回報，並實測主程式及封裝版本。
- 宿主目前不支援將 ZIP 直接放入目錄即自動載入；可透過主程式選單安裝 ZIP 或資料夾。不可把規劃中的功能記為已完成。
- 宿主提供描述檔命令宣告；以 `D:\ViberCoding\PDFQuickSign\PLUGIN_API.md` 中「實驗性描述檔命令」為準。命令可使用宿主合作式背景工作，並可宣告群組工具列與 PDF 簽名預覽右鍵入口；編輯器右鍵、任意介面位置與設定頁宣告尚未完成。
- 宿主提供 `read_pdf_page` 取得目前 PDF 頁面文字快照及版本識別；不可當成原檔雜湊或簽章驗證。待套用簽名或 PDF 編輯模式會拒絕讀取；未支援 OCR、Office、選取範圍或直接修改。參數、大小限制與執行緒要求見 `PLUGIN_API.md`。
- 一般外掛設定可透過描述檔 `settings` 宣告，未載入外掛也會在「設定 → 外掛」顯示；可宣告開關、文字、選項與整數。欄位格式、儲存限制與明文安全限制見 `PLUGIN_API.md`；不得將機密、權杖或文件放入這些設定。
- 多程序需要更新不同設定欄位時，使用 `host.update_settings(changes)` 合併；`host.write_settings` 仍會整份取代。鎖只協調使用宿主設定 API 的程序，外部直接改 JSON 不受鎖保護。
- Windows 外掛需要小型機密時，可在描述檔宣告 `secret` 欄位並透過 `host.get_secret` 使用 Windows 認證管理員；一般 JSON 禁止保存機密。不得記錄或回顯機密，也不可用此介面存私鑰、PFX 或文件。這不是 OAuth／Entra 串接，也不是對同一 Windows 使用者或同程序外掛的安全隔離；實際外部呼叫須取得使用者授權。
- 描述檔命令可用 `requires` 宣告 `pdf`、`office`、`document` 或 `none`，宿主依目前選取分頁啟用並在執行前再次檢查；其他文件內容與權限仍由外掛處理。詳細規格見 `PLUGIN_API.md`。
- 外掛處理 PDF 結果時可由 `read_pdf_page()` 取得來源 token 與 revision，完成後在主執行緒呼叫 `open_pdf_result(path, token, revision)`；宿主重新檢查來源和獨立結果檔，再開新分頁。不覆寫原檔，且這不是簽章驗證或惡意外掛隔離。詳細限制見 `PLUGIN_API.md`。
- `read_pdf_snapshot()` 可在主執行緒取得包含記憶體修改的完整 PDF 工作副本及版本，再傳給背景工作；此副本經重新序列化，不能當作原檔、保留簽章的副本或簽署證據。不可未經使用者明確操作與授權上傳文件。
- 若 BPM／簽署管理需要目前磁碟 PDF 的精確位元組，使用宿主 `read_original_pdf()`；保存傳送用 bytes 與其 SHA-256，重新確認時傳入先前雜湊。這只做文件一致性檢查，並不驗證簽章、身分或 CA 信任，限制與未保存工作稿處理見 `PLUGIN_API.md`。
- DOCX／XLSX／PPTX 可用 `read_original_office()` 取得磁碟位元組與 SHA-256。宿主無法判斷 Office 程式中尚未儲存的修改；外掛送出前應明確要求使用者確認磁碟版本。OOXML 目錄初檢不等於 Office 原生簽章驗證。
- 資料型外掛命令可宣告 `mode: workspace`，由主程式承載原生工作頁與生命週期；同一外掛目前只支援一個工作頁，重複執行會切回既有頁面。預設 `action` 是一次性命令。
- 所有外掛均可由使用者在宿主設定頁啟用、停用、更新、回復或移除；停用不刪除設定或原始碼。外掛不可假設其他已開啟的程序會立即卸載。
- 背景工作應定期檢查宿主提供的取消事件，並在完成前避免不可逆副作用；`cancel_job()` 是請求而非強制終止。可用 `on_cancelled` 在工作真正返回後恢復按鈕。不要自行啟動無法受宿主管理的執行緒來繞過此機制。
- `requires_modules` 只宣告宿主正式承諾的共用模組。一般依賴使用 `runtime.mode`：純宿主 API 用 `host`、私有純 Python 用 `bundled`、原生 DLL／模型／衝突版本用 `worker`。`bundled`／`worker` 必須附 `runtime.sha256` 並宣告對應能力；規格見 `PLUGIN_API.md`。
- 使用者可在主程式「設定 → 外掛」自行調整外掛工具列命令；`prominence` 是預設值而非強制排序，外掛不應自行覆寫使用者的選擇。
- 主程式安裝確認與設定頁會靜態提示入口檔可能使用了外掛內套件的全域匯入；請修成相對匯入並實測。此提示不會分析所有子模組或動態匯入，也不證明外掛可用。
- 宣告 `context` 的文件命令可出現在 PDF 編輯器右鍵；執行前主程式會詢問是否套用尚未完成的編輯並退出編輯模式。可檢查 `document.editor_selection` 能力並呼叫 `get_invocation_context()` 取得與工作快照版本綁定的選取文字與矩形描述；這不是穩定物件 ID 或修改介面，文字和座標須自行核對。已開啟工作頁可訂閱 `invocation_context_changed`。不得記錄或自動上傳使用者選取的內容。
- 需選取物件才能執行的命令可宣告 `requires_selection: true`，並搭配 `context` 位置和 PDF／文件條件；舊版宿主可能忽略此欄位，外掛本身仍須檢查能力與選取資料。
- 宣告 `context` 且適用 Office 的命令也可從主程式 Office 文件面板右鍵開啟；不會加入 Office 應用程式自己的功能表。`read_original_office` 僅讀取磁碟檔，不能取得 Office 中未儲存的修改。
- 描述檔可用 `"requires_capabilities":["document.pdf_original","jobs"]` 宣告必要宿主能力；新版宿主會在安裝與發現時檢查，缺少時顯示原因且不載入。舊版 API v1 可能忽略此欄位，因此外掛執行時仍須檢查 `host.capabilities` 與方法是否存在。這不是權限或隔離，也不表示 OAuth、Azure 或 BPM 已實作。
- 多文件外掛可透過 `document.list_open`／`document.select_open` 能力列出並切換已開啟的文件；僅由使用者操作觸發切換，並使用清單返回的 token 防止切換前文件狀態變化。內容仍須經相應快照或原檔介面讀取，token 並非文件雜湊。詳細契約見 `PLUGIN_API.md`。
- 文件比較等外掛可檢查 `document.pdf_multi_snapshot`，以 `host.read_open_pdf_snapshots(使用者選擇的文件清單)` 同時取得多份 PDF 工作快照，不需切換分頁。不得把序列化快照當成原檔雜湊或簽章證據；能力與大小限制詳見主程式 `PLUGIN_API.md`。
- 由多份 PDF 產生獨立結果時，可檢查 `document.pdf_multi_result` 並使用 `open_pdf_result_for_sources`，傳入每份快照的來源路徑、token、revision 及工作開始時的目前文件 token；任一來源變更都會拒絕開啟結果。此介面不驗證簽章，也不提供檔案安全隔離。
- 單一 PDF 的未簽署處理結果若在記憶體中，可檢查 `document.pdf_bytes_result`，以 `open_pdf_bytes_result` 交給主程式開啟為未儲存工作稿；來源版本不符或結果含簽章／簽署證據會拒絕。這不是簽章驗證或同使用者程序隔離，使用者仍需保存工作稿。
- 外掛間可用 `services.local` 登記及呼叫短時間本機服務，或用 `services.async` 處理背景工作；請依主程式 `PLUGIN_API.md` 使用版本化服務名稱、結構化參數與明確失敗處理。非同步提供者須尊重取消事件並設逾時；不可在服務資料傳遞 token。這只是協作介面，尚未提供 OAuth／Azure／BPM 實際實作、身分驗證或權限隔離。
- 命令可用 `requires_services` 宣告服務名稱與提供者外掛 ID，主程式會在服務就緒前停用命令並提供開啟提供者的入口。宿主不會自動啟動提供者，外掛仍須檢查服務可用性及處理執行期間消失；ID 並非作者身分驗證。
- 需將使用者選定文件交給另一個本機外掛時，可檢查 `services.async_bytes`，以 `attachments` 傳不可變位元組；接收端須明確宣告 `accept_binary=True`。原始 PDF／Office 位元組應使用宿主原檔介面並保留雜湊，不可把工作快照誤當原檔。實際外傳必須由使用者明確同意，這個介面不驗證提供者、CA 或傳送目的地。
- 更新／回退會檢查目標描述檔宣告的欄位與目前 JSON 設定是否相容；一般設定轉為 `secret` 不能自動搬移明文。未宣告的設定、外掛私有資料與憑證不會自動遷移；請設計可回退的格式遷移，並保持明確的版本相容性，詳見主程式 `PLUGIN_API.md`。

| 位置 | 用途 |
|---|---|
| `D:\ViberCoding\PDFQuickSign` | 現有主程式專案，不另開發一套主程式。 |
| `D:\ViberCoding\PDFQuickSign\plugin_host.py` | 已實作的描述檔檢查、安裝與載入程式。 |
| `D:\ViberCoding\PDFQuickSign\quick_sign.py` | 主視窗、外掛工作頁及目前宿主 API。 |
| `D:\ViberCoding\PDFQuickSign\plugins` | 此專案開發及本機封裝版本的已安裝外掛。 |
| `D:\ViberCoding\PDFQuickSign\Release_cxfreeze\PDFQuickSign\PDFQuickSign.exe` | 目前封裝後的主程式。 |
| `D:\ViberCoding\PDFQuickSign_Plugin\Mermaid` | Mermaid 外掛開發專案。 |
| `D:\ViberCoding\PDFQuickSign_Plugin\OfficeViewer` | Office 預覽外掛開發專案。 |

開發資料夾與安裝資料夾是不同位置。開發完成後交付可安裝資料夾或 ZIP，透過主程式安裝；不要把使用者文件或可變資料放進外掛程式資料夾。若交付環境沒有這份主程式原始碼專案，實際外掛目錄為執行檔旁的 `plugins`；安裝完成畫面會顯示位置。

主程式在本專案中使用 `D:\ViberCoding\PDFQuickSign\plugins`，因此清理 `Release_cxfreeze\PDFQuickSign` 不應刪除開發版使用的已安裝外掛。不要假定其他電腦也有 D 槽或上述路徑。

## 2. 體驗與整合原則

1. UI 使用 Tkinter／ttk 原生元件，嵌入宿主提供的 `parent`，不另外建立 `Tk()`、不開獨立瀏覽器或 WebView。除非操作本身需要，例如檔案選取或確認，否則不要建立獨立工作視窗。
2. 圖表或文件等資料可用主視窗工作頁；翻譯、OCR、AI Chat 等依賴目前文件的功能應透過主程式工具列／功能入口整合，不自行新增常駐資料分頁或自行另建設定視窗。現可載入後註冊命令或用單次命令入口，尚不能在外掛未載入時自動註冊。
3. 外掛應使用宿主配色，按鈕文字與圖示可辨識，視窗縮放、主題切換、鍵盤操作、提示及捲軸行為要與主程式一致。不得以全域事件綁定破壞 PDF 編輯、其他分頁或主視窗快捷鍵。
4. 本機檔案的開啟、儲存與預覽應可離線執行；只有使用者明確執行 AI 相關操作時才呼叫已設定的 AI PC API。不能硬編碼正式服務地址或 API 金鑰。此原則不禁止使用者明確選擇使用 AI PC OCR 或翻譯服務。
5. 使用者不須另行安裝 Python、Node.js 或自行執行 pip。所有必要套件、DLL 與模型必須隨外掛 runtime／Worker 交付，或由外掛在使用者確認後下載並驗證；安裝器不執行 wheel、pip 或任意安裝腳本。
6. 不覆蓋或破壞原文件；資料保存、取消、關閉時的「是／否／取消」、回復與錯誤提示均須完成。已簽署 PDF 的原檔保護與證據鏈由宿主既有機制處理，不自行繞過。
7. 外掛與主程式共用進程及使用者權限，**不是沙箱**。安裝與載入不等於經過安全審核；只安裝可信來源。不要擅自存取與工作無關的檔案或上傳文件。

## 3. 目前真正可用的外掛格式（API v1）

安裝包可為一個資料夾，或含此資料夾的 ZIP：

```text
my-plugin/
  plugin.json
  plugin.py
  package/                 # 可選：本外掛的 Python 程式與資源
    __init__.py
    view.py
```

`plugin.json` 必須是 UTF-8 JSON，且直接放在外掛根目錄：

```json
{
  "id": "my-plugin",
  "name": "我的外掛",
  "version": "1.0.0",
  "api_version": 1,
  "entry": "plugin.py"
}
```

- `id`：唯一，首字為小寫英文字母，後續僅小寫字母、數字、`-`、`_`，長度最多 48。現有 `mermaid-studio` 已使用；測試時請用自己的 ID，避免覆蓋正式版本。
- `name`、`version`：非空字串，分別最多 80、40 字元；`api_version` 必須是整數 `1`。
- `entry`：必須是該資料夾**直接包含**的 `.py` 檔名，只允許英文字母、數字、`-`、`_`。不得用 `../` 或巢狀入口。
- `plugin.json` 上限 64 KiB；安裝上限 20,000 個項目及解壓後 2 GiB。禁止 ZIP 路徑跳脫、絕對路徑、符號連結及重複安裝 ID；安裝器不會覆寫現有外掛。大型模型仍應評估另行按需下載，避免每次更新搬移巨量資料。
- 安裝可選來源資料夾或 ZIP；ZIP 可直接包含上述檔案，也可只包含一層外掛根資料夾。安裝階段只檢查與複製，不應執行外掛程式；使用者點選外掛時才載入。
- 如使用子套件，採用相對匯入，例如 `from .package.view import View`。入口由宿主以套件方式載入；不要假設工作目錄在外掛資料夾，也不要使用會與其他外掛衝突的全域套件名稱。

### 3.1 可直接載入的最小入口

下列範例只驗證嵌入與生命週期，不代表文件編輯、AI 或完整產品功能已完成：

```python
from tkinter import ttk


class Plugin:
    def __init__(self, host, parent):
        self.host = host
        self.frame = ttk.Frame(parent, padding=12)
        self.frame.pack(fill="both", expand=True)
        self.label = ttk.Label(self.frame, text="外掛已開啟")
        self.label.pack(anchor="w")
        ttk.Button(self.frame, text="查看來源文件", command=self.show_document).pack(anchor="w", pady=8)

    def show_document(self):
        document = self.host.current_document()
        self.label.configure(text=document["name"] if document else "目前沒有來源文件")

    def on_focus(self):
        self.host.set_status("外掛工作頁已開啟")

    def can_close(self):
        return True

    def close(self):
        pass


def create_plugin(host, parent):
    return Plugin(host, parent)
```

`create_plugin(host, parent)` 必須可呼叫並回傳實例。不得在模組匯入時自動執行 AI、掃描文件、覆寫檔案或建立第二個根視窗。

### 3.2 現有宿主介面，勿自行擴大解讀

| 名稱 | 目前行為 |
|---|---|
| `host.api_version` | 整數 `1`；可透過 `host.capabilities` 檢查目前能力。 |
| `host.current_document()` | 回傳 `None` 或含 `path`、`name`、`type`、`token` 的字典；為最近選擇且仍開啟的文件。`document_is_current(token)` 可檢查身分與部分狀態，但不是完整內容版本系統。 |
| `host.theme()` | 回傳目前主程式色票字典；可用 `subscribe('theme_changed', callback)` 接收變更。 |
| `host.set_status(text)` | 更新主視窗狀態列，最多使用前 500 字；只可從 Tk 主執行緒呼叫。 |
| `instance.on_focus()` | 選取外掛工作頁時，宿主會呼叫；可選。 |
| `instance.can_close()` | 頁面或主程式關閉前呼叫；回傳 `False` 可取消關閉。未儲存內容須在此處理「是／否／取消」。可選。 |
| `instance.close()` | 關閉時清理資源、背景工作、計時器、暫存與外部程序；可選。 |

新增的 `open_document`、`save_current_document`、`invoke_tool`、`ask_ai`、`read_settings`、`write_settings`、`subscribe`、`register_command`、`register_settings`、`run_background`、`cancel_job` 的參數、限制與執行緒規則，請直接參照主程式的 `PLUGIN_API.md`。`command_only = True` 並實作 `run()` 可執行目前文件的動作而不開外掛工作頁。

目前同一外掛 ID 只開一個工作頁；使用者在 PDF 編輯模式時要先套用或關閉編輯，才能開啟外掛。介面顯示在主視窗工作區，切換分頁時宿主控制顯示與隱藏。不要自行呼叫 `mainloop()`，也不要銷毀宿主根視窗或宿主的 `parent`。

`Mermaid\plugin\host_interface.py` 或兩份 `*PROPOSAL.md` 的 `workspace_root`、`save_file`、`ai_generate`、`emit_event` 等是**提案或測試宿主介面**，現有主程式並未實作。不能直接要求主程式滿足它們；要保留抽象與測試宿主，並向主程式端提交具體缺口。

### 3.3 Runtime 封裝規則

開發版的 `plugin.json` 也必須宣告 runtime；不可只在交付 ZIP 臨時補上。`host` 模式不得匯入主程式未承諾的第三方套件。`bundled` 的 Python 路徑會附加到宿主搜尋路徑，不會覆蓋既有宿主套件，因此不適合需要特定衝突版本的套件。`worker` 的 UI 橋接仍可由輕量 `plugin.py` 建立，但運算、原生載入與模型推論放在獨立程序；Worker 崩潰不得使簽署核心退出。

執行 `D:\ViberCoding\PDFQuickSign_Plugin\Build_Plugin_Runtime.ps1 -PluginPath <外掛資料夾>` 產生 `runtime.sha256`。建立 ZIP、更新任何 runtime 檔或模型後都要重跑。HANDOFF 記錄 runtime 大小、檔案數、平台、ABI、授權及乾淨 Windows 測試。

## 4. 要達到內建功能體驗：待主程式提供的契約

以下列出完整整合仍需補齊或驗證的能力。部分已有初版，請以 `PLUGIN_API.md` 為準。外掛需寫明資料格式、錯誤與取消語意及測試；主程式端負責決定並版本化介面。不能直接修改 `quick_sign.py` 內部物件或宣稱自行實作後即支援所有主程式版本。

| 能力 | 需協調的最低內容 |
|---|---|
| 文件工作區 | 已有文件身分及切換事件初版；仍需完整未儲存版本、關閉事件與更強的版本一致性。 |
| 開啟與儲存 | 使用者選檔、另存、確認覆寫、原檔備份及失敗回復；未儲存狀態與關閉的「是／否／取消」。 |
| 工具列與功能入口 | 已有載入後註冊文字命令與單次命令；仍需圖示、提示、命令宣告及可用狀態。OCR／翻譯／AI Chat 依附目前文件，不自行做常駐資料頁。 |
| 設定 | 已有外掛專屬 JSON 讀寫及載入後的集中設定區註冊；仍需未載入外掛的設定宣告、驗證與遷移。 |
| 背景工作 | 已有執行緒、合作式取消、錯誤及主執行緒回呼；仍需跨外掛統一進度、逾時與更強文件版本檢查。 |
| AI 與網路 | 已有使用主程式 AI 設定的文字請求；仍需更細權限、逾時與媒體輸入契約。使用者明確觸發，不硬編碼帳密或服務。 |
| 主題與視窗 | 色票／字體／圖示尺寸變更通知；對話框依主視窗定位，視窗變更及 HiDPI 可正常使用。 |
| 日誌 | 使用宿主日誌與設定的啟停規則；記錄工作狀態與可診斷錯誤，不記錄 API 金鑰或完整私人文件內容。 |
| 匯入與輸出 | SVG／PDF 等交付給宿主的型別、座標、版本與使用者確認；不能直接覆寫已簽文件。 |
| 依賴與更新 | EXE／架構與 Python ABI、原生 DLL／字型、版本相容、授權、可回退升級及乾淨電腦驗證。 |

建議外掛以 `hasattr` 或明確能力版本處理可選功能：能力不存在時清楚停用該功能並說明，不能靜默改成模擬成功，也不能假裝已整合宿主設定。待雙方同意後再寫入正式協定及相容性測試。

## 5. Mermaid 外掛專項

開發來源：`D:\ViberCoding\PDFQuickSign_Plugin\Mermaid`。可參考原網站專案 `D:\ViberCoding\Mermaid-Studio-20261127`，以其實際功能與使用者操作為比對依據；目前 `D:\ViberCoding\PDFQuickSign\plugins\mermaid` 是初版，**不是原網站功能完整移植**。兩個位置不會自動同步，請先建立差異清單，不可直接覆蓋使用者正在使用的版本。

1. 建立符合第 3 節的安裝包與入口，視圖嵌入 `parent`，讓開啟 Mermaid 直接進入原生圖表編輯，不依賴 WebView、瀏覽器或遠端繪圖網站。
2. 本機 `.mmd` 為語意主檔，`.studio.json` 為版面／樣式等副檔；開啟、保存、另存、關閉重開與不同步處理均須明確。兩檔不一致或副檔損毀時不得靜默覆寫或丟棄。
3. 對照原網站逐項列出已實作／未實作：節點、連線、群組、文字、形狀、顏色、座標、選取、拖曳、縮放、復原／重做、屬性面板、右鍵、快捷鍵、圖種及現有圖開啟。不得把部分 Mermaid 解析器稱為完整支援。
4. 測試 `.mmd` 單檔、雙檔、原網站既有專案、版面與文字重開，以及未支援語法的保護；Visio／draw.io 資料的匯入、保存與可編輯性須獨立列驗收結果，不能因有 sidecar 就稱已整合。
5. SVG 匯出及複製到剪貼簿須以 Office 文件實際貼上驗收，分別測試向量格式與相容性；不得把 SVG 原始碼文字的複製稱為 Office 可貼上的 SVG 圖片。
6. AI 對話或生成僅在使用者操作時透過宿主未來提供的 AI 能力；回覆先預覽與驗證，確認後才套用，錯誤與取消不得覆蓋原圖。宿主能力尚未提供時，清楚顯示不可用及所需介面，不硬編碼網址繞過設定。

## 6. OfficeViewer 外掛專項

開發來源：`D:\ViberCoding\PDFQuickSign_Plugin\OfficeViewer`。目前這個目錄沒有符合第 3 節的描述檔與入口，且 PDFQuickSign 建置環境尚未確認封裝 betteroffice。現有提案中的版本、平台、授權及相依宣稱都須由開發者查證，不能直接當作已驗收事實。

1. 提供原生工作區預覽入口及 DOCX／XLSX／PPTX 各自真實檔案測試；分頁、工作表、縮放、捲動、錯誤及關閉資源須驗收。
2. 盤點實際套件名稱、Python 版本／ABI、Windows x64 原生相依、字型與授權；在 PDFQuickSign 封裝環境實際載入。若需要新增主程式套件或獨立 worker，先向主程式端提出具體依賴與變更；不要要求一般使用者安裝 Python／Office／LibreOffice 作為未揭露的前置條件。
3. 不能假定 Python wheel 複製入 ZIP 即可被 cx_Freeze 自動載入；須提供能重現的封裝方式、實際程式庫檔案與乾淨 Windows 測試。
4. 若提供 Office → PDF，應在副本中操作並檢查頁數、內容、圖片、字型與頁面大小。預覽引擎若無法做到原生 Office 高保真，須明示限制；不可稱已完成 Office 文件編輯或簽章。
5. 此外掛目前沒有自動取代主程式 Office 入口的宿主 API；入口註冊、目前文件同步與簽署後續工作須先與主程式端約定並實測。

## 7. 安裝、測試與交付

1. 在各自開發資料夾製作獨立的可安裝目錄或 ZIP，確定根目錄有 `plugin.json` 及入口，排除 `.git`、快取、私人資料和模型權重暫存。不要直接修改既有正式外掛或使用者檔案。
2. 用主程式選單「文件 → 更多 → 本機外掛 → 安裝外掛資料夾／ZIP」安裝。重新開啟同一選單可見外掛。外掛 ID 已存在時不會覆寫，請先提出版本升級及回退方案，勿要求使用者直接刪除資料。
3. 原始碼環境參考測試：在 `D:\ViberCoding\PDFQuickSign` 執行 `.\.build_venv\Scripts\python.exe -m pytest tests\test_plugin_host.py -q`，另執行外掛本身的測試。此步不等於封裝驗收。
4. 主程式開發端以目前既有 `Build_CxFreeze.ps1` 封裝；若 EXE 或背景工作區正在使用，先妥善保存並關閉，不強制終止或刪除鎖定檔案。交付時保留上一版本與回退方法。
5. 用封裝後 EXE 實際安裝、開啟、切換 PDF／Office／外掛工作頁、使用主要操作、保存、關閉並重開；至少在一台沒有 Python 開發環境的目標 Windows 電腦驗證。測試失敗、缺少引擎或無法驗證的項目逐項標註，不用 Mock 或單元測試冒充實機通過。
6. 如有 AI 功能，區分本機處理與傳送 AI PC 的資料，使用者操作前能辨識；測試不可用或逾時時不損壞原始資料。正式服務部署或共用設定變更由相應管理端處理。
7. 最終交付：可安裝檔案位置、`plugin.json` 及版本、完整功能與限制清單、主程式需補介面、依賴／授權、操作說明、實際測試結果及回退方法。說清楚哪些是主程式內實測，哪些僅在測試宿主完成。

## 8. 交給開發 AI 的執行指令

> 請先閱讀 `D:\ViberCoding\PDFQuickSign_Plugin\PDFQuickSign_外掛開發與整合指引.md`，以及 `D:\ViberCoding\PDFQuickSign\plugin_host.py`、`D:\ViberCoding\PDFQuickSign\PLUGIN_GUIDE.md` 和 `quick_sign.py` 中的 `_plugin_root`、`_populate_plugin_menu`、`_open_plugin`、`_close_plugin`。在指定的外掛開發資料夾內盤點現有程式，保留既有可用功能，依本指引產出可安裝外掛與測試；不重寫 PDFQuickSign，不改動正式外掛及使用者文件。優先採用現有 API v1，對不能以現有 API 安全完成的能力，產出具體主程式介面需求及驗收測試，交給主程式開發端處理。完成後實測原始碼與封裝版；無法實測時明確標示原因，不得聲稱完整整合。


## 主程式外掛生命週期補充（2026-11-28）

- 主程式設定中的一般外掛可「移除並保留備份」；外掛整個資料夾會移至主程式 `plugins/.plugin-backups/<id>/<識別碼>/plugin`，設定和 Windows 認證管理員機密仍保留。使用主程式安裝功能選擇該備份 `plugin` 目錄可重新安裝。核心提供者不能移除，載入過的外掛需先重新啟動主程式，並關閉其他使用中的 PDFQuickSign。請勿假設移除會清除機密或使用者資料。
- 同一工作頁支援選擇性實作 `on_workspace_command(command_id)`：已開啟的工作頁收到再次選取的命令；首次仍使用 `run_command(command_id)`。外掛可檢查 `host.capabilities` 包含 `workspace.command_redispatch`，舊版主程式不支援時應提供清楚替代流程。完整契約見主程式 `PLUGIN_API.md`。

- 宣告式設定可於 `plugin.json` 頂層指定 `settings_category`：`plugins`（預設）、`signature`、`date`、`output`、`appearance`、`ai`、`outlook`，宿主預設在相應既有設定頁呈現欄位；個別欄位可覆寫分類。外掛需要此功能時宣告並檢查 `settings.categories` 能力；舊宿主可能忽略宣告。設定仍由外掛自己的 `host.read_settings()` 讀取，不是修改主程式原有設定。

- 個別宣告式設定欄位可指定 `category` 覆寫 `settings_category`，例如將模型放 `ai`、輸出品質放 `output`；需要此功能時宣告並檢查 `settings.field_categories`。所有一般欄位共用草稿且一起儲存，機密仍獨立儲存。舊宿主可能忽略逐欄分類。

- 背景工作的 `cancel_event.report(value)` 僅回報最新進度，宿主可合併尚未顯示的更新。不可依賴逐次回報必定送達，不要在進度傳遞文件內容或必要結果；應以完成回呼回傳結果。

- 多文件外掛若要交回未簽署 PDF 位元組，可檢查能力 `document.pdf_multi_bytes_result`，以 `open_pdf_bytes_result_for_sources(data, sources, active_token)` 交回；所有來源須提供快照 token 與 revision。此結果會是未保存工作稿，預設名稱依第一份來源，不能用來交回已簽署文件。完整契約及舊版相容性見主程式 `PLUGIN_API.md`。

- 預覽工具可在命令宣告 `group: preview`，以 `surfaces` 選擇 `menu`／`toolbar`／`context`；需檢查能力 `commands.preview_group`，舊主程式可能無法載入此群組。工具列排列仍由主程式管理。

- 宿主外掛命令支援更多現有圖示，如 `translate`、`folder-audit`、`settings`、`zoom-in`、`mail`；完整清單與舊版相容性見主程式 `PLUGIN_API.md` 的 `commands.extended_icons`。

- 主程式「設定 → 外掛」也提供 ZIP／資料夾安裝、更新與回退入口，完成後會刷新清單。外掛曾載入時更新須先重新啟動主程式；僅安裝可信來源。

- 宿主設定頁可顯示單一工作的數值進度：`cancel_event.report({"percent":42})` 或 `cancel_event.report({"index":2,"total":5})`；index 是目前處理項次，不等同完成數。宿主不顯示回報中的檔名及其他文字，並可能合併更新。
