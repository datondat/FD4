/** Owns sign-in state and account form behavior. */
export class AuthManager {
  constructor(api, onChange, notify) {
    this.api = api;
    this.onChange = onChange;
    this.notify = notify;
    this.session = JSON.parse(localStorage.getItem("la-auth") || "null");
    this.mode = "login";
    this.loginAfterRecoveryCode = false;
    this.bind();
  }

  get token() { return this.session?.access_token || null; }
  get user() { return this.session?.user || null; }

  bind() {
    document.getElementById("authMode").onclick = () => this.show(this.mode === "login" ? "register" : "login");
    document.getElementById("authClose").onclick = () => document.getElementById("authDialog").close();
    document.getElementById("authForm").onsubmit = (event) => this.submit(event);
    document.getElementById("accountBtn").onclick = () => this.accountAction();
    document.getElementById("forgotPassword").onclick = () => {
      document.getElementById("forgotForm").elements.email.value = document.querySelector('#authForm input[name="email"]').value;
      document.getElementById("authDialog").close();
      document.getElementById("forgotDialog").showModal();
    };
    document.getElementById("forgotForm").onsubmit = (event) => this.requestPasswordReset(event);
    document.getElementById("recoveryCodeBtn").onclick = () => this.createRecoveryCode();
    document.getElementById("copyRecoveryCode").onclick = () => this.copyRecoveryCode();
    document.getElementById("recoveryCodeDone").onclick = () => this.closeRecoveryCode();
  }

  show(mode = "login") {
    this.mode = mode;
    document.getElementById("authTitle").textContent = mode === "login" ? "Đăng nhập" : "Tạo tài khoản";
    document.getElementById("authSubmit").textContent = mode === "login" ? "Đăng nhập" : "Đăng ký";
    document.getElementById("authMode").textContent = mode === "login" ? "Tạo tài khoản" : "Đã có tài khoản? Đăng nhập";
    document.getElementById("nameField").hidden = mode === "login";
    document.getElementById("forgotPassword").hidden = mode !== "login";
    document.getElementById("authDialog").showModal();
  }

  async submit(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const data = {email: fields.get("email"), password: fields.get("password")};
    if (this.mode === "register") data.full_name = fields.get("full_name");
    try {
      const result = await this.api.json(`/auth/${this.mode === "login" ? "login" : "register"}`, "POST", data);
      const {recovery_code: recoveryCode, ...session} = result;
      this.session = session;
      localStorage.setItem("la-auth", JSON.stringify(this.session));
      document.getElementById("authDialog").close();
      this.onChange();
      this.notify(`Xin chào ${this.user.full_name}.`);
      if (this.mode === "register" && recoveryCode) this.showRecoveryCode(recoveryCode, false);
    } catch (error) { this.notify(error.message); }
  }

  async requestPasswordReset(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    if (fields.get("new_password") !== fields.get("confirm_password")) { this.notify("Hai mật khẩu nhập lại chưa khớp."); return; }
    try {
      const result = await this.api.json("/auth/password/recover", "POST", {email: fields.get("email").trim(), recovery_code: fields.get("recovery_code").trim(), new_password: fields.get("new_password")});
      document.getElementById("forgotDialog").close();
      this.showRecoveryCode(result.recovery_code, true);
      document.getElementById("recoveryCodeMessage").textContent = result.message;
    } catch (error) { this.notify(error.message || "Email hoặc mã khôi phục không đúng."); }
  }

  async createRecoveryCode() {
    try {
      const result = await this.api.request("/auth/recovery-code", {method: "POST", token: this.token});
      this.showRecoveryCode(result.recovery_code, false);
    } catch (error) { this.notify(error.message || "Không tạo được mã khôi phục."); }
  }

  showRecoveryCode(code, loginAfter) {
    this.loginAfterRecoveryCode = loginAfter;
    document.getElementById("recoveryCodeValue").value = code;
    document.getElementById("recoveryCodeTitle").textContent = loginAfter ? "Lưu mã khôi phục mới" : "Lưu mã khôi phục";
    document.getElementById("recoveryCodeMessage").textContent = loginAfter
      ? "Mật khẩu đã đổi. Mã cũ đã hết hiệu lực; lưu mã mới ở nơi an toàn trước khi tiếp tục."
      : "Mã này chỉ hiển thị một lần. Lưu lại ở nơi an toàn; tạo mã khác sẽ làm mã trước đó mất hiệu lực.";
    document.getElementById("recoveryCodeDialog").showModal();
  }

  async copyRecoveryCode() {
    const field = document.getElementById("recoveryCodeValue");
    field.select(); field.setSelectionRange(0, field.value.length);
    try {
      await navigator.clipboard.writeText(field.value);
      this.notify("Đã sao chép mã khôi phục.");
    } catch { document.execCommand("copy"); this.notify("Đã sao chép mã khôi phục."); }
  }

  closeRecoveryCode() {
    document.getElementById("recoveryCodeDialog").close();
    if (this.loginAfterRecoveryCode) { this.loginAfterRecoveryCode = false; this.show("login"); }
  }

  async accountAction() {
    if (!this.session) return this.show("login");
    const action = prompt(`Đã đăng nhập: ${this.user.full_name}\nNhập logout để đăng xuất, orders để xem đơn hàng hoặc pay để thanh toán lại đơn chưa trả.`);
    if (action === "logout") {
      this.session = null;
      localStorage.removeItem("la-auth");
      this.onChange();
      this.notify("Đã đăng xuất.");
    } else if (action === "orders") {
      try {
        const rows = await this.api.request("/orders", {token: this.token});
        this.notify(rows.length ? rows.map((order) => `Đơn #${order.id} · ${this.formatMoney(order.total)} · ${order.status} · ${order.payment_status === "paid" ? "Đã thanh toán" : "Chưa thanh toán"}`).join(" | ") : "Bạn chưa có đơn hàng.");
      } catch (error) { this.notify(error.message); }
    } else if (action === "pay") {
      const orderId = prompt("Nhập mã đơn hàng cần thanh toán lại:");
      if (!orderId) return;
      try {
        const order = await this.api.request(`/orders/${encodeURIComponent(orderId)}/payment`, {method: "POST", token: this.token});
        const form = document.createElement("form"); form.method = "POST"; form.action = order.payment.action; form.hidden = true;
        for (const [name, value] of Object.entries(order.payment.fields)) {
          const input = document.createElement("input"); input.type = "hidden"; input.name = name; input.value = value; form.append(input);
        }
        document.body.append(form); form.submit();
      } catch (error) { this.notify(error.message); }
    }
  }

  formatMoney(value) {
    return new Intl.NumberFormat("vi-VN", {style: "currency", currency: "VND"}).format(value);
  }
}
