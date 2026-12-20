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
            self.account_action()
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

        def apply_session(result, success_title="Đăng nhập thành công", show_code=False):
            window.api.token = result["access_token"]
            window.user = result["user"]
            window.buyer_controller.switch_cart_owner(f"user:{window.user['id']}")
            window.account_name.configure(text=f"{window.user['full_name']} · {window.user['role']}")
            window.account_button.set_text("Tài khoản")
            seller_access = window.user["role"] == "admin" or window.user.get("is_seller", False)
            window.products_view.set_manage_enabled(seller_access)
            window.set_seller_access(seller_access)
            window.buyer_controller.refresh_products()
            window.order_controller.refresh_orders()
            messagebox.showinfo(success_title, f"Xin chào {window.user['full_name']}.", parent=window)
            if show_code and result.get("recovery_code"):
                self.show_recovery_code(result["recovery_code"])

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
                    apply_session(result, "Tạo tài khoản thành công", show_code=True)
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
        ttk.Button(actions, text="Quên mật khẩu?", command=self.forgot_password).pack(side="left", padx=(8, 0))
        ttk.Button(actions, text="Đăng ký người mua", command=register_customer).pack(side="left")
        dialog.update_idletasks()
        x = window.winfo_rootx() + (window.winfo_width() - dialog.winfo_width()) // 2
        y = window.winfo_rooty() + (window.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")

    def account_action(self):
        if not self.window.user:
            self.login()
            return
        dialog = tk.Toplevel(self.window)
        dialog.title("Tài khoản LA Fashion")
        dialog.configure(bg="#f6f4ef")
        dialog.resizable(False, False)
        dialog.transient(self.window)
        dialog.grab_set()
        panel = ttk.Frame(dialog, padding=22)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text=self.window.user["full_name"], style="DialogTitle.TLabel").pack(anchor="w")
        ttk.Label(panel, text=self.window.user["email"], style="Sub.TLabel").pack(anchor="w", pady=(2, 14))

        def show_orders():
            dialog.destroy()
            self.window.tabs.select(self.window.orders_view)
            self.window.order_controller.refresh_orders()

        def make_recovery_code():
            try:
                result = self.window.api.request("/auth/recovery-code", "POST")
                dialog.destroy()
                self.show_recovery_code(result["recovery_code"])
            except ApiError as exc:
                messagebox.showerror("Không tạo được mã", str(exc), parent=dialog)

        actions = ttk.Frame(panel)
        actions.pack(fill="x", pady=(4, 12))
        ttk.Button(actions, text="Đơn hàng của tôi", command=show_orders).pack(fill="x", pady=3)
        ttk.Button(actions, text="Tạo mã khôi phục", command=make_recovery_code).pack(fill="x", pady=3)
        ttk.Button(actions, text="Đăng xuất", command=lambda: (dialog.destroy(), self.logout())).pack(fill="x", pady=3)
        ttk.Button(actions, text="Đóng", command=dialog.destroy).pack(fill="x", pady=3)
        dialog.update_idletasks()
        dialog.geometry(f"+{self.window.winfo_rootx() + (self.window.winfo_width()-dialog.winfo_width())//2}+{self.window.winfo_rooty() + (self.window.winfo_height()-dialog.winfo_height())//2}")

    def logout(self):
        window = self.window
        window.api.token = ""
        window.buyer_controller.switch_cart_owner("guest", clear_target=True)
        window.user = None
        window.account_name.configure(text="")
        window.account_button.set_text("Đăng nhập")
        window.products_view.set_manage_enabled(False)
        window.set_seller_access(False)
        window.buyer_controller.refresh_products()
        window.order_controller.refresh_orders()
        messagebox.showinfo("Đã đăng xuất", "Phiên đăng nhập Desktop đã kết thúc.", parent=window)

    def forgot_password(self):
        dialog = tk.Toplevel(self.window)
        dialog.title("Khôi phục mật khẩu")
        dialog.configure(bg="#f6f4ef")
        dialog.resizable(False, False)
        dialog.transient(self.window)
        dialog.grab_set()
        panel = ttk.Frame(dialog, padding=22)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Khôi phục mật khẩu", style="DialogTitle.TLabel").pack(anchor="w", pady=(0, 10))
        values = {}
        for label, show in (("Email", ""), ("Mã khôi phục", ""), ("Mật khẩu mới", "*"), ("Nhập lại mật khẩu", "*")):
            ttk.Label(panel, text=label).pack(anchor="w", pady=(7, 2))
            entry = ttk.Entry(panel, width=42, show=show)
            entry.pack(fill="x")
            values[label] = entry

        def submit_reset():
            email = values["Email"].get().strip()
            code = values["Mã khôi phục"].get().strip()
            password = values["Mật khẩu mới"].get()
            confirm = values["Nhập lại mật khẩu"].get()
            if password != confirm:
                messagebox.showwarning("Mật khẩu chưa khớp", "Hai mật khẩu nhập lại chưa giống nhau.", parent=dialog)
                return
            try:
                result = self.window.api.request("/auth/password/recover", "POST", {"email": email, "recovery_code": code, "new_password": password})
                dialog.destroy()
                messagebox.showinfo("Đã đổi mật khẩu", result.get("message", "Mật khẩu đã được đổi."), parent=self.window)
                self.show_recovery_code(result["recovery_code"])
            except ApiError as exc:
                messagebox.showerror("Không khôi phục được", str(exc), parent=dialog)

        buttons = ttk.Frame(panel)
        buttons.pack(fill="x", pady=(16, 0))
        ttk.Button(buttons, text="Đóng", command=dialog.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(buttons, text="Đặt lại mật khẩu", style="Accent.TButton", command=submit_reset).pack(side="right")
        values["Email"].focus_set()

    def show_recovery_code(self, code):
        dialog = tk.Toplevel(self.window)
        dialog.title("Lưu mã khôi phục")
        dialog.configure(bg="#f6f4ef")
        dialog.resizable(False, False)
        dialog.transient(self.window)
        dialog.grab_set()
        panel = ttk.Frame(dialog, padding=22)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Lưu mã khôi phục", style="DialogTitle.TLabel").pack(anchor="w")
        ttk.Label(panel, text="Mã chỉ hiện một lần. Hãy lưu ở nơi an toàn.", style="Sub.TLabel", wraplength=390).pack(anchor="w", pady=(4, 12))
        code_var = tk.StringVar(value=code)
        entry = ttk.Entry(panel, textvariable=code_var, width=50, state="readonly")
        entry.pack(fill="x", pady=(0, 12))

        def copy_code():
            self.window.clipboard_clear()
            self.window.clipboard_append(code)
            messagebox.showinfo("Đã sao chép", "Mã khôi phục đã được sao chép.", parent=dialog)

        actions = ttk.Frame(panel)
        actions.pack(fill="x")
        ttk.Button(actions, text="Sao chép", command=copy_code).pack(side="left")
        ttk.Button(actions, text="Đã lưu", style="Accent.TButton", command=dialog.destroy).pack(side="right")
