"""Product catalog tab and its UI controls."""
import tkinter as tk
from tkinter import ttk

from ..constants import CATEGORIES
from .widgets import RoundedPanel, create_table


class ProductsView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=18)
        self.controller = controller
        self.query_var = tk.StringVar()
        self.category_var = tk.StringVar(value="Tất cả danh mục")
        self._build()

    def _build(self):
        head_panel = RoundedPanel(self, fill="#ffffff", parent_bg="#f4f1ec", radius=15)
        head_panel.pack(fill="x", pady=(0, 14))
        head = head_panel.content; head.configure(padx=17, pady=13)
        ttk.Label(head, text="Gian hàng của bạn", style="Title.TLabel").pack(side="left")
        ttk.Label(head, text="Thêm ảnh qua Web hoặc nhập hàng loạt bằng CSV", style="Sub.TLabel").pack(side="right", anchor="s")
        self.count = ttk.Label(head, text="", style="Sub.TLabel"); self.count.pack(side="right", anchor="s")
        filters_panel = RoundedPanel(self, fill="#ffffff", parent_bg="#f4f1ec", radius=13)
        filters_panel.pack(fill="x", pady=(0, 12))
        filters = filters_panel.content; filters.configure(padx=12, pady=9)
        self.query_entry = ttk.Entry(filters, textvariable=self.query_var, width=32)
        self.query_entry.pack(side="left", padx=(0, 8))
        self.query_entry.bind("<Return>", lambda _event: self.controller.refresh_products())
        self.category_box = ttk.Combobox(filters, textvariable=self.category_var, values=["Tất cả danh mục", *CATEGORIES], state="readonly", width=23)
        self.category_box.pack(side="left", padx=(0, 8))
        self.category_box.bind("<<ComboboxSelected>>", lambda _event: self.controller.refresh_products())
        ttk.Button(filters, text="Tìm", command=self.controller.refresh_products).pack(side="left")
        ttk.Button(filters, text="Làm mới", command=self.controller.clear_filters).pack(side="left", padx=6)
        summary_panel = RoundedPanel(self, fill="#ffffff", parent_bg="#f4f1ec", radius=13)
        summary_panel.pack(fill="x", pady=(0, 12))
        summary = summary_panel.content; summary.configure(padx=14, pady=10)
        ttk.Label(summary, text="Sản phẩm đang kinh doanh", font=("Segoe UI", 11, "bold")).pack(side="left")
        ttk.Label(summary, text="Chọn một sản phẩm để sửa hoặc xóa", style="Sub.TLabel").pack(side="right")
        self.tree = create_table(self, [("id", "Mã", 70), ("name", "Tên sản phẩm", 330), ("category", "Danh mục", 210), ("price", "Giá (VND)", 150), ("stock", "Tồn kho", 100)])
        self.tree.bind("<Double-1>", lambda _event: self.controller.edit_product())
        actions_panel = RoundedPanel(self, fill="#ffffff", parent_bg="#f4f1ec", radius=13)
        actions_panel.pack(fill="x", pady=(12, 0))
        actions = actions_panel.content; actions.configure(padx=12, pady=9)
        self.add_button = ttk.Button(actions, text="＋  Thêm sản phẩm", style="Accent.TButton", command=self.controller.add_product)
        self.add_button.pack(side="left")
        self.edit_button = ttk.Button(actions, text="Sửa sản phẩm", command=self.controller.edit_product)
        self.edit_button.pack(side="left", padx=8)
        self.delete_button = ttk.Button(actions, text="Xóa sản phẩm", command=self.controller.delete_product)
        self.delete_button.pack(side="left")
        self.reviews_button = ttk.Button(actions, text="Đánh giá & phản hồi", command=self.controller.manage_reviews)
        self.reviews_button.pack(side="left", padx=(8, 0))
        ttk.Button(actions, text="Tin nhắn tư vấn", command=self.controller.window.chat_controller.open_inbox).pack(side="left", padx=(12, 0))
        ttk.Label(actions, text="Nhấp đúp một dòng để sửa", style="Sub.TLabel").pack(side="right")
        self.set_manage_enabled(False)

    def set_manage_enabled(self, enabled):
        state = "normal" if enabled else "disabled"
        for button in (self.add_button, self.edit_button, self.delete_button, self.reviews_button):
            button.configure(state=state)

    def clear_filters(self):
        self.query_var.set("")
        self.category_var.set("Tất cả danh mục")
        self.controller.refresh_products()
