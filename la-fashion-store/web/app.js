import {ApiClient} from "./api.js";
import {AuthManager} from "./auth.js";
import {ProductCatalog} from "./catalog.js";
import {ReviewManager} from "./reviews.js";
import {SellerPortal} from "./seller.js";
import {ChatManager} from "./chat.js";

/** Coordinates shared UI state and connects feature objects. */
class FashionStoreApp {
  constructor() {
    this.api = new ApiClient();
    this.cart = JSON.parse(localStorage.getItem("la-cart") || "[]");
    if (this.cart.length && typeof this.cart[0] === "number") this.cart = this.cart.map((id) => ({product_id: id, quantity: 1}));
    this.auth = new AuthManager(this.api, () => this.refreshHeader(), (message) => this.notify(message));
    this.chat = new ChatManager(this.api, this.auth, (message) => this.notify(message));
    this.reviews = new ReviewManager(this.api, this.auth, (message) => this.notify(message), () => this.catalog.load());
    this.catalog = new ProductCatalog(this.api, (product) => this.addToCart(product), (product) => this.reviews.open(product), (product) => this.chat.startForProduct(product), (message) => this.notify(message));
    this.seller = new SellerPortal(this.api, this.auth, this.catalog, (message) => this.notify(message));
    document.getElementById("cartBtn").onclick = () => this.openCart();
    document.getElementById("imageFile").onchange = (event) => this.searchByImage(event);
    this.refreshHeader();
    this.handlePaymentReturn();
  }

  notify(message) {
    const box = document.getElementById("notice"); box.textContent = message; box.hidden = false;
  }

  refreshHeader() {
    document.getElementById("cartCount").textContent = this.cart.reduce((count, line) => count + line.quantity, 0);
    localStorage.setItem("la-cart", JSON.stringify(this.cart));
    document.getElementById("accountBtn").textContent = this.auth.user?.full_name || "Tài khoản";
    document.getElementById("chatBtn").hidden = !this.auth.user;
    document.getElementById("sellerBtn").hidden = !(this.auth.user && (this.auth.user.is_seller || this.auth.user.role === "admin"));
  }

  addToCart(product) {
    const line = this.cart.find((item) => item.product_id === product.id);
    if (line) { line.quantity += 1; line.product_name = product.name; }
    else this.cart.push({product_id: product.id, product_name: product.name, quantity: 1});
    this.refreshHeader(); this.notify(`Đã thêm “${product.name}” vào giỏ hàng.`);
  }

  openCart() {
    if (!this.cart.length) { this.notify("Giỏ hàng đang trống."); return; }
    const summary = this.cart.map((item) => `${item.product_name || `Mã ${item.product_id}`} × ${item.quantity}`).join(", ");
    if (confirm(`Giỏ hàng: ${summary}\n\nTiến hành đặt hàng?`)) this.checkout();
  }

  async checkout() {
    if (!this.auth.user) { this.notify("Đăng nhập hoặc đăng ký để đặt hàng."); this.auth.show("login"); return; }
    const address = prompt("Địa chỉ nhận hàng:"); if (!address) return;
    const phone = prompt("Số điện thoại nhận hàng:"); if (!phone) return;
    try {
      const order = await this.api.json("/orders", "POST", {items: this.cart, shipping_address: address, phone}, this.auth.token);
      sessionStorage.setItem(`la-checkout-${order.id}`, JSON.stringify(this.cart.map((line) => line.product_id)));
      this.notify(`Đơn #${order.id} đã tạo · ${this.money(order.total)}. Đang chuyển tới cổng thanh toán…`);
      const form = document.createElement("form");
      form.method = "POST"; form.action = order.payment.action; form.hidden = true;
      for (const [name, value] of Object.entries(order.payment.fields)) {
        const input = document.createElement("input"); input.type = "hidden"; input.name = name; input.value = value; form.append(input);
      }
      document.body.append(form); form.submit();
    } catch (error) { this.notify(error.message); }
  }

  async handlePaymentReturn() {
    const query = new URLSearchParams(window.location.search);
    const state = query.get("payment");
    const orderId = query.get("order_id");
    if (!state) return;
    window.history.replaceState({}, "", window.location.pathname);
    if (state !== "success") {
      this.notify(state === "cancel" ? `Bạn đã hủy thanh toán đơn #${orderId}. Đơn vẫn chưa được xác nhận.` : `Thanh toán đơn #${orderId} chưa hoàn tất.`);
      return;
    }
    this.notify(`Đã quay lại từ cổng thanh toán đơn #${orderId}. Đang chờ SePay xác nhận…`);
    for (let attempt = 0; attempt < 10; attempt++) {
      try {
        const orders = await this.api.request("/orders", {token: this.auth.token});
        const order = orders.find((item) => String(item.id) === String(orderId));
        if (order?.payment_status === "paid") {
          const bought = new Set(JSON.parse(sessionStorage.getItem(`la-checkout-${order.id}`) || "[]"));
          this.cart = this.cart.filter((line) => !bought.has(line.product_id));
          sessionStorage.removeItem(`la-checkout-${order.id}`);
          this.refreshHeader();
          this.notify(`Đã nhận thanh toán đơn #${order.id}.`);
          return;
        }
      } catch { /* IPN confirmation may arrive after the return redirect. */ }
      await new Promise((resolve) => setTimeout(resolve, 2000));
    }
    this.notify(`Đang chờ xác nhận IPN cho đơn #${orderId}. Trạng thái sẽ cập nhật tại phần đơn hàng.`);
  }

  async searchByImage(event) {
    const file = event.target.files[0]; if (!file) return;
    if (file.size > 8 * 1024 * 1024) { this.notify("Ảnh vượt quá giới hạn 8 MB."); event.target.value = ""; return; }
    const form = new FormData(); form.append("file", file); this.notify("AI đang phân loại ảnh…");
    try {
      const result = await this.api.request("/search/image", {method: "POST", body: form});
      document.getElementById("category").value = String(result.predicted_label);
      document.getElementById("resultTitle").textContent = `${result.category} · độ tin cậy ${(result.confidence * 100).toFixed(1)}% · ${result.products.length} kết quả`;
      const detail = document.getElementById("aiDetails"); detail.replaceChildren(); detail.hidden = false;
      const label = document.createElement("strong"); label.textContent = "AI nhận diện · "; detail.append(label);
      for (const prediction of result.top_predictions) {
        const chip = document.createElement("span"); chip.className = "aiChip";
        chip.textContent = `${prediction.category} ${Math.round(prediction.confidence * 100)}%`; detail.append(chip);
      }
      this.catalog.render(result.products); this.notify(`Nhận diện ${result.category}, xếp hạng ảnh trong ${result.search_time_ms} ms.`);
    } catch (error) { this.notify(error.message || "Không kết nối được dịch vụ AI."); }
    finally { event.target.value = ""; }
  }

  money(value) { return new Intl.NumberFormat("vi-VN", {style: "currency", currency: "VND"}).format(value); }
}

new FashionStoreApp();
