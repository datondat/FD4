import {ApiClient} from "./api.js?v=ui-3";
import {AuthManager} from "./auth.js?v=ui-2";
import {ProductCatalog} from "./catalog.js?v=ui-3";
import {ReviewManager} from "./reviews.js";
import {SellerPortal} from "./seller.js?v=ui-3";
import {ChatManager} from "./chat.js?v=ui-3";

/** Coordinates shared UI state and connects feature objects. */
class FashionStoreApp {
  constructor() {
    this.api = new ApiClient();
    this.auth = new AuthManager(this.api, () => this.onAuthChange(), (message) => this.notify(message));
    this.cartOwner = this.cartOwnerKey();
    const cartKey = this.cartStorageKey(this.cartOwner);
    let savedCart = localStorage.getItem(cartKey);
    const legacyCart = localStorage.getItem("la-cart");
    if (savedCart === null && legacyCart !== null) {
      savedCart = legacyCart;
      localStorage.setItem(cartKey, legacyCart);
      localStorage.removeItem("la-cart");
    }
    this.cart = this.parseCart(savedCart);
    this.chat = new ChatManager(this.api, this.auth, (message) => this.notify(message));
    this.reviews = new ReviewManager(this.api, this.auth, (message) => this.notify(message), () => this.catalog.load());
    this.catalog = new ProductCatalog(this.api, (product) => this.addToCart(product), (product) => this.reviews.open(product), (product) => this.chat.startForProduct(product), (message) => this.notify(message));
    this.seller = new SellerPortal(this.api, this.auth, this.catalog, (message) => this.notify(message));
    document.getElementById("cartBtn").onclick = () => this.openCart();
    document.getElementById("backToShop").onclick = () => this.setCartPage(false);
    window.addEventListener("hashchange", () => {
      const showCart = window.location.hash === "#cart";
      if (showCart) this.renderCart();
      this.setCartPage(showCart, false);
    });
    document.getElementById("accountBtn").onclick = () => this.openAccount();
    document.getElementById("goCheckout").onclick = () => this.beginCheckout();
    document.getElementById("checkoutForm").onsubmit = (event) => this.createOrder(event);
    document.getElementById("checkoutDialog").addEventListener("close", () => { if (this.cart.length) this.setCartPage(true); });
    document.getElementById("payNow").onclick = () => this.submitPayment();
    document.getElementById("ordersBtn").onclick = () => this.loadOrders();
    document.getElementById("logoutBtn").onclick = () => this.logout();
    document.querySelectorAll("[data-close]").forEach((button) => button.onclick = () => document.getElementById(button.dataset.close).close());
    document.querySelectorAll(".categoryNav button").forEach((button) => button.onclick = () => this.catalog.selectQuickCategory(button.dataset.category, button.textContent));
    document.getElementById("imageFile").onchange = (event) => this.searchByImage(event);
    this.refreshHeader();
    if (window.location.hash === "#cart") this.openCart();
    this.handlePaymentReturn();
  }

  notify(message) {
    const box = document.getElementById("notice"); box.textContent = message; box.hidden = false;
  }

  refreshHeader() {
    document.getElementById("cartCount").textContent = this.cart.reduce((count, line) => count + line.quantity, 0);
    this.saveCart();
    document.getElementById("accountBtn").textContent = this.auth.user?.full_name || "Tài khoản";
    document.getElementById("chatBtn").hidden = !this.auth.user;
    document.getElementById("sellerBtn").hidden = !(this.auth.user && (this.auth.user.is_seller || this.auth.user.role === "admin"));
  }

  cartOwnerKey() { return this.auth.user ? `user:${this.auth.user.id}` : "guest"; }

  cartStorageKey(owner) { return `la-cart:${owner}`; }

  parseCart(value) {
    let cart = [];
    try { cart = value ? JSON.parse(value) : []; } catch { cart = []; }
    if (cart.length && typeof cart[0] === "number") cart = cart.map((id) => ({product_id: id, quantity: 1}));
    return Array.isArray(cart) ? cart : [];
  }

  saveCart(owner = this.cartOwner) {
    localStorage.setItem(this.cartStorageKey(owner), JSON.stringify(this.cart));
  }

  onAuthChange() {
    const nextOwner = this.cartOwnerKey();
    if (nextOwner !== this.cartOwner) {
      this.saveCart(this.cartOwner);
      this.cartOwner = nextOwner;
      this.cart = this.parseCart(localStorage.getItem(this.cartStorageKey(nextOwner)));
    }
    this.refreshHeader();
    if (this.cartPageWasOpen) this.renderCart();
  }

  addToCart(product) {
    if (Number(product.stock) <= 0) { this.notify("Sản phẩm hiện đã hết hàng."); return; }
    const line = this.cart.find((item) => item.product_id === product.id);
    if (line && line.quantity >= Number(product.stock)) { this.notify("Số lượng trong giỏ đã đạt tồn kho."); return; }
    if (line) { line.quantity += 1; line.product_name = product.name; line.price = product.price; line.image_url = product.image_url; line.stock = product.stock; }
    else this.cart.push({product_id: product.id, product_name: product.name, price: product.price, image_url: product.image_url, stock: product.stock, quantity: 1});
    this.refreshHeader(); this.notify(`Đã thêm “${product.name}” vào giỏ hàng.`);
  }

  openCart() {
    this.renderCart();
    this.setCartPage(true);
  }

  setCartPage(show, updateUrl = true) {
    const page = document.getElementById("cartPage");
    page.hidden = !show;
    page.style.display = show ? "block" : "none";
    for (const selector of [".hero", ".serviceBar", "main > .sectionHead", "#products"]) {
      const element = document.querySelector(selector); if (element) element.hidden = show;
    }
    const sellerPanel = document.getElementById("sellerPanel");
    if (show && !this.cartPageWasOpen) { this.sellerPanelWasOpen = !sellerPanel.hidden; sellerPanel.hidden = true; }
    if (!show && this.cartPageWasOpen) sellerPanel.hidden = !this.sellerPanelWasOpen;
    this.cartPageWasOpen = show;
    if (updateUrl) window.history.replaceState({}, "", `${window.location.pathname}${window.location.search}${show ? "#cart" : ""}`);
    window.scrollTo({top: 0, behavior: "smooth"});
  }

  renderCart() {
    const host = document.getElementById("cartLines"); host.replaceChildren();
    if (!this.cart.length) { const empty = document.createElement("p"); empty.className = "emptyState"; empty.textContent = "Giỏ hàng của bạn đang trống. Khám phá sản phẩm và thêm món đồ yêu thích nhé."; host.append(empty); }
    for (const line of this.cart) {
      const row = document.createElement("div"); row.className = "cartLine";
      const img = document.createElement("img"); img.src = this.api.imageUrl(line.image_url) || new URL("product-placeholder.svg", window.location.href).href; img.alt = line.product_name || "Sản phẩm";
      img.onerror = () => { img.onerror = null; img.src = new URL("product-placeholder.svg", window.location.href).href; img.classList.add("imageUnavailable"); };
      const details = document.createElement("div"); details.className = "cartLineInfo";
      const name = document.createElement("strong"); name.textContent = line.product_name || `Sản phẩm #${line.product_id}`;
      const price = document.createElement("small"); price.textContent = this.money(line.price || 0);
      details.append(name, price);
      const quantity = document.createElement("div"); quantity.className = "quantityControl";
      const minus = document.createElement("button"); minus.textContent = "−"; minus.setAttribute("aria-label", "Giảm số lượng"); minus.onclick = () => this.changeQuantity(line.product_id, -1);
      const count = document.createElement("span"); count.textContent = line.quantity;
      const plus = document.createElement("button"); plus.textContent = "+"; plus.setAttribute("aria-label", "Tăng số lượng"); plus.onclick = () => this.changeQuantity(line.product_id, 1);
      quantity.append(minus, count, plus);
      const remove = document.createElement("button"); remove.className = "removeLine"; remove.textContent = "Xóa"; remove.onclick = () => { this.cart = this.cart.filter((item) => item.product_id !== line.product_id); this.refreshHeader(); this.renderCart(); };
      row.append(img, details, quantity, remove); host.append(row);
    }
    const total = this.cart.reduce((sum, line) => sum + Number(line.price || 0) * line.quantity, 0);
    document.getElementById("cartTotal").textContent = this.money(total);
    document.getElementById("cartPageCount").textContent = `${this.cart.reduce((sum, line) => sum + line.quantity, 0)} sản phẩm`;
    document.getElementById("goCheckout").disabled = !this.cart.length;
  }

  changeQuantity(productId, delta) {
    const line = this.cart.find((item) => item.product_id === productId); if (!line) return;
    if (delta > 0 && line.stock != null && line.quantity >= line.stock) { this.notify("Số lượng đã đạt tồn kho hiện tại."); return; }
    line.quantity += delta; if (line.quantity <= 0) this.cart = this.cart.filter((item) => item.product_id !== productId);
    this.refreshHeader(); this.renderCart();
  }

  beginCheckout() {
    if (!this.cart.length) return;
    if (!this.auth.user) { this.setCartPage(false); this.notify("Đăng nhập hoặc đăng ký để đặt hàng."); this.auth.show("login"); return; }
    this.setCartPage(false);
    const form = document.getElementById("checkoutForm");
    form.elements.recipient.value = this.auth.user.full_name || "";
    const host = document.getElementById("checkoutLines"); host.replaceChildren();
    for (const line of this.cart) { const row = document.createElement("p"); row.textContent = `${line.product_name} × ${line.quantity} — ${this.money((line.price || 0) * line.quantity)}`; host.append(row); }
    document.getElementById("checkoutTotal").textContent = this.money(this.cart.reduce((sum, line) => sum + Number(line.price || 0) * line.quantity, 0));
    document.getElementById("checkoutDialog").showModal();
  }

  async createOrder(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    try {
      const recipient = fields.get("recipient").trim();
      const order = await this.api.json("/orders", "POST", {items: this.cart.map(({product_id, quantity}) => ({product_id, quantity})), shipping_address: `${recipient} · ${fields.get("address").trim()}`, phone: fields.get("phone").trim()}, this.auth.token);
      sessionStorage.setItem(`la-checkout-${order.id}`, JSON.stringify(this.cart.map((line) => line.product_id)));
      this.pendingPayment = order.payment; this.pendingOrder = order;
      document.getElementById("checkoutDialog").close();
      document.getElementById("paymentSummary").textContent = `Đơn #${order.id} · ${this.money(order.total)} · Người nhận: ${fields.get("recipient")}`;
      document.getElementById("paymentDialog").showModal();
      this.notify(`Đã tạo đơn #${order.id}. Chọn thanh toán qua SePay để tiếp tục.`);
    } catch (error) { this.notify(error.message); }
  }

  submitPayment() {
    if (!this.pendingPayment) return;
    const form = document.createElement("form"); form.method = "POST"; form.action = this.pendingPayment.action; form.hidden = true;
    for (const [name, value] of Object.entries(this.pendingPayment.fields)) { const input = document.createElement("input"); input.type = "hidden"; input.name = name; input.value = value; form.append(input); }
    document.body.append(form); form.submit();
  }

  async openAccount() {
    if (!this.auth.user) { this.auth.show("login"); return; }
    document.getElementById("accountHeading").textContent = `Xin chào, ${this.auth.user.full_name}`;
    document.getElementById("orderHistory").replaceChildren();
    document.getElementById("accountDialog").showModal();
    await this.loadOrders();
  }

  async loadOrders() {
    if (!this.auth.user) return;
    const host = document.getElementById("orderHistory"); host.replaceChildren();
    try {
      const orders = await this.api.request("/orders", {token: this.auth.token});
      if (!orders.length) { const p = document.createElement("p"); p.className = "emptyState"; p.textContent = "Bạn chưa có đơn hàng nào."; host.append(p); return; }
      for (const order of orders) {
        const card = document.createElement("article"); card.className = "orderCard";
        const head = document.createElement("div"); head.className = "orderCardHead";
        const title = document.createElement("strong"); title.textContent = `Đơn hàng #${order.id}`;
        const state = document.createElement("span"); state.className = order.payment_status === "paid" ? "statusPaid" : "statusPending"; state.textContent = order.payment_status === "paid" ? "Đã thanh toán" : "Chưa thanh toán";
        head.append(title, state); card.append(head);
        const items = document.createElement("p"); items.textContent = (order.items || []).map((item) => `${item.product_name} × ${item.quantity}`).join(" · ");
        const total = document.createElement("strong"); total.textContent = this.money(order.total);
        card.append(items, total);
        if (order.payment_status !== "paid") { const pay = document.createElement("button"); pay.className = "add"; pay.textContent = "Thanh toán đơn này"; pay.onclick = () => this.retryPayment(order.id); card.append(pay); }
        host.append(card);
      }
    } catch (error) { const p = document.createElement("p"); p.className = "emptyState"; p.textContent = error.message; host.append(p); }
  }

  async retryPayment(orderId) {
    try { const result = await this.api.request(`/orders/${orderId}/payment`, {method: "POST", token: this.auth.token}); this.pendingPayment = result.payment; this.pendingOrder = result; this.submitPayment(); }
    catch (error) { this.notify(error.message); }
  }

  logout() {
    this.auth.session = null;
    localStorage.removeItem("la-auth");
    document.getElementById("accountDialog").close();
    this.auth.onChange();
    // A signed-out visitor always starts with an empty cart. The signed-in
    // account's saved cart remains under its own user key for the next login.
    this.cart = [];
    this.saveCart("guest");
    this.refreshHeader();
    if (this.cartPageWasOpen) this.renderCart();
    this.notify("Đã đăng xuất. Giỏ hàng tài khoản đã được lưu riêng.");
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
