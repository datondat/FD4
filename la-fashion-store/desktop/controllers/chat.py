"""Desktop buyer/seller inbox with a threaded WebSocket client."""
import json
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import websocket

from ..api_client import ApiError


class ChatController:
    def __init__(self, window):
        self.window = window
        self.socket = None
        self.chat_window = None
        self.messages = None
        self.status = None

    def start_for_product(self, product):
        if not self.window.user:
            messagebox.showinfo("Đăng nhập để chat", "Đăng nhập hoặc đăng ký tài khoản người mua để hỏi người bán.", parent=self.window)
            self.window.account_controller.login()
            return
        try:
            conversation = self.window.api.request("/chat/conversations", "POST", {"product_id": product["id"]})
            self.open_conversation(conversation)
        except ApiError as exc:
            messagebox.showerror("Không mở được chat", str(exc), parent=self.window)

    def open_inbox(self):
        if not self.window.user:
            messagebox.showinfo("Đăng nhập", "Đăng nhập để xem tin nhắn tư vấn.", parent=self.window)
            self.window.account_controller.login()
            return
        try:
            rows = self.window.api.request("/chat/conversations")
        except ApiError as exc:
            messagebox.showerror("Không tải được hộp thư", str(exc), parent=self.window)
            return
        dialog = tk.Toplevel(self.window)
        dialog.title("Tin nhắn tư vấn")
        dialog.geometry("520x420")
        dialog.transient(self.window)
        panel = ttk.Frame(dialog, padding=18)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Hộp thư tư vấn", style="DialogTitle.TLabel").pack(anchor="w", pady=(0, 10))
        listing = tk.Listbox(panel, font=("Segoe UI", 10), activestyle="none")
        listing.pack(fill="both", expand=True)
        for item in rows:
            who = item["other_name"]
            latest = item.get("last_message") or "Chưa có tin nhắn"
            listing.insert("end", f"{who} · {item['product_name']}   —   {latest[:70]}")
        if not rows:
            listing.insert("end", "Chưa có cuộc trò chuyện. Người mua có thể bắt đầu chat từ tab CỬA HÀNG.")

        def open_selected(_event=None):
            selection = listing.curselection()
            if selection and rows:
                dialog.destroy()
                self.open_conversation(rows[selection[0]])

        listing.bind("<Double-1>", open_selected)
        ttk.Button(panel, text="Mở cuộc trò chuyện", style="Accent.TButton", command=open_selected).pack(anchor="e", pady=(10, 0))

    def open_conversation(self, conversation):
        self._close_socket()
        dialog = tk.Toplevel(self.window)
        dialog.title(f"Tư vấn · {conversation['product_name']}")
        dialog.geometry("560x600")
        dialog.minsize(420, 420)
        dialog.transient(self.window)
        self.chat_window = dialog
        panel = ttk.Frame(dialog, padding=14)
        panel.pack(fill="both", expand=True)
        other = conversation["seller_name"] if self.window.user["id"] == conversation["buyer_id"] else conversation["buyer_name"]
        ttk.Label(panel, text=f"{other} · {conversation['product_name']}", style="DialogTitle.TLabel").pack(anchor="w")
        self.status = ttk.Label(panel, text="Đang kết nối…", style="Sub.TLabel")
        self.status.pack(anchor="w", pady=(2, 8))
        self.messages = tk.Text(panel, wrap="word", state="disabled", bg="white", relief="flat", padx=12, pady=10)
        self.messages.pack(fill="both", expand=True)
        form = ttk.Frame(panel)
        form.pack(fill="x", pady=(10, 0))
        self.input = ttk.Entry(form)
        self.input.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(form, text="Gửi", style="Accent.TButton", command=self._send).pack(side="right")
        self.input.bind("<Return>", lambda _event: self._send())
        try:
            history = self.window.api.request(f"/chat/conversations/{conversation['id']}/messages")
            for message in history:
                self._append_message(message)
        except ApiError as exc:
            self._append_text(f"Không tải được lịch sử: {exc}\n")
        dialog.protocol("WM_DELETE_WINDOW", self._close_chat)
        base = self.window.api.base_url.rstrip("/").replace("https://", "wss://").replace("http://", "ws://")
        url = f"{base}/chat/conversations/{conversation['id']}/stream"
        self.socket = websocket.WebSocketApp(url, on_open=self._on_open, on_message=self._on_message, on_error=self._on_error, on_close=self._on_close)
        threading.Thread(target=self.socket.run_forever, daemon=True).start()
        self.input.focus_set()

    def _on_open(self, socket):
        socket.send(json.dumps({"type": "auth", "token": self.window.api.token}))
        self.window.after(0, lambda: self._set_status("Đang xác thực và kết nối…"))

    def _on_message(self, _socket, raw):
        try:
            payload=json.loads(raw)
            if payload.get("type")=="ready":
                self.window.after(0, lambda: self._set_status("Đang kết nối trực tiếp"))
            elif payload.get("type")=="message":
                self.window.after(0, lambda item=payload["message"]: self._append_message(item))
        except (ValueError, KeyError):
            pass

    def _on_error(self, _socket, error):
        self.window.after(0, lambda: self._set_status(f"Kết nối chat lỗi: {error}"))

    def _on_close(self, _socket, _code, _reason):
        try:
            self.window.after(0, lambda: self._set_status("Đã ngắt kết nối chat"))
        except tk.TclError:
            pass

    def _set_status(self, value):
        if self.status and self.status.winfo_exists():
            self.status.configure(text=value)

    def _append_text(self, value):
        if self.messages and self.messages.winfo_exists():
            self.messages.configure(state="normal")
            self.messages.insert("end", value)
            self.messages.see("end")
            self.messages.configure(state="disabled")

    def _append_message(self, item):
        if self.messages and self.messages.winfo_exists():
            owner="Bạn" if item["sender_id"]==self.window.user["id"] else "Người chat"
            self._append_text(f"{owner} · {item['created_at']}\n{item['body']}\n\n")

    def _send(self):
        body=self.input.get().strip()
        if not body:
            return
        if not self.socket or not self.socket.sock or not self.socket.sock.connected:
            self._set_status("Chưa kết nối. Đóng và mở lại cuộc trò chuyện để thử lại.")
            return
        try:
            self.socket.send(json.dumps({"message":body},ensure_ascii=False))
            self.input.delete(0,"end")
        except websocket.WebSocketException as exc:
            self._set_status(f"Không gửi được tin nhắn: {exc}")

    def _close_socket(self):
        if self.socket:
            try:
                self.socket.close()
            except Exception:
                pass
            self.socket=None

    def _close_chat(self):
        self._close_socket()
        if self.chat_window and self.chat_window.winfo_exists():
            self.chat_window.destroy()
        self.chat_window=None
