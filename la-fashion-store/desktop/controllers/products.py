"""Product catalog workflows for the Desktop application."""
from tkinter import messagebox
from urllib.parse import urlencode

from ..api_client import ApiError
from ..constants import CATEGORIES, CATEGORY_TO_ID
from ..product_dialog import ProductDialog
from ..review_dialog import SellerReviewsDialog


class ProductController:
    def __init__(self, window):
        self.window = window
        self.products = []

    def clear_filters(self):
        view = self.window.products_view
        view.query_var.set("")
        view.category_var.set("Tất cả danh mục")
        self.refresh_products()

    def refresh_products(self, category_id=None):
        window, view = self.window, self.window.products_view
        params = {"limit": 200}
        query = view.query_var.get().strip()
        if query:
            params["q"] = query
        selected_category = view.category_var.get()
        if category_id is not None:
            params["category_id"] = category_id
            view.category_var.set(CATEGORIES[category_id])
        elif selected_category in CATEGORY_TO_ID:
            params["category_id"] = CATEGORY_TO_ID[selected_category]
        try:
            self.products = window.api.request("/products?" + urlencode(params))
            view.tree.delete(*view.tree.get_children())
            for item in self.products:
                view.tree.insert("", "end", iid=str(item["id"]), values=(item["id"], item["name"], item["category"], f"{item['price']:,.0f}", item["stock"]))
            view.count.configure(text=f"{len(self.products)} sản phẩm")
            window.api_status.configure(text="API đang chạy", foreground="#367351")
        except ApiError as exc:
            window.api_status.configure(text="Lỗi kết nối", foreground="#b95136")
            messagebox.showerror("Không tải được sản phẩm", str(exc), parent=window)

    def _selected_product(self):
        selection = self.window.products_view.tree.selection()
        if not selection:
            messagebox.showinfo("Chọn sản phẩm", "Hãy chọn một sản phẩm trước.", parent=self.window)
            return None
        product_id = int(selection[0])
        return next((item for item in self.products if item["id"] == product_id), None)

    def add_product(self):
        dialog = ProductDialog(self.window)
        self.window.wait_window(dialog)
        if dialog.result is None:
            return
        try:
            payload = dict(dialog.result)
            image_path = payload.pop("image_file", "")
            if image_path:
                payload.pop("image_url", None)
                self.window.api.request("/seller/products", "POST", payload, file_path=image_path, file_field="image")
            else:
                self.window.api.request("/products", "POST", payload)
            self.refresh_products()
            self.window.buyer_controller.refresh_products()
        except ApiError as exc:
            messagebox.showerror("Không thêm được sản phẩm", str(exc), parent=self.window)

    def edit_product(self):
        product = self._selected_product()
        if not product:
            return
        dialog = ProductDialog(self.window, product)
        self.window.wait_window(dialog)
        if dialog.result is None:
            return
        try:
            payload = dict(dialog.result)
            image_path = payload.pop("image_file", "")
            self.window.api.request(f"/products/{product['id']}", "PUT", payload)
            if image_path:
                self.window.api.request(f"/seller/products/{product['id']}/image", "POST", file_path=image_path, file_field="image")
            self.refresh_products()
            self.window.buyer_controller.refresh_products()
        except ApiError as exc:
            messagebox.showerror("Không cập nhật được sản phẩm", str(exc), parent=self.window)

    def manage_reviews(self):
        product = self._selected_product()
        if product:
            SellerReviewsDialog(self.window, self.window.api, product)

    def delete_product(self):
        product = self._selected_product()
        if not product or not messagebox.askyesno("Xóa sản phẩm", f"Xóa ‘{product['name']}’?", parent=self.window):
            return
        try:
            self.window.api.request(f"/products/{product['id']}", "DELETE")
            self.refresh_products()
            self.window.buyer_controller.refresh_products()
        except ApiError as exc:
            messagebox.showerror("Không xóa được sản phẩm", str(exc), parent=self.window)
