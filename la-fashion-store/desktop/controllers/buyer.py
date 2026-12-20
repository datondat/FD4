"""Buyer storefront workflows: browse, cart, checkout, and reviews."""
import html
import tkinter as tk
import tempfile
import webbrowser
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk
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
        total = sum(line["price"] * line["quantity"] for line in lines)
        dialog = tk.Toplevel(self.window)
        dialog.title("Xác nhận và thanh toán")
        dialog.configure(bg="#f4f1ec")
        dialog.transient(self.window)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.geometry("560x650")

        card = ttk.Frame(dialog, padding=24, style="Section.TFrame")
        card.pack(fill="both", expand=True, padx=16, pady=16)
        ttk.Label(card, text="HOÀN TẤT ĐẶT HÀNG", style="Sub.TLabel").pack(anchor="w")
        ttk.Label(card, text="Thông tin giao hàng", style="DialogTitle.TLabel").pack(anchor="w", pady=(3, 14))
        summary = tk.Frame(card, bg="#faf8f5", padx=12, pady=8)
        summary.pack(fill="x", pady=(0, 14))
        for line in lines:
            tk.Label(summary, text=f"{line['product_name']}  × {line['quantity']}", bg="#faf8f5", fg="#403a34", anchor="w", font=("Segoe UI", 9)).pack(fill="x", pady=3)
        tk.Label(summary, text=f"Tổng cộng: {total:,.0f} ₫", bg="#faf8f5", fg="#d94b32", anchor="w", font=("Segoe UI", 11, "bold")).pack(fill="x", pady=(8, 3))
        ttk.Label(card, text="Địa chỉ giao hàng").pack(anchor="w", pady=(6, 4))
        address_var = tk.StringVar()
        address_entry = ttk.Entry(card, textvariable=address_var, width=58)
        address_entry.pack(fill="x", ipady=6)
        ttk.Label(card, text="Số điện thoại nhận hàng").pack(anchor="w", pady=(13, 4))
        phone_var = tk.StringVar()
        ttk.Entry(card, textvariable=phone_var, width=58).pack(fill="x", ipady=6)
        payment = tk.Frame(card, bg="#edf5ee", padx=12, pady=11)
        payment.pack(fill="x", pady=16)
        tk.Label(payment, text="Thanh toán qua SePay", bg="#edf5ee", fg="#315f3f", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
        tk.Label(payment, text="Bạn sẽ chuyển tới trang thanh toán sau khi tạo đơn.", bg="#edf5ee", fg="#5e7061", font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(3, 0))

        def submit_order():
            address, phone = address_var.get().strip(), phone_var.get().strip()
            if len(address) < 5 or len(phone) < 8:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập địa chỉ (ít nhất 5 ký tự) và số điện thoại hợp lệ.", parent=dialog)
                return
            payload = {"items": [{"product_id": line["product_id"], "quantity": line["quantity"]} for line in lines], "shipping_address": address, "phone": phone}
            try:
                order = self.window.api.request("/orders", "POST", payload)
                self._open_payment(order)
                self.cart.clear()
                self.update_cart_summary()
                dialog.destroy()
                self.refresh_products()
                self.window.order_controller.refresh_orders()
                messagebox.showinfo("Đơn hàng đã tạo", f"Đơn #{order['id']} · {order['total']:,.0f} ₫. Hoàn tất thanh toán trên trang SePay.", parent=self.window)
            except ApiError as exc:
                messagebox.showerror("Không đặt được hàng", str(exc), parent=dialog)

        buttons = ttk.Frame(card, style="Section.TFrame")
        buttons.pack(fill="x", side="bottom", pady=(10, 0))
        ttk.Button(buttons, text="Quay lại", command=dialog.destroy).pack(side="left")
        ttk.Button(buttons, text="Tạo đơn và thanh toán", style="Accent.TButton", command=submit_order).pack(side="right")
        address_entry.focus_set()

    def _open_payment(self, order):
        payment = order["payment"]
        inputs = "\n".join(f'<input type="hidden" name="{html.escape(str(key), quote=True)}" value="{html.escape(str(value), quote=True)}">' for key, value in payment["fields"].items())
        page = f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>Thanh toán đơn hàng #{order["id"]}</title><body><form id="pay" method="post" action="{html.escape(payment["action"], quote=True)}">{inputs}</form><p>Đang mở cổng thanh toán SePay…</p><script>document.getElementById("pay").submit()</script></body></html>'
        payment_file = Path(tempfile.gettempdir()) / f"la-fashion-payment-{order['id']}.html"
        payment_file.write_text(page, encoding="utf-8")
        webbrowser.open(payment_file.as_uri())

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
