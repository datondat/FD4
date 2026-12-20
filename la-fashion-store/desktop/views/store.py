"""Desktop storefront view for customer browsing and shopping."""
import tkinter as tk
from tkinter import ttk

from ..constants import CATEGORIES
from .widgets import RoundedButton, RoundedPanel, create_table


class StoreView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=22)
        self.controller = controller
        self.query_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self._build()

    def _build(self):
        header_panel = RoundedPanel(self, fill="#ffffff", parent_bg="#f4f1ec", radius=15)
        header_panel.pack(fill="x", pady=(0, 14))
        header = header_panel.content
        header.configure(padx=18, pady=13)
        copy = ttk.Frame(header, style="Section.TFrame")
        copy.pack(side="left")
        ttk.Label(copy, text="CỬA HÀNG THỜI TRANG", style="Sub.TLabel").pack(anchor="w", pady=(0, 3))
        ttk.Label(copy, text="Chọn món đồ bạn yêu thích", style="Title.TLabel").pack(anchor="w")
        self.count = ttk.Label(header, text="", style="Sub.TLabel")
        self.count.pack(side="right")
        filters_panel = RoundedPanel(self, fill="#ffffff", parent_bg="#f4f1ec", radius=13)
        filters_panel.pack(fill="x", pady=(0, 12))
        filters = filters_panel.content
        filters.configure(padx=12, pady=9)
        search = ttk.Entry(filters, textvariable=self.query_var, width=42)
        search.pack(side="left", padx=(0, 8))
        search.bind("<Return>", lambda _event: self.controller.refresh_products())
        categories = ["Tất cả danh mục", *CATEGORIES]
        self.category_var.set(categories[0])
        self.category_box = ttk.Combobox(filters, textvariable=self.category_var, values=categories, state="readonly", width=22)
        self.category_box.pack(side="left", padx=(0, 8))
        self.category_box.bind("<<ComboboxSelected>>", self._category_changed)
        ttk.Button(filters, text="Tìm kiếm", style="Accent.TButton", command=self.controller.refresh_products).pack(side="left")
        ttk.Button(filters, text="Làm mới", command=self._clear_filters).pack(side="left", padx=7)
        self.tree = create_table(self, [("name", "Sản phẩm", 380), ("category", "Danh mục", 200), ("price", "Giá bán", 150), ("stock", "Tồn kho", 90), ("rating", "Đánh giá", 110)])
        self.tree.bind("<<TreeviewSelect>>", self.controller.show_details)
        detail_panel = RoundedPanel(self, fill="#ffffff", parent_bg="#f4f1ec", radius=15)
        detail_panel.pack(fill="x", pady=(13, 0))
        detail_card = detail_panel.content
        detail_card.configure(padx=14, pady=12)
        ttk.Label(detail_card, text="CHI TIẾT SẢN PHẨM", style="Sub.TLabel").pack(anchor="w", pady=(0, 6))
        self.details = tk.Text(detail_card, height=5, wrap="word", relief="flat", bg="#faf8f5", fg="#29251f", font=("Segoe UI", 10), padx=14, pady=11, state="disabled")
        self.details.pack(fill="x")
        actions = ttk.Frame(detail_card, style="Section.TFrame")
        actions.pack(fill="x", pady=(12, 0))
        RoundedButton(actions, text="Thêm vào giỏ", command=self.controller.add_to_cart, primary=True, parent_bg="#ffffff").pack(side="left")
        ttk.Button(actions, text="Xem / gửi đánh giá", command=self.controller.review_product).pack(side="left", padx=8)
        ttk.Button(actions, text="Chat với người bán", command=self.controller.chat_selected).pack(side="left")
        self.cart_summary = ttk.Label(actions, text="GIỎ HÀNG  ·  0 sản phẩm  ·  0 ₫", font=("Segoe UI", 10, "bold"), foreground="#d94b32", background="white")
        self.cart_summary.pack(side="left", padx=14)
        RoundedButton(actions, text="Đặt hàng", command=self.controller.checkout, primary=True, parent_bg="#ffffff").pack(side="right")

    def _category_changed(self, _event=None):
        selected = self.category_var.get()
        self.category_var.set(selected)
        self.controller.refresh_products()

    def _clear_filters(self):
        self.query_var.set("")
        self.category_var.set("Tất cả danh mục")
        self.category_box.set("Tất cả danh mục")
        self.controller.refresh_products()
