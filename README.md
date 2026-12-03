# 工程法規通 Pro v2.1 全免費版
台灣工程法規查詢 PWA。本機條文檢索無需 API 金鑰，已移除所有付費 AI 功能。初始版僅有官方入口／章節索引；首次同步後才會有法律、命令全文。

## 免費 HTTPS 部署（GitHub Pages）
1. 建立 GitHub 帳號，建立公開 repository，名稱例如 `engineering-law`，預設分支 `main`。
2. 解壓縮本 ZIP。將 `site`、`sync.py`、`.github` 資料夾與 README 放到 repository 根目錄並 commit。注意 `.github` 是隱藏資料夾，不可遺漏；若 iPhone 上傳資料夾不便，可使用 GitHub 網頁逐一建立檔案或在電腦用 GitHub Desktop。
3. Settings → Pages → Build and deployment → Source 選 GitHub Actions。
4. Actions → Update engineering law data → Run workflow → main → Run workflow。若權限錯誤，Settings → Actions → General 檢查工作流程權限及分支保護允許 bot 寫入（使用公開個人 repo 即可）。
5. Actions 執行完成後，Settings → Pages 可找到 HTTPS 網址。Safari 開啟，分享 → 加入主畫面。
6. 自動排程每天約台北時間 03:17 執行，GitHub 可能延遲或因公開 repo 長期未活動停用排程。可在 Actions 手動重跑。排程更新資料後會 commit 並部署網站。首頁的重新讀取僅抓取已部署的資料。

## 本機測試
`pip install beautifulsoup4==4.13.4` 然後 `python sync.py`，再執行 `python -m http.server 8080 --directory site`。瀏覽 http://localhost:8080 。直接開啟 index.html 僅有內建索引。

## 資料範圍與限制
- 法務部：官方 JSON ZIP 法律及命令資料，以工程相關法規名稱關鍵字選取，保留條文、修正日、施行日及相關註記，不保證所有工程相關法規均被收錄。來源：https://law.moj.gov.tw/ 。政府資料開放授權條款第1版 https://data.gov.tw/license 。
- 國土署：自動解析公開的建築施工規範章碼、名稱及契約適用欄位，不下載全文附件。來源 https://www.nlma.gov.tw/ch/titlelist/areaah/4740 。
- 工程會：嘗試解析官方網站的表格，若網站為動態渲染或阻擋，自動標記失敗，保留既有索引與官方入口。尚未實測成功抓取。來源 https://pcic.pcc.gov.tw/pwc-web/service/tec0301 。
- CNS：只提供 https://www.cnsonline.com.tw 官方入口，未做全文同步。地方自治條例、機關行政規則、個案契約與 PDF 規範全文不保證收錄。
- 資料異動只比較已同步內容，非正式修法公告；初次成功同步無歷史差異。同步失敗保留上次成功資料。官方本身有發布延遲。施工適用應查閱契約版本及官方原文；檢索結果仍需核對原文。
- 離線只可看曾載入並快取的資料。收藏儲存於裝置瀏覽器。未提供推播、帳號或跨裝置同步。
- 開發環境無法直接連網驗證官方端點及 GitHub 實際部署。測試採用合成資料，不能當作實際法規。

## 2.0 工程智慧問答
底部點「工程問答」，輸入完整問題或點範例，再點查找。程式會抽取常見工程關鍵字、從已同步條文中排序最多 8 筆（每部法規最多 3 條），並列出官方原文、修正／施行日期與來源更新狀態。這是關鍵字檢索，不是語意模型；相關條文不一定直接適用，沒有全文時只顯示官方入口。超過 48 小時未成功同步會在問答引用上提示。保留原版搜尋、收藏、更新紀錄與每日排程。工程規範 PDF 全文仍未同步，CNS 仍為官方入口。

## 更新舊版
若已部署 V1.0，使用 V2.1 的 `site/index.html`、`site/sw.js` 取代舊檔；移除舊版 `ai-worker` 資料夾並更新 README。請保留 repository 的 `site/data` 已同步資料，不要以 ZIP 的空白 manifest 覆蓋。提交 main 後更新排程將重新部署。若尚未部署，依前面部署步驟操作。

## 測試限制
本機瀏覽器測試使用合成條文，非正式法規。尚未在實際 GitHub 帳號部署，故真實同步需於部署後驗證。
