"""Seller review browser and reply editor for the Desktop application."""
import tkinter as tk
from tkinter import messagebox, ttk

from .api_client import ApiError


class SellerReviewsDialog(tk.Toplevel):
    def __init__(self, parent, api, product):
        super().__init__(parent)
        self.api = api
        self.product = product
        self.reviews = []
        self.title(f"Đánh giá · {product['name']}")
        self.geometry("720x520")
        self.minsize(620, 420)
        self.transient(parent)
        self.grab_set()
        self._build()
        self.load_reviews()

    def _build(self):
        panel = ttk.Frame(self, padding=18)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text=f"Đánh giá sản phẩm · {self.product['name']}", style="DialogTitle.TLabel").pack(anchor="w", pady=(0, 10))
        body = ttk.Frame(panel)
        body.pack(fill="both", expand=True)
        list_frame = ttk.Frame(body)
        list_frame.pack(side="left", fill="both", expand=True, padx=(0, 12))
        self.listbox = tk.Listbox(list_frame, activestyle="none", font=("Segoe UI", 9), relief="flat", exportselection=False)
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.listbox.bind("<<ListboxSelect>>", self._select_review)
        detail = ttk.Frame(body, padding=14, style="Section.TFrame")
        detail.pack(side="right", fill="both", expand=True)
        self.detail_text = tk.Text(detail, height=8, wrap="word", state="disabled", bg="#faf8f5", relief="flat", padx=10, pady=9)
        self.detail_text.pack(fill="both", expand=True)
        ttk.Label(detail, text="Phản hồi của cửa hàng").pack(anchor="w", pady=(12, 4))
        self.reply = tk.Text(detail, height=4, wrap="word", bg="white", relief="solid", bd=1, padx=8, pady=7)
        self.reply.pack(fill="x")
        actions = ttk.Frame(panel)
        actions.pack(fill="x", pady=(12, 0))
        self.status = ttk.Label(actions, text="", style="Sub.TLabel")
        self.status.pack(side="left")
        ttk.Button(actions, text="Đóng", command=self.destroy).pack(side="right", padx=(8, 0))
        self.send_button = ttk.Button(actions, text="Lưu phản hồi", style="Accent.TButton", command=self.save_reply)
        self.send_button.pack(side="right")

    def load_reviews(self):
        try:
            self.reviews = self.api.request(f"/products/{self.product['id']}/reviews")
            self.listbox.delete(0, "end")
            for review in self.reviews:
                stars = "★" * review["rating"] + "☆" * (5 - review["rating"])
                self.listbox.insert("end", f"{stars}  {review['full_name']} · {review.get('comment') or 'Không có nhận xét'}")
            if not self.reviews:
                self.status.configure(text="Sản phẩm chưa có đánh giá.")
                self.send_button.configure(state="disabled")
            else:
                self.status.configure(text=f"{len(self.reviews)} đánh giá")
                self.send_button.configure(state="normal")
                self.listbox.selection_set(0)
                self._show_review(self.reviews[0])
        except ApiError as exc:
            self.status.configure(text=str(exc))
            self.send_button.configure(state="disabled")

    def _select_review(self, _event=None):
        selection = self.listbox.curselection()
        if selection:
            self._show_review(self.reviews[selection[0]])

    def _show_review(self, review):
        stars = "★" * review["rating"] + "☆" * (5 - review["rating"])
        value = f"{review['full_name']} · {stars}\n\n{review.get('comment') or 'Không có nhận xét.'}"
        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", "end")
        self.detail_text.insert("1.0", value)
        self.detail_text.configure(state="disabled")
        self.reply.delete("1.0", "end")
        self.reply.insert("1.0", review.get("seller_reply") or "")

    def save_reply(self):
        selection = self.listbox.curselection()
        if not selection:
            return
        review = self.reviews[selection[0]]
        reply = self.reply.get("1.0", "end").strip()
        if not reply:
            messagebox.showwarning("Thiếu phản hồi", "Nhập nội dung phản hồi trước khi lưu.", parent=self)
            return
        try:
            self.api.request(f"/reviews/{review['id']}/reply", "PUT", {"seller_reply": reply})
            self.status.configure(text="Đã lưu phản hồi.")
            self.load_reviews()
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(selection[0])
            self._show_review(self.reviews[selection[0]])
        except ApiError as exc:
            messagebox.showerror("Không lưu được phản hồi", str(exc), parent=self)
