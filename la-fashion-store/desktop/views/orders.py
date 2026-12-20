"""Order history tab and order detail panel."""
import tkinter as tk
from tkinter import ttk

from .widgets import RoundedButton, RoundedPanel, create_table


class OrdersView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=18)
        self.controller = controller
        self._build()

    def _build(self):
        title_panel = RoundedPanel(self, fill="#ffffff", parent_bg="#f4f1ec", radius=15)
        title_panel.pack(fill="x", pady=(0, 14))
        title = title_panel.content; title.configure(padx=17, pady=12)
        ttk.Label(title, text="Đơn hàng", style="Title.TLabel").pack(side="left")
        RoundedButton(title, text="Tải lại", command=self.controller.refresh_orders, parent_bg="#ffffff").pack(side="right")
        RoundedButton(title, text="Thanh toán đơn đã chọn", command=self.controller.retry_payment, primary=True, parent_bg="#ffffff").pack(side="right", padx=8)
        self.tree = create_table(self, [("id", "Mã đơn", 90), ("created", "Thời gian", 190), ("total", "Tổng tiền", 160), ("status", "Đơn hàng · thanh toán", 250)])
        self.tree.bind("<<TreeviewSelect>>", self.controller.show_order_details)
        detail_panel = RoundedPanel(self, fill="#ffffff", parent_bg="#f4f1ec", radius=15)
        detail_panel.pack(fill="x", pady=(14, 0))
        ttk.Label(detail_panel.content, text="Chi tiết đơn hàng", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(10, 5))
        self.details = tk.Text(detail_panel.content, height=8, wrap="word", relief="flat", bg="#faf8f5", fg="#292923", font=("Segoe UI", 9), padx=12, pady=10, state="disabled")
        self.details.pack(fill="x", padx=12, pady=(0, 12))

    def show_text(self, value):
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", value)
        self.details.configure(state="disabled")
