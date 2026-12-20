"""Account, API health, and server connection workflows."""
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from ..api_client import ApiError


class AccountController:
    def __init__(self, window):
        self.window = window

    def check_api(self):
        try:
            result = self.window.api.request("/health")
            model = "AI sẵn sàng" if result.get("model_loaded") else "Chưa nạp mô hình"
            self.window.api_status.configure(text=f"API đang chạy · {model}", foreground="#367351")
        except ApiError:
            self.window.api_status.configure(text="API chưa kết nối", foreground="#b95136")

    def change_server(self):
        window = self.window
        value = simpledialog.askstring("Kết nối máy chủ", "Nhập URL API đầy đủ. Railway: https://shop.beossss.id.vn/api\nChạy local: http://127.0.0.1:8000/api", initialvalue=window.api.base_url, parent=window)
        if not value:
            return
        candidate = value.strip().rstrip("/")
        if not candidate.endswith("/api"):
            candidate += "/api"
        previous = window.api.base_url
        window.api.base_url = candidate
        try:
            window.api.request("/health")
            window.api.save_server(candidate)
            window.api_status.configure(text=f"Đang dùng {candidate}", foreground="#367351")
            window.product_controller.refresh_products()
        except (ApiError, OSError) as exc:
            window.api.base_url = previous
            messagebox.showerror("Không kết nối được máy chủ", str(exc), parent=window)

    def login(self):
        window = self.window
        if window.user:
            window.api.token = ""
            window.user = None
            window.account_name.configure(text="")
            window.account_button.set_text("Đăng nhập")
            window.products_view.set_manage_enabled(False)
            window.set_seller_access(False)
            window.buyer_controller.refresh_products()
            window.order_controller.refresh_orders()
            messagebox.showinfo("Đã đăng xuất", "Phiên đăng nhập Desktop đã kết thúc.", parent=window)
            return
        dialog = tk.Toplevel(window)
        dialog.title("Đăng nhập")
        dialog.configure(bg="#f6f4ef")
        dialog.resizable(False, False)
        dialog.transient(window)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=24)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Đăng nhập Desktop", style="DialogTitle.TLabel").pack(anchor="w", pady=(0, 12))
        ttk.Label(frame, text="Email").pack(anchor="w")
        email = ttk.Entry(frame, width=38)
        email.pack(fill="x", pady=(4, 12))
        email.focus_set()
        ttk.Label(frame, text="Mật khẩu").pack(anchor="w")
        password = ttk.Entry(frame, width=38, show="*")
        password.pack(fill="x", pady=(4, 16))

        def apply_session(result, success_title="Đăng nhập thành công"):
            window.api.token = result["access_token"]
            window.user = result["user"]
            window.account_name.configure(text=f"{window.user['full_name']} · {window.user['role']}")
            window.account_button.set_text("Đăng xuất")
            seller_access = window.user["role"] == "admin" or window.user.get("is_seller", False)
            window.products_view.set_manage_enabled(seller_access)
            window.set_seller_access(seller_access)
            window.buyer_controller.refresh_products()
            window.order_controller.refresh_orders()
            messagebox.showinfo(success_title, f"Xin chào {window.user['full_name']}.", parent=window)

        def submit(_event=None):
            try:
                result = window.api.request("/auth/login", "POST", {"email": email.get().strip(), "password": password.get()})
                dialog.destroy()
                apply_session(result)
            except ApiError as exc:
                messagebox.showerror("Đăng nhập thất bại", str(exc), parent=dialog)

        def register_customer():
            register = tk.Toplevel(dialog)
            register.title("Tạo tài khoản người mua")
            register.configure(bg="#f6f4ef")
            register.resizable(False, False)
            register.transient(dialog)
            panel = ttk.Frame(register, padding=22)
            panel.pack(fill="both", expand=True)
            ttk.Label(panel, text="Tạo tài khoản người mua", style="DialogTitle.TLabel").pack(anchor="w", pady=(0, 12))
            ttk.Label(panel, text="Họ và tên").pack(anchor="w")
            full_name = ttk.Entry(panel, width=38)
            full_name.pack(fill="x", pady=(4, 10))
            ttk.Label(panel, text="Email").pack(anchor="w")
            new_email = ttk.Entry(panel, width=38)
            new_email.pack(fill="x", pady=(4, 10))
            ttk.Label(panel, text="Mật khẩu (ít nhất 8 ký tự)").pack(anchor="w")
            new_password = ttk.Entry(panel, width=38, show="*")
            new_password.pack(fill="x", pady=(4, 14))

            def create_account():
                try:
                    result = window.api.request("/auth/register", "POST", {"full_name": full_name.get().strip(), "email": new_email.get().strip(), "password": new_password.get(), "account_type": "customer"})
                    register.destroy()
                    dialog.destroy()
                    apply_session(result, "Tạo tài khoản thành công")
                except ApiError as exc:
                    messagebox.showerror("Không tạo được tài khoản", str(exc), parent=register)

            controls = ttk.Frame(panel)
            controls.pack(fill="x", pady=(8, 0))
            ttk.Button(controls, text="Hủy", command=register.destroy).pack(side="right", padx=(8, 0))
            ttk.Button(controls, text="Tạo tài khoản", style="Accent.TButton", command=create_account).pack(side="right")

        password.bind("<Return>", submit)
        actions = ttk.Frame(frame)
        actions.pack(fill="x")
        ttk.Button(actions, text="Đóng", command=dialog.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(actions, text="Đăng nhập", style="Accent.TButton", command=submit).pack(side="right")
        ttk.Button(actions, text="Đăng ký người mua", command=register_customer).pack(side="left")
        dialog.update_idletasks()
        x = window.winfo_rootx() + (window.winfo_width() - dialog.winfo_width()) // 2
        y = window.winfo_rooty() + (window.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")
