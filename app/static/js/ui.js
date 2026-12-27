// Small DOM helpers. Text is always inserted as text, never as HTML (prevents XSS).
export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value);
  }
  node.append(...children.filter((child) => child !== null && child !== false));
  return node;
}

export const money = (value) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(value);

export const button = (label, onclick, style = "secondary") =>
  el("button", { type: "button", class: style, onclick }, label);

export const badge = (status) => el("span", { class: `badge ${status}` }, status);

export function table(headings, rows) {
  if (!rows.length) return el("p", { class: "card muted" }, "No records found.");
  return el("div", { class: "card table-wrap" },
    el("table", {},
      el("thead", {}, el("tr", {}, ...headings.map((h) => el("th", {}, h)))),
      el("tbody", {}, ...rows.map((cells) => el("tr", {}, ...cells.map((c) => el("td", {}, c)))))));
}

export function toast(message, isError = false) {
  const box = document.getElementById("toast");
  box.textContent = message;
  box.className = isError ? "show error" : "show";
  clearTimeout(box.timer);
  box.timer = setTimeout(() => (box.className = ""), 4000);
}

// A modal form. `fields` = [{name, label, type, value, options, required}]
export function formDialog(title, fields, onSubmit) {
  const dialog = document.getElementById("dialog");
  const error = el("p", { class: "error", role: "alert" });
  const inputs = fields.map((field) => {
    const attrs = { name: field.name };
    if (field.required !== false) attrs.required = "";
    let input;
    if (field.options) {
      input = el("select", attrs, ...field.options.map(([value, label]) => el("option", { value }, label)));
    } else {
      input = el("input", { ...attrs, type: field.type || "text" });
      if (field.type === "number") Object.assign(input, { step: "0.01", min: "0.01" });
    }
    if (field.value !== undefined) input.value = field.value;
    return el("label", {}, field.label, input);
  });

  const form = el("form", {}, el("h2", {}, title), error, ...inputs,
    el("div", { class: "actions" },
      el("button", { type: "submit" }, "Save"),
      button("Cancel", () => dialog.close())));

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    error.textContent = "";
    try {
      await onSubmit(Object.fromEntries(new FormData(form)));
      dialog.close();
    } catch (problem) {
      error.textContent = problem.message;
    }
  });
  dialog.replaceChildren(form);
  dialog.showModal();
}
