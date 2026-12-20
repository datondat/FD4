/** Seller product form, owned catalog, and review-reply workflow. */
export class SellerPortal {
  constructor(api, auth, catalog, notify) {
    this.api = api; this.auth = auth; this.catalog = catalog; this.notify = notify;
    document.getElementById("sellerBtn").onclick = () => this.open();
    document.getElementById("sellerClose").onclick = () => this.close();
    document.getElementById("productForm").onsubmit = (event) => this.createProduct(event);
  }

  async open() {
    document.getElementById("sellerPanel").hidden = false;
    document.querySelector("main > .sectionHead").hidden = true;
    document.getElementById("products").hidden = true;
    await this.loadProducts();
  }

  close() {
    document.getElementById("sellerPanel").hidden = true;
    document.querySelector("main > .sectionHead").hidden = false;
    document.getElementById("products").hidden = false;
  }

  async createProduct(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    if (form.get("image").size > 8 * 1024 * 1024) { this.notify("Ảnh vượt quá giới hạn 8 MB."); return; }
    try {
      const product = await this.api.request("/seller/products", {method: "POST", body: form, token: this.auth.token});
      event.currentTarget.reset(); this.notify(`Đã đăng sản phẩm “${product.name}”.`);
      await this.loadProducts(); await this.catalog.load();
    } catch (error) { this.notify(error.message); }
  }

  async loadProducts() {
    const host = document.getElementById("sellerProducts"); host.textContent = "Đang tải sản phẩm…";
    try {
      const products = await this.api.request("/seller/products", {token: this.auth.token});
      host.replaceChildren();
      if (!products.length) { host.textContent = "Cửa hàng chưa có sản phẩm."; return; }
      for (const product of products) host.append(await this.createSellerProduct(product));
    } catch (error) { host.textContent = error.message || "Không tải được danh sách sản phẩm."; }
  }

  async createSellerProduct(product) {
    const section = document.createElement("section"); section.className = "sellerItem";
    const heading = document.createElement("div");
    const title = document.createElement("strong"); title.textContent = product.name;
    const price = document.createElement("span"); price.textContent = ` · ${this.money(product.price)}`;
    heading.append(title, price);
    const replaceButton = document.createElement("button"); replaceButton.className = "reviewLink"; replaceButton.textContent = "Thay ảnh sản phẩm";
    const imageInput = document.createElement("input"); imageInput.type = "file"; imageInput.accept = "image/png,image/jpeg,image/webp"; imageInput.hidden = true;
    replaceButton.onclick = () => imageInput.click();
    imageInput.onchange = async () => {
      const file = imageInput.files[0];
      if (!file) return;
      if (file.size > 8 * 1024 * 1024) { this.notify("Ảnh vượt quá giới hạn 8 MB."); imageInput.value = ""; return; }
      const body = new FormData(); body.append("image", file);
      try {
        await this.api.request(`/seller/products/${product.id}/image`, {method: "POST", body, token: this.auth.token});
        this.notify(`Đã cập nhật ảnh cho “${product.name}”.`);
        await this.catalog.load();
        await this.loadProducts();
      } catch (error) { this.notify(error.message || "Không cập nhật được ảnh."); }
      finally { imageInput.value = ""; }
    };
    section.append(heading, replaceButton, imageInput);
    try {
      const reviews = await this.api.request(`/products/${product.id}/reviews`);
      if (!reviews.length) { const empty = document.createElement("p"); empty.className = "meta"; empty.textContent = "Chưa có đánh giá."; section.append(empty); }
      for (const review of reviews) section.append(this.createReplyForm(review));
    } catch { const error = document.createElement("p"); error.className = "meta"; error.textContent = "Không tải được đánh giá."; section.append(error); }
    return section;
  }

  createReplyForm(review) {
    const box = document.createElement("div"); box.className = "sellerReview";
    const comment = document.createElement("p"); comment.textContent = `${review.full_name} · ${"★".repeat(review.rating)}: ${review.comment || "(không có nhận xét)"}`;
    const field = document.createElement("textarea"); field.rows = 2; field.maxLength = 1000; field.placeholder = "Phản hồi với người mua"; field.value = review.seller_reply || "";
    const send = document.createElement("button"); send.className = "add"; send.textContent = "Gửi phản hồi";
    send.onclick = async () => {
      try {
        await this.api.json(`/reviews/${review.id}/reply`, "PUT", {seller_reply: field.value}, this.auth.token);
        this.notify("Đã lưu phản hồi đánh giá.");
      } catch (error) { this.notify(error.message); }
    };
    box.append(comment, field, send); return box;
  }

  money(value) { return new Intl.NumberFormat("vi-VN", {style: "currency", currency: "VND"}).format(value); }
}
