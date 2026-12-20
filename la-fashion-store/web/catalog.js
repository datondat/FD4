/** Loads catalog data and renders product cards. */
export class ProductCatalog {
  constructor(api, addToCart, openReviews, openChat, notify) {
    this.api = api;
    this.addToCart = addToCart;
    this.openReviews = openReviews;
    this.openChat = openChat;
    this.notify = notify;
    this.categories = [];
    this.quickFilter = "";
    this.bind();
    this.loadCategories();
    this.load();
  }

  bind() {
    document.getElementById("category").onchange = () => { this.quickFilter = ""; this.load(); };
    document.getElementById("searchBtn").onclick = () => { this.quickFilter = ""; this.load(); };
    document.getElementById("query").onkeydown = (event) => { if (event.key === "Enter") { this.quickFilter = ""; this.load(); } };
  }

  async loadCategories() {
    try {
      const categories = await this.api.request("/categories");
      this.categories = categories;
      for (const category of categories) {
        const option = document.createElement("option");
        option.value = category.id; option.textContent = category.name;
        document.getElementById("category").append(option);
        document.querySelector('#productForm select[name="category_id"]').append(option.cloneNode(true));
      }
    } catch {}
  }

  selectQuickCategory(key, label) {
    this.quickFilter = key;
    document.getElementById("category").value = "";
    document.getElementById("query").value = "";
    document.getElementById("resultTitle").textContent = key === "sale" ? "Giá tốt mỗi ngày" : label;
    this.load(); document.getElementById("products").scrollIntoView({behavior: "smooth", block: "start"});
  }

  async load() {
    const query = new URLSearchParams();
    const category = document.getElementById("category").value;
    const text = document.getElementById("query").value.trim();
    if (category) query.set("category_id", category);
    if (text) query.set("q", text);
    try {
      let products = await this.api.request(`/products?${query}`);
      const rules = {women: ["váy", "áo thun/áo kiểu"], men: ["quần dài", "áo sơ mi", "áo chui đầu"], accessories: ["xăng-đan", "giày thể thao", "túi", "bốt cổ ngắn"], minimal: ["tối giản", "basic", "trơn"]};
      if (this.quickFilter === "sale") products = [...products].sort((a, b) => Number(a.price) - Number(b.price));
      else if (rules[this.quickFilter]) products = products.filter((product) => rules[this.quickFilter].some((word) => `${product.category} ${product.name}`.toLocaleLowerCase("vi").includes(word)));
      this.render(products);
    }
    catch { this.render([]); this.notify("Không kết nối được API. Hãy khởi động backend ở http://localhost:8000."); }
  }

  render(products) {
    const host = document.getElementById("products");
    host.replaceChildren();
    document.getElementById("productCount").textContent = `${products.length} sản phẩm`;
    if (!products.length) {
      const empty = document.createElement("p"); empty.className = "meta";
      empty.textContent = "Chưa có sản phẩm trong danh mục này."; host.append(empty); return;
    }
    for (const product of products) host.append(this.createCard(product));
  }

  createCard(product) {
    const card = document.createElement("article"); card.className = "card";
    const photo = document.createElement("div"); photo.className = "photo";
    const image = document.createElement("img"); image.src = this.api.imageUrl(product.image_url) || this.placeholderUrl(); image.alt = product.name;
    image.onerror = () => { image.onerror = null; image.src = this.placeholderUrl(); image.classList.add("imageUnavailable"); };
    photo.append(image);
    const info = document.createElement("div"); info.className = "info";
    const title = document.createElement("h3"); title.textContent = product.name;
    photo.tabIndex = 0; photo.setAttribute("role", "button"); photo.setAttribute("aria-label", `Xem ${product.name}`);
    photo.onclick = () => this.openDetails(product); photo.onkeydown = (event) => { if (event.key === "Enter") this.openDetails(product); };
    title.className = "productTitle"; title.onclick = () => this.openDetails(product);
    const category = document.createElement("div"); category.className = "meta"; category.textContent = product.category;
    const rating = document.createElement("div"); rating.className = "ratingLine";
    const imageMatch = product.similarity == null ? "" : `Độ phù hợp ảnh ${Math.round(product.similarity * 100)}% · `;
    rating.textContent = `${imageMatch}★ ${Number(product.average_rating || 0).toFixed(1)} · ${product.review_count || 0} đánh giá`;
    const priceRow = document.createElement("div"); priceRow.className = "priceRow";
    const price = document.createElement("span"); price.textContent = this.money(product.price);
    const add = document.createElement("button"); add.className = "add"; add.textContent = Number(product.stock) > 0 ? "Thêm giỏ" : "Hết hàng"; add.disabled = Number(product.stock) <= 0;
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

  openDetails(product) {
    const host = document.getElementById("productDetails"); host.replaceChildren();
    const image = document.createElement("img"); image.className = "detailImage"; image.src = this.api.imageUrl(product.image_url) || this.placeholderUrl(); image.alt = product.name;
    image.onerror = () => { image.onerror = null; image.src = this.placeholderUrl(); image.classList.add("imageUnavailable"); };
    const copy = document.createElement("div"); copy.className = "detailCopy";
    const name = document.createElement("h2"); name.textContent = product.name;
    const category = document.createElement("p"); category.className = "meta"; category.textContent = `${product.category} · Còn ${product.stock} sản phẩm`;
    const price = document.createElement("strong"); price.className = "detailPrice"; price.textContent = this.money(product.price);
    const description = document.createElement("p"); description.textContent = product.description || "Sản phẩm thời trang được lựa chọn cho phong cách hàng ngày.";
    const add = document.createElement("button"); add.className = "add"; add.textContent = "Thêm vào giỏ hàng"; add.disabled = Number(product.stock) <= 0; add.onclick = () => this.addToCart(product);
    const reviews = document.createElement("button"); reviews.className = "reviewLink"; reviews.textContent = `★ ${Number(product.average_rating || 0).toFixed(1)} · Xem đánh giá`; reviews.onclick = () => this.openReviews(product);
    copy.append(name, category, price, description, add, reviews); host.append(image, copy); document.getElementById("productDialog").showModal();
  }

  money(value) {
    return new Intl.NumberFormat("vi-VN", {style: "currency", currency: "VND"}).format(value);
  }

  placeholderUrl() { return new URL("product-placeholder.svg", window.location.href).href; }
}
