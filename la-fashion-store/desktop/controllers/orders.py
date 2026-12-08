"""Order history workflows for the Desktop application."""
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
                view.tree.insert("", "end", iid=str(order["id"]), values=(order["id"], order["created_at"], f"{order['total']:,.0f} ₫", order["status"]))
            if not self.orders:
                view.show_text("Tài khoản chưa có đơn hàng.")
        except ApiError as exc:
            view.show_text(str(exc))

    def show_order_details(self, _event=None):
        selected = self.window.orders_view.tree.selection()
        if not selected:
            return
        order = next((item for item in self.orders if item["id"] == int(selected[0])), None)
        if not order:
            return
        lines = [f"Đơn hàng #{order['id']} · {order['status']}", f"Người nhận: {order['phone']}", f"Địa chỉ: {order['shipping_address']}", "", "Sản phẩm:"]
        lines.extend(f"  • {line['product_name']} × {line['quantity']}  ({line['unit_price']:,.0f} ₫/sp)" for line in order["items"])
        lines.append(f"\nTổng cộng: {order['total']:,.0f} ₫")
        self.window.orders_view.show_text("\n".join(lines))
