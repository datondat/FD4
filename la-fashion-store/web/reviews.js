/** Buyer review dialog and seller-reply presentation. */
export class ReviewManager {
  constructor(api, auth, notify, onReviewSaved) {
    this.api = api; this.auth = auth; this.notify = notify; this.onReviewSaved = onReviewSaved; this.product = null;
    document.getElementById("reviewClose").onclick = () => document.getElementById("reviewsDialog").close();
    document.getElementById("reviewForm").onsubmit = (event) => this.submit(event);
  }

  async open(product) {
    this.product = product;
    document.getElementById("reviewsTitle").textContent = `Đánh giá · ${product.name}`;
    document.getElementById("reviewsDialog").showModal();
    await this.load();
  }

  async load() {
    const host = document.getElementById("reviewList"); host.textContent = "Đang tải đánh giá…";
    try {
      const reviews = await this.api.request(`/products/${this.product.id}/reviews`);
      host.replaceChildren();
      if (!reviews.length) { host.textContent = "Chưa có đánh giá. Hãy chia sẻ nhận xét đầu tiên."; return; }
      for (const review of reviews) host.append(this.createReview(review));
    } catch { host.textContent = "Không tải được đánh giá."; }
  }

  createReview(review) {
    const article = document.createElement("article"); article.className = "reviewItem";
    const title = document.createElement("strong"); title.textContent = `${review.full_name} · ${"★".repeat(review.rating)}${"☆".repeat(5 - review.rating)}`;
    const comment = document.createElement("p"); comment.textContent = review.comment || "Không có nhận xét.";
    article.append(title, comment);
    if (review.seller_reply) { const reply = document.createElement("div"); reply.className = "sellerReply"; reply.textContent = `Phản hồi của người bán: ${review.seller_reply}`; article.append(reply); }
    return article;
  }

  async submit(event) {
    event.preventDefault();
    if (!this.auth.user) { this.auth.show("login"); this.notify("Đăng nhập tài khoản người mua để đánh giá."); return; }
    if (this.auth.user.is_seller || this.auth.user.role === "admin") { this.notify("Đánh giá chỉ dành cho tài khoản người mua."); return; }
    const values = new FormData(event.currentTarget);
    try {
      await this.api.json(`/products/${this.product.id}/reviews`, "POST", {rating: Number(values.get("rating")), comment: values.get("comment")}, this.auth.token);
      this.notify("Đã gửi đánh giá sản phẩm."); await this.load(); this.onReviewSaved();
    } catch (error) { this.notify(error.message); }
  }
}
