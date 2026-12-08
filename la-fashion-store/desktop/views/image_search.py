"""Image search tab, upload preview, and ranked result table."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from ..api_client import ApiError
from .widgets import create_table


class ImageSearchView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=18)
        self.controller = controller
        self.preview_image = None
        self._build()

    def _build(self):
        ttk.Label(self, text="Tìm sản phẩm bằng ảnh", style="Title.TLabel").pack(anchor="w")
        ttk.Label(self, text="AI dự đoán danh mục và xếp sản phẩm theo độ phù hợp ảnh.", style="Sub.TLabel").pack(anchor="w", pady=(3, 18))
        body = ttk.Frame(self); body.pack(fill="both", expand=True)
        left = ttk.Frame(body, width=280); left.pack(side="left", fill="y", padx=(0, 20)); left.pack_propagate(False)
        self.preview = tk.Label(left, text="Chưa chọn ảnh", bg="white", fg="#8b877f", width=32, height=15, relief="flat")
        self.preview.pack(fill="x", pady=(0, 12))
        ttk.Button(left, text="Chọn ảnh và nhận diện", style="Accent.TButton", command=self.classify).pack(fill="x")
        self.summary = ttk.Label(left, text="Kết quả AI sẽ hiển thị tại đây.", wraplength=270, justify="left")
        self.summary.pack(anchor="w", pady=14)
        right = ttk.Frame(body); right.pack(side="left", fill="both", expand=True)
        ttk.Label(right, text="Sản phẩm phù hợp nhất", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 8))
        self.results = create_table(right, [("id", "Mã", 65), ("name", "Tên sản phẩm", 250), ("category", "Danh mục", 160), ("similarity", "Phù hợp ảnh", 95), ("price", "Giá (VND)", 120), ("stock", "Tồn kho", 80)])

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
            for item in result["products"]:
                values = (item["id"], item["name"], item["category"], f"{item.get('similarity', 0):.0%}", f"{item['price']:,.0f}", item["stock"])
                self.results.insert("", "end", iid=str(item["id"]), values=values)
            self.controller.tabs.select(self)
        except (ApiError, OSError, ValueError) as exc:
            messagebox.showerror("Không nhận diện được ảnh", str(exc), parent=self)
            self.summary.configure(text="Không thể hoàn tất nhận diện. Kiểm tra API và mô hình AI.")
