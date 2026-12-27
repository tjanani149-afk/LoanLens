import { api } from "./api.js";

const form = document.getElementById("auth-form");
const message = document.getElementById("message");
let registering = false;

document.getElementById("toggle").addEventListener("click", (event) => {
  registering = !registering;
  document.getElementById("name-field").hidden = !registering;
  document.getElementById("submit").textContent = registering ? "Register" : "Log in";
  event.target.textContent = registering ? "I already have an account" : "Create an account";
  message.textContent = "";
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  message.textContent = "";
  try {
    await api(registering ? "/api/auth/register" : "/api/auth/login", {
      method: "POST",
      body: Object.fromEntries(new FormData(form)),
    });
    location.href = "/";
  } catch (error) {
    message.textContent = error.message;
  }
});
