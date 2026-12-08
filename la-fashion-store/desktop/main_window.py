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


class StoreDesktop(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LA Fashion | Cửa hàng thời trang")
        self.geometry("1240x800")
        self.minsize(980, 680)
        self.configure(bg="#f5f3f0")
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
        self.buyer_controller.refresh_products()
        self.product_controller.refresh_products()
        self.account_controller.check_api()

    def _configure_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#f5f3f0")
        style.configure("Header.TFrame", background="#29251f")
        style.configure("Header.TLabel", background="#29251f", foreground="white")
        style.configure("HeaderMuted.TLabel", background="#29251f", foreground="#d2cbc2", font=("Segoe UI", 9))
        style.configure("Hero.TFrame", background="#fff1eb")
        style.configure("HeroTitle.TLabel", background="#fff1eb", foreground="#29251f", font=("Segoe UI", 17, "bold"))
        style.configure("HeroSub.TLabel", background="#fff1eb", foreground="#766e65", font=("Segoe UI", 9))
        style.configure("TLabel", background="#f5f3f0", foreground="#29251f", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"), foreground="#29251f")
        style.configure("Sub.TLabel", font=("Segoe UI", 9), foreground="#837f76")
        style.configure("DialogTitle.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("TButton", font=("Segoe UI", 9), padding=(12, 8))
        style.configure("Accent.TButton", background="#ee4d2d", foreground="white", font=("Segoe UI", 9, "bold"))
        style.map("Accent.TButton", background=[("active", "#d83c20")])
        style.configure("Treeview", rowheight=31, font=("Segoe UI", 9), background="white", fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), padding=8)
        style.configure("TNotebook", background="#f5f3f0", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 10), font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#ffffff")], foreground=[("selected", "#ee4d2d")])

    def _build_header(self):
        header = ttk.Frame(self, padding=(26, 18, 26, 12), style="Header.TFrame")
        header.pack(fill="x")
        brand = ttk.Frame(header, style="Header.TFrame")
        brand.pack(side="left")
        ttk.Label(brand, text="LA FASHION", style="Header.TLabel", font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(brand, text="CỬA HÀNG THỜI TRANG · QUẢN LÝ TẬP TRUNG", style="Header.TLabel", font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))
        right = ttk.Frame(header, style="Header.TFrame")
        right.pack(side="right")
        self.api_status = ttk.Label(right, text="Đang kết nối…", style="HeaderMuted.TLabel")
        self.api_status.pack(side="left", padx=(0, 14))
        ttk.Button(right, text="Máy chủ", command=self.account_controller.change_server).pack(side="left", padx=(0, 8))
        self.account_name = ttk.Label(right, text="", style="HeaderMuted.TLabel")
        self.account_name.pack(side="left", padx=(0, 8))
        self.account_button = ttk.Button(right, text="Đăng nhập", command=self.account_controller.login)
        self.account_button.pack(side="left")
        ttk.Separator(self).pack(fill="x", padx=26, pady=(2, 12))
        hero = ttk.Frame(self, padding=(20, 14), style="Hero.TFrame")
        hero.pack(fill="x", padx=26, pady=(0, 14))
        ttk.Label(hero, text="Chào mừng đến với LA Fashion", style="HeroTitle.TLabel").pack(anchor="w")
        ttk.Label(hero, text="Quản lý sản phẩm, đơn hàng và tìm kiếm thời trang bằng AI ngay tại đây.", style="HeroSub.TLabel").pack(anchor="w", pady=(4, 0))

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
