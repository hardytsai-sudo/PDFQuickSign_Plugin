# PDFQuickSign 外掛開發進度追蹤

> 最後更新：2026-11-28
> 狀態：初始化盤點中

## 工作清單

| 工作 ID | 外掛名稱 | 規格類型 | 規格名稱 | 優先級 | 相依工作 | 執行狀態 | 驗收結果 | 安裝狀態 | 未完成原因 |
|---|---|---|---|---|---|---|---|---|---|
| BT-A1 | batch-tools | 作業 | 批次合併／拆分 | A | 無 | 待處理 | - | - | - |
| BT-A2 | batch-tools | 作業 | 批次加水印 | A | 無 | 已完成（2026-11-30） | service.py watermark_text_page/watermark_image_page/apply_watermark；44/44 tests pass；已同步 | - | - |
| BT-A3 | batch-tools | 作業 | 批次加密／解密 | A | 無 | 待處理 | - | - | - |
| BT-A4 | batch-tools | 作業 | 批次 OCR 輸出格式選擇 | A | 無 | 已完成（2026-11-30） | run_ocr fmt=pdf/docx/xlsx/txt + export_ocr_*；25/25 tests pass；已同步 | - | - |
| BT-A5 | batch-tools | 作業 | 批次簽章狀態檢查 | A | signature-audit | 已完成 | 11/11 tests pass（2026-11-30） | 開發版 | - |
| BT-B1 | batch-tools | 作業 | 批次頁面旋轉／重新排序 | B | 無 | 待處理 | - | - | - |
| BT-B2 | batch-tools | 作業 | 批次移除／保留特定頁 | B | 無 | 待處理 | - | - | - |
| CH-A1 | chat-provider | 作業 | 文件摘要 | A | 無 | 已完成（2026-11-30） | service.py build_summary_messages()+prepare_summary_text()；獨立測試 7/7 pass；20,000 字截斷 + 頁範圍標註 | 已同步 | - |
| CH-A2 | chat-provider | 作業 | 多輪對話上下文記憶 | A | 無 | 已完成（2026-11-30） | service.py ConversationMemory + ask() memory 參數；19/19 tests pass；已同步 | - | - |
| CH-A3 | chat-provider | 作業 | 敏感內容過濾／本地化選項 | A | 無 | 已完成（2026-11-30） | service.py evaluate_request() 雙阻擋路徑；41/41 tests pass；已同步 | - | - |
| CH-B1 | chat-provider | 作業 | 跨文件問答 | B | 無 | 已完成（2026-11-30） | service.py build_multi_doc_context/build_multi_doc_messages/ask_multi；63/63 tests pass；已同步 | - | - |
| CH-B2 | chat-provider | 作業 | 答案複製／匯出／插入註解 | B | 無 | 已完成（2026-11-30） | service.py prepare_copy_text/build_answer_txt/save_answer_txt/build_annotation_payload/insert_annotation；84/84 tests pass；已同步 | - | - |
| DC-A1 | document-compare | 作業 | 視覺差異疊圖 | A | 無 | 已完成（2026-11-30） | service.py diff_arrays/find_change_regions/visual_diff/highlight_diff；39/39 tests pass；已同步 | - | - |
| DC-A2 | document-compare | 作業 | 變更統計摘要 | A | 無 | 已完成 | 6/6 新測試通過 + 主程式既有測試通過（向後相容） | 待同步 | - |
| DC-A3 | document-compare | 作業 | 報告匯出（PDF/HTML） | A | 無 | 已完成（2026-11-30） | service.py export_report() HTML+PDF + plugin.py 匯出按鈕；15/15 tests pass；已同步 | - | - |
| DC-A4 | document-compare | 作業 | 掃描件 OCR 後比較 | A | ocr-provider | 已完成（2026-11-30） | service.py detect_pages_without_text/compare_with_ocr；48/48 tests pass；已同步 | - | - |
| DC-A5 | document-compare | 作業 | 簽章狀態比較 | A | signature-audit | 已完成（2026-11-30） | service.py compare_signatures() 複用 SA explorer；24/24 tests pass；已同步 | - | - |
| DC-B1 | document-compare | 作業 | 變更導航 | B | DC-A1 | 待處理 | - | - | - |
| DC-B2 | document-compare | 作業 | 跨格式比較 | B | OfficeViewer | 待處理 | - | - | - |
| OC-A1 | ocr-provider | 作業 | 多語言支援 | A | 無 | 已完成（2026-11-30） | service.py detect_language_packs/available_languages/missing_languages/format_language_status/validate_language_selection；74/74 tests pass；已同步 | - | - |
| OC-A2 | ocr-provider | 作業 | 版面區塊標註 | A | 無 | 已完成（2026-11-30） | service.py parse_layout_regions/filter_regions/format_region_list/export_regions_txt；58/58 tests pass；已同步 | - | - |
| OC-A3 | ocr-provider | 作業 | 可搜尋 PDF + DOCX/XLSX 雙輸出 | A | 無 | 已完成（2026-11-30） | service.py save_as 三格式分派＋複用 BatchTools 組裝層；27/27 tests pass；已同步 | - | - |
| OC-B1 | ocr-provider | 作業 | OCR 品質評分／信心度顯示 | B | 無 | 已完成（2026-11-30） | service.py score_page/score_document 三級分色；18/18 tests pass；已同步 | - | - |
| OC-B2 | ocr-provider | 作業 | 手寫文字辨識 | B | 無 | 已完成（2026-11-30） | service.py detect_handwriting_capability/format_handwriting_status；39/39 tests pass；已同步 | - | - |
| SA-A1 | signature-audit | 作業 | 批次盤點結果彙總介面 | A | 無 | 已完成（2026-11-30） | service.py 14/14 tests pass；plugin.py UI 型工作頁（Treeview+統計列+CSV 匯出）；待主程式 EXE 實機驗收 | - | - |
| SA-A2 | signature-audit | 作業 | 簽章狀態圖示整合到文件列表 | A | 無 | 已完成（2026-11-30） | service.status_code() 四態 API + STATUS_CODES；20/20 tests pass；已同步安裝版 | 待主程式 EXE 實機驗收 | - |
| SA-A3 | signature-audit | 作業 | 長期有效性（LTV）檢查 | A | 無 | 已完成（2026-11-30） | service.py check_ltv() 三態；32/32 tests pass；UI 加 LTV 欄；已同步 | - | - |
| SA-B1 | signature-audit | 作業 | 自我簽章／不受信任憑證警示 | B | 無 | 已完成（2026-11-30） | service.py check_certificate_trust/format_trust_warnings；46/46 tests pass；已同步 | - | - |
| SM-A1 | signature-management | 作業 | 可視化有效性報告 | A | signature-audit | 已完成（2026-11-30） | service.py build_validity_report/format_card 10/10 tests pass；plugin.py 新增「有效性報告」工作頁（逐簽章狀態卡，未驗證灰色標註）；待同步安裝目錄 | - | - |
| SM-A2 | signature-management | 作業 | 與 document-compare 整合 | A | document-compare | 已完成（2026-11-30） | compare_returned() 複用 DC compare()，6/6 tests pass；plugin.py 新增「回收件比對原稿」工作頁；待主程式 EXE 實機驗收 | - | - |
| SM-B1 | signature-management | 作業 | 保留政策／歸檔標記 | B | 無 | 已完成（2026-11-30） | service.py mark_retention/unmark_retention/list_retention/export_retention_csv/format_retention_row；39/39 tests pass；已同步 | - | - |
| TR-A1 | translation-provider | 作業 | 術語表／詞彙表 | A | 無 | 已完成（2026-11-30） | service.py 20/20 tests pass；plugin.py UI 型工作頁（Treeview+增刪改查）；已同步安裝目錄 | - | - |
| TR-A2 | translation-provider | 作業 | 雙語對照輸出 | A | 無 | 已完成（2026-11-30） | service.py supports_bilingual/build_bilingual_pairs/export_bilingual_html；35/35 tests pass；已同步 | - | - |
| TR-A3 | translation-provider | 作業 | 掃描件 OCR 後翻譯 | A | ocr-provider | 已完成（2026-11-30） | service.py detect_scanned_pages/prepare_translation/format_ocr_note；52/52 tests pass；已同步 | - | - |
| TR-B1 | translation-provider | 作業 | 批次翻譯 | B | 無 | 待處理 | - | - | - |
| TR-B2 | translation-provider | 作業 | 編輯模式 | B | 無 | 待處理 | - | - | - |
| MS-A1 | mermaid-studio | 作業 | 匯入既有 .mmd / draw.io | A | 無 | 待處理 | - | - | - |
| MS-A2 | mermaid-studio | 作業 | 更多圖型 | A | 無 | 待處理 | - | - | - |
| MS-A3 | mermaid-studio | 作業 | 匯出 PNG/EMF | A | 無 | 待處理 | - | - | - |
| MS-B1 | mermaid-studio | 作業 | 貼上圖片/SVG 作為節點 | B | 無 | 待處理 | - | - | - |
| MS-B2 | mermaid-studio | 作業 | 節點樣式庫／主題預設 | B | 無 | 待處理 | - | - | - |
| OV-A1 | OfficeViewer | 作業 | XLSX 多工作表切換 UI | A | 無 | 待處理 | - | - | - |
| OV-A2 | OfficeViewer | 作業 | 文字搜尋 | A | 無 | 待處理 | - | - | - |
| OV-A3 | OfficeViewer | 作業 | 匯出可編輯 Word/Excel | A | 無 | 待處理 | - | - | - |
| OV-B1 | OfficeViewer | 作業 | PPTX 投影片縮圖導覽列 | B | 無 | 待處理 | - | - | - |
| OV-B2 | OfficeViewer | 作業 | 大檔效能優化（縮圖快取） | B | 無 | 待處理 | - | - | - |

## 總計

- A 級工作：26 項
- B 級工作：18 項
- S 級需求：不處理（依指示）

## 外掛盤點狀態

- batch-tools：已盤點（2026-11-30；BT-A5 測試修復通過）
- chat-provider：待檢查
- document-compare：已盤點（2026-11-30；DC-A2 變更統計完成並驗證）
- ocr-provider：待檢查
- signature-audit：已盤點（2026-11-30；SA-A1 彙總介面完成並驗證）
- signature-management：待檢查
- translation-provider：待檢查
- mermaid-studio：待檢查
- OfficeViewer：待檢查

## 初始化狀態

- PLUGIN_PROGRESS.md：已建立
- 需求規格：已讀取 (AB級作業提示詞.md)
- 外掛介面規格：已讀取 (PLUGIN_API.md)
- 外掛開發指南：已讀取 (PDFQuickSign_外掛開發與整合指引.md)
