"""Desktop storefront view for customer browsing and shopping."""
import tkinter as tk
from tkinter import ttk

from ..constants import CATEGORIES
from .widgets import create_table


class StoreView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=18)
        self.controller = controller
        self.query_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self._build()

    def _build(self):
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 14))
        ttk.Label(header, text="Chọn món đồ bạn yêu thích", style="Title.TLabel").pack(side="left")
        self.count = ttk.Label(header, text="", style="Sub.TLabel")
        self.count.pack(side="right")
        filters = ttk.Frame(self)
        filters.pack(fill="x", pady=(0, 12))
        search = ttk.Entry(filters, textvariable=self.query_var, width=34)
        search.pack(side="left", padx=(0, 8))
        search.bind("<Return>", lambda _event: self.controller.refresh_products())
        categories = ["Tất cả danh mục", *CATEGORIES]
        self.category_var.set(categories[0])
        self.category_box = ttk.Combobox(filters, textvariable=self.category_var, values=categories, state="readonly", width=22)
        self.category_box.pack(side="left", padx=(0, 8))
        self.category_box.bind("<<ComboboxSelected>>", self._category_changed)
        ttk.Button(filters, text="Tìm kiếm", style="Accent.TButton", command=self.controller.refresh_products).pack(side="left")
        ttk.Button(filters, text="Làm mới", command=self._clear_filters).pack(side="left", padx=7)
        self.tree = create_table(self, [("name", "Sản phẩm", 310), ("category", "Danh mục", 190), ("price", "Giá", 140), ("stock", "Còn hàng", 90), ("rating", "Đánh giá", 100)])
        self.tree.bind("<<TreeviewSelect>>", self.controller.show_details)
        ttk.Label(self, text="Thông tin sản phẩm", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(12, 5))
        self.details = tk.Text(self, height=5, wrap="word", relief="flat", bg="white", fg="#29251f", font=("Segoe UI", 9), padx=12, pady=9, state="disabled")
        self.details.pack(fill="x")
        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=(12, 0))
        ttk.Button(actions, text="Thêm vào giỏ", style="Accent.TButton", command=self.controller.add_to_cart).pack(side="left")
        ttk.Button(actions, text="Xem / gửi đánh giá", command=self.controller.review_product).pack(side="left", padx=8)
        ttk.Button(actions, text="Chat với người bán", command=self.controller.chat_selected).pack(side="left")
        self.cart_summary = ttk.Label(actions, text="Giỏ hàng: 0 sản phẩm · Tạm tính 0 ₫", style="Sub.TLabel")
        self.cart_summary.pack(side="left", padx=14)
        ttk.Button(actions, text="Đặt hàng", style="Accent.TButton", command=self.controller.checkout).pack(side="right")

    def _category_changed(self, _event=None):
        selected = self.category_var.get()
        self.category_var.set(selected)
        self.controller.refresh_products()

    def _clear_filters(self):
        self.query_var.set("")
        self.category_var.set("Tất cả danh mục")
        self.category_box.set("Tất cả danh mục")
        self.controller.refresh_products()
