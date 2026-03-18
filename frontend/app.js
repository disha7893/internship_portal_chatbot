const messagesEl = document.getElementById("messages");
const formEl = document.getElementById("chatForm");
const inputEl = document.getElementById("messageInput");
const statusLineEl = document.getElementById("statusLine");
const healthBoxEl = document.getElementById("healthBox");
const template = document.getElementById("messageTemplate");

const newChatBtn = document.getElementById("newChatBtn");
const loadFaqBtn = document.getElementById("loadFaqBtn");
const chips = Array.from(document.querySelectorAll(".chip"));

let sessionId = localStorage.getItem("crelon_session_id") || null;

function appendMessage(role, text, meta = "") {
  const node = template.content.firstElementChild.cloneNode(true);
  node.classList.add(role);
  node.querySelector(".meta").textContent = meta || (role === "user" ? "You" : "Assistant");
  node.querySelector(".bubble").textContent = text;
  messagesEl.appendChild(node);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

async function checkHealth() {
  try {
    const res = await fetch("/health");
    const data = await res.json();
    if (data.db === "ok") {
      healthBoxEl.textContent = "Backend healthy and schema ready.";
      healthBoxEl.className = "ok";
    } else {
      healthBoxEl.textContent = `Backend running, missing tables: ${data.missing_tables?.join(", ") || "unknown"}`;
      healthBoxEl.className = "err";
    }
  } catch {
    healthBoxEl.textContent = "Unable to reach backend.";
    healthBoxEl.className = "err";
  }
}

async function sendChat(message) {
  appendMessage("user", message);
  statusLineEl.textContent = "Assistant is thinking...";

  try {
    const res = await fetch("/chat/message", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, session_id: sessionId, user_id: 1 }),
    });

    const data = await res.json();
    if (!res.ok) {
      appendMessage("bot", data.error || "Request failed", "Error");
      statusLineEl.textContent = "Request failed. Try again.";
      return;
    }

    sessionId = data.session_id;
    localStorage.setItem("crelon_session_id", sessionId);
    appendMessage("bot", data.response, `Intent: ${data.intent || "unknown"}`);
    statusLineEl.textContent = "Ready to help students and startups.";
  } catch {
    appendMessage("bot", "Network issue. Please check backend and try again.", "Error");
    statusLineEl.textContent = "Network issue.";
  }
}

async function loadFaqs() {
  try {
    const res = await fetch("/faqs");
    const data = await res.json();
    const faqs = (data.faqs || []).slice(0, 8);
    if (!faqs.length) {
      appendMessage("bot", "No FAQs found.", "FAQs");
      return;
    }
    const text = faqs.map((f, i) => `${i + 1}. ${f.question}`).join("\n");
    appendMessage("bot", `Top FAQs:\n${text}`, "FAQs");
  } catch {
    appendMessage("bot", "Could not load FAQs right now.", "Error");
  }
}

formEl.addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = inputEl.value.trim();
  if (!message) return;
  inputEl.value = "";
  await sendChat(message);
});

newChatBtn.addEventListener("click", () => {
  sessionId = null;
  localStorage.removeItem("crelon_session_id");
  messagesEl.innerHTML = "";
  appendMessage("bot", "New chat started. Ask me about internships, skills, FAQs, or startup matching.", "Assistant");
});

loadFaqBtn.addEventListener("click", loadFaqs);

chips.forEach((chip) => {
  chip.addEventListener("click", async () => {
    const msg = chip.dataset.message;
    if (!msg) return;
    await sendChat(msg);
  });
});

appendMessage("bot", "Hi! I am your Crelon Internship Assistant. Use quick actions or type your query.", "Assistant");
checkHealth();
