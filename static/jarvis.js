(function () {
  "use strict";

  // ── DOM refs ──────────────────────────────────────────────────────────────
  const micBtn      = document.getElementById("mic-btn");
  const micLabel    = document.getElementById("mic-label");
  const statusLine  = document.getElementById("status-line");
  const convLog     = document.getElementById("conv-log");
  const emptyState  = document.getElementById("empty-state");
  const waveform    = document.getElementById("waveform");
  const textForm    = document.getElementById("text-form");
  const textInput   = document.getElementById("text-input");
  const textSend    = document.getElementById("text-send");
  const clearBtn    = document.getElementById("clear-btn");

  // ── State ─────────────────────────────────────────────────────────────────
  let mediaRecorder  = null;
  let audioChunks    = [];
  let isRecording    = false;
  let isProcessing   = false;
  let stream         = null;

  // ── Helpers ───────────────────────────────────────────────────────────────

  function setStatus(text) {
    statusLine.textContent = text;
  }

  function setIdle() {
    isProcessing = false;
    isRecording  = false;
    micBtn.classList.remove("recording", "processing");
    micLabel.textContent = "CLICK TO SPEAK"; // Promenjeno u Click
    waveform.classList.remove("active");
    setStatus("Ready");
    textSend.disabled = false;
  }

  function blobToBase64(blob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onloadend = () => {
        const b64 = reader.result.split(",")[1];
        resolve(b64);
      };
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });
  }

  // Helper za čišćenje i bazično formatiranje trading teksta (uklanjanje **)
  function formatTradingText(text) {
    return text.replace(/\*\*(.*?)\*\*/g, '<strong style="color: #00d4ff;">$1</strong>');
  }

  // ── Conversation log ──────────────────────────────────────────────────────

  function removeEmpty() {
    if (emptyState) emptyState.remove();
  }

  function appendBubble(role, text) {
    removeEmpty();
    const div = document.createElement("div");
    div.className = `bubble ${role}`;
    const label = document.createElement("div");
    label.className = "label";
    label.textContent = role === "user" ? "YOU" : "JARVIS";
    
    const content = document.createElement("div");
    // Koristimo innerHTML da bi prihvatio <strong> tagove za važne trading parametre
    content.innerHTML = formatTradingText(text);
    
    div.appendChild(label);
    div.appendChild(content);
    convLog.appendChild(div);
    convLog.scrollTop = convLog.scrollHeight;
    return div;
  }

  function showTyping() {
    removeEmpty();
    const div = document.createElement("div");
    div.className = "typing";
    div.id = "typing-indicator";
    div.innerHTML = "<span></span><span></span><span></span>";
    convLog.appendChild(div);
    convLog.scrollTop = convLog.scrollHeight;
  }

  function removeTyping() {
    const el = document.getElementById("typing-indicator");
    if (el) el.remove();
  }

  // ── API calls ─────────────────────────────────────────────────────────────

  async function sendAudio(blob) {
    isProcessing = true;
    micBtn.classList.remove("recording");
    micBtn.classList.add("processing");
    micLabel.textContent = "PROCESSING...";
    waveform.classList.remove("active");
    setStatus("Transcribing...");
    textSend.disabled = true;

    let b64;
    try {
      b64 = await blobToBase64(blob);
    } catch (err) {
      setStatus("Failed to encode audio.");
      setIdle();
      return;
    }

    showTyping();
    setStatus("Waiting for JARVIS...");

    try {
      const res = await fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ audio: b64 }),
      });
      const data = await res.json();
      removeTyping();

      if (!res.ok || data.error) {
        setStatus("Error: " + (data.error || res.statusText));
        setIdle();
        return;
      }

      appendBubble("user", data.user);
      appendBubble("assistant", data.assistant);
      setStatus("JARVIS responded.");
    } catch (err) {
      removeTyping();
      setStatus("Network error: " + err.message);
    } finally {
      setIdle();
    }
  }

  async function sendText(message) {
    if (!message.trim()) return;
    appendBubble("user", message);
    showTyping();
    setStatus("Waiting for JARVIS...");
    textSend.disabled = true;

    try {
      const res = await fetch("/text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message }),
      });
      const data = await res.json();
      removeTyping();

      if (!res.ok || data.error) {
        setStatus("Error: " + (data.error || res.statusText));
        return;
      }

      appendBubble("assistant", data.assistant);
      setStatus("JARVIS responded.");
    } catch (err) {
      removeTyping();
      setStatus("Network error: " + err.message);
    } finally {
      textSend.disabled = false;
    }
  }

  // ── Recording logic ───────────────────────────────────────────────────────

  async function startRecording() {
    if (isRecording || isProcessing) return;

    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      setStatus("Microphone access denied.");
      return;
    }

    audioChunks = [];
    const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
      ? "audio/webm;codecs=opus"
      : MediaRecorder.isTypeSupported("audio/webm")
      ? "audio/webm"
      : "";

    const options = mimeType ? { mimeType } : {};
    mediaRecorder = new MediaRecorder(stream, options);

    mediaRecorder.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) audioChunks.push(e.data);
    };

    mediaRecorder.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(audioChunks, { type: mediaRecorder.mimeType || "audio/webm" });
      sendAudio(blob);
    };

    mediaRecorder.start(100);
    isRecording = true;

    micBtn.classList.add("recording");
    micLabel.textContent = "STOP RECORDING"; // Jasan info korisniku
    waveform.classList.add("active");
    setStatus("Listening...");
  }

  function stopRecording() {
    if (!isRecording || !mediaRecorder) return;
    isRecording = false;
    if (mediaRecorder.state !== "inactive") {
      mediaRecorder.stop();
    }
  }

  // ── Mic button events (PROMENJENO NA TOGGLE KLIK) ─────────────────────────

  micBtn.addEventListener("click", (e) => {
    e.preventDefault();
    if (isProcessing) return;
    
    if (!isRecording) {
      startRecording();
    } else {
      stopRecording();
    }
  });

  // Sprečavanje kontekstnog menija
  micBtn.addEventListener("contextmenu", (e) => e.preventDefault());

  // ── Text form ─────────────────────────────────────────────────────────────

  textForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const msg = textInput.value.trim();
    if (!msg) return;
    textInput.value = "";
    sendText(msg);
  });

  // ── Clear button ──────────────────────────────────────────────────────────

  clearBtn.addEventListener("click", async () => {
    try {
      await fetch("/clear", { method: "POST" });
    } catch (_) {}
    convLog.innerHTML = "";
    setStatus("Conversation cleared.");
  });

  // ── Initial status check ──────────────────────────────────────────────────

  (async () => {
    try {
      const res = await fetch("/status");
      const data = await res.json();
      if (data.status === "ready") {
        setStatus("Ready");
        micLabel.textContent = "CLICK TO SPEAK";
      }
    } catch (_) {
      setStatus("Cannot reach server.");
    }
  })();
})();