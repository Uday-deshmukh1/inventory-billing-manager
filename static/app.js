let token = "";
let state = {};
const $ = (selector) => document.querySelector(selector);
const el = (tag, value, className) => {
  const n = document.createElement(tag);
  if (value !== undefined) n.textContent = value;
  if (className) n.className = className;
  return n;
};
function notice(message, error = false) {
  $("#notice").textContent = message;
  $("#notice").className = error ? "error" : "";
}
function button(label, action, className = "secondary") {
  const b = el("button", label, className);
  b.type = "button";
  b.onclick = async () => {
    b.disabled = true;
    try {
      await action();
    } catch (e) {
      notice(e.message, true);
    } finally {
      b.disabled = false;
    }
  };
  return b;
}
function item(title, detail, tag = "") {
  const n = el("article", undefined, "item");
  n.append(el("h3", title));
  if (tag) n.append(el("span", tag, "tag"));
  n.append(el("p", detail));
  return n;
}
function empty(target, message) {
  target.replaceChildren(el("p", message, "empty"));
}
function stats(values) {
  const target = $("#stats");
  target.replaceChildren();
  for (const [label, value] of values) {
    const n = el("div", undefined, "stat");
    n.append(el("strong", String(value)), el("span", label));
    target.append(n);
  }
}
function download(name, value) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2)], { type: "application/json" }),
  );
  const a = el("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
async function api(payload) {
  const response = await fetch("/api/action", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-App-Token": token },
    body: JSON.stringify(payload),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Request failed");
  state = body.data;
  render();
  return body.result;
}
function form(selector, action) {
  $(selector).onsubmit = async (event) => {
    event.preventDefault();
    const f = event.currentTarget;
    const submit = f.querySelector("[type=submit]");
    submit.disabled = true;
    try {
      await action(Object.fromEntries(new FormData(f)));
      notice("Done.");
    } catch (e) {
      notice(e.message, true);
    } finally {
      submit.disabled = false;
    }
  };
}
async function start() {
  try {
    const response = await fetch("/api/state");
    if (!response.ok) throw new Error("Could not load local data.");
    const body = await response.json();
    token = body.token;
    state = body.data;
    render();
  } catch (e) {
    notice(e.message, true);
  }
}

const money = (value) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(
    value / 100,
  );
let saleRequest = crypto.randomUUID();
function render() {
  stats([
    ["Products", state.products.length],
    ["Sales", state.sales.length],
    ["Revenue", money(state.sales.reduce((a, b) => a + b.total_paise, 0))],
  ]);
  const list = $("#list");
  list.replaceChildren();
  const select = $("#product_id");
  const old = select.value;
  select.replaceChildren();
  if (!state.products.length)
    empty(list, "Add your first product to start tracking stock.");
  for (const p of state.products) {
    const option = el("option", p.name + " (" + p.stock + " available)");
    option.value = p.id;
    select.append(option);
    const n = item(
      p.name + " · " + p.sku,
      money(p.price_paise) + " / unit · " + p.stock + " in stock",
      p.stock <= 5 ? "Low stock" : "Available",
    );
    n.append(
      button("Restock", async () => {
        const quantity = prompt("How many units should be added?");
        if (quantity !== null)
          await api({ action: "restock", product_id: p.id, quantity });
      }),
    );
    list.append(n);
  }
  if ([...select.options].some((o) => o.value === old)) select.value = old;
  const sales = $("#sales");
  sales.replaceChildren();
  if (!state.sales.length) empty(sales, "No sales recorded.");
  for (const s of state.sales) {
    const n = item(
      "Receipt #" + s.id + " · " + s.name,
      s.quantity + " units · " + money(s.total_paise) + " · " + s.customer,
    );
    n.append(button("View receipt", () => receipt(s)));
    sales.append(n);
  }
}
function receipt(s) {
  const n = item(
    "Receipt #" + s.id,
    s.created_at +
      "\nCustomer: " +
      s.customer +
      "\n" +
      s.sku +
      " · " +
      s.name +
      "\n" +
      s.quantity +
      " × " +
      money(s.unit_paise) +
      "\nTotal: " +
      money(s.total_paise) +
      "\nEducational receipt · Tax not included",
  );
  n.append(button("Print", () => window.print()));
  $("#receipt").replaceChildren(n);
}
form("#product-form", async (data) => {
  await api({ ...data, action: "product" });
  $("#product-form").reset();
});
form("#sale-form", async (data) => {
  const result = await api({
    ...data,
    action: "sale",
    request_id: saleRequest,
  });
  saleRequest = crypto.randomUUID();
  receipt(state.sales.find((s) => s.id === result.sale_id));
});
$("#sale-form").oninput = () => {
  saleRequest = crypto.randomUUID();
};
$("#export").onclick = () => download("sales.json", state.sales);
start();
