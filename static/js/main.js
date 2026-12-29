document.addEventListener("DOMContentLoaded", () => {
  // Mobile Sidebar Toggle
  const sidebar = document.getElementById("appSidebar");
  const sidebarToggleBtn = document.getElementById("sidebarToggleBtn");
  if (sidebar && sidebarToggleBtn) {
    sidebarToggleBtn.addEventListener("click", () => sidebar.classList.toggle("open"));
  }

  // -------------------------------------------------------------------------
  // Global UI Animation Toggle (persisted)
  // -------------------------------------------------------------------------
  const animToggleBtn = document.getElementById("animToggleBtn");
  const applyAnimPref = (enabled) => {
    document.body.classList.toggle("no-anim", !enabled);
    if (animToggleBtn) {
      animToggleBtn.textContent = enabled ? "✨ Animations: ON" : "✨ Animations: OFF";
    }
  };
  let animEnabled = localStorage.getItem("cg_anim") !== "off";
  applyAnimPref(animEnabled);
  if (animToggleBtn) {
    animToggleBtn.addEventListener("click", () => {
      animEnabled = !animEnabled;
      localStorage.setItem("cg_anim", animEnabled ? "on" : "off");
      applyAnimPref(animEnabled);
    });
  }

  // -------------------------------------------------------------------------
  // Scanner Mode Switcher, Upload Preview, Leaf Cropper & USB Mobile Camera
  // -------------------------------------------------------------------------
  const dropZone = document.getElementById("dropZone");
  const leafInput = document.getElementById("leafInput");
  const dropPlaceholder = document.getElementById("dropPlaceholder");
  const previewBox = document.getElementById("previewBox");
  const previewImg = document.getElementById("previewImg");
  const previewName = document.getElementById("previewName");
  const clearBtn = document.getElementById("clearBtn");
  const uploadForm = document.getElementById("uploadForm");
  const submitBtn = document.getElementById("submitBtn");
  const scanOverlay = document.getElementById("scanLoadingOverlay");

  const cropperPanel = document.getElementById("cropperPanel");
  const cropCanvas = document.getElementById("cropCanvas");
  const applyCropBtn = document.getElementById("applyCropBtn");
  const resetCropBtn = document.getElementById("resetCropBtn");
  const cropStatus = document.getElementById("cropStatus");

  let originalFile = null;
  let loadedImg = null;
  let selection = null;
  let isDragging = false;
  let startPt = null;

  function drawCropCanvas() {
    if (!cropCanvas || !loadedImg) return;
    const ctx = cropCanvas.getContext("2d");
    ctx.clearRect(0, 0, cropCanvas.width, cropCanvas.height);
    ctx.drawImage(loadedImg, 0, 0, cropCanvas.width, cropCanvas.height);
    if (selection && Math.abs(selection.w) > 8 && Math.abs(selection.h) > 8) {
      ctx.fillStyle = "rgba(0, 0, 0, 0.35)";
      ctx.fillRect(0, 0, cropCanvas.width, cropCanvas.height);
      const x = selection.w >= 0 ? selection.x : selection.x + selection.w;
      const y = selection.h >= 0 ? selection.y : selection.y + selection.h;
      const w = Math.abs(selection.w);
      const h = Math.abs(selection.h);
      ctx.drawImage(
        loadedImg,
        (x / cropCanvas.width) * loadedImg.naturalWidth,
        (y / cropCanvas.height) * loadedImg.naturalHeight,
        (w / cropCanvas.width) * loadedImg.naturalWidth,
        (h / cropCanvas.height) * loadedImg.naturalHeight,
        x, y, w, h
      );
      ctx.strokeStyle = "#22c55e";
      ctx.lineWidth = 2;
      ctx.strokeRect(x, y, w, h);
    }
  }

  function loadImageForPreviewAndCropper(file, keepOriginal = true) {
    if (!file) return;
    if (keepOriginal) originalFile = file;
    const reader = new FileReader();
    reader.onload = (e) => {
      if (previewImg) previewImg.src = e.target.result;
      if (previewName) previewName.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
      if (dropPlaceholder) dropPlaceholder.classList.add("hidden");
      if (previewBox) previewBox.classList.remove("hidden");

      if (cropperPanel && cropCanvas && keepOriginal) {
        const img = new Image();
        img.onload = () => {
          loadedImg = img;
          const maxW = 420;
          const scale = Math.min(1, maxW / img.naturalWidth);
          cropCanvas.width = Math.round(img.naturalWidth * scale);
          cropCanvas.height = Math.round(img.naturalHeight * scale);
          selection = null;
          if (cropStatus) cropStatus.textContent = "";
          cropperPanel.classList.remove("hidden");
          drawCropCanvas();
        };
        img.src = e.target.result;
      }
    };
    reader.readAsDataURL(file);
  }

  function attachFileToScanner(file) {
    if (!leafInput || !file) return;
    const dt = new DataTransfer();
    dt.items.add(file);
    leafInput.files = dt.files;
    loadImageForPreviewAndCropper(file, true);
  }

  if (cropCanvas) {
    const getPos = (evt) => {
      const rect = cropCanvas.getBoundingClientRect();
      return {
        x: (evt.clientX - rect.left) * (cropCanvas.width / rect.width),
        y: (evt.clientY - rect.top) * (cropCanvas.height / rect.height),
      };
    };
    cropCanvas.addEventListener("mousedown", (e) => {
      isDragging = true;
      startPt = getPos(e);
      selection = { x: startPt.x, y: startPt.y, w: 0, h: 0 };
      drawCropCanvas();
    });
    window.addEventListener("mousemove", (e) => {
      if (!isDragging || !startPt) return;
      const pt = getPos(e);
      selection.w = pt.x - startPt.x;
      selection.h = pt.y - startPt.y;
      drawCropCanvas();
    });
    window.addEventListener("mouseup", () => { isDragging = false; });
  }

  if (applyCropBtn && cropCanvas && leafInput) {
    applyCropBtn.addEventListener("click", () => {
      if (!loadedImg || !selection || Math.abs(selection.w) < 15 || Math.abs(selection.h) < 15) {
        if (cropStatus) cropStatus.textContent = "Drag a box over the leaf first.";
        return;
      }
      const x = selection.w >= 0 ? selection.x : selection.x + selection.w;
      const y = selection.h >= 0 ? selection.y : selection.y + selection.h;
      const w = Math.abs(selection.w);
      const h = Math.abs(selection.h);

      const outCanvas = document.createElement("canvas");
      outCanvas.width = Math.max(64, Math.round((w / cropCanvas.width) * loadedImg.naturalWidth));
      outCanvas.height = Math.max(64, Math.round((h / cropCanvas.height) * loadedImg.naturalHeight));
      outCanvas.getContext("2d").drawImage(
        loadedImg,
        (x / cropCanvas.width) * loadedImg.naturalWidth,
        (y / cropCanvas.height) * loadedImg.naturalHeight,
        (w / cropCanvas.width) * loadedImg.naturalWidth,
        (h / cropCanvas.height) * loadedImg.naturalHeight,
        0, 0, outCanvas.width, outCanvas.height
      );

      outCanvas.toBlob((blob) => {
        if (!blob) return;
        const croppedFile = new File([blob], "cropped_leaf.jpg", { type: "image/jpeg" });
        const dt = new DataTransfer();
        dt.items.add(croppedFile);
        leafInput.files = dt.files;
        loadImageForPreviewAndCropper(croppedFile, false);
        if (cropStatus) cropStatus.textContent = `Leaf crop applied (${outCanvas.width}x${outCanvas.height}px)`;
      }, "image/jpeg", 0.94);
    });
  }

  if (resetCropBtn && leafInput) {
    resetCropBtn.addEventListener("click", () => {
      if (!originalFile) return;
      attachFileToScanner(originalFile);
      if (cropStatus) cropStatus.textContent = "Reset to full image.";
    });
  }

  if (leafInput && dropZone) {
    leafInput.addEventListener("change", () => {
      if (leafInput.files && leafInput.files[0]) loadImageForPreviewAndCropper(leafInput.files[0], true);
    });
    dropZone.addEventListener("dragover", (e) => { e.preventDefault(); dropZone.classList.add("dragover"); });
    dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
    dropZone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropZone.classList.remove("dragover");
      if (e.dataTransfer.files && e.dataTransfer.files[0]) attachFileToScanner(e.dataTransfer.files[0]);
    });
  }

  if (clearBtn && leafInput) {
    clearBtn.addEventListener("click", () => {
      leafInput.value = "";
      originalFile = null;
      loadedImg = null;
      selection = null;
      if (previewImg) previewImg.src = "";
      if (previewName) previewName.textContent = "";
      if (previewBox) previewBox.classList.add("hidden");
      if (dropPlaceholder) dropPlaceholder.classList.remove("hidden");
      if (cropperPanel) cropperPanel.classList.add("hidden");
    });
  }

  if (uploadForm && submitBtn) {
    uploadForm.addEventListener("submit", () => {
      if (leafInput && leafInput.files && leafInput.files.length > 0) {
        submitBtn.textContent = "Analyzing Leaf...";
        if (scanOverlay) scanOverlay.classList.remove("hidden");
      }
    });
  }
  window.addEventListener("pageshow", () => {
    if (scanOverlay) scanOverlay.classList.add("hidden");
  });

  // Async AI Vision Second-Opinion on /scan/<id>
  const asyncAiBox = document.getElementById("asyncAiVisionBox");
  if (asyncAiBox && asyncAiBox.dataset.endpoint) {
    fetch(asyncAiBox.dataset.endpoint, { method: "POST" })
      .then((r) => r.json())
      .then((ai) => {
        const dots = document.getElementById("asyncAiDots");
        const heading = document.getElementById("asyncAiHeading");
        const body = document.getElementById("asyncAiBody");
        if (dots) dots.remove();
        if (!ai || !ai.available) {
          if (heading) heading.textContent = "AI Vision Second-Opinion Unavailable";
          if (body) body.textContent = (ai && ai.reason) || "Local CNN diagnosis and curated medicine guidance above remain active.";
          return;
        }
        if (heading) heading.textContent = `AI Verification: ${ai.suggested_crop || ""} — ${ai.suggested_disease || ""}`;
        let html = "";
        if (ai.is_supported_leaf === false) {
          html += `<div class="alert alert-warning"><strong>Unsupported Leaf Notice:</strong> AI Vision noticed this photo may not be one of the 14 supported crop leaves or is unclear.</div>`;
        }
        if (ai.visual_assessment) html += `<p><strong>Visual Assessment:</strong> ${formatSafeMarkdown(ai.visual_assessment)}</p>`;
        if (ai.medicine_guidance) html += `<p><strong>Recommended Medicine / Control Summary:</strong> ${formatSafeMarkdown(ai.medicine_guidance)}</p>`;
        if (Array.isArray(ai.further_steps) && ai.further_steps.length) {
          html += `<div><strong>What To Do Further:</strong><ol class="steps-ol">` +
            ai.further_steps.map((s) => `<li>${formatSafeMarkdown(s)}</li>`).join("") + `</ol></div>`;
        }
        if (body) {
          body.className = "";
          body.innerHTML = html;
        }
      })
      .catch(() => {
        const dots = document.getElementById("asyncAiDots");
        const heading = document.getElementById("asyncAiHeading");
        const body = document.getElementById("asyncAiBody");
        if (dots) dots.remove();
        if (heading) heading.textContent = "AI Vision Second-Opinion Unavailable";
        if (body) body.textContent = "Using local EfficientNet-B0 diagnosis and curated medicine guidance above.";
      });
  }

  // USB / Mobile Camera Scanner Mode
  const usbPanel = document.getElementById("usbScannerPanel");
  const modeTabs = document.querySelectorAll(".mode-tab");
  const detectCamBtn = document.getElementById("detectCamBtn");
  const startCamBtn = document.getElementById("startCamBtn");
  const stopCamBtn = document.getElementById("stopCamBtn");
  const captureCamBtn = document.getElementById("captureCamBtn");
  const usbCameraSelect = document.getElementById("usbCameraSelect");
  const usbVideoWrap = document.getElementById("usbVideoWrap");
  const usbVideo = document.getElementById("usbVideo");
  const usbCamStatus = document.getElementById("usbCamStatus");
  const browseUsbBtn = document.getElementById("browseUsbBtn");
  const adbPullBtn = document.getElementById("adbPullBtn");
  const usbPullStatus = document.getElementById("usbPullStatus");
  let activeStream = null;

  function stopCameraStream() {
    if (activeStream) {
      activeStream.getTracks().forEach((t) => t.stop());
      activeStream = null;
    }
    if (usbVideo) usbVideo.srcObject = null;
    if (usbVideoWrap) usbVideoWrap.classList.add("hidden");
  }

  modeTabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      modeTabs.forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      if (usbPanel) {
        const isUsb = tab.dataset.mode === "usb";
        usbPanel.classList.toggle("hidden", !isUsb);
        if (!isUsb) stopCameraStream();
      }
    });
  });

  async function populateCameras() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) {
      if (usbCamStatus) usbCamStatus.textContent = "Browser camera access requires localhost or HTTPS.";
      return;
    }
    try {
      // Request temporary access so camera labels (DroidCam, USB Camera, etc.) appear
      const temp = await navigator.mediaDevices.getUserMedia({ video: true });
      temp.getTracks().forEach((t) => t.stop());
      const devices = await navigator.mediaDevices.enumerateDevices();
      const cams = devices.filter((d) => d.kind === "videoinput");
      if (usbCameraSelect) {
        usbCameraSelect.innerHTML = "";
        cams.forEach((cam, idx) => {
          const opt = document.createElement("option");
          opt.value = cam.deviceId;
          opt.textContent = cam.label || `Camera ${idx + 1}`;
          usbCameraSelect.appendChild(opt);
        });
      }
      if (usbCamStatus) {
        usbCamStatus.textContent = cams.length
          ? `Found ${cams.length} camera(s). Select your USB / Mobile camera and click Start Camera.`
          : "No USB/webcam detected. Connect phone camera app or browse USB storage below.";
      }
    } catch (err) {
      if (usbCamStatus) usbCamStatus.textContent = `Camera permission denied or unavailable (${err.message}).`;
    }
  }

  if (detectCamBtn) detectCamBtn.addEventListener("click", populateCameras);

  if (startCamBtn && usbVideo) {
    startCamBtn.addEventListener("click", async () => {
      stopCameraStream();
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        if (usbCamStatus) usbCamStatus.textContent = "Camera API not available in this browser context.";
        return;
      }
      const devId = usbCameraSelect ? usbCameraSelect.value : "";
      const constraints = devId
        ? { video: { deviceId: { exact: devId }, width: { ideal: 1280 }, height: { ideal: 720 } } }
        : { video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 720 } } };
      try {
        activeStream = await navigator.mediaDevices.getUserMedia(constraints);
        usbVideo.srcObject = activeStream;
        if (usbVideoWrap) usbVideoWrap.classList.remove("hidden");
        if (usbCamStatus) usbCamStatus.textContent = "Live camera active — aim at a single leaf and click Capture Leaf Photo.";
      } catch (err) {
        if (usbCamStatus) usbCamStatus.textContent = `Could not start camera: ${err.message}`;
      }
    });
  }

  if (stopCamBtn) stopCamBtn.addEventListener("click", stopCameraStream);

  if (captureCamBtn && usbVideo) {
    captureCamBtn.addEventListener("click", () => {
      if (!activeStream || !usbVideo.videoWidth) return;
      const snap = document.createElement("canvas");
      snap.width = usbVideo.videoWidth;
      snap.height = usbVideo.videoHeight;
      snap.getContext("2d").drawImage(usbVideo, 0, 0);
      snap.toBlob((blob) => {
        if (!blob) return;
        const captured = new File([blob], `usb_mobile_leaf_${Date.now()}.jpg`, { type: "image/jpeg" });
        attachFileToScanner(captured);
        stopCameraStream();
        if (usbCamStatus) usbCamStatus.textContent = "Captured! Crop the leaf below if needed and click Analyze Leaf.";
      }, "image/jpeg", 0.94);
    });
  }

  if (browseUsbBtn && leafInput) {
    browseUsbBtn.addEventListener("click", () => leafInput.click());
  }

  if (adbPullBtn) {
    adbPullBtn.addEventListener("click", async () => {
      if (usbPullStatus) usbPullStatus.textContent = "Checking USB-connected Android phone...";
      try {
        const res = await fetch(adbPullBtn.dataset.endpoint);
        const data = await res.json();
        if (!res.ok || !data.ok) {
          if (usbPullStatus) usbPullStatus.textContent = data.error || "No USB phone photo found.";
          return;
        }
        const blobRes = await fetch(data.data_url);
        const blob = await blobRes.blob();
        const file = new File([blob], data.filename || "usb_phone_leaf.jpg", { type: "image/jpeg" });
        attachFileToScanner(file);
        if (usbPullStatus) usbPullStatus.textContent = `Loaded '${file.name}' from USB phone!`;
      } catch (_e) {
        if (usbPullStatus) usbPullStatus.textContent = "Unable to read from USB phone.";
      }
    });
  }

  // -------------------------------------------------------------------------
  // Wispr Flow-Style Voice Toggle (Tap ON to speak -> Tap OFF to auto-send)
  // -------------------------------------------------------------------------
  const voiceBar = document.getElementById("voiceBar");
  const voiceStateText = document.getElementById("voiceStateText");
  const autoVoiceToggle = document.getElementById("autoVoiceToggle");
  const stopSpeakBtn = document.getElementById("stopSpeakBtn");
  const wisprToggleBtn = document.getElementById("wisprToggleBtn");
  const wisprBtnText = document.getElementById("wisprBtnText");

  let autoVoice = localStorage.getItem("cg_autovoice") === "on";
  const updateAutoVoiceUI = () => {
    if (!autoVoiceToggle) return;
    autoVoiceToggle.classList.toggle("active", autoVoice);
    autoVoiceToggle.textContent = autoVoice ? "🔊 Voice Reply: ON" : "🔇 Voice Reply";
    autoVoiceToggle.setAttribute("aria-pressed", autoVoice ? "true" : "false");
  };
  updateAutoVoiceUI();
  if (autoVoiceToggle) {
    autoVoiceToggle.addEventListener("click", () => {
      autoVoice = !autoVoice;
      localStorage.setItem("cg_autovoice", autoVoice ? "on" : "off");
      updateAutoVoiceUI();
    });
  }

  function setVoiceState(mode, label) {
    if (voiceBar) {
      voiceBar.classList.remove("is-listening", "is-speaking");
      if (mode === "listening") voiceBar.classList.add("is-listening");
      if (mode === "speaking") voiceBar.classList.add("is-speaking");
    }
    if (voiceStateText) {
      if (label) {
        voiceStateText.textContent = label;
        voiceStateText.classList.remove("hidden");
      } else {
        voiceStateText.classList.add("hidden");
      }
    }
    if (stopSpeakBtn) stopSpeakBtn.classList.toggle("hidden", mode !== "speaking");
  }

  function speakText(text, langPref) {
    if (!("speechSynthesis" in window) || !text) return;
    window.speechSynthesis.cancel();
    const clean = text.replace(/[*#_`]/g, "").replace(/\s+/g, " ").trim().slice(0, 1800);
    const utter = new SpeechSynthesisUtterance(clean);
    const hasKannada = /[\u0C80-\u0CFF]/.test(clean);
    utter.lang = (langPref === "Kannada" || hasKannada) ? "kn-IN" : "en-IN";
    utter.rate = 0.96;
    utter.onstart = () => setVoiceState("speaking", "Speaking reply...");
    utter.onend = () => setVoiceState("idle", "");
    utter.onerror = () => setVoiceState("idle", "");
    setVoiceState("speaking", "Speaking reply...");
    window.speechSynthesis.speak(utter);
  }

  if (stopSpeakBtn && "speechSynthesis" in window) {
    stopSpeakBtn.addEventListener("click", () => {
      window.speechSynthesis.cancel();
      setVoiceState("idle", "");
    });
  }

  function formatSafeMarkdown(raw) {
    const div = document.createElement("div");
    div.textContent = raw || "";
    let html = div.innerHTML;
    html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    const lines = html.split(/\r?\n/);
    let out = "";
    let inList = false;
    lines.forEach((line) => {
      const trimmed = line.trim();
      if (/^([•\-\*]|\d+\.)\s+/.test(trimmed)) {
        if (!inList) { out += "<ul>"; inList = true; }
        out += `<li>${trimmed.replace(/^([•\-\*]|\d+\.)\s+/, "")}</li>`;
      } else {
        if (inList) { out += "</ul>"; inList = false; }
        if (trimmed) out += `<p>${trimmed}</p>`;
      }
    });
    if (inList) out += "</ul>";
    return out || html;
  }

  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const chatLog = document.getElementById("chatLog");
  const chatSendBtn = document.getElementById("chatSendBtn");
  const activeLang = (chatForm && chatForm.dataset.lang) || (voiceBar && voiceBar.dataset.lang) || "English";

  // Format existing server-rendered bubbles & add Listen mini button
  if (chatLog) {
    chatLog.querySelectorAll(".chat-assistant .chat-text").forEach((el) => {
      const raw = el.dataset.raw || el.textContent;
      el.innerHTML = formatSafeMarkdown(raw);
      const bubble = el.closest(".chat-bubble");
      if (bubble && !bubble.querySelector(".chat-speak-mini")) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "chat-speak-mini";
        btn.textContent = "🔊 Listen";
        btn.addEventListener("click", () => speakText(raw, activeLang));
        bubble.appendChild(btn);
      }
    });
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  document.querySelectorAll(".prompt-pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (chatInput && !chatInput.disabled) {
        const promptText = (btn.dataset.prompt || "").trim();
        if (promptText) {
          sendChatMessage(promptText);
        }
      }
    });
  });

  async function sendChatMessage(rawMsg) {
    const msg = (rawMsg || "").trim();
    if (!msg || !chatForm || !chatLog) return;

    const emptyNote = document.getElementById("chatEmpty");
    if (emptyNote) emptyNote.remove();

    const userBubble = document.createElement("div");
    userBubble.className = "chat-bubble chat-user";
    userBubble.innerHTML = `<span class="chat-role">You</span><div class="chat-text"></div>`;
    userBubble.querySelector(".chat-text").textContent = msg;
    chatLog.appendChild(userBubble);

    const typingBubble = document.createElement("div");
    typingBubble.className = "chat-bubble chat-assistant";
    typingBubble.innerHTML = `<span class="chat-role">CropGuard AI</span><div class="typing-dots"><span></span><span></span><span></span></div>`;
    chatLog.appendChild(typingBubble);
    chatLog.scrollTop = chatLog.scrollHeight;

    if (chatInput) chatInput.value = "";
    const origLabel = (chatSendBtn && (chatSendBtn.dataset.label || chatSendBtn.textContent)) || "Send";
    if (chatSendBtn) {
      chatSendBtn.disabled = true;
      chatSendBtn.textContent = "...";
    }

    try {
      const resp = await fetch(chatForm.dataset.endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify({ message: msg }),
      });
      typingBubble.remove();

      const ctype = resp.headers.get("content-type") || "";
      if (!ctype.includes("application/json")) {
        throw new Error("Session expired or unexpected response. Please refresh the page.");
      }
      const data = await resp.json();
      const replyText = data.answer || data.error || "Unable to respond.";

      const botBubble = document.createElement("div");
      botBubble.className = "chat-bubble chat-assistant";
      botBubble.innerHTML = `<span class="chat-role">CropGuard AI</span><div class="chat-text"></div>`;
      botBubble.querySelector(".chat-text").innerHTML = formatSafeMarkdown(replyText);

      const listenBtn = document.createElement("button");
      listenBtn.type = "button";
      listenBtn.className = "chat-speak-mini";
      listenBtn.textContent = "🔊 Listen";
      listenBtn.addEventListener("click", () => speakText(replyText, activeLang));
      botBubble.appendChild(listenBtn);

      chatLog.appendChild(botBubble);
      chatLog.scrollTop = chatLog.scrollHeight;

      if (autoVoice && data.answer) {
        speakText(data.answer, activeLang);
      }
    } catch (err) {
      typingBubble.remove();
      const errBubble = document.createElement("div");
      errBubble.className = "chat-bubble chat-assistant";
      errBubble.textContent = err.message || "Unable to reach AI Agronomist right now.";
      chatLog.appendChild(errBubble);
    } finally {
      if (chatSendBtn) {
        chatSendBtn.disabled = false;
        chatSendBtn.textContent = origLabel;
      }
    }
  }

  if (chatForm && chatInput && chatLog) {
    chatForm.addEventListener("submit", (e) => {
      e.preventDefault();
      sendChatMessage(chatInput.value);
    });
  }

  // Wispr Flow Toggle Recording: Click ON to speak continuously -> Click OFF to stop & auto-send prompt
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  let activeRec = null;
  let isRecordingVoice = false;
  let capturedTranscript = "";
  let interimTranscript = "";
  let shouldSendOnStop = false;
  let stopSafetyTimer = null;

  const updateWisprUI = (recording) => {
    if (!wisprToggleBtn) return;
    wisprToggleBtn.classList.toggle("is-recording", recording);
    wisprToggleBtn.setAttribute("aria-pressed", recording ? "true" : "false");
    if (wisprBtnText) {
      wisprBtnText.textContent = recording ? "⏹ Listening... Tap to Send" : "🎙 Tap to Speak";
    }
  };

  function finalizeVoiceAndSend() {
    if (stopSafetyTimer) { clearTimeout(stopSafetyTimer); stopSafetyTimer = null; }
    const finalText = (chatInput.value || capturedTranscript || interimTranscript).trim();
    const autoSend = shouldSendOnStop;
    isRecordingVoice = false;
    activeRec = null;
    shouldSendOnStop = false;
    updateWisprUI(false);

    if (autoSend && finalText) {
      setVoiceState("idle", "");
      sendChatMessage(finalText);
    } else if (finalText) {
      setVoiceState("idle", "Recorded — edit or press Send.");
    } else {
      setVoiceState("idle", "");
    }
  }

  if (wisprToggleBtn && chatInput && chatForm) {
    wisprToggleBtn.addEventListener("click", () => {
      if (!SpeechRec) {
        setVoiceState("idle", "Voice dictation requires Google Chrome or Microsoft Edge.");
        return;
      }

      if (isRecordingVoice && activeRec) {
        shouldSendOnStop = true;
        isRecordingVoice = false;
        updateWisprUI(false);
        try {
          activeRec.stop();
        } catch (_e) {}
        // Safety fallback if browser delays firing onend after stop()
        stopSafetyTimer = setTimeout(finalizeVoiceAndSend, 500);
        return;
      }

      capturedTranscript = "";
      interimTranscript = "";
      shouldSendOnStop = false;
      const rec = new SpeechRec();
      rec.lang = activeLang === "Kannada" ? "kn-IN" : "en-IN";
      rec.continuous = true;
      rec.interimResults = true;

      rec.onstart = () => {
        isRecordingVoice = true;
        activeRec = rec;
        updateWisprUI(true);
        setVoiceState("listening", `🎙 Listening (${rec.lang})... Speak now, tap toggle again to send.`);
      };

      rec.onresult = (evt) => {
        let finals = "";
        let interims = "";
        for (let i = 0; i < evt.results.length; i++) {
          const piece = evt.results[i][0].transcript;
          if (evt.results[i].isFinal) {
            finals += piece + " ";
          } else {
            interims += piece;
          }
        }
        capturedTranscript = finals.trim();
        interimTranscript = interims.trim();
        const combined = [capturedTranscript, interimTranscript].filter(Boolean).join(" ").trim();
        chatInput.value = combined;
        setVoiceState("listening", combined ? `🎙 "${combined}"` : `🎙 Listening (${rec.lang})...`);
      };

      rec.onerror = (evt) => {
        isRecordingVoice = false;
        activeRec = null;
        shouldSendOnStop = false;
        updateWisprUI(false);
        setVoiceState("idle", `Mic error: ${evt.error}. Allow microphone permission in browser.`);
      };

      rec.onend = finalizeVoiceAndSend;

      try {
        rec.start();
      } catch (err) {
        setVoiceState("idle", `Could not start mic: ${err.message}`);
      }
    });
  }

  // Voice Read-Aloud on Scan Report
  const speakBtn = document.getElementById("speakReportBtn");
  const reportEl = document.getElementById("diagnosisReportText");
  if (speakBtn && reportEl && "speechSynthesis" in window) {
    speakBtn.addEventListener("click", () => {
      if (window.speechSynthesis.speaking) {
        window.speechSynthesis.cancel();
        speakBtn.textContent = "🔊 Listen / ಕೇಳಿ";
        setVoiceState("idle", "Voice Assistant Ready");
        return;
      }
      const text = reportEl.innerText.replace(/\s+/g, " ").trim().slice(0, 1800);
      speakText(text, speakBtn.dataset.lang || "English");
      speakBtn.textContent = "⏹ Stop Audio";
    });
  }

  // -------------------------------------------------------------------------
  // Filters & Farmer Toolkit Calculators
  // -------------------------------------------------------------------------
  const metricsSearch = document.getElementById("metricsSearch");
  const metricsTable = document.getElementById("metricsTable");
  if (metricsSearch && metricsTable) {
    metricsSearch.addEventListener("input", () => {
      const q = metricsSearch.value.trim().toLowerCase();
      metricsTable.querySelectorAll("tbody tr").forEach((row) => {
        row.style.display = row.textContent.toLowerCase().includes(q) ? "" : "none";
      });
    });
  }

  const kbSearch = document.getElementById("kbSearch");
  const kbCropFilter = document.getElementById("kbCropFilter");
  const kbGrid = document.getElementById("kbGrid");
  if (kbGrid && (kbSearch || kbCropFilter)) {
    const applyKbFilter = () => {
      const q = kbSearch ? kbSearch.value.trim().toLowerCase() : "";
      const crop = kbCropFilter ? kbCropFilter.value : "";
      kbGrid.querySelectorAll(".kb-card").forEach((card) => {
        const matchesCrop = !crop || card.dataset.crop === crop;
        const matchesQuery = !q || (card.dataset.search || "").includes(q);
        card.style.display = matchesCrop && matchesQuery ? "" : "none";
      });
    };
    if (kbSearch) kbSearch.addEventListener("input", applyKbFilter);
    if (kbCropFilter) kbCropFilter.addEventListener("change", applyKbFilter);
  }

  const calcRate = document.getElementById("calcRate");
  const calcUnit = document.getElementById("calcUnit");
  const calcTank = document.getElementById("calcTank");
  const calcCount = document.getElementById("calcCount");
  if (calcRate && calcUnit && calcTank && calcCount) {
    const updateTankCalc = () => {
      const rate = Math.max(0, parseFloat(calcRate.value) || 0);
      const tank = Math.max(1, parseFloat(calcTank.value) || 16);
      const count = Math.max(1, parseInt(calcCount.value, 10) || 1);
      const unit = calcUnit.value;
      document.getElementById("calcPerTank").textContent = `${(rate * tank).toFixed(1)} ${unit}`;
      document.getElementById("calcTotalProd").textContent = `${(rate * tank * count).toFixed(1)} ${unit}`;
      document.getElementById("calcTotalWater").textContent = `${(tank * count).toFixed(0)} L`;
    };
    [calcRate, calcUnit, calcTank, calcCount].forEach((el) => el.addEventListener("input", updateTankCalc));
    updateTankCalc();
  }

  const defSel = document.getElementById("deficiencySelect");
  if (defSel) {
    const defData = {
      nitrogen: {
        title: "Possible Nitrogen (N) Deficiency",
        desc: "Plants pull nitrogen from older bottom leaves to feed new growth. Fungicide sprays will NOT fix this.",
        action: "Next Step: Check soil moisture and apply balanced compost, vermicompost, or recommended nitrogen top-dressing after soil check.",
      },
      magnesium: {
        title: "Possible Magnesium (Mg) Deficiency",
        desc: "Yellow patches appear between green veins on older leaves, often in acidic or sandy soils after heavy rain.",
        action: "Next Step: Confirm soil pH; magnesium sulfate (Epsom salt) or dolomitic lime is commonly advised by local agronomists.",
      },
      iron: {
        title: "Possible Iron (Fe) Chlorosis",
        desc: "Youngest top leaves turn pale yellow while veins stay sharply green—common in alkaline or waterlogged soils.",
        action: "Next Step: Improve soil drainage and avoid over-liming; ask your agro officer about chelated iron foliar nutrition.",
      },
      potassium: {
        title: "Possible Potassium (K) Deficiency",
        desc: "Leaf outer edges turn yellow then dry brown ('marginal scorch') without soft fungal mold or target rings.",
        action: "Next Step: Test soil potash levels and enrich soil with wood ash, compost, or recommended potash fertilizer.",
      },
      water: {
        title: "Possible Overwatering / Root Oxygen Stress",
        desc: "Soggy soil suffocates roots, causing yellowing and wilting that can look like wilt or blight.",
        action: "Next Step: Pause irrigation until top 3–5 cm of soil dries slightly and improve field drainage channels.",
      },
    };
    defSel.addEventListener("change", () => {
      const info = defData[defSel.value];
      if (!info) return;
      document.getElementById("defTitle").textContent = info.title;
      document.getElementById("defDesc").textContent = info.desc;
      document.getElementById("defAction").innerHTML = `<strong>${info.action.split(":")[0]}:</strong>${info.action.split(":").slice(1).join(":")}`;
    });
  }
});
