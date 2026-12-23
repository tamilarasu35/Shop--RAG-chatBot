(() => {
  // Demo only: production value comes from the session cookie on the server.
  const DEMO_CUSTOMER_ID = "user_123";
  const page = document.body.dataset.page || "";

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  async function apiGet(url, withAuth = false) {
    const headers = {};
    if (withAuth) {
      headers["X-User-Id"] = DEMO_CUSTOMER_ID;
    }
    const res = await fetch(url, { headers });
    const data = await res.json().catch(() => ({}));
    return { status: res.status, ok: res.ok, data };
  }

  function renderRecordPanel(container, recordObj) {
    const details = el("details", "store-record");
    const summary = el("summary", "", "Record (API JSON)");
    const pre = el("pre", "");
    pre.textContent = JSON.stringify(recordObj, null, 2);
    details.appendChild(summary);
    details.appendChild(pre);
    container.appendChild(details);
  }

  function statusBadge(statusText) {
    const lower = String(statusText || "").toLowerCase();
    const cls = lower.includes("delivered") ? "store-badge store-badge-ok" : "store-badge store-badge-warn";
    return el("span", cls, statusText);
  }

  async function loadProductsPage() {
    const form = document.getElementById("store-search-form");
    const input = document.getElementById("store-search-input");
    const grid = document.getElementById("store-products-grid");

    async function runSearch(query) {
      while (grid.firstChild) grid.removeChild(grid.firstChild);
      const qs = query ? `?q=${encodeURIComponent(query)}` : "";
      const { ok, data } = await apiGet(`/api/products${qs}`);
      if (!ok || !Array.isArray(data.products)) {
        grid.appendChild(el("p", "store-meta", "Could not load products."));
        return;
      }
      if (data.products.length === 0) {
        grid.appendChild(el("p", "store-meta", "No matching products found."));
        return;
      }
      data.products.forEach((p) => {
        const card = el("article", "store-card");
        const meta = el("span", "store-meta");
        meta.appendChild(el("span", "sd-mono", p.id));
        meta.appendChild(document.createTextNode(` · ${p.category}`));
        card.appendChild(meta);
        card.appendChild(el("h2", "store-card-title", p.name));
        card.appendChild(el("span", "store-price", `₹${p.price_inr}`));
        card.appendChild(el("span", "store-meta", `Sizes: ${p.sizes.join(", ")}`));
        const link = el("a", "store-btn store-btn-outline", "View");
        link.href = p.url || `/product/${encodeURIComponent(p.id)}`;
        card.appendChild(link);
        grid.appendChild(card);
      });
    }

    const params = new URLSearchParams(window.location.search);
    const initialQ = params.get("q") || "";
    input.value = initialQ;
    await runSearch(initialQ);

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      runSearch(input.value.trim());
    });
  }

  async function loadProductDetailPage() {
    const container = document.getElementById("store-product-detail");
    const parts = window.location.pathname.split("/").filter(Boolean);
    const productId = parts[parts.length - 1] || "";
    const { ok, data } = await apiGet(`/api/products/${encodeURIComponent(productId)}`);

    if (!ok) {
      container.appendChild(el("h1", "store-page-title", "Product not found"));
      container.appendChild(
        el("p", "store-lead", "The requested product does not exist in the demo catalog.")
      );
      return;
    }

    const card = el("article", "store-card");
    const meta = el("span", "store-meta");
    meta.appendChild(el("span", "sd-mono", data.id));
    meta.appendChild(document.createTextNode(` · ${data.category}`));
    card.appendChild(meta);
    card.appendChild(el("h1", "store-page-title", data.name));
    card.appendChild(el("span", "store-price", `₹${data.price_inr}`));

    const sizesHeading = el("h2", "store-card-title", "Sizes and availability");
    const sizesList = el("ul", "store-sizes");
    sizesList.setAttribute("aria-label", "Available sizes");
    data.sizes.forEach((sz) => {
      const li = el("li", "store-size-item");
      li.appendChild(el("span", "", `Size ${sz}`));
      const inStock = Boolean(data.in_stock && data.in_stock[sz]);
      li.appendChild(
        el(
          "span",
          inStock ? "store-badge store-badge-ok" : "store-badge store-badge-err",
          inStock ? "In stock" : "Out of stock"
        )
      );
      sizesList.appendChild(li);
    });

    card.appendChild(sizesHeading);
    card.appendChild(sizesList);
    container.appendChild(card);
    renderRecordPanel(container, data);
  }

  async function loadOrdersPage() {
    const list = document.getElementById("store-orders-list");
    const { ok, data } = await apiGet("/api/me/orders", true);
    if (!ok || !Array.isArray(data.orders)) {
      list.appendChild(el("p", "store-meta", "Could not load orders."));
      return;
    }
    if (data.orders.length === 0) {
      list.appendChild(el("p", "store-meta", "No orders found for this account."));
      return;
    }
    data.orders.forEach((order) => {
      const card = el("article", "store-card");
      const title = el("h2", "store-card-title", "Order ");
      title.appendChild(el("span", "sd-mono", order.id));
      card.appendChild(title);
      card.appendChild(el("span", "store-meta", `Placed on ${order.placed_on}`));
      card.appendChild(statusBadge(order.status));
      card.appendChild(el("span", "store-price", `Total: ₹${order.total_inr}`));
      const itemNames = (order.items || []).map((i) => i.description).join(", ");
      card.appendChild(el("p", "store-meta", itemNames));
      const link = el("a", "store-btn store-btn-outline", "View order");
      link.href = `/orders/${encodeURIComponent(order.id)}`;
      card.appendChild(link);
      list.appendChild(card);
    });
  }

  async function loadOrderDetailPage() {
    const container = document.getElementById("store-order-detail");
    const parts = window.location.pathname.split("/").filter(Boolean);
    const orderId = parts[parts.length - 1] || "";
    const { ok, data } = await apiGet(`/api/me/orders/${encodeURIComponent(orderId)}`, true);

    if (!ok) {
      container.appendChild(el("h1", "store-page-title", "Order not found"));
      container.appendChild(
        el(
          "p",
          "store-lead",
          "Order not found. It may belong to another customer or may not exist."
        )
      );
      return;
    }

    const card = el("article", "store-card");
    const title = el("h1", "store-page-title", "Order ");
    title.appendChild(el("span", "sd-mono", data.id));
    card.appendChild(title);
    card.appendChild(el("span", "store-meta", `Placed on ${data.placed_on}`));
    card.appendChild(statusBadge(data.status));
    card.appendChild(el("span", "store-price", `Total: ₹${data.total_inr}`));

    card.appendChild(el("h2", "store-card-title", "Items"));
    const itemsList = el("ul", "store-timeline");
    itemsList.setAttribute("aria-label", "Order items");
    (data.items || []).forEach((item) => {
      const li = el("li", "");
      const link = el("a", "sd-source-link", item.description);
      link.href = item.url || `/product/${encodeURIComponent(item.product_id)}`;
      li.appendChild(link);
      li.appendChild(el("span", "store-meta", `(Size ${item.size}, Qty ${item.quantity})`));
      itemsList.appendChild(li);
    });
    card.appendChild(itemsList);

    if (data.shipment) {
      card.appendChild(el("h2", "store-card-title", "Shipment"));
      const shipLine = el("p", "store-meta", `Carrier: ${data.shipment.carrier} · Tracking: `);
      shipLine.appendChild(el("span", "sd-mono", data.shipment.tracking_number));
      card.appendChild(shipLine);
      card.appendChild(el("p", "store-meta", `Shipment status: ${data.shipment.status}`));
      if (data.shipment.delivered_on) {
        card.appendChild(el("p", "store-meta", `Delivered on: ${data.shipment.delivered_on}`));
      } else if (data.shipment.expected_delivery) {
        card.appendChild(
          el("p", "store-meta", `Expected delivery: ${data.shipment.expected_delivery}`)
        );
      }

      if (Array.isArray(data.shipment.events) && data.shipment.events.length > 0) {
        card.appendChild(el("h3", "store-card-title", "Event timeline"));
        const timeline = el("ul", "store-timeline");
        timeline.setAttribute("aria-label", "Shipment events");
        data.shipment.events.forEach((ev) => {
          const li = el("li", "");
          li.appendChild(el("span", "store-meta", ev.at));
          li.appendChild(el("span", "", ev.event));
          timeline.appendChild(li);
        });
        card.appendChild(timeline);
      }
    }

    container.appendChild(card);
    renderRecordPanel(container, data);
  }

  if (page === "products") loadProductsPage();
  if (page === "product") loadProductDetailPage();
  if (page === "orders") loadOrdersPage();
  if (page === "order") loadOrderDetailPage();
})();
