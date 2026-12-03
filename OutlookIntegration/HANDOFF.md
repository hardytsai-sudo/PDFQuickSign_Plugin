# OutlookIntegration 交接

- 外掛 ID：`outlook-integration`
- 用途：在精簡版 PDFQuickSign 中按需提供傳統 Outlook COM 增益集的狀態、註冊、修復、移除及診斷。
- runtime：獨立 `worker`；pywin32 與 COM 程式碼不載入主程式程序。
- 0.2.0 起 Outlook 按鈕使用主程式通用 `--plugin-command outlook-integration:manage` 入口，郵件附件由外掛 Worker 匯入；需要 2026-12-01 preview6 或更新的精簡主程式。
- 0.2.1 補齊 workspace 命令的 `run_command`／`on_workspace_command` 宿主入口，修正「功能外掛缺少命令入口」。
- 0.2.2 將 Outlook 管理改為 `external` 命令位置；Outlook 按鈕仍可啟動，但不再混入文件選單、工具列或文件右鍵選單。需要支援 `commands.external_surface` 的主程式。
- 建置：在專案根目錄執行 `powershell -ExecutionPolicy Bypass -File .\Build_Outlook_Plugin.ps1`。
- 安裝：PDFQuickSign → 設定 → 外掛 → 安裝 ZIP，選擇 `Release_packages` 產物。
- 限制：僅支援 Windows 傳統 Outlook；不支援新版 Outlook。操作註冊前必須關閉 Outlook。
- 安全性：僅寫入目前使用者的 Outlook/COM 註冊；不修改 Office 巨集安全性，不自動寄信。
