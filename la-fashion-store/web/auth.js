/** Owns sign-in state and account form behavior. */
export class AuthManager {
  constructor(api, onChange, notify) {
    this.api = api;
    this.onChange = onChange;
    this.notify = notify;
    this.session = JSON.parse(localStorage.getItem("la-auth") || "null");
    this.mode = "login";
    this.bind();
  }

  get token() { return this.session?.access_token || null; }
  get user() { return this.session?.user || null; }

  bind() {
    document.getElementById("authMode").onclick = () => this.show(this.mode === "login" ? "register" : "login");
    document.getElementById("authClose").onclick = () => document.getElementById("authDialog").close();
    document.getElementById("authForm").onsubmit = (event) => this.submit(event);
    document.getElementById("accountBtn").onclick = () => this.accountAction();
  }

  show(mode = "login") {
    this.mode = mode;
    document.getElementById("authTitle").textContent = mode === "login" ? "Đăng nhập" : "Tạo tài khoản";
    document.getElementById("authSubmit").textContent = mode === "login" ? "Đăng nhập" : "Đăng ký";
    document.getElementById("authMode").textContent = mode === "login" ? "Tạo tài khoản" : "Đã có tài khoản? Đăng nhập";
    document.getElementById("nameField").hidden = mode === "login";
    document.getElementById("accountTypeField").hidden = mode === "login";
    document.getElementById("storeNameField").hidden = true;
    document.getElementById("authDialog").showModal();
  }

  async submit(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const data = {email: fields.get("email"), password: fields.get("password")};
    if (this.mode === "register") Object.assign(data, {
      full_name: fields.get("full_name"), account_type: fields.get("account_type"), store_name: fields.get("store_name"),
    });
    try {
      this.session = await this.api.json(`/auth/${this.mode === "login" ? "login" : "register"}`, "POST", data);
      localStorage.setItem("la-auth", JSON.stringify(this.session));
      document.getElementById("authDialog").close();
      this.onChange();
      this.notify(`Xin chào ${this.user.full_name}.`);
    } catch (error) { this.notify(error.message); }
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
