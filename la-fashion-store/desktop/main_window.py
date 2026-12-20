"""Main application window: compose Desktop views and controllers."""
import tkinter as tk
from tkinter import ttk

from .api_client import ApiClient
from .controllers.account import AccountController
from .controllers.buyer import BuyerController
from .controllers.chat import ChatController
from .controllers.orders import OrderController
from .controllers.products import ProductController
from .views.image_search import ImageSearchView
from .views.orders import OrdersView
from .views.products import ProductsView
from .views.store import StoreView
from .views.widgets import RoundedButton, RoundedPanel


class StoreDesktop(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LA Fashion | Cửa hàng thời trang")
        screen_width, screen_height = self.winfo_screenwidth(), self.winfo_screenheight()
        window_width = min(1360, max(760, int(screen_width * 0.90)))
        window_height = min(860, max(620, int(screen_height * 0.88)))
        self.minsize(min(1020, window_width), min(700, window_height))
        self.geometry(f"{window_width}x{window_height}+{(screen_width-window_width)//2}+{(screen_height-window_height)//2}")
        self.configure(bg="#f4f1ec")
        self.api = ApiClient()
        self.user = None
        self._configure_style()
        self.product_controller = ProductController(self)
        self.buyer_controller = BuyerController(self)
        self.chat_controller = ChatController(self)
        self.order_controller = OrderController(self)
        self.account_controller = AccountController(self)
        self._build_header()
        self._build_tabs()
        self.set_seller_access(False)
        self.buyer_controller.refresh_products()
        self.product_controller.refresh_products()
        self.account_controller.check_api()
        self.after(0, self._center_window)

    def _center_window(self):
        self.update_idletasks()
        width, height = self.winfo_width(), self.winfo_height()
        x = max(0, (self.winfo_screenwidth() - width) // 2)
        y = max(0, (self.winfo_screenheight() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _configure_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#f4f1ec")
        style.configure("Header.TFrame", background="#211f1d")
        style.configure("Header.TLabel", background="#211f1d", foreground="white")
        style.configure("HeaderMuted.TLabel", background="#211f1d", foreground="#d3cbc1", font=("Segoe UI", 9))
        style.configure("Hero.TFrame", background="#f8e9df", relief="flat")
        style.configure("HeroTitle.TLabel", background="#f8e9df", foreground="#29251f", font=("Segoe UI", 19, "bold"))
        style.configure("HeroSub.TLabel", background="#f8e9df", foreground="#766e65", font=("Segoe UI", 10))
        style.configure("TLabel", background="#f4f1ec", foreground="#29251f", font=("Segoe UI", 10))
        style.configure("Title.TLabel", background="#ffffff", font=("Segoe UI", 22, "bold"), foreground="#29251f")
        style.configure("Sub.TLabel", background="#ffffff", font=("Segoe UI", 9), foreground="#837f76")
        style.configure("PageTitle.TLabel", background="#f4f1ec", font=("Segoe UI", 22, "bold"), foreground="#29251f")
        style.configure("Section.TFrame", background="#ffffff", relief="flat")
        style.configure("DialogTitle.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("TButton", font=("Segoe UI", 9), padding=(13, 9), borderwidth=0)
        style.map("TButton", background=[("active", "#eee7df")])
        style.configure("Accent.TButton", background="#d94b32", foreground="white", font=("Segoe UI", 9, "bold"), padding=(14, 10))
        style.map("Accent.TButton", background=[("active", "#d83c20")])
        style.configure("Treeview", rowheight=38, font=("Segoe UI", 9), background="white", fieldbackground="white", borderwidth=0)
        style.map("Treeview", background=[("selected", "#f9ded5")], foreground=[("selected", "#29251f")])
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), padding=10, background="#f7f4f0")
        style.configure("TNotebook", background="#f4f1ec", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(20, 12), font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#ffffff")], foreground=[("selected", "#ee4d2d")])

    def _build_header(self):
        header_panel = RoundedPanel(self, fill="#211f1d", parent_bg="#f4f1ec", radius=18, margin=5)
        header_panel.pack(fill="x", padx=18, pady=(14, 5))
        header = header_panel.content
        header.configure(padx=24, pady=15)
        brand = ttk.Frame(header, style="Header.TFrame")
        brand.pack(side="left")
        ttk.Label(brand, text="LA FASHION", style="Header.TLabel", font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(brand, text="CỬA HÀNG THỜI TRANG · QUẢN LÝ TẬP TRUNG", style="Header.TLabel", font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))
        right = ttk.Frame(header, style="Header.TFrame")
        right.pack(side="right")
        self.api_status = ttk.Label(right, text="Đang kết nối…", style="HeaderMuted.TLabel")
        self.api_status.pack(side="left", padx=(0, 14))
        RoundedButton(right, text="Máy chủ", command=self.account_controller.change_server, parent_bg="#211f1d").pack(side="left", padx=(0, 8))
        self.account_name = ttk.Label(right, text="", style="HeaderMuted.TLabel")
        self.account_name.pack(side="left", padx=(0, 8))
        self.account_button = RoundedButton(right, text="Đăng nhập", command=self.account_controller.login, primary=True, parent_bg="#211f1d")
        self.account_button.pack(side="left")
        hero_panel = RoundedPanel(self, fill="#f8e9df", parent_bg="#f4f1ec", radius=18, margin=5)
        hero_panel.pack(fill="x", padx=24, pady=(8, 14))
        hero = hero_panel.content
        hero.configure(padx=19, pady=13)
        ttk.Label(hero, text="Chào mừng đến với LA Fashion", style="HeroTitle.TLabel").pack(anchor="w")
        ttk.Label(hero, text="Khám phá sản phẩm, thêm vào giỏ và đặt hàng trực tuyến.", style="HeroSub.TLabel").pack(anchor="w", pady=(4, 0))

    def _build_tabs(self):
        container = ttk.Frame(self, padding=(24, 0, 24, 22))
        container.pack(fill="both", expand=True)
        self.tabs = ttk.Notebook(container)
        self.tabs.pack(fill="both", expand=True)
        self.store_view = StoreView(self.tabs, self.buyer_controller)
        self.products_view = ProductsView(self.tabs, self.product_controller)
        self.orders_view = OrdersView(self.tabs, self.order_controller)
        self.image_search_view = ImageSearchView(self.tabs, self)
        self.tabs.add(self.store_view, text="CỬA HÀNG")
        self.tabs.add(self.products_view, text="QUẢN LÝ SẢN PHẨM")
        self.tabs.add(self.orders_view, text="ĐƠN HÀNG")
        self.tabs.add(self.image_search_view, text="TÌM KIẾM BẰNG ẢNH")

    def set_seller_access(self, enabled):
        """Only sellers and administrators see the product management workspace."""
        if enabled:
            if str(self.products_view) not in self.tabs.tabs():
                self.tabs.insert(1, self.products_view, text="QUẢN LÝ SẢN PHẨM")
        elif str(self.products_view) in self.tabs.tabs():
            self.tabs.forget(self.products_view)
