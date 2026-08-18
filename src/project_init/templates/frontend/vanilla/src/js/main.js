import { greeting } from "./greeting.js";

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("greeting").textContent = greeting();
});