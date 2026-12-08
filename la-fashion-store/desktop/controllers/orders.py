"""Order history workflows for the Desktop application."""
import html
import tempfile
import webbrowser
from pathlib import Path
from tkinter import messagebox

from ..api_client import ApiError


class OrderController:
    def __init__(self, window):
        self.window = window
        self.orders = []

    def refresh_orders(self):
        window, view = self.window, self.window.orders_view
        view.tree.delete(*view.tree.get_children())
        if not window.user:
            self.orders = []
            view.show_text("Đăng nhập để xem lịch sử đơn hàng.")
            return
        try:
            self.orders = window.api.request("/orders")
            for order in self.orders:
                view.tree.insert("", "end", iid=str(order["id"]), values=(order["id"], order["created_at"], f"{order['total']:,.0f} ₫", f"{order['status']} · {'Đã trả' if order.get('payment_status') == 'paid' else 'Chưa trả'}"))
            if not self.orders:
                view.show_text("Tài khoản chưa có đơn hàng.")
        except ApiError as exc:
            view.show_text(str(exc))

    def retry_payment(self):
        selection = self.window.orders_view.tree.selection()
        if not selection:
            messagebox.showinfo("Chọn đơn hàng", "Chọn đơn cần thanh toán trước.", parent=self.window)
            return
        order = next((item for item in self.orders if item["id"] == int(selection[0])), None)
        if not order or order.get("payment_status") == "paid":
            messagebox.showinfo("Thanh toán", "Đơn đã thanh toán hoặc không còn khả dụng.", parent=self.window)
            return
        try:
            result = self.window.api.request(f"/orders/{order['id']}/payment", "POST")
            payment = result["payment"]
            inputs = "\n".join(f'<input type="hidden" name="{html.escape(str(key), quote=True)}" value="{html.escape(str(value), quote=True)}">' for key, value in payment["fields"].items())
            page = f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>Thanh toán đơn hàng</title><body><form id="pay" method="post" action="{html.escape(payment["action"], quote=True)}">{inputs}</form><script>document.getElementById("pay").submit()</script></body></html>'
            payment_file = Path(tempfile.gettempdir()) / f"la-fashion-payment-{order['id']}.html"
            payment_file.write_text(page, encoding="utf-8")
            webbrowser.open(payment_file.as_uri())
        except ApiError as exc:
            messagebox.showerror("Không tạo được thanh toán", str(exc), parent=self.window)

    def show_order_details(self, _event=None):
        selected = self.window.orders_view.tree.selection()
        if not selected:
            return
        order = next((item for item in self.orders if item["id"] == int(selected[0])), None)
        if not order:
            return
        lines = [f"Đơn hàng #{order['id']} · {order['status']}", f"Thanh toán: {'Đã thanh toán' if order.get('payment_status') == 'paid' else 'Chưa thanh toán'}", f"Người nhận: {order['phone']}", f"Địa chỉ: {order['shipping_address']}", "", "Sản phẩm:"]
        lines.extend(f"  • {line['product_name']} × {line['quantity']}  ({line['unit_price']:,.0f} ₫/sp)" for line in order["items"])
        lines.append(f"\nTổng cộng: {order['total']:,.0f} ₫")
        self.window.orders_view.show_text("\n".join(lines))
