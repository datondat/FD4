/** Loads catalog data and renders product cards. */
export class ProductCatalog {
  constructor(api, addToCart, openReviews, openChat, notify) {
    this.api = api;
    this.addToCart = addToCart;
    this.openReviews = openReviews;
    this.openChat = openChat;
    this.notify = notify;
    this.bind();
    this.loadCategories();
    this.load();
  }

  bind() {
    document.getElementById("category").onchange = () => this.load();
    document.getElementById("searchBtn").onclick = () => this.load();
    document.getElementById("query").onkeydown = (event) => { if (event.key === "Enter") this.load(); };
  }

  async loadCategories() {
    try {
      const categories = await this.api.request("/categories");
      for (const category of categories) {
        const option = document.createElement("option");
        option.value = category.id; option.textContent = category.name;
        document.getElementById("category").append(option);
        document.querySelector('#productForm select[name="category_id"]').append(option.cloneNode(true));
      }
    } catch {}
  }

  async load() {
    const query = new URLSearchParams();
    const category = document.getElementById("category").value;
    const text = document.getElementById("query").value.trim();
    if (category) query.set("category_id", category);
    if (text) query.set("q", text);
    try { this.render(await this.api.request(`/products?${query}`)); }
    catch { this.render([]); this.notify("Không kết nối được API. Hãy khởi động backend ở http://localhost:8000."); }
  }

  render(products) {
    const host = document.getElementById("products");
    host.replaceChildren();
    if (!products.length) {
      const empty = document.createElement("p"); empty.className = "meta";
      empty.textContent = "Chưa có sản phẩm trong danh mục này."; host.append(empty); return;
    }
    for (const product of products) host.append(this.createCard(product));
  }

  createCard(product) {
    const card = document.createElement("article"); card.className = "card";
    const photo = document.createElement("div"); photo.className = "photo";
    if (product.image_url) {
      const image = document.createElement("img"); image.src = this.api.imageUrl(product.image_url); image.alt = product.name; photo.append(image);
    } else photo.textContent = product.category;
    const info = document.createElement("div"); info.className = "info";
    const title = document.createElement("h3"); title.textContent = product.name;
    const category = document.createElement("div"); category.className = "meta"; category.textContent = product.category;
    const rating = document.createElement("div"); rating.className = "ratingLine";
    const imageMatch = product.similarity == null ? "" : `Độ phù hợp ảnh ${Math.round(product.similarity * 100)}% · `;
    rating.textContent = `${imageMatch}★ ${Number(product.average_rating || 0).toFixed(1)} · ${product.review_count || 0} đánh giá`;
    const priceRow = document.createElement("div"); priceRow.className = "priceRow";
    const price = document.createElement("span"); price.textContent = this.money(product.price);
    const add = document.createElement("button"); add.className = "add"; add.textContent = "Thêm giỏ";
    add.onclick = () => this.addToCart(product);
    priceRow.append(price, add);
    const links = document.createElement("div"); links.className = "cardLinks";
    const reviews = document.createElement("button"); reviews.className = "reviewLink"; reviews.textContent = "Xem / gửi đánh giá";
    reviews.onclick = () => this.openReviews(product);
    const chat = document.createElement("button"); chat.className = "reviewLink chatLink"; chat.textContent = "Chat với người bán";
    chat.onclick = () => this.openChat(product);
    links.append(reviews, chat);
    info.append(title, category, rating, priceRow, links); card.append(photo, info);
    return card;
  }

  money(value) {
    return new Intl.NumberFormat("vi-VN", {style: "currency", currency: "VND"}).format(value);
  }
}
