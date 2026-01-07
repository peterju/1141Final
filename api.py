import sqlite3

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict

app = FastAPI(
    title="名言佳句 API",
    version="0.0.1",
    description="這是一個名言佳句的管理系統 API，可以用來新增、修改、刪除及查詢名言佳句。",
)
DB_NAME = "quotes.db"


# --- 資料模型 ---
class PostCreate(BaseModel):
    text: str
    author: str
    tags: str


class PostResponse(PostCreate):
    id: int
    model_config = ConfigDict(
        from_attributes=True
    )  # 啟用 from_attributes=True，讓 Pydantic 可以從物件屬性（如 sqlite3.Row 或 ORM 實例）直接讀取資料。
       # 注意：這在 FastAPI 中主要對單一物件的回應有效。若端點回傳的是物件列表 (e.g., response_model=list[PostResponse])，
       # 仍需手動將列表中的每個物件轉換為 dict。


# --- 資料庫輔助函式 ---
def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def get_quote_by_id(quote_id: int):
    """輔助函式：根據 ID 取得單筆名言"""
    conn = get_db_connection()
    quote_row = conn.execute(
        "SELECT * FROM quotes WHERE id = ?", (quote_id,)
    ).fetchone()
    conn.close()
    if not quote_row:
        raise HTTPException(status_code=404, detail="Quote not found")
    return quote_row


# --- API 端點 ---


@app.get("/")
def read_root():
    return {"message": "Quotes API is running"}


@app.get("/quotes", response_model=list[PostResponse])
def get_quotes():
    """取得所有名言"""
    conn = get_db_connection()
    quotes_rows = conn.execute("SELECT * FROM quotes").fetchall()
    conn.close()
    quotes = [dict(row) for row in quotes_rows]
    return quotes


@app.post("/quotes", response_model=PostResponse)
def create_quote(quote: PostCreate):
    """新增名言"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO quotes (text, author, tags) VALUES (?, ?, ?)",
        (quote.text, quote.author, quote.tags),
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()

    if new_id is None:
        raise HTTPException(status_code=500, detail="Failed to create quote")

    new_quote = get_quote_by_id(new_id)
    return new_quote


@app.put("/quotes/{quote_id}", response_model=PostResponse)
def update_quote(quote_id: int, quote: PostCreate):
    """修改名言"""
    get_quote_by_id(quote_id)  # 檢查是否存在

    conn = get_db_connection()
    conn.execute(
        "UPDATE quotes SET text = ?, author = ?, tags = ? WHERE id = ?",
        (quote.text, quote.author, quote.tags, quote_id),
    )
    conn.commit()
    conn.close()

    updated_quote = get_quote_by_id(quote_id)
    return updated_quote


@app.delete("/quotes/{quote_id}")
def delete_quote(quote_id: int):
    """刪除名言"""
    get_quote_by_id(quote_id)  # 檢查是否存在

    conn = get_db_connection()
    conn.execute("DELETE FROM quotes WHERE id = ?", (quote_id,))
    conn.commit()
    conn.close()
    return {"message": "Quote deleted successfully"}
