"""Buyer storefront workflows: browse, cart, checkout, and reviews."""
import html
import tempfile
import webbrowser
from pathlib import Path
from tkinter import messagebox, simpledialog
from urllib.parse import urlencode

from ..api_client import ApiError
from ..constants import CATEGORY_TO_ID


class BuyerController:
    def __init__(self, window):
        self.window = window
        self.products = []
        self.cart = {}

    def refresh_products(self):
        view = self.window.store_view
        params = {"limit": 200}
        if view.query_var.get().strip():
            params["q"] = view.query_var.get().strip()
        category_name = view.category_var.get()
        if category_name in CATEGORY_TO_ID:
            params["category_id"] = CATEGORY_TO_ID[category_name]
        try:
            self.products = self.window.api.request("/products?" + urlencode(params))
            view.tree.delete(*view.tree.get_children())
            for item in self.products:
                view.tree.insert("", "end", iid=str(item["id"]), values=(item["name"], item["category"], f"{item['price']:,.0f} ₫", item["stock"], f"★ {item.get('average_rating', 0):.1f}"))
            view.count.configure(text=f"{len(self.products)} sản phẩm")
        except ApiError as exc:
            messagebox.showerror("Không tải được cửa hàng", str(exc), parent=self.window)

    def selected_product(self, notify=True):
        selection = self.window.store_view.tree.selection()
        if not selection:
            if notify:
                messagebox.showinfo("Chọn sản phẩm", "Chọn sản phẩm trong danh sách trước.", parent=self.window)
            return None
        product_id = int(selection[0])
        return next((item for item in self.products if item["id"] == product_id), None)

    def show_details(self, _event=None):
        item = self.selected_product(False)
        if not item:
            return
        description = item.get("description") or "Chưa có mô tả sản phẩm."
        image = "Có ảnh sản phẩm" if item.get("image_url") else "Chưa có ảnh sản phẩm"
        text = (f"{item['name']}\n{item['category']} · {item['price']:,.0f} ₫ · Còn {item['stock']} sản phẩm\n"
                f"Đánh giá: ★ {item.get('average_rating', 0):.1f} ({item.get('review_count', 0)} lượt) · {image}\n\n{description}")
        self.window.store_view.details.configure(state="normal")
        self.window.store_view.details.delete("1.0", "end")
        self.window.store_view.details.insert("1.0", text)
        self.window.store_view.details.configure(state="disabled")

    def chat_selected(self):
        item = self.selected_product()
        if item:
            self.window.chat_controller.start_for_product(item)

    def add_to_cart(self):
        item = self.selected_product()
        if not item:
            return
        if item["stock"] <= 0:
            messagebox.showinfo("Hết hàng", "Sản phẩm hiện đã hết hàng.", parent=self.window)
            return
        current = self.cart.get(item["id"], {}).get("quantity", 0)
        if current >= item["stock"]:
            messagebox.showinfo("Đã đạt số lượng tối đa", "Số lượng trong giỏ đã bằng tồn kho.", parent=self.window)
            return
        self.cart[item["id"]] = {"product_id": item["id"], "product_name": item["name"], "price": item["price"], "quantity": current + 1}
        self.update_cart_summary()

    def update_cart_summary(self):
        lines = list(self.cart.values())
        quantity = sum(line["quantity"] for line in lines)
        total = sum(line["price"] * line["quantity"] for line in lines)
        self.window.store_view.cart_summary.configure(text=f"Giỏ hàng: {quantity} sản phẩm · Tạm tính {total:,.0f} ₫")

    def checkout(self):
        if not self.cart:
            messagebox.showinfo("Giỏ hàng trống", "Thêm sản phẩm vào giỏ trước khi đặt hàng.", parent=self.window)
            return
        if not self.window.user:
            messagebox.showinfo("Đăng nhập để mua hàng", "Đăng nhập tài khoản người mua để tiếp tục đặt hàng.", parent=self.window)
            self.window.account_controller.login()
            return
        lines = list(self.cart.values())
        summary = "\n".join(f"• {line['product_name']} × {line['quantity']}" for line in lines)
        total = sum(line["price"] * line["quantity"] for line in lines)
        if not messagebox.askyesno("Xác nhận đơn hàng", f"{summary}\n\nTạm tính: {total:,.0f} ₫\n\nTiếp tục nhập thông tin nhận hàng?", parent=self.window):
            return
        address = simpledialog.askstring("Địa chỉ giao hàng", "Nhập địa chỉ nhận hàng:", parent=self.window)
        if not address or len(address.strip()) < 5:
            return
        phone = simpledialog.askstring("Số điện thoại", "Nhập số điện thoại nhận hàng:", parent=self.window)
        if not phone or len(phone.strip()) < 8:
            return
        payload = {"items": [{"product_id": line["product_id"], "quantity": line["quantity"]} for line in lines], "shipping_address": address.strip(), "phone": phone.strip()}
        try:
            order = self.window.api.request("/orders", "POST", payload)
            payment = order["payment"]
            inputs = "\n".join(f'<input type="hidden" name="{html.escape(str(key), quote=True)}" value="{html.escape(str(value), quote=True)}">' for key, value in payment["fields"].items())
            page = f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>Chuyển tới thanh toán</title><body><form id="pay" method="post" action="{html.escape(payment["action"], quote=True)}">{inputs}</form><p>Đang chuyển tới cổng thanh toán SePay…</p><script>document.getElementById("pay").submit()</script></body></html>'
            payment_file = Path(tempfile.gettempdir()) / f"la-fashion-payment-{order['id']}.html"
            payment_file.write_text(page, encoding="utf-8")
            webbrowser.open(payment_file.as_uri())
            self.refresh_products()
            self.window.order_controller.refresh_orders()
            messagebox.showinfo("Đơn hàng đã tạo", f"Đơn #{order['id']} · {order['total']:,.0f} ₫. Hoàn tất thanh toán trên trình duyệt; trạng thái sẽ cập nhật sau khi SePay xác nhận.", parent=self.window)
        except ApiError as exc:
            messagebox.showerror("Không đặt được hàng", str(exc), parent=self.window)

    def review_product(self):
        item = self.selected_product()
        if not item:
            return
        try:
            reviews = self.window.api.request(f"/products/{item['id']}/reviews")
        except ApiError as exc:
            messagebox.showerror("Không tải được đánh giá", str(exc), parent=self.window)
            return
        lines = [f"★ {review['rating']} · {review['full_name']}: {review.get('comment') or '(không có nhận xét)'}" for review in reviews]
        if not lines:
            lines = ["Sản phẩm chưa có đánh giá."]
        if reviews:
            lines.extend(f"  Phản hồi người bán: {review['seller_reply']}" for review in reviews if review.get("seller_reply"))
        if not messagebox.askyesno("Đánh giá sản phẩm", "\n\n".join(lines) + "\n\nBạn muốn gửi/cập nhật đánh giá của mình?", parent=self.window):
            return
        if not self.window.user:
            messagebox.showinfo("Đăng nhập", "Đăng nhập tài khoản để gửi đánh giá.", parent=self.window)
            self.window.account_controller.login()
            return
        rating = simpledialog.askinteger("Đánh giá", "Chọn số sao từ 1 đến 5:", minvalue=1, maxvalue=5, parent=self.window)
        if rating is None:
            return
        comment = simpledialog.askstring("Nhận xét", "Chia sẻ cảm nhận về sản phẩm (có thể để trống):", parent=self.window)
        try:
            self.window.api.request(f"/products/{item['id']}/reviews", "POST", {"rating": rating, "comment": comment or ""})
            messagebox.showinfo("Cảm ơn bạn", "Đánh giá đã được lưu.", parent=self.window)
            self.refresh_products()
        except ApiError as exc:
            messagebox.showerror("Không gửi được đánh giá", str(exc), parent=self.window)
