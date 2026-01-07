import sqlite3
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
# from selenium.webdriver.chrome.service import Service
# from webdriver_manager.chrome import ChromeDriverManager

# --- 資料庫設定 ---
DB_NAME = "quotes.db"


def init_db():
    """初始化資料庫"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            author TEXT NOT NULL,
            tags TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_quote(text, author, tags):
    """存入單筆資料"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO quotes (text, author, tags) VALUES (?, ?, ?)", (text, author, tags)
    )
    conn.commit()
    conn.close()


# --- 爬蟲主程式 ---
def main():
    init_db()

    # 設定 Headless 模式 (不顯示瀏覽器視窗)
    options = Options()
    options.add_argument("--headless")

    print("啟動瀏覽器...")
    # service = Service(ChromeDriverManager().install())
    # driver = webdriver.Chrome(service=service, options=options)
    browser = webdriver.Chrome(options=options)
    browser.get("http://quotes.toscrape.com/js/")

    # 爬取前 5 頁
    for page in range(1, 6):
        print(f"正在爬取第 {page} 頁...")

        # 等待網頁 JavaScript 載入
        time.sleep(2)

        # 抓取所有名言區塊
        quotes = browser.find_elements(By.CLASS_NAME, "quote")

        for quote in quotes:
            text = quote.find_element(By.CLASS_NAME, "text").text
            # 去除引號，讓資料乾淨一點
            text = text.replace("“", "").replace("”", "")

            author = quote.find_element(By.CLASS_NAME, "author").text

            # 抓取標籤並合併成字串
            tags_elements = quote.find_elements(By.CSS_SELECTOR, ".tags .tag")
            tags_list = []
            for tag in tags_elements:
                tags_list.append(tag.text)
            tags_str = ",".join(tags_list)

            # 存入資料庫
            save_quote(text, author, tags_str)

        # 嘗試點擊下一頁 (如果是第5頁就不點了)
        if page < 5:
            try:
                next_btn = browser.find_element(By.CSS_SELECTOR, "li.next > a")
                next_btn.click()
            except Exception:
                print("找不到下一頁按鈕，停止爬取。")
                break

    browser.quit()
    print("爬取完成，資料已存入 quotes.db")


if __name__ == "__main__":
    main()
