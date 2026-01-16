# 1141Final

## 1141 Scripting 程式設計期末考

:::info
**注意事項**

- **考試目標**：整合 Selenium 動態爬蟲、FastAPI 後端開發與 Tkinter 視窗程式設計（含多執行緒防凍結）。
- **作弊處理**：本考試可參考書籍或網路上任何資料，惟不可以任何方式與第三者交流溝通（包含通訊軟體、傳紙條等），若有任何不誠實的投機行為，將依校規辦理，且當次的成績 0 分計算。
- **繳交方式**：請在完成下列題目後，將完整的專案上傳至您的 GitHub Repository，並將您的 GitHub 專案網址貼到 👉[【期末考繳交表單】](https://forms.gle/Csv2yT5uvNhQDXDt6)。
- **權限設定**：如有專案設定 public 可能遭其他同學看到的疑慮，可設定為 private 再將老師的郵件 `peterju.tw@gmail.com` 加入你專案的合作開發。
- **專案結構**：請確保您的專案結構完整，包含程式碼、README.md、requirements.txt 等檔案。
- **作答風格**：請使用課堂上教授的函式 (function) 與腳本 (script) 風格進行作答。除非題目明確要求（例如 Pydantic 模型），否則不要自行定義類別 (class)。
  :::

:::danger

- 請於 **1/7(三) 17:00** 以前完成本次期末作業。
- 繳交期限過後不可再更新答案。
  :::

---

## 全端整合專案：動態名言佳句管理系統

本次期末考將模擬一個完整的軟體開發流程。你需要抓取一個使用 JavaScript 動態渲染的「名人名言資料庫」網站資料：**[Quotes to Scrape (JavaScript 版本)](http://quotes.toscrape.com/js/)**，並將其存入資料庫，再設計 API 存取資料，最後製作一個不會卡頓的視窗程式來進行這些資料的 CRUD。

### 系統架構圖

```mermaid
graph LR
    A[目標網站] -- Selenium --> B(pacho.py)
    B -- 存入 --> C[(SQLite DB)]
    C -- 讀取/寫入 --> D(api.py / FastAPI)
    E[gui.py / Tkinter] -- 呼叫(Requests) --> D
    
    style B fill:#ee9,stroke:#333,stroke-width:2px
    style D fill:#9ef,stroke:#333,stroke-width:2px
    style E fill:#f9f,stroke:#333,stroke-width:2px
```

---

### 第一部分：動態爬蟲 (pacho.py)

**目標：** 從「名人名言資料庫」網站：[http://quotes.toscrape.com/js/](http://quotes.toscrape.com/js/) 爬取資料。

**功能要求：**

1.  **Selenium 爬蟲**：必須使用 Selenium 驅動瀏覽器（建議使用 `--headless` 模式）。
2.  **資料擷取**：需爬取 **前 5 頁** 的所有名言，每則名言需包含：
    - **內容 (text)**：例如 "The world as we have created it is a process of our thinking..."
    - **作者 (author)**：例如 "Albert Einstein"
    - **標籤 (tags)**：將該名言的所有標籤合併成一個字串，以逗號分隔（例如 "change,deep-thoughts,thinking"）。
3.  **分頁處理**：程式需模擬點擊「Next」按鈕進行換頁。
4.  **資料儲存**：爬取結束後，將資料存入 `quotes.db` 的 `quotes` 資料表中。若資料庫不存在需自動建立。
5. **執行命令：**
```bash=
python pacho.py
```

**資料庫結構 (quotes.db)：**

```sql
CREATE TABLE IF NOT EXISTS quotes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    author TEXT NOT NULL,
    tags TEXT
);
```

---

### 第二部分：後端 API (api.py)

**目標：** 使用 **FastAPI** 建立 RESTful API，讓外部程式可以操作資料庫。

**功能要求：**

1.  **資料庫連線**：連接 `quotes.db`。
2.  **Pydantic 驗證模型**：
    - PostCreate：繼承自 BaseModel，包含 text: str, author: str, tags: str，用於新增時的資料驗證。
    - PostResponse：繼承自 PostCreate，並額外包含 id: int，用於讀取時的資料回傳。雖然 Pydantic 模型可以透過 `model_config = ConfigDict(from_attributes=True)` 來支援從物件屬性讀取資料，但在使用原生 `sqlite3` 且回傳列表時，仍建議手動將 `sqlite3.Row` 轉換為 `dict` 以確保 FastAPI 的資料驗證能正確執行。
3.  **API 端點設計**：
    為了讓前端 (gui.py) 能更容易地處理回應，我們要求所有 API 端點都回傳統一的 JSON 格式。
    - GET /quotes
      - 成功回應 (200)：回傳一個包含所有名言物件的列表 `List[PostResponse]`。
      - 範例：`[{"id": 1, "text": "...", "author": "...", "tags": "..."}, ...]`
    - POST /quotes
      - 接收資料：接收一個符合 PostCreate 模型的 JSON 物件。
      - 成功回應 (200)：在資料庫建立新資料後，回傳包含新 id 的完整名言物件 PostResponse。
      - 範例：`{"id": 10, "text": "...", "author": "...", "tags": "..."} `
    - PUT /quotes/{quote_id}
      - 接收資料：接收一個符合 PostCreate 模型的 JSON 物件。
      - 成功回應 (200)：更新資料庫後，回傳更新後的完整名言物件 PostResponse。
      - 找不到資料 (404)：若該 quote_id 不存在，需回傳 `HTTPException(status_code=404, detail="Quote not found")`。
    - DELETE /quotes/{quote_id}
      - 成功回應 (200)：刪除成功後，回傳一個簡單的成功訊息。
      - 範例：{"message": "Quote deleted successfully"}
      - 找不到資料 (404)：若該 quote_id 不存在，需回傳 `HTTPException(status_code=404, detail="Quote not found")`。
4.  **執行命令：**

```bash=
uvicorn api:app --reload
```

![image](https://hackmd.io/_uploads/r1z7J4z4-e.png)
:::success
💡 **提示**

在使用原生 `sqlite3.Row` 時，由於它並非標準字典，即使在 Pydantic 中設定了 `from_attributes=True`，FastAPI 的 `response_model` 在處理列表（例如 `list[PostResponse]`）時仍可能發生驗證錯誤。因此，最穩健的做法是在回傳前手動將查詢結果轉換為字典：`[dict(row) for row in rows]`。
:::

---

### 第三部分：視窗管理程式 (gui.py) - 詳細需求

**目標：** 使用 Tkinter 設計一個 GUI，透過 呼叫 API 來進行 CRUD 操作。

**<span style="color:red">關鍵要求：必須實作多執行緒 (Threading) 機制，確保在進行 API 請求時，視窗畫面不會凍結（卡死）。</span>**

**介面佈局要求（參考圖）：**
視窗大小：800x600，請使用 Pack、Grid 或 Place 進行合理佈局，建議由上到下分為「資料顯示區」、「編輯/新增區」、「操作選項區」與「狀態列」。

![image](https://hackmd.io/_uploads/S1TExQG4-g.png)

1.  **資料顯示區 (Treeview)**：
    - 元件：使用 ttk.Treeview 元件。
    - 欄位：應包含 ID, Author, Text, Tags 四個欄位。可設定欄位寬度，讓內容盡量完整顯示。
    - 啟動載入：程式一啟動，就應自動觸發一次「重新整理」的邏輯，從 API 載入初始資料。
    - 互動要求：
      - 事件綁定：需綁定 <<TreeviewSelect>> 事件。
      - 連動行為：當使用者在 Treeview 中點擊任一列時，該列的 Author, Text, Tags 資料需自動填入下方的「新增/編輯區」對應的輸入框中。同時，「更新」和「刪除」按鈕應變為 normal (可用) 狀態。
2.  **新增/編輯區**：
    - 名言內容 (Text)：建議使用 `tkinter.Text` 元件，並設定適當的高度（例如 height=5），以便輸入多行文字。
    - 作者 (Author)：使用 `tkinter.Entry` 元件。
    - 標籤 (Tags)：使用 `tkinter.Entry` 元件。
    - 應包含對應的 `tkinter.Label` 標示各輸入框的用途。
3.  **操作選項區**：
    此區的按鈕在點擊後，都應觸發多執行緒的 API 請求，並在請求期間與完成後更新狀態列。

- 重新整理 (Refresh) 按鈕：
  - 行為：清除 Treeview 中的所有舊資料，並呼叫 `GET /quotes` API 重新載入。
  - 完成後：狀態列顯示 "資料載入完成"。
- 新增 (Add) 按鈕：
  - 行為：讀取「新增/編輯區」三個輸入框的內容，並呼叫 `POST /quotes` API。
  - 完成後：觸發一次「重新整理」邏輯，更新 Treeview，並清空輸入框。狀態列顯示 "新增成功！"。
- 更新 (Update) 按鈕：
  - 初始狀態：程式啟動時，此按鈕應為 `disabled` (禁用) 狀態。
  - 行為：讀取「新增/編輯區」的內容，並取得當前在 Treeview 中選中的項目 ID，呼叫 `PUT /quotes/{id}` API。
  - 完成後：觸發一次「重新整理」邏輯。狀態列顯示 "更新成功！"。
- 刪除 (Delete) 按鈕：
  - 初始狀態：程式啟動時，此按鈕應為 `disabled` (禁用) 狀態。
  - 行為：取得當前在 Treeview 中選中的項目 ID，呼叫 `DELETE /quotes/{id}` API。
  - 完成後：觸發一次「重新整理」邏輯。狀態列顯示 "刪除成功！"。

4.  **狀態列 (Status Bar)**：
    - 元件：使用 `tkinter.Label` 元件，建議設定 `relief=tk.SUNKEN` 和 `anchor=tk.W` 樣式。
    - 行為：此標籤的文字應能反映當前程式的狀態，提供使用者即時回饋。
    - 狀態文字參考：
      - 請求開始時： "連線中，請稍候..."
      - GET 成功： "資料載入完成"
      - POST/PUT/DELETE 成功： "操作成功！" (可自訂，如 "新增成功！")
      - API 連線失敗： "錯誤：無法連線至後端 API。請確認 API 是否已啟動。"
      - 操作失敗 (如 404)： "錯誤：操作失敗，找不到目標資料。"
      - 提示：建議設計一個函式，專門用來更新狀態列文字，並可選擇在數秒後自動清除。

:::success
**💡 技術提示 I：API 呼叫範本 (CRUD)**
我們在講義上示範了 `requests.get`，以下提供其他方法的呼叫範本供參考：

1. **新增資料 (POST)** - 傳送 JSON 資料
   ```python
   data = {"text": "...", "author": "...", "tags": "..."}
   # 注意：使用 json=data 參數，requests 會自動處理 header 與格式
   response = requests.post("http://.../quotes", json=data)
   ```
2. **修改資料 (PUT)** - 指定 ID 並傳送 JSON 資料
   ```python
   new_data = {"text": "...", "author": "...", "tags": "..."}
   response = requests.put(f"http://.../quotes/{quote_id}", json=new_data)
   ```
3. **刪除資料 (DELETE)** - 指定 ID
   ```python
   response = requests.delete(f"http://.../quotes/{quote_id}")
   ```
   :::

:::info
**💡 技術提示 II：多執行緒設計模式 (Threading Pattern)**
為了避免視窗凍結，你的 GUI 程式碼結構應該遵循以下模式：

1.  **主執行緒 (UI)**：負責處理按鈕點擊，啟動子執行緒，並顯示「載入中」狀態。
2.  **子執行緒 (Worker)**：負責執行耗時的 `requests` 請求。
3.  **回到主執行緒 (UI Update)**：利用 `window.after(0, callback)` 機制，將 API 回傳的結果帶回主執行緒更新畫面。

**參考程式碼骨架：**

```python
import threading
import tkinter as tk
import requests

def api_worker_thread():
    """ [子執行緒] 負責跑網路，絕對不能操作 GUI """
    try:
        # 執行耗時的 API 呼叫
        response = requests.get(...)
        data = response.json()

        # 任務完成，通知主執行緒更新畫面
        # 注意：使用 lambda 或 partial 傳遞參數
        window.after(0, lambda: update_ui_success(data))
    except Exception as e:
        window.after(0, lambda: update_ui_error(str(e)))

def update_ui_success(data):
    """ [主執行緒] 負責更新畫面 (Treeview/Label) """
    # 這裡才能操作 Treeview.insert 或 Label.config
    pass

def on_button_click():
    """ [主執行緒] 按下按鈕 """
    # 1. 鎖定按鈕、顯示轉圈圈或 Loading 文字
    # 2. 啟動子執行緒
    threading.Thread(target=api_worker_thread, daemon=True).start()
```

:::

---

### 專案結構要求

```
final-exam-project/
├── pacho.py         # 爬蟲程式 (Selenium)
├── api.py           # 後端 API (FastAPI)
├── gui.py           # 前端介面 (Tkinter)
├── quotes.db        # 資料庫 (由程式 pacho.py 產生)
├── requirements.txt # 套件依賴清單
├── README.md        # 專案說明與操作截圖
├── .gitignore       # 忽略 .db 與 __pycache__
└── LICENSE
```

### 評分標準 (總分 100 分)

1.  **動態爬蟲 pacho.py (25%)**

    - 能正確使用 Selenium 抓取 JS 渲染後的網頁內容 (10%)
    - 能正確處理分頁 (Next 按鈕點擊) (10%)
    - 資料能正確寫入 SQLite 資料庫 (5%)

2.  **後端 API api.py (25%)**

    - FastAPI 架構正確，Swagger UI 可正常運作 (5%)
    - GET/POST/PUT/DELETE 四個功能皆實作正確 (15%)
    - Pydantic 模型定義正確 (5%)

3.  **視窗程式 gui.py (40%)**

    - GUI 佈局合理，包含 Treeview 與輸入框 (10%)
    - **多執行緒實作**：API 請求時視窗**不會凍結**，且能正確更新畫面 (15%)
    - **API 整合**：能正確呼叫 API 進行 CRUD 操作 (10%)
    - 互動性：點選列表可將資料帶入輸入框、狀態列提示 (5%)

4.  **專案完整性與品質 (10%)**
    - README.md 包含執行步驟與成果截圖（API Swagger 截圖、GUI 運作截圖）。
    - 程式碼符合 PEP8 規範，有適當註解與例外處理。
    - requirements.txt 完整。

---

### 參考執行流程

老師在批改時會依照以下步驟操作，請確保你的專案能順利執行：

1.  安裝套件：`pip install -r requirements.txt`
2.  執行爬蟲：`python pacho.py` (此時應產生 quotes.db 並有 50 筆資料)
3.  啟動 API：`uvicorn api:app --reload` (注意：GUI 執行時，API 必須保持開啟狀態)
4.  執行 GUI：`python gui.py` (測試新增、刪除、修改功能是否同步影響 API 與資料庫，且操作時畫面流暢)


