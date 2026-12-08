"""Order history tab and order detail panel."""
import tkinter as tk
from tkinter import ttk

from .widgets import create_table


class OrdersView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=18)
        self.controller = controller
        self._build()

    def _build(self):
        title = ttk.Frame(self); title.pack(fill="x", pady=(0, 14))
        ttk.Label(title, text="Đơn hàng", style="Title.TLabel").pack(side="left")
        ttk.Button(title, text="Tải lại", command=self.controller.refresh_orders).pack(side="right")
        ttk.Button(title, text="Thanh toán đơn đã chọn", command=self.controller.retry_payment).pack(side="right", padx=8)
        self.tree = create_table(self, [("id", "Mã đơn", 90), ("created", "Thời gian", 190), ("total", "Tổng tiền", 160), ("status", "Đơn hàng · thanh toán", 250)])
        self.tree.bind("<<TreeviewSelect>>", self.controller.show_order_details)
        ttk.Label(self, text="Chi tiết đơn hàng", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(15, 6))
        self.details = tk.Text(self, height=8, wrap="word", relief="flat", bg="white", fg="#292923", font=("Segoe UI", 9), padx=12, pady=10, state="disabled")
        self.details.pack(fill="x")

    def show_text(self, value):
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", value)
        self.details.configure(state="disabled")
