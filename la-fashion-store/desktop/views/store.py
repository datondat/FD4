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
        self.quick_view = None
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
        self.cart_summary = tk.Label(toolbar, text="Giỏ · 0 món · 0 ₫", bg=CARD, fg=ACCENT, font=("Segoe UI", 9, "bold"))
        self.cart_summary.pack(side="right", padx=(10, 0))
        ttk.Button(toolbar, text="Xem giỏ hàng", command=self.controller.open_cart).pack(side="right")

        gallery = tk.Frame(self, bg=BG)
        gallery.pack(fill="both", expand=True)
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

    def _sync_scrollregion(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _resize_gallery(self, event):
        self.canvas.itemconfigure(self.grid_window, width=event.width)
        self._layout_cards(event.width)

    def _layout_cards(self, width):
        if not self.cards:
            return
        columns = max(2, min(4, width // 250))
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

    def _apply_image(self, label, image):
        if not label.winfo_exists():
            return
        photo = ImageTk.PhotoImage(image)
        label.configure(image=photo, text="", height=190)
        label.image = photo

    def select_product(self, product_id):
        item = next((product for product in self.products if int(product["id"]) == int(product_id)), None)
        if not item:
            return None
        self.selected_id = int(product_id)
        for card_id, card in self.cards.items():
            card.configure(highlightbackground="#d84b32" if card_id == self.selected_id else "#e8e4dd", highlightthickness=2 if card_id == self.selected_id else 1)
        self.controller.show_details(item)
        return item

    def show_product_details(self, product):
        if self.quick_view is None or not self.quick_view.winfo_exists():
            self.quick_view = tk.Toplevel(self.winfo_toplevel())
            self.quick_view.title("Chi tiết sản phẩm · LA Fashion")
            self.quick_view.configure(bg=BG)
            self.quick_view.transient(self.winfo_toplevel())
            self.quick_view.minsize(760, 590)
            self.quick_view.geometry("900x690")
            self.quick_view.protocol("WM_DELETE_WINDOW", self._close_quick_view)
        dialog = self.quick_view
        for child in dialog.winfo_children():
            child.destroy()
        shell = tk.Frame(dialog, bg=CARD, padx=22, pady=18)
        shell.pack(fill="both", expand=True, padx=12, pady=12)
        top = tk.Frame(shell, bg=CARD)
        top.pack(fill="x", pady=(0, 12))
        tk.Label(top, text="CHI TIẾT SẢN PHẨM", bg=CARD, fg=ACCENT, font=("Segoe UI", 8, "bold")).pack(side="left")
        ttk.Button(top, text="Đóng", command=self._close_quick_view).pack(side="right")

        hero = tk.Frame(shell, bg=CARD)
        hero.pack(fill="x")
        image_box = tk.Frame(hero, bg="#f0ece6", width=290, height=260)
        image_box.pack(side="left", padx=(0, 20))
        image_box.pack_propagate(False)
        photo_label = tk.Label(image_box, text="Đang tải ảnh…" if product.get("image_url") else "Chưa có ảnh", bg="#f0ece6", fg=MUTED, font=("Segoe UI", 10))
        photo_label.product_id = product["id"]
        photo_label.pack(fill="both", expand=True)
        cached = getattr(self.card_image_labels.get(product["id"]), "image", None)
        if cached:
            photo_label.configure(image=cached, text="")
            photo_label.image = cached
        elif product.get("image_url"):
            self._load_card_image(product, photo_label, (280, 250))

        copy = tk.Frame(hero, bg=CARD)
        copy.pack(side="left", fill="both", expand=True, anchor="n")
        tk.Label(copy, text=product["name"], bg=CARD, fg=INK, font=("Georgia", 20, "bold"), wraplength=480, justify="left", anchor="w").pack(fill="x", pady=(2, 10))
        tk.Label(copy, text=f'{product["price"]:,.0f} ₫', bg=CARD, fg=ACCENT, font=("Segoe UI", 17, "bold"), anchor="w").pack(fill="x")
        tk.Label(copy, text=f'{product["category"]}   ·   ★ {product.get("average_rating", 0):.1f} ({product.get("review_count", 0)} đánh giá)   ·   Còn {product["stock"]}', bg=CARD, fg=MUTED, font=("Segoe UI", 9), anchor="w", wraplength=470, justify="left").pack(fill="x", pady=(7, 12))
        description = product.get("description") or "Sản phẩm thời trang LA Fashion. Nhắn cho cửa hàng nếu bạn cần tư vấn thêm."
        if len(description) > 340:
            description = description[:337].rstrip() + "…"
        tk.Label(copy, text=description, bg=CARD, fg="#514c45", font=("Segoe UI", 10), wraplength=470, justify="left", anchor="nw").pack(fill="x", pady=(0, 14))
        buttons = tk.Frame(copy, bg=CARD)
        buttons.pack(anchor="w")
        RoundedButton(buttons, text="Thêm vào giỏ", command=lambda item=product: self.controller.add_to_cart(item), primary=True, parent_bg=CARD, height=39).pack(side="left")
        ttk.Button(buttons, text="Đánh giá", command=lambda item=product: self.controller.review_product(item)).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="Chat tư vấn", command=lambda item=product: self.controller.chat_selected(item)).pack(side="left", padx=(8, 0))

        ttk.Separator(shell).pack(fill="x", pady=16)
        tk.Label(shell, text="Có thể bạn cũng thích", bg=CARD, fg=INK, font=("Georgia", 15, "bold")).pack(anchor="w", pady=(0, 10))
        related = [item for item in self.products if item["id"] != product["id"] and item.get("category") == product.get("category")]
        related += [item for item in self.products if item["id"] != product["id"] and item not in related]
        related = related[:3]
        suggestions = tk.Frame(shell, bg=CARD)
        suggestions.pack(fill="x")
        if not related:
            tk.Label(suggestions, text="Chưa có sản phẩm tương tự để gợi ý.", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        for column, item in enumerate(related):
            card = tk.Frame(suggestions, bg="#faf9f6", padx=9, pady=9, highlightthickness=1, highlightbackground="#ece8e1")
            card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0))
            suggestions.grid_columnconfigure(column, weight=1, uniform="suggestion")
            thumb = tk.Label(card, text="LA FASHION", bg="#efebe5", fg="#aaa196", height=4, font=("Georgia", 9, "bold"))
            thumb.product_id = item["id"]
            thumb.pack(fill="x", pady=(0, 7))
            if item.get("image_url"):
                self._load_card_image(item, thumb, (190, 90))
            name = tk.Label(card, text=item["name"], bg="#faf9f6", fg=INK, font=("Segoe UI", 9, "bold"), anchor="w", justify="left", wraplength=210)
            name.pack(fill="x")
            price = tk.Label(card, text=f'{item["price"]:,.0f} ₫', bg="#faf9f6", fg=ACCENT, font=("Segoe UI", 9, "bold"), anchor="w")
            price.pack(fill="x", pady=(4, 0))
            for widget in (card, thumb, name, price):
                widget.bind("<Button-1>", lambda _event, chosen=item: self.show_product_details(chosen))

        dialog.update_idletasks()
        self._center_dialog(dialog)
        dialog.lift()

    def _load_card_image(self, product, label, size=(230, 205)):
        image_url = product.get("image_url") or ""
        api_url = self.controller.window.api.base_url
        url = image_url if image_url.startswith(("http://", "https://")) else urljoin(api_url.rsplit("/api", 1)[0] + "/", image_url.lstrip("/"))

        def fetch():
            try:
                with urlopen(url, timeout=6) as response:
                    source = Image.open(io.BytesIO(response.read())).convert("RGB")
                    image = ImageOps.fit(source, size, method=Image.Resampling.LANCZOS)
                try:
                    self.after(0, lambda: self._apply_image(label, image))
                except (RuntimeError, tk.TclError):
                    pass
            except (OSError, URLError, ValueError):
                pass

        self.image_loader.submit(fetch)

    def _center_dialog(self, dialog):
        width, height = dialog.winfo_width(), dialog.winfo_height()
        root = self.winfo_toplevel()
        x = root.winfo_rootx() + (root.winfo_width() - width) // 2
        y = root.winfo_rooty() + (root.winfo_height() - height) // 2
        dialog.geometry(f"+{max(0, x)}+{max(0, y)}")

    def _close_quick_view(self):
        if self.quick_view is not None and self.quick_view.winfo_exists():
            self.quick_view.destroy()
        self.quick_view = None
