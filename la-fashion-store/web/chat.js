/** Buyer/seller conversation inbox and live WebSocket chat. */
export class ChatManager {
  constructor(api, auth, notify) {
    this.api = api;
    this.auth = auth;
    this.notify = notify;
    this.socket = null;
    this.ready = false;
    this.minimized = false;
    this.minimizedInbox = false;
    document.getElementById("chatBtn").onclick = () => this.openInbox();
    document.getElementById("chatClose").onclick = () => this.closeChat();
    document.getElementById("chatMinimize").onclick = () => this.minimizeChat();
    document.getElementById("chatInboxMinimize").onclick = () => this.minimizeInbox();
    document.getElementById("chatRestore").onclick = () => this.restoreChat();
    document.getElementById("chatDialog").addEventListener("cancel", (event) => {
      event.preventDefault();
      this.minimizeChat();
    });
    document.getElementById("chatForm").onsubmit = (event) => this.send(event);
    document.getElementById("chatInboxClose").onclick = () => document.getElementById("chatInboxDialog").close();
  }

  async startForProduct(product) {
    if (!this.auth.user) {
      this.notify("Đăng nhập tài khoản người mua để nhắn tin với cửa hàng.");
      this.auth.show("login");
      return;
    }
    try {
      const conversation = await this.api.json("/chat/conversations", "POST", {product_id: product.id}, this.auth.token);
      await this.openConversation(conversation);
    } catch (error) { this.notify(error.message || "Không mở được cuộc trò chuyện."); }
  }

  async openInbox() {
    if (!this.auth.user) return this.auth.show("login");
    try {
      this.closeSocket();
      document.getElementById("chatDialog").close();
      document.getElementById("chatRestore").hidden = true;
      this.minimized = false;
      this.minimizedInbox = false;
      const rows = await this.api.request("/chat/conversations", {token: this.auth.token});
      const host = document.getElementById("chatInboxList");
      host.replaceChildren();
      if (!rows.length) {
        const empty = document.createElement("p");
        empty.className = "meta";
        empty.textContent = this.auth.user.is_seller ? "Chưa có khách hàng nhắn tin." : "Bạn chưa có cuộc trò chuyện nào. Hãy mở một sản phẩm và chọn Chat với người bán.";
        host.append(empty);
      }
      for (const row of rows) {
        const button = document.createElement("button");
        button.className = "chatConversation";
        const title = document.createElement("strong");
        title.textContent = `${row.other_name} · ${row.product_name}`;
        const latest = document.createElement("small");
        latest.textContent = row.last_message || "Bắt đầu tư vấn sản phẩm này";
        button.append(title, latest);
        button.onclick = () => {
          document.getElementById("chatInboxDialog").close();
          this.openConversation(row);
        };
        host.append(button);
      }
      document.getElementById("chatInboxDialog").showModal();
      this.minimizedInbox = false;
    } catch (error) { this.notify(error.message || "Không tải được tin nhắn."); }
  }

  async openConversation(conversation) {
    this.closeSocket();
    const dialog = document.getElementById("chatDialog");
    dialog.close();
    this.minimized = false;
    this.minimizedInbox = false;
    document.getElementById("chatRestore").hidden = true;
    document.getElementById("chatUnread").hidden = true;
    const other = this.auth.user.id === conversation.buyer_id ? conversation.seller_name : conversation.buyer_name;
    document.getElementById("chatTitle").textContent = `${other} · ${conversation.product_name}`;
    const history = document.getElementById("chatMessages");
    history.replaceChildren();
    dialog.dataset.conversationId = conversation.id;
    try {
      const messages = await this.api.request(`/chat/conversations/${conversation.id}/messages`, {token: this.auth.token});
      for (const message of messages) this.renderMessage(message);
      dialog.show();
      history.scrollTop = history.scrollHeight;
      const wsBase = this.api.server.replace(/^http/, "ws");
      this.ready = false;
      this.socket = new WebSocket(`${wsBase}/api/chat/conversations/${conversation.id}/stream`);
      this.socket.onopen = () => this.socket?.send(JSON.stringify({type: "auth", token: this.auth.token}));
      this.socket.onmessage = (event) => {
        const payload = JSON.parse(event.data);
        if (payload.type === "ready") this.ready = true;
        if (payload.type === "message") {
          this.renderMessage(payload.message);
          history.scrollTop = history.scrollHeight;
          if (this.minimized && payload.message.sender_id !== this.auth.user.id) {
            document.getElementById("chatUnread").hidden = false;
          }
        }
      };
      this.socket.onclose = () => {
        if (dialog.open) this.notify("Kết nối chat bị ngắt. Đóng và mở lại cuộc trò chuyện để kết nối lại.");
      };
    } catch (error) { this.notify(error.message || "Không tải được nội dung chat."); }
  }

  renderMessage(message) {
    const history = document.getElementById("chatMessages");
    const bubble = document.createElement("div");
    bubble.className = `chatBubble ${message.sender_id === this.auth.user.id ? "mine" : "theirs"}`;
    const body = document.createElement("span");
    body.textContent = message.body;
    const time = document.createElement("small");
    time.textContent = message.created_at;
    bubble.append(body, time);
    history.append(bubble);
  }

  send(event) {
    event.preventDefault();
    const field = document.getElementById("chatInput");
    const message = field.value.trim();
    if (!message) return;
    if (!this.socket || this.socket.readyState !== WebSocket.OPEN || !this.ready) {
      this.notify("Đang kết nối lại cuộc trò chuyện. Vui lòng thử gửi sau giây lát.");
      return;
    }
    this.socket.send(JSON.stringify({message}));
    field.value = "";
  }

  closeSocket() {
    if (this.socket) {
      this.socket.onclose = null;
      this.socket.close();
      this.socket = null;
      this.ready = false;
    }
  }

  closeChat() {
    this.closeSocket();
    document.getElementById("chatDialog").close();
    document.getElementById("chatRestore").hidden = true;
    document.getElementById("chatUnread").hidden = true;
    this.minimized = false;
  }

  minimizeChat() {
    const dialog = document.getElementById("chatDialog");
    if (!dialog.open) return;
    dialog.close();
    this.minimized = true;
    this.minimizedInbox = false;
    document.getElementById("chatRestore").hidden = false;
  }

  minimizeInbox() {
    const dialog = document.getElementById("chatInboxDialog");
    if (!dialog.open) return;
    dialog.close();
    this.minimizedInbox = true;
    this.minimized = true;
    document.getElementById("chatRestore").hidden = false;
  }

  restoreChat() {
    if (this.minimizedInbox) {
      document.getElementById("chatInboxDialog").showModal();
      this.minimizedInbox = false;
      this.minimized = false;
      document.getElementById("chatRestore").hidden = true;
      return;
    }
    const dialog = document.getElementById("chatDialog");
    if (!dialog.dataset.conversationId) return;
    dialog.show();
    this.minimized = false;
    document.getElementById("chatRestore").hidden = true;
    document.getElementById("chatUnread").hidden = true;
    document.getElementById("chatInput").focus();
  }
}
