const chatWindow = document.getElementById("chat-window");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");

function addBubble(text, role) {
  const node = document.createElement("div");
  node.className = "bubble " + role;
  node.textContent = text;
  chatWindow.appendChild(node);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

if (chatForm) {
  chatForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = chatInput.value.trim();
    if (!message) return;
    addBubble(message, "user");
    chatInput.value = "";
    const waiting = document.createElement("div");
    waiting.className = "bubble assistant";
    waiting.textContent = "NOVA is thinking…";
    chatWindow.appendChild(waiting);
    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({message})
      });
      const data = await response.json();
      waiting.textContent = data.reply || data.error || "Something went wrong.";
    } catch {
      waiting.textContent = "Could not reach the server. Please try again.";
    }
    chatWindow.scrollTop = chatWindow.scrollHeight;
  });
}

const uploadForm = document.getElementById("upload-form");
if (uploadForm) {
  uploadForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const output = document.getElementById("summary-output");
    const button = uploadForm.querySelector("button");
    button.disabled = true;
    button.textContent = "Summarizing…";
    output.textContent = "NOVA is reading your document. Please wait.";
    try {
      const response = await fetch("/api/documents", {method: "POST", body: new FormData(uploadForm)});
      const data = await response.json();
      output.textContent = data.summary || data.error || "No summary returned.";
    } catch {
      output.textContent = "Upload failed. Check your connection and try again.";
    } finally {
      button.disabled = false;
      button.textContent = "Summarize document";
    }
  });
}
