"""Buyer storefront workflows: browse, cart, checkout, and reviews."""
import html
import json
import tkinter as tk
import tempfile
import webbrowser
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk
from urllib.parse import urlencode

from ..api_client import ApiError
from ..api_client import SETTINGS_DIR
from ..constants import CATEGORY_TO_ID


class BuyerController:
    def __init__(self, window):
        self.window = window
        self.products = []
        self.cart = {}
        self.cart_owner = "guest"
        self.cart_file = SETTINGS_DIR / "desktop-carts.json"
        self._load_cart(self.cart_owner)
        self.cart_dialog = None

    def _read_saved_carts(self):
        try:
            return json.loads(self.cart_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _load_cart(self, owner):
        carts = self._read_saved_carts()
        saved = carts.get(owner, {})
        self.cart = {int(product_id): line for product_id, line in saved.items()}

    def _save_cart(self):
        carts = self._read_saved_carts()
        carts[self.cart_owner] = {str(product_id): line for product_id, line in self.cart.items()}
        try:
            SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
            self.cart_file.write_text(json.dumps(carts, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass

    def switch_cart_owner(self, owner, clear_target=False):
        self._save_cart()
        self.cart_owner = str(owner)
        if clear_target:
            carts = self._read_saved_carts()
            carts[self.cart_owner] = {}
            try:
                SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
                self.cart_file.write_text(json.dumps(carts, ensure_ascii=False, indent=2), encoding="utf-8")
            except OSError:
                pass
        self._load_cart(self.cart_owner)
        self.update_cart_summary()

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
            view.render_products(self.products)
        except ApiError as exc:
            messagebox.showerror("Không tải được cửa hàng", str(exc), parent=self.window)

    def selected_product(self, notify=True):
        product_id = self.window.store_view.selected_id
        if product_id is None:
            if notify:
                messagebox.showinfo("Chọn sản phẩm", "Chọn một sản phẩm trước.", parent=self.window)
            return None
        return next((item for item in self.products if item["id"] == product_id), None)

    def show_details(self, item=None):
        item = item or self.selected_product(False)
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
        self._show_product_image(item)

    def _show_product_image(self, item):
        view = self.window.store_view
        image_label = view.card_image_labels.get(item["id"])
        photo = getattr(image_label, "image", None)
        view.product_image.configure(image=photo or "", text="" if photo else ("Đang tải ảnh…" if item.get("image_url") else "Chưa có ảnh"))
        view.product_image.image = photo

    def chat_selected(self, item=None):
        item = item or self.selected_product()
        if item:
            self.window.chat_controller.start_for_product(item)

    def add_to_cart(self, item=None):
        item = item or self.selected_product()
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
        self._save_cart()
        lines = list(self.cart.values())
        quantity = sum(line["quantity"] for line in lines)
        total = sum(line["price"] * line["quantity"] for line in lines)
        self.window.store_view.cart_summary.configure(text=f"Giỏ hàng: {quantity} sản phẩm · Tạm tính {total:,.0f} ₫")

    def open_cart(self):
        if self.cart_dialog is not None and self.cart_dialog.winfo_exists():
            self.cart_dialog.lift()
            return
        dialog = tk.Toplevel(self.window)
        self.cart_dialog = dialog
        dialog.title("Giỏ hàng của bạn")
        dialog.configure(bg="#f4f1ec")
        dialog.transient(self.window)
        dialog.grab_set()
        dialog.minsize(560, 380)
        dialog.geometry("680x500")
        card = ttk.Frame(dialog, padding=22, style="Section.TFrame")
        card.pack(fill="both", expand=True, padx=16, pady=16)
        header = ttk.Frame(card, style="Section.TFrame")
        header.pack(fill="x", pady=(0, 12))
        ttk.Label(header, text="Giỏ hàng của bạn", style="DialogTitle.TLabel").pack(side="left")
        self.cart_count_label = ttk.Label(header, text="", style="Sub.TLabel")
        self.cart_count_label.pack(side="right", anchor="s")
        rows = ttk.Frame(card, style="Section.TFrame")
        rows.pack(fill="both", expand=True)
        self.cart_rows = rows
        self.cart_empty_label = ttk.Label(rows, text="Giỏ hàng đang trống. Chọn sản phẩm và bấm Thêm vào giỏ.", style="Sub.TLabel")
        footer = ttk.Frame(card, style="Section.TFrame")
        footer.pack(fill="x", pady=(14, 0))
        self.cart_total_label = ttk.Label(footer, text="Tạm tính: 0 ₫", font=("Segoe UI", 11, "bold"), foreground="#d94b32", background="white")
        self.cart_total_label.pack(side="left")
        ttk.Button(footer, text="Tiếp tục mua sắm", command=dialog.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(footer, text="Đặt hàng", style="Accent.TButton", command=lambda: self._checkout_from_cart(dialog)).pack(side="right")
        dialog.protocol("WM_DELETE_WINDOW", lambda: self._close_cart_dialog(dialog))
        self._render_cart_dialog()
        dialog.update_idletasks()
        x = self.window.winfo_rootx() + (self.window.winfo_width() - dialog.winfo_width()) // 2
        y = self.window.winfo_rooty() + (self.window.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")

    def _render_cart_dialog(self):
        if not self.cart_dialog or not self.cart_dialog.winfo_exists():
            return
        for child in self.cart_rows.winfo_children():
            if child is not self.cart_empty_label:
                child.destroy()
        lines = list(self.cart.values())
        self.cart_empty_label.pack_forget()
        for line in lines:
            row = ttk.Frame(self.cart_rows, padding=(8, 8), style="Section.TFrame")
            row.pack(fill="x", pady=3)
            details = ttk.Frame(row, style="Section.TFrame")
            details.pack(side="left", fill="x", expand=True)
            ttk.Label(details, text=line["product_name"], font=("Segoe UI", 10, "bold"), background="white").pack(anchor="w")
            ttk.Label(details, text=f'{line["price"]:,.0f} ₫ / sản phẩm', style="Sub.TLabel").pack(anchor="w")
            ttk.Button(row, text="−", width=3, command=lambda item_id=line["product_id"]: self._change_cart_quantity(item_id, -1)).pack(side="left", padx=(5, 0))
            ttk.Label(row, text=str(line["quantity"]), width=3, anchor="center", background="white").pack(side="left")
            ttk.Button(row, text="+", width=3, command=lambda item_id=line["product_id"]: self._change_cart_quantity(item_id, 1)).pack(side="left")
            ttk.Button(row, text="Xóa", command=lambda item_id=line["product_id"]: self._remove_cart_item(item_id)).pack(side="left", padx=(8, 0))
            ttk.Label(row, text=f'{line["price"] * line["quantity"]:,.0f} ₫', width=15, anchor="e", foreground="#d94b32", background="white").pack(side="right", padx=(8, 0))
        if not lines:
            self.cart_empty_label.pack(expand=True)
        quantity = sum(line["quantity"] for line in lines)
        total = sum(line["price"] * line["quantity"] for line in lines)
        self.cart_count_label.configure(text=f"{quantity} sản phẩm")
        self.cart_total_label.configure(text=f"Tạm tính: {total:,.0f} ₫")

    def _change_cart_quantity(self, product_id, delta):
        line = self.cart.get(product_id)
        if not line:
            return
        product = next((item for item in self.products if item["id"] == product_id), None)
        if delta > 0 and product and line["quantity"] >= product["stock"]:
            messagebox.showinfo("Đã đạt tồn kho", "Số lượng trong giỏ đã bằng số lượng còn lại.", parent=self.cart_dialog)
            return
        line["quantity"] += delta
        if line["quantity"] <= 0:
            self.cart.pop(product_id, None)
        self.update_cart_summary()
        self._render_cart_dialog()

    def _remove_cart_item(self, product_id):
        self.cart.pop(product_id, None)
        self.update_cart_summary()
        self._render_cart_dialog()

    def _close_cart_dialog(self, dialog):
        if self.cart_dialog is dialog:
            self.cart_dialog = None
        dialog.destroy()

    def _checkout_from_cart(self, dialog):
        if self.cart_dialog is dialog:
            self.cart_dialog = None
        dialog.destroy()
        self.checkout()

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

    def review_product(self, item=None):
        item = item or self.selected_product()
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
