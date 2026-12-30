// The page. Everything from the server is shown with textContent, never as HTML.
const T = {
  he: {
    brand: "בריאותי באחריותי", loginLead: "חנות הטבע. הכניסה בשם משתמש וסיסמה.", username: "שם משתמש", password: "סיסמה", enter: "כניסה",
    chat: "צ'אט", categories: "קטגוריות", logout: "יציאה", send: "שליחה", newChat: "שיחה חדשה",
    privacy: "אין לשתף פרטים רפואיים או אישיים", placeholder: "שאלה על מוצר…", welcome: "במה אפשר לעזור?",
    searching: "בודק בקטלוג…", out: "אזל מהמלאי", inStock: "במלאי", sale: "הנחה", age: "מגיל (חודשים):",
    filesNotAccepted: "אפשר לשלוח טקסט בלבד, בלי קבצים או תמונות.",
    errors: { wrong_password: "שם משתמש או סיסמה שגויים.", locked: "יותר מדי ניסיונות. נסו שוב בעוד שעה.", too_many: "נסו שוב בעוד שעה.", sign_in: "צריך להיכנס מחדש.", text_only: "אפשר לשלוח טקסט בלבד.", other: "משהו השתבש. נסו שוב." },
    starters: ["יש לכם שמן לבנדר?", "מה יש לכם לשינה?", "יש מבצע על שמנים?", "האם ויטמין C כשר?", "מה מומלץ לחיזוק מערכת החיסון?", "יש משהו לעיכול?", "אילו ויטמינים יש לילדים?", "יש לכם קרם הגנה?"],
  },
  en: {
    brand: "My Health, My Responsibility", loginLead: "The nature store. Sign in with the customer name and password.", username: "Username", password: "Password", enter: "Enter",
    chat: "Chat", categories: "Categories", logout: "Sign out", send: "Send", newChat: "New chat",
    privacy: "Do not share medical or personal details", placeholder: "Ask about a product…", welcome: "How can I help?",
    searching: "Checking the catalog…", out: "Out of stock", inStock: "In stock", sale: "off", age: "From age (months):",
    filesNotAccepted: "Text only, please. Files and images are not accepted.",
    errors: { wrong_password: "Wrong username or password.", locked: "Too many attempts. Try again in an hour.", too_many: "Try again in an hour.", sign_in: "Please sign in again.", text_only: "Text only, please.", other: "Something went wrong. Try again." },
    starters: ["Do you have lavender oil?", "What do you have for sleep?", "Are there deals on oils?", "Is Vitamin C kosher?", "What do you have for the immune system?", "Do you have something for digestion?", "Which vitamins do you have for children?", "Do you have sunscreen?"],
  },
};
const $ = (id) => document.getElementById(id);
let lang = localStorage.getItem("lang") === "en" ? "en" : "he";
let shop = null;
let category = "";
let busy = false;

const t = (key) => T[lang][key];
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function applyLanguage() {
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "he" ? "rtl" : "ltr";
  document.title = t("brand");
  document.querySelectorAll("[data-t]").forEach((n) => { n.textContent = t(n.dataset.t); });
  document.querySelectorAll(".lang").forEach((b) => { b.textContent = lang === "he" ? "English" : "עברית"; b.lang = lang === "he" ? "en" : "he"; });
  $("input").placeholder = t("placeholder");
  $("input").setAttribute("aria-label", t("placeholder"));
  if ($("messages").querySelector(".welcome")) welcome();
  if (shop) renderCatalog();
}

async function api(path, options = {}) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const code = typeof body.detail === "string" ? body.detail : "other";
    if (code === "sign_in") show("login");
    throw new Error(T[lang].errors[code] || T[lang].errors.other);
  }
  return res;
}

function show(view) {
  $("login").hidden = view !== "login";
  $("app").hidden = view === "login";
  if (view === "login") return;
  for (const name of ["chat", "catalog"]) {
    $(name).hidden = name !== view;
    $(`tab-${name}`).toggleAttribute("aria-current", false);
  }
  $(`tab-${view}`).setAttribute("aria-current", "page");
}

// ---------- chat ----------
function welcome() {
  const box = el("div", "welcome");
  const starters = el("div", "starters");
  for (const question of t("starters")) {
    const b = el("button", "soft", question);
    b.type = "button";
    b.addEventListener("click", () => send(question));
    starters.append(b);
  }
  box.append(el("h2", "", t("welcome")), starters);
  $("messages").replaceChildren(box);
}

function bubble(role, text) {
  $("messages").querySelector(".welcome")?.remove();
  const node = el("div", `bubble ${role}`, text);
  node.dir = "auto";
  $("messages").append(node);
  node.scrollIntoView({ block: "end" });
  return node;
}

async function loadHistory() {
  const rows = await (await api("/api/history")).json();
  if (!rows.length) return welcome();
  $("messages").replaceChildren();
  rows.forEach((m) => bubble(m.role, m.text));
}

async function send(text) {
  if (busy || !text.trim()) return;
  busy = true;
  $("send").disabled = true;
  const mine = bubble("user", text.trim());
  const reply = bubble("assistant", "…");
  let answer = "";
  try {
    const res = await api("/api/chat", { method: "POST", body: JSON.stringify({ message: text.trim(), lang }) });
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split("\n\n");
      buffer = parts.pop();
      for (const part of parts) {
        const event = JSON.parse(part.slice(6));
        if (event.type === "tool") $("status").textContent = t("searching");
        if (event.type === "text") { $("status").textContent = ""; answer += event.text; reply.textContent = answer; reply.scrollIntoView({ block: "end" }); }
      }
    }
    // The stored copy has any link removed: show that one.
    if (/:\/\/|www\.|\.[a-z]{2,}\b/i.test(mine.textContent)) await loadHistory();
  } catch (err) {
    reply.textContent = err.message;
  } finally {
    $("status").textContent = "";
    busy = false;
    $("send").disabled = false;
  }
}

function counter() { $("counter").textContent = `${$("input").value.length}/500`; }

// ---------- categories ----------
function openMenu(open) {
  $("categories").hidden = !open;
  $("tab-catalog").setAttribute("aria-expanded", String(open));
}

function renderMenu() {
  const en = lang === "en";
  $("categories").replaceChildren(...shop.categories.map((c) => {
    const item = el("li");
    const b = el("button", "", en ? c.name_en : c.name);
    b.type = "button";
    if (c.id === category) b.setAttribute("aria-current", "true");
    b.addEventListener("click", () => {
      category = c.id;
      openMenu(false);
      show("catalog");
      renderCatalog();
      $("tab-catalog").focus();
    });
    item.append(b);
    return item;
  }));
}

function renderCatalog() {
  const en = lang === "en";
  renderMenu();
  const chosen = shop.categories.find((c) => c.id === category);
  if (!chosen) return;
  $("category-title").textContent = en ? chosen.name_en : chosen.name;
  const items = shop.products.filter((p) => p.categories.includes(category));
  $("products").replaceChildren(...items.map((p) => {
    const card = el("article", "product");
    const arch = el("div", "arch");
    arch.append(productArt(p, en ? p.name_en : p.name, t("brand")));
    const price = el("p", "price");
    if (p.discount_percent) price.append(el("s", "", `₪${p.price}`));
    price.append(el("strong", "", `₪${p.final_price}`));
    card.append(arch, el("h3", "", en ? p.name_en : p.name), el("p", "", en ? p.use_en : p.use), price);
    if (p.discount_percent) card.append(el("p", "sale", en ? `${p.discount_percent}% ${t("sale")}` : `${t("sale")} ${p.discount_percent}%`));
    card.append(el("p", p.available ? "" : "out", p.available ? t("inStock") : t("out")), el("p", "", en ? p.kosher_en : p.kosher));
    if (p.min_age_months) card.append(el("p", "", `${t("age")} ${p.min_age_months}`));
    if (p.consult_note) card.append(el("p", "", en ? p.consult_note_en : p.consult_note));
    return card;
  }));
  $("catalog").scrollTop = 0;
}

// ---------- events ----------
$("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("login-error").textContent = "";
  try {
    await api("/api/login", { method: "POST", body: JSON.stringify({ username: $("username").value, password: $("password").value }) });
    $("password").value = "";
    show("chat");
    await loadHistory();
  } catch (err) { $("login-error").textContent = err.message; }
});
$("composer").addEventListener("submit", (e) => {
  e.preventDefault();
  if (busy) return;
  const text = $("input").value;
  $("input").value = "";
  counter();
  send(text);
});
$("input").addEventListener("input", counter);
$("input").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("composer").requestSubmit(); } });
function refuseFiles(e) {
  const files = (e.clipboardData || e.dataTransfer)?.files;
  if (e.type === "dragover") return e.preventDefault();
  if (files?.length) { e.preventDefault(); $("status").textContent = t("filesNotAccepted"); }
}
for (const type of ["paste", "drop", "dragover"]) document.addEventListener(type, refuseFiles);
$("new-chat").addEventListener("click", async () => { await api("/api/history", { method: "DELETE" }); welcome(); $("input").focus(); });
$("logout").addEventListener("click", async () => { await api("/api/logout", { method: "POST" }); shop = null; $("messages").replaceChildren(); show("login"); });
$("tab-chat").addEventListener("click", () => { openMenu(false); show("chat"); });
$("tab-catalog").addEventListener("click", async () => {
  if (!$("categories").hidden) return openMenu(false);
  shop = await (await api("/api/catalog")).json();
  renderMenu();
  openMenu(true);
});
document.addEventListener("click", (e) => { if (!e.target.closest(".menu")) openMenu(false); });
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !$("categories").hidden) { openMenu(false); $("tab-catalog").focus(); }
});
document.querySelectorAll(".lang").forEach((b) => b.addEventListener("click", () => {
  lang = lang === "he" ? "en" : "he";
  localStorage.setItem("lang", lang);
  applyLanguage();
}));

applyLanguage();
loadHistory().then(() => show("chat")).catch(() => show("login"));
