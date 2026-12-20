"""Image-led storefront for the Desktop application."""
import io
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from tkinter import ttk
from urllib.error import URLError
from urllib.parse import urljoin
from urllib.request import urlopen

from PIL import Image, ImageOps, ImageTk

from ..constants import CATEGORIES
from .widgets import RoundedButton


BG = "#f4f2ed"
INK = "#25231f"
MUTED = "#827d74"
ACCENT = "#d84b32"
CARD = "#ffffff"


class StoreView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=(22, 16))
        self.controller = controller
        self.query_var = tk.StringVar()
        self.category_var = tk.StringVar(value="Tất cả danh mục")
        self.products = []
        self.cards = {}
        self.card_image_labels = {}
        self.image_loader = ThreadPoolExecutor(max_workers=4, thread_name_prefix="la-product-image")
        self.selected_id = None
        self._build()

    def _build(self):
        mast = tk.Frame(self, bg=BG)
        mast.pack(fill="x", pady=(0, 12))
        tk.Label(mast, text="KHÁM PHÁ", bg=BG, fg=ACCENT, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        title_line = tk.Frame(mast, bg=BG)
        title_line.pack(fill="x", pady=(1, 2))
        tk.Label(title_line, text="Chọn món đồ bạn yêu thích", bg=BG, fg=INK, font=("Georgia", 23, "bold")).pack(side="left")
        self.count = tk.Label(title_line, text="", bg=BG, fg=MUTED, font=("Segoe UI", 9))
        self.count.pack(side="right", anchor="s", pady=(0, 5))

        toolbar = tk.Frame(self, bg=CARD, padx=12, pady=10, highlightthickness=1, highlightbackground="#e8e4dd")
        toolbar.pack(fill="x", pady=(0, 13))
        self.search = ttk.Entry(toolbar, textvariable=self.query_var, font=("Segoe UI", 10))
        self.search.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 9))
        self.search.bind("<Return>", lambda _event: self.controller.refresh_products())
        categories = ["Tất cả danh mục", *CATEGORIES]
        self.category_box = ttk.Combobox(toolbar, textvariable=self.category_var, values=categories, state="readonly", width=22)
        self.category_box.pack(side="left", ipady=4, padx=(0, 8))
        self.category_box.bind("<<ComboboxSelected>>", lambda _event: self.controller.refresh_products())
        RoundedButton(toolbar, text="Tìm kiếm", command=self.controller.refresh_products, primary=True, parent_bg=CARD, height=37).pack(side="left")
        ttk.Button(toolbar, text="Làm mới", command=self._clear_filters).pack(side="left", padx=(7, 0))

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True)
        gallery = tk.Frame(body, bg=BG)
        gallery.pack(side="left", fill="both", expand=True, padx=(0, 14))
        self.canvas = tk.Canvas(gallery, bg=BG, bd=0, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(gallery, orient="vertical", command=self.canvas.yview)
        self.grid_frame = tk.Frame(self.canvas, bg=BG)
        self.grid_window = self.canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.grid_frame.bind("<Configure>", self._sync_scrollregion)
        self.canvas.bind("<Configure>", self._resize_gallery)
        self.canvas.bind_all("<MouseWheel>", self._wheel)

        side = tk.Frame(body, bg=CARD, width=278, padx=15, pady=15, highlightthickness=1, highlightbackground="#e8e4dd")
        side.pack(side="right", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="CHI TIẾT SẢN PHẨM", bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(1, 9))
        self.product_image = tk.Label(side, text="Chọn sản phẩm", bg="#f2eee8", fg=MUTED, width=30, height=12, font=("Segoe UI", 9))
        self.product_image.pack(fill="x", pady=(0, 12))
        self.details = tk.Text(side, height=8, wrap="word", relief="flat", bg=CARD, fg=INK, font=("Segoe UI", 9), padx=0, pady=2, state="disabled")
        self.details.pack(fill="both", expand=True)
        actions = tk.Frame(side, bg=CARD)
        actions.pack(fill="x", pady=(10, 0))
        RoundedButton(actions, text="Thêm vào giỏ", command=self.controller.add_to_cart, primary=True, parent_bg=CARD, height=39).pack(fill="x", pady=(0, 6))
        ttk.Button(actions, text="Đánh giá sản phẩm", command=self.controller.review_product).pack(fill="x", pady=3)
        ttk.Button(actions, text="Chat với người bán", command=self.controller.chat_selected).pack(fill="x", pady=3)
        ttk.Separator(side).pack(fill="x", pady=12)
        self.cart_summary = tk.Label(side, text="Giỏ hàng · 0 sản phẩm · 0 ₫", bg=CARD, fg=ACCENT, font=("Segoe UI", 9, "bold"), anchor="w")
        self.cart_summary.pack(fill="x", pady=(0, 8))
        row = tk.Frame(side, bg=CARD)
        row.pack(fill="x")
        ttk.Button(row, text="Xem giỏ", command=self.controller.open_cart).pack(side="left", fill="x", expand=True, padx=(0, 5))
        RoundedButton(row, text="Thanh toán", command=self.controller.checkout, primary=True, parent_bg=CARD, height=36).pack(side="left", fill="x", expand=True)
        self._set_details("Chọn một sản phẩm để xem thông tin, đánh giá và tình trạng hàng.")

    def _sync_scrollregion(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _resize_gallery(self, event):
        self.canvas.itemconfigure(self.grid_window, width=event.width)
        self._layout_cards(event.width)

    def _layout_cards(self, width):
        if not self.cards:
            return
        columns = max(2, min(4, width // 225))
        for index, card in enumerate(self.cards.values()):
            card.grid(row=index // columns, column=index % columns, sticky="nsew", padx=6, pady=6)
        for column in range(columns):
            self.grid_frame.grid_columnconfigure(column, weight=1, uniform="product-card")

    def _wheel(self, event):
        if self.winfo_exists() and self.canvas.winfo_containing(event.x_root, event.y_root):
            self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def _clear_filters(self):
        self.query_var.set("")
        self.category_var.set("Tất cả danh mục")
        self.controller.refresh_products()

    def render_products(self, products):
        self.products = products
        self.count.configure(text=f"{len(products)} sản phẩm")
        for child in self.grid_frame.winfo_children():
            child.destroy()
        self.cards.clear()
        self.card_image_labels.clear()
        self.selected_id = None
        for product in products:
            self._create_card(product)
        if not products:
            tk.Label(self.grid_frame, text="Chưa tìm thấy sản phẩm phù hợp.", bg=BG, fg=MUTED, font=("Segoe UI", 11)).grid(row=0, column=0, sticky="w", padx=14, pady=25)
        self._layout_cards(max(1, self.canvas.winfo_width()))
        self.canvas.yview_moveto(0)
        self._set_details("Chọn một sản phẩm để xem thông tin, đánh giá và tình trạng hàng.")
        self.product_image.configure(image="", text="Chọn sản phẩm")

    def _create_card(self, product):
        product_id = product["id"]
        card = tk.Frame(self.grid_frame, bg=CARD, highlightthickness=1, highlightbackground="#e8e4dd", cursor="hand2")
        self.cards[product_id] = card
        image = tk.Label(card, text="LA\nFASHION", bg="#efebe5", fg="#aaa196", font=("Georgia", 15, "bold"), height=11)
        image.product_id = product_id
        self.card_image_labels[product_id] = image
        image.pack(fill="x", padx=1, pady=(1, 0))
        image.bind("<Button-1>", lambda _event, item=product: self.select_product(item["id"]))
        info = tk.Frame(card, bg=CARD, padx=11, pady=10)
        info.pack(fill="x")
        tk.Label(info, text=product["name"], bg=CARD, fg=INK, font=("Segoe UI", 10, "bold"), anchor="w", justify="left", wraplength=215).pack(fill="x")
        tk.Label(info, text=f'{product["category"]}   ·   ★ {product.get("average_rating", 0):.1f}   ·   Còn {product["stock"]}', bg=CARD, fg=MUTED, font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(4, 6))
        foot = tk.Frame(info, bg=CARD)
        foot.pack(fill="x")
        tk.Label(foot, text=f'{product["price"]:,.0f} ₫', bg=CARD, fg=ACCENT, font=("Segoe UI", 11, "bold")).pack(side="left")
        add_button = RoundedButton(foot, text="Thêm +", command=lambda item=product: self.controller.add_to_cart(item), primary=True, parent_bg=CARD, width=76, height=31)
        add_button.pack(side="right")
        for widget in (card, info, *info.winfo_children(), *(child for child in foot.winfo_children() if child is not add_button)):
            widget.bind("<Button-1>", lambda _event, item=product: self.select_product(item["id"]))
        card.bind("<Enter>", lambda _event, target=card: target.configure(highlightbackground="#d8a295"))
        card.bind("<Leave>", lambda _event, target=card: target.configure(highlightbackground="#e8e4dd"))
        if product.get("image_url"):
            self._load_card_image(product, image)

    def _load_card_image(self, product, label):
        image_url = product.get("image_url") or ""
        api_url = self.controller.window.api.base_url
        url = image_url if image_url.startswith(("http://", "https://")) else urljoin(api_url.rsplit("/api", 1)[0] + "/", image_url.lstrip("/"))

        def fetch():
            try:
                with urlopen(url, timeout=6) as response:
                    source = Image.open(io.BytesIO(response.read())).convert("RGB")
                    image = ImageOps.fit(source, (230, 205), method=Image.Resampling.LANCZOS)
                try:
                    self.after(0, lambda: self._apply_image(label, image))
                except (RuntimeError, tk.TclError):
                    pass
            except (OSError, URLError, ValueError):
                pass

        self.image_loader.submit(fetch)

    def _apply_image(self, label, image):
        if not label.winfo_exists():
            return
        photo = ImageTk.PhotoImage(image)
        label.configure(image=photo, text="", height=190)
        label.image = photo
        if self.selected_id == getattr(label, "product_id", None):
            self.product_image.configure(image=photo, text="")
            self.product_image.image = photo

    def select_product(self, product_id):
        item = next((product for product in self.products if int(product["id"]) == int(product_id)), None)
        if not item:
            return None
        self.selected_id = int(product_id)
        for card_id, card in self.cards.items():
            card.configure(highlightbackground="#d84b32" if card_id == self.selected_id else "#e8e4dd", highlightthickness=2 if card_id == self.selected_id else 1)
        self.controller.show_details(item)
        image_label = self.card_image_labels.get(self.selected_id)
        photo = getattr(image_label, "image", None)
        if photo:
            self.product_image.configure(image=photo, text="")
            self.product_image.image = photo
        else:
            self.product_image.configure(image="", text="Đang tải ảnh…" if item.get("image_url") else "Chưa có ảnh")
        return item

    def _set_details(self, value):
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", value)
        self.details.configure(state="disabled")
