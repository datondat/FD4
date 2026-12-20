"""Image search tab, upload preview, and ranked result table."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from ..api_client import ApiError
from .widgets import RoundedButton, RoundedPanel, create_table


class ImageSearchView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=18)
        self.controller = controller
        self.preview_image = None
        self.result_products = {}
        self._build()

    def _build(self):
        title_panel = RoundedPanel(self, fill="#ffffff", parent_bg="#f4f1ec", radius=15)
        title_panel.pack(fill="x", pady=(0, 14))
        title = title_panel.content; title.configure(padx=17, pady=13)
        ttk.Label(title, text="Tìm sản phẩm bằng ảnh", style="Title.TLabel").pack(anchor="w")
        ttk.Label(title, text="AI dự đoán danh mục và xếp sản phẩm theo độ phù hợp ảnh.", style="Sub.TLabel").pack(anchor="w", pady=(3, 0))
        body = ttk.Frame(self); body.pack(fill="both", expand=True)
        left_panel = RoundedPanel(body, fill="#ffffff", parent_bg="#f4f1ec", radius=15)
        left_panel.configure(width=330)
        left_panel.pack(side="left", fill="y", padx=(0, 15))
        left_panel.pack_propagate(False)
        left = left_panel.content; left.configure(width=300, padx=14, pady=14); left.pack_propagate(False)
        self.preview = tk.Label(left, text="Chưa chọn ảnh", bg="#faf8f5", fg="#8b877f", width=32, height=15, relief="flat")
        self.preview.pack(fill="x", pady=(0, 12))
        RoundedButton(left, text="Chọn ảnh và nhận diện", command=self.classify, primary=True, parent_bg="#ffffff").pack(fill="x")
        self.summary = ttk.Label(left, text="Kết quả AI sẽ hiển thị tại đây.", wraplength=270, justify="left", background="#ffffff")
        self.summary.pack(anchor="w", pady=14)
        right_panel = RoundedPanel(body, fill="#ffffff", parent_bg="#f4f1ec", radius=15)
        right_panel.pack(side="left", fill="both", expand=True)
        right = right_panel.content; right.configure(padx=14, pady=14)
        ttk.Label(right, text="Sản phẩm phù hợp nhất", font=("Segoe UI", 11, "bold"), background="#ffffff").pack(anchor="w", pady=(0, 8))
        self.results = create_table(right, [("id", "Mã", 65), ("name", "Tên sản phẩm", 250), ("category", "Danh mục", 160), ("similarity", "Phù hợp ảnh", 95), ("price", "Giá (VND)", 120), ("stock", "Tồn kho", 80)])
        self.results.bind("<Double-1>", lambda _event: self.open_in_store())
        actions = ttk.Frame(right)
        actions.pack(fill="x", pady=(10, 0))
        ttk.Button(actions, text="Xem chi tiết", command=self.open_in_store).pack(side="left")
        ttk.Button(actions, text="Thêm vào giỏ", command=self.add_to_cart).pack(side="left", padx=(8, 0))
        ttk.Button(actions, text="Đánh giá", command=self.review_product).pack(side="left", padx=(8, 0))
        ttk.Button(actions, text="Chat tư vấn", command=self.chat_seller).pack(side="left", padx=(8, 0))

    def selected_product(self):
        selection = self.results.selection()
        return self.result_products.get(int(selection[0])) if selection else None

    def add_to_cart(self):
        item = self.selected_product()
        if item:
            self.controller.buyer_controller.add_to_cart(item)

    def review_product(self):
        item = self.selected_product()
        if item:
            self.controller.buyer_controller.review_product(item)

    def chat_seller(self):
        item = self.selected_product()
        if item:
            self.controller.buyer_controller.chat_selected(item)

    def open_in_store(self):
        item = self.selected_product()
        if not item:
            return
        buyer = self.controller.buyer_controller
        self.controller.store_view.query_var.set("")
        self.controller.store_view.category_var.set("Tất cả danh mục")
        buyer.refresh_products()
        self.controller.tabs.select(self.controller.store_view)
        self.controller.store_view.select_product(item["id"])

    def classify(self):
        path = filedialog.askopenfilename(title="Chọn ảnh thời trang", filetypes=[("Ảnh", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Tất cả", "*.*")])
        if not path:
            return
        try:
            with Image.open(path) as image:
                image.thumbnail((250, 250))
                self.preview_image = ImageTk.PhotoImage(image.copy())
            self.preview.configure(image=self.preview_image, text="", width=250, height=250)
            self.summary.configure(text="Đang gửi ảnh tới AI…")
            self.update_idletasks()
            result = self.controller.api.request("/search/image", "POST", file_path=path)
            lines = [f"Danh mục: {result['category']}", f"Độ tin cậy: {result['confidence']:.1%}", "", "Top dự đoán:"]
            lines.extend(f"• {item['category']} — {item['confidence']:.1%}" for item in result["top_predictions"])
            lines.append(f"\nXếp hạng trực tiếp: {result.get('search_time_ms', 0):.0f} ms")
            self.summary.configure(text="\n".join(lines))
            self.results.delete(*self.results.get_children())
            self.result_products = {item["id"]: item for item in result["products"]}
            for item in result["products"]:
                values = (item["id"], item["name"], item["category"], f"{item.get('similarity', 0):.0%}", f"{item['price']:,.0f}", item["stock"])
                self.results.insert("", "end", iid=str(item["id"]), values=values)
            self.controller.tabs.select(self)
        except (ApiError, OSError, ValueError) as exc:
            messagebox.showerror("Không nhận diện được ảnh", str(exc), parent=self)
            self.summary.configure(text="Không thể hoàn tất nhận diện. Kiểm tra API và mô hình AI.")
