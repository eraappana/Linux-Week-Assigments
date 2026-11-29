const form = document.querySelector("#chat-form");
const conversation = document.querySelector("#messages");
const field = document.querySelector("#message");
const button = form.querySelector("button");
const status = document.querySelector("#status");

function addMessage(role, text) {
  const item = document.createElement("li");
  const name = document.createElement("strong");
  name.textContent = role === "user" ? "You" : "JobBot";
  const content = document.createTextNode("\n" + text);
  item.append(name, content);
  conversation.append(item);
  return content;
}

async function loadHistory() {
  const response = await fetch(form.dataset.history);
  if (!response.ok) throw new Error("Conversation history is unavailable.");
  const history = await response.json();
  conversation.replaceChildren();
  for (const entry of history) addMessage(entry.role, entry.content);
}

async function readReply(response, content) {
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let pending = "";
  let completed = false;
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      pending += value;
      const lines = pending.split("\n");
      pending = lines.pop();
      for (const line of lines) {
        const event = JSON.parse(line);
        if (event.error) throw new Error(event.error);
        if (event.token) content.appendData(event.token);
        if (event.done) completed = true;
      }
    }
    if (!completed) throw new Error("The connection ended before the reply completed.");
  } finally {
    await reader.cancel();
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = field.value.trim();
  if (!message || button.disabled) return;
  button.disabled = true;
  status.textContent = "Waiting for the model…";
  try {
    const response = await fetch(form.dataset.chat, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    if (!response.ok) throw new Error("Could not send your message.");
    addMessage("user", message);
    await readReply(response, addMessage("assistant", ""));
    field.value = "";
    status.textContent = "Reply saved.";
  } catch (error) {
    status.textContent = error.message;
    try {
      await loadHistory();
    } catch {
      status.textContent += " Reload to restore the conversation.";
    }
  } finally {
    button.disabled = false;
    field.focus();
  }
});

loadHistory().catch((error) => {
  status.textContent = error.message;
}).finally(() => {
  button.disabled = false;
});
