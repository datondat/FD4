"""Product editor dialog."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from .constants import CATEGORIES, CATEGORY_TO_ID


class ProductDialog(tk.Toplevel):
    def __init__(self, parent, product=None):
        super().__init__(parent)
        self.parent = parent
        self.product = product or {}
        self.result = None
        self.image_path = ""
        self.title("Sửa sản phẩm" if product else "Thêm sản phẩm")
        self.configure(bg="#f6f4ef")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        frame = ttk.Frame(self, padding=22)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=self.title(), style="DialogTitle.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 16))
        self.name = tk.StringVar(value=self.product.get("name", ""))
        self.category = tk.StringVar(value=self.product.get("category", CATEGORIES[0]))
        self.price = tk.StringVar(value=str(self.product.get("price", "")))
        self.stock = tk.StringVar(value=str(self.product.get("stock", 0)))
        self.image_url = tk.StringVar(value=self.product.get("image_url", ""))
        self.description = tk.StringVar(value=self.product.get("description", ""))
        fields = [("Tên sản phẩm", self.name), ("Danh mục", self.category), ("Giá (VND)", self.price), ("Tồn kho", self.stock), ("URL ảnh (tùy chọn)", self.image_url), ("Mô tả", self.description)]
        self.widgets = {}
        for row, (label, variable) in enumerate(fields, 1):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=6, padx=(0, 15))
            if label == "Danh mục":
                widget = ttk.Combobox(frame, textvariable=variable, values=CATEGORIES, state="readonly", width=38)
            else:
                widget = ttk.Entry(frame, textvariable=variable, width=41)
            widget.grid(row=row, column=1, sticky="ew", pady=6)
            self.widgets[label] = widget
        ttk.Label(frame, text="Ảnh sản phẩm").grid(row=7, column=0, sticky="w", pady=6, padx=(0, 15))
        image_row = ttk.Frame(frame)
        image_row.grid(row=7, column=1, sticky="ew", pady=6)
        current_image = "Đang dùng ảnh hiện tại" if product and product.get("image_url") else "Chưa chọn ảnh"
        self.image_label = ttk.Label(image_row, text=current_image, width=25)
        self.image_label.pack(side="left", padx=(0, 8))
        ttk.Button(image_row, text="Thay ảnh…" if product else "Chọn ảnh…", command=self.choose_image).pack(side="left")
        actions = ttk.Frame(frame)
        actions.grid(row=8, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(actions, text="Hủy", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(actions, text="Lưu sản phẩm", style="Accent.TButton", command=self.save).pack(side="right")
        self.bind("<Return>", lambda _event: self.save())
        self.widgets["Tên sản phẩm"].focus_set()

    def choose_image(self):
        path = filedialog.askopenfilename(parent=self, title="Chọn ảnh sản phẩm", filetypes=[("Ảnh", "*.png *.jpg *.jpeg *.webp"), ("Tất cả", "*.*")])
        if path:
            self.image_path = path
            self.image_label.configure(text=path.split("/")[-1].split("\\")[-1])

    def save(self):
        name = self.name.get().strip()
        if not name:
            messagebox.showwarning("Thiếu thông tin", "Hãy nhập tên sản phẩm.", parent=self)
            return
        try:
            price = float(self.price.get().replace(",", ""))
            stock = int(self.stock.get())
            if price < 0 or stock < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Thông tin chưa hợp lệ", "Giá phải là số không âm và tồn kho là số nguyên không âm.", parent=self)
            return
        self.result = {
            "name": name,
            "category_id": CATEGORY_TO_ID.get(self.category.get(), 0),
            "price": price,
            "stock": stock,
            "image_url": self.image_url.get().strip(),
            "description": self.description.get().strip(),
            "image_file": self.image_path,
        }
        self.destroy()

