import { api } from "./api.js";
import { el, money, button, badge, table, toast, formDialog } from "./ui.js";

const view = document.getElementById("view");
const today = () => new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD, local time

// Confirm, call the API, show the result, redraw.
async function remove(question, path, after) {
  if (!confirm(question)) return;
  try {
    await api(path, { method: "DELETE" });
    toast("Deleted.");
    after();
  } catch (error) {
    toast(error.message, true);
  }
}

// ---------- Dashboard ----------
function bars(title, rows, format) {
  const largest = Math.max(1, ...rows.map(([, value]) => Number(value)));
  return el("section", { class: "card" }, el("h2", {}, title),
    rows.length ? null : el("p", { class: "muted" }, "No data yet."),
    ...rows.map(([label, value, style]) => {
      const fill = el("div", { class: `bar-fill ${style || ""}` });
      fill.style.width = `${(Number(value) / largest) * 100}%`;
      return el("div", { class: "bar-row" },
        el("span", {}, label), el("div", { class: "bar" }, fill), el("strong", {}, format(value)));
    }));
}

async function dashboard() {
  const d = await api("/api/dashboard");
  const stats = [
    ["Customers", d.total_customers], ["Loans", d.total_loans], ["Repaid", d.repaid_loans],
    ["Pending", d.pending_loans], ["Defaulted", d.defaulted_loans],
    ["Total loan amount", money(d.total_loan_amount)], ["Total repayable", money(d.total_repayable)],
    ["Total repaid", money(d.total_repaid)], ["Outstanding", money(d.outstanding_balance)],
  ];
  return [
    el("h1", {}, "Dashboard"),
    d.has_sample_data
      ? el("p", { class: "notice" }, "Includes FICTIONAL sample data. These are not real financial records.")
      : null,
    el("div", { class: "stats" }, ...stats.map(([label, value]) =>
      el("div", { class: "card" }, el("span", { class: "muted" }, label), el("b", {}, String(value))))),
    bars("Repayment status", [
      ["Repaid", d.repaid_loans, "repaid"], ["Pending", d.pending_loans, "pending"],
      ["Defaulted", d.defaulted_loans, "defaulted"]], String),
    bars("Monthly repayments (last 12 months)",
      d.monthly_repayments.map((m) => [m.month, m.total]), money),
  ];
}

// ---------- Customers ----------
function customerForm(customer, after) {
  formDialog(customer ? "Edit customer" : "Add customer", [
    { name: "full_name", label: "Full name", value: customer?.full_name },
    { name: "email", label: "Email", type: "email", value: customer?.email },
    { name: "phone", label: "Phone (optional)", value: customer?.phone, required: false },
  ], async (body) => {
    await api(customer ? `/api/customers/${customer.id}` : "/api/customers",
      { method: customer ? "PUT" : "POST", body });
    toast("Customer saved.");
    after();
  });
}

// A search box that redraws only the results, so typing keeps focus.
function searchList(heading, addButton, filters, load) {
  const results = el("div");
  let latest = 0;
  const refresh = async () => {
    const request = ++latest;
    try {
      const node = await load(refresh);
      if (request === latest) results.replaceChildren(node); // ignore stale responses
    } catch (error) {
      toast(error.message, true);
    }
  };
  filters.forEach((f) => f.addEventListener("input", refresh));
  refresh();
  return [
    el("header", {}, el("h1", {}, heading), addButton(refresh)),
    el("div", { class: "filters" }, ...filters),
    results,
  ];
}

function customersPage() {
  const q = el("input", { type: "search", placeholder: "Search name, email or phone", "aria-label": "Search customers" });
  return searchList("Customers",
    (refresh) => button("Add customer", () => customerForm(null, refresh), "primary"),
    [q],
    async (refresh) => {
      const { customers } = await api(`/api/customers?q=${encodeURIComponent(q.value)}`);
      return table(["Name", "Email", "Phone", "Actions"], customers.map((c) => [
        el("span", {}, c.full_name, c.is_sample ? el("small", {}, " SAMPLE") : null),
        c.email, c.phone || "-",
        el("div", { class: "actions" },
          button("Edit", () => customerForm(c, refresh)),
          button("Delete", () => remove(`Delete customer ${c.full_name}?`, `/api/customers/${c.id}`, refresh), "danger")),
      ]));
    });
}

// ---------- Loans ----------
async function loanForm(loan, after) {
  const fields = [];
  if (!loan) {
    const { customers } = await api("/api/customers");
    if (!customers.length) return toast("Add a customer first.", true);
    fields.push({ name: "customer_id", label: "Customer", options: customers.map((c) => [c.id, `${c.full_name} (${c.email})`]) });
  }
  fields.push(
    { name: "principal", label: "Principal (INR)", type: "number", value: loan?.principal },
    { name: "total_repayable", label: "Total repayable (INR)", type: "number", value: loan?.total_repayable },
    { name: "issued_on", label: "Issue date", type: "date", value: loan?.issued_on || today() },
    { name: "due_on", label: "Due date", type: "date", value: loan?.due_on });
  formDialog(loan ? "Edit loan" : "Add loan", fields, async (body) => {
    await api(loan ? `/api/loans/${loan.id}` : "/api/loans", { method: loan ? "PUT" : "POST", body });
    toast("Loan saved.");
    after();
  });
}

function loansPage() {
  const q = el("input", { type: "search", placeholder: "Search customer", "aria-label": "Search loans" });
  const status = el("select", { "aria-label": "Filter by status" },
    ...[["", "All statuses"], ["pending", "Pending"], ["repaid", "Repaid"], ["defaulted", "Defaulted"]]
      .map(([value, label]) => el("option", { value }, label)));
  return searchList("Loans",
    (refresh) => button("Add loan", () => loanForm(null, refresh), "primary"),
    [q, status],
    async () => {
      const { loans } = await api(`/api/loans?q=${encodeURIComponent(q.value)}&status=${status.value}`);
      return table(["Customer", "Principal", "Outstanding", "Due", "Status", ""], loans.map((l) => [
        l.customer_name, money(l.principal), money(l.outstanding), l.due_on, badge(l.status),
        el("a", { href: `#loan/${l.id}` }, "View"),
      ]));
    });
}

async function loanDetail(id) {
  const { loan } = await api(`/api/loans/${id}`);
  const setStatus = async (status) => {
    try {
      await api(`/api/loans/${id}/status`, { method: "PATCH", body: { status } });
      toast("Status updated.");
      render();
    } catch (error) {
      toast(error.message, true);
    }
  };
  const addRepayment = () => formDialog("Record repayment", [
    { name: "amount", label: `Amount (outstanding ${money(loan.outstanding)})`, type: "number" },
    { name: "paid_on", label: "Payment date", type: "date", value: today() },
    { name: "note", label: "Note (optional)", required: false },
  ], async (body) => {
    await api(`/api/loans/${id}/repayments`, { method: "POST", body });
    toast("Repayment recorded.");
    render();
  });

  const facts = [
    ["Principal", money(loan.principal)], ["Total repayable", money(loan.total_repayable)],
    ["Repaid", money(loan.amount_repaid)], ["Outstanding", money(loan.outstanding)],
    ["Issued", loan.issued_on], ["Due", loan.due_on],
  ];
  const open = loan.status !== "repaid";
  return [
    el("header", {}, el("h1", {}, `Loan #${loan.id}: ${loan.customer_name}`), badge(loan.status)),
    el("div", { class: "actions" },
      open ? button("Record repayment", addRepayment, "primary") : null,
      open ? button(loan.status === "pending" ? "Mark defaulted" : "Mark pending",
        () => setStatus(loan.status === "pending" ? "defaulted" : "pending")) : null,
      button("Edit loan", () => loanForm(loan, render)),
      button("Delete loan", () => remove("Delete this loan and its repayment history?",
        `/api/loans/${id}`, () => (location.hash = "loans")), "danger")),
    el("div", { class: "stats" }, ...facts.map(([label, value]) =>
      el("div", { class: "card" }, el("span", { class: "muted" }, label), el("b", {}, value)))),
    el("h2", {}, "Repayment history"),
    table(["Date", "Amount", "Note", ""], loan.repayments.map((r) => [
      r.paid_on, money(r.amount), r.note || "-",
      button("Delete", () => remove("Delete this repayment?", `/api/repayments/${r.id}`, render), "danger"),
    ])),
  ];
}

// ---------- Router ----------
let renderCount = 0;
async function render() {
  const current = ++renderCount;
  const [page, id] = (location.hash.slice(1) || "dashboard").split("/");
  const pages = { dashboard, customers: customersPage, loans: loansPage, loan: () => loanDetail(Number(id)) };
  try {
    const nodes = await (pages[page] || dashboard)();
    if (current === renderCount) view.replaceChildren(...nodes.filter(Boolean));
  } catch (error) {
    if (current === renderCount) view.replaceChildren(el("p", { class: "error" }, error.message));
  }
}

window.addEventListener("hashchange", render);
document.getElementById("logout").addEventListener("click", async () => {
  await api("/api/auth/logout", { method: "POST" });
  location.href = "/login";
});

const { user } = await api("/api/auth/me");
document.getElementById("user-name").textContent = user.name;
render();
