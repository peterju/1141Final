import threading
import tkinter as tk
from tkinter import messagebox, ttk
import requests

# API 網址常數
API_URL = "http://127.0.0.1:8000/quotes"

# 全域變數
current_selected_id = None

# --------------------------
#   第一部分：API 呼叫與錯誤處理
# --------------------------

def handle_api_error(response):
    """從 API 回應中解析詳細錯誤訊息"""
    try:
        error_data = response.json()
        detail = error_data.get("detail", "未知的 API 錯誤")
        return f"API 錯誤 ({response.status_code}): {detail}"
    except ValueError:
        error_text = response.text
        return f"API 伺服器錯誤 ({response.status_code}):\n{error_text}"

def run_in_thread(func, *args):
    """通用函式：在子執行緒中執行任務"""
    def thread_task():
        try:
            func(*args)
        except requests.ConnectionError:
            error_msg = f"連線錯誤: 無法連線至 API 伺服器於 {API_URL}"
            form.after(0, lambda: ui_show_error(error_msg))
        except requests.HTTPError as e:
            error_msg = handle_api_error(e.response)
            form.after(0, lambda: ui_show_error(error_msg))
        except Exception as e:
            error_msg = f"發生未預期的錯誤: {e}"
            form.after(0, lambda: ui_show_error(error_msg))

    threading.Thread(target=thread_task, daemon=True).start()

def ui_clear_entries():
    """清空輸入框 (新增成功後呼叫)"""
    entry_author.delete(0, tk.END)
    entry_text.delete("1.0", tk.END)
    entry_tags.delete(0, tk.END)

def api_refresh():
    update_status("正在讀取資料...", "blue")
    response = requests.get(API_URL)
    response.raise_for_status()
    data = response.json()
    form.after(0, lambda: ui_refresh_success(data))

def api_add(data_dict):
    update_status("正在新增資料...", "blue")
    response = requests.post(API_URL, json=data_dict)
    response.raise_for_status()
    form.after(0, on_refresh_click)
    form.after(0, ui_clear_entries)  # 成功後才清空
    form.after(0, lambda: update_status("新增成功", "green"))

def api_update(quote_id, data_dict):
    update_status(f"正在更新 ID:{quote_id}...", "blue")
    url = f"{API_URL}/{quote_id}"
    response = requests.put(url, json=data_dict)
    response.raise_for_status()
    form.after(0, on_refresh_click)
    form.after(0, lambda: update_status("更新成功", "green"))

def api_delete(quote_id):
    update_status(f"正在刪除 ID:{quote_id}...", "red")
    url = f"{API_URL}/{quote_id}"
    response = requests.delete(url)
    response.raise_for_status()
    form.after(0, on_refresh_click)
    form.after(0, lambda: update_status("刪除成功", "green"))

# --------------------------
#   第二部分：主執行緒 UI 更新函式
# --------------------------

def update_status(msg, color="black"):
    lbl_status.config(text=msg, fg=color)

def ui_show_error(error_msg):
    messagebox.showerror("API 错误", error_msg)
    update_status("发生错误", "red")

def ui_refresh_success(data):
    for item in tree.get_children():
        tree.delete(item)
    for item in data:
        tree.insert("", tk.END, values=(item["id"], item["author"], item["text"], item["tags"]))

    btn_update.config(state=tk.DISABLED)
    btn_delete.config(state=tk.DISABLED)
    global current_selected_id
    current_selected_id = None
    update_status("资料载入完成", "green")

def ui_fill_entries(event):
    global current_selected_id
    selected_items = tree.selection()
    if not selected_items: return

    values = tree.item(selected_items[0], "values")
    q_id, q_author, q_text, q_tags = values
    current_selected_id = q_id

    entry_author.delete(0, tk.END); entry_author.insert(0, q_author)
    entry_text.delete("1.0", tk.END); entry_text.insert("1.0", q_text)
    entry_tags.delete(0, tk.END); entry_tags.insert(0, q_tags)

    update_status(f"已選取 ID: {q_id}", "black")
    btn_update.config(state=tk.NORMAL)
    btn_delete.config(state=tk.NORMAL)

# --------------------------
#   第三部分：按鈕事件 (啟動執行緒)
# --------------------------

def on_refresh_click():
    run_in_thread(api_refresh)

def on_add_click():
    text_content = entry_text.get("1.0", tk.END).strip()
    if not text_content:
        messagebox.showwarning("警告", "名言內容不可為空")
        return
    data = {"text": text_content, "author": entry_author.get(), "tags": entry_tags.get()}
    # 注意：這裡不先清空，而是等 api_add 成功後再回調 ui_clear_entries
    run_in_thread(api_add, data)

def on_update_click():
    if current_selected_id is None:
        messagebox.showwarning("警告", "請先選擇一筆資料")
        return
    text_content = entry_text.get("1.0", tk.END).strip()
    if not text_content:
        messagebox.showwarning("警告", "名言內容不可為空")
        return
    data = {"text": text_content, "author": entry_author.get(), "tags": entry_tags.get()}
    run_in_thread(api_update, current_selected_id, data)

def on_delete_click():
    if current_selected_id is None:
        messagebox.showwarning("警告", "請先選擇一筆資料")
        return
    if messagebox.askyesno("確認", f"確定要刪除 ID:{current_selected_id} 嗎？"):
        run_in_thread(api_delete, current_selected_id)

# --------------------------
#   第四部分：主程式 GUI 佈局
# --------------------------

form = tk.Tk()
form.title("名言佳句管理系統 (Threading 版)")
form.geometry("800x600")

# --- 主框架 ---
main_frame = tk.Frame(form)
main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

# --- Treeview ---
frame_tree = tk.Frame(main_frame)
columns = ("id", "author", "text", "tags")
tree = ttk.Treeview(frame_tree, columns=columns, show="headings", height=15)
tree.heading("id", text="ID"); tree.column("id", width=50, anchor="center")
tree.heading("author", text="作者"); tree.column("author", width=150)
tree.heading("text", text="名言內容"); tree.column("text", width=380)
tree.heading("tags", text="標籤"); tree.column("tags", width=150)
scrollbar = ttk.Scrollbar(frame_tree, orient=tk.VERTICAL, command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)
tree.grid(row=0, column=0, sticky="nsew"); scrollbar.grid(row=0, column=1, sticky="ns")
frame_tree.grid_rowconfigure(0, weight=1); frame_tree.grid_columnconfigure(0, weight=1)
tree.bind("<<TreeviewSelect>>", ui_fill_entries)

# --- 編輯區 ---
frame_edit = tk.LabelFrame(main_frame, text="編輯/新增區", padx=10, pady=10)
tk.Label(frame_edit, text="名言內容 (Text):").grid(row=0, column=0, sticky="w")
entry_text = tk.Text(frame_edit, height=5, wrap=tk.WORD)
entry_text.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(0, 5))
tk.Label(frame_edit, text="作者 (Author):").grid(row=2, column=0, sticky="w")
entry_author = tk.Entry(frame_edit)
entry_author.grid(row=3, column=0, columnspan=2, sticky="ew", padx=(0, 5))
tk.Label(frame_edit, text="標籤 (Tags):").grid(row=2, column=2, sticky="w")
entry_tags = tk.Entry(frame_edit)
entry_tags.grid(row=3, column=2, columnspan=2, sticky="ew", padx=(5, 0))
frame_edit.grid_columnconfigure(tuple(range(4)), weight=1)

# --- 操作按鈕區 ---
frame_buttons = tk.LabelFrame(main_frame, text="操作選項", padx=10, pady=10)
btn_refresh = tk.Button(frame_buttons, text="重新整理 (Refresh)", command=on_refresh_click, bg="lightblue")
btn_add = tk.Button(frame_buttons, text="新增 (Add)", command=on_add_click, bg="lightgreen")
btn_update = tk.Button(frame_buttons, text="更新 (Update)", command=on_update_click, bg="orange", state=tk.DISABLED)
btn_delete = tk.Button(frame_buttons, text="刪除 (Delete)", command=on_delete_click, bg="salmon", state=tk.DISABLED)
buttons = [btn_refresh, btn_add, btn_update, btn_delete]
for i, btn in enumerate(buttons):
    btn.grid(row=0, column=i, sticky="ew", padx=5, pady=5)
    frame_buttons.grid_columnconfigure(i, weight=1)

# --- 狀態列 ---
lbl_status = tk.Label(main_frame, text="就緒", bd=1, relief=tk.SUNKEN, anchor="w")

# --- 主框架 Grid 佈局 ---
main_frame.grid_rowconfigure(0, weight=1) # Treeview 佔用主要空間
main_frame.grid_rowconfigure(1, weight=0) # 編輯區固定大小
main_frame.grid_rowconfigure(2, weight=0) # 按鈕區固定大小
main_frame.grid_rowconfigure(3, weight=0) # 狀態列固定大小
main_frame.grid_columnconfigure(0, weight=1)

frame_tree.grid(row=0, column=0, sticky="nsew")
frame_edit.grid(row=1, column=0, sticky="ew", pady=5)
frame_buttons.grid(row=2, column=0, sticky="ew")
lbl_status.grid(row=3, column=0, sticky="ew", pady=(5, 0))

# --- 啟動 ---
on_refresh_click()
form.mainloop()
