const form = document.getElementById("chat-form");
const input = document.getElementById("question");
const chat = document.getElementById("chat");
const metricsOutput = document.getElementById("metrics-output");

function pushBubble(text, role) {
  const div = document.createElement("div");
  div.className = `bubble ${role}`;
  div.textContent = text;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (!question) return;

  pushBubble(question, "user");
  input.value = "";

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    if (!response.ok) {
      const errorBody = await response.json();
      throw new Error(errorBody.detail || "Failed to fetch answer");
    }

    const data = await response.json();
    const assumptions = data.assumptions?.length ? `\n\nAssumptions:\n- ${data.assumptions.join("\n- ")}` : "";
    const caveats = data.caveats?.length ? `\n\nData caveats:\n- ${data.caveats.join("\n- ")}` : "";

    pushBubble(`${data.answer}${assumptions}${caveats}`, "assistant");
    metricsOutput.textContent = JSON.stringify(data.metrics, null, 2);
  } catch (err) {
    pushBubble(`Error: ${err.message}`, "assistant");
  }
});
