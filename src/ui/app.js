/* Clinical Rehab Studio Frontend (Lucide Icons + Chart.js + Live Synced Willy) */
const I18N = {
  en: {
    stepPain: "Pain",
    stepEx1: "Exercise 1",
    stepEx2: "Exercise 2",
    stepSummary: "Summary",
    switchUser: "Switch User",
    authEyebrow: "SHOULDER RECOVERY STUDIO",
    authHeading: "Hi! Sign in to start your session",
    authSub: "Pick a test account or register your profile on the right.",
    proto1: "1. Check-In & Pain",
    proto2: "2. Abduction (2 reps)",
    proto3: "3. Flexion (2 reps)",
    proto4: "4. Summary",
    existingUserTab: "Existing Patient (Code)",
    newUserTab: "New Patient",
    enterCodeLabel: "Enter your 6-digit personal code",
    signInBtn: "Sign In",
    quickDemoLabel: "Quick Test Accounts",
    fullName: "Full Name",
    age: "Age",
    sexLabel: "3D Model / Sex",
    sexMale: "Man (Blue)",
    sexFemale: "Woman (Pink)",
    armLabel: "Affected Shoulder",
    armRight: "Right Arm",
    armLeft: "Left Arm",
    postureLabel: "Default Posture",
    seatedYes: "Seated",
    seatedNo: "Standing",
    reasonLabel: "Rehab Goal / Reason (optional)",
    createProfileBtn: "Create Profile & Generate Code",
    accountReadyTitle: "Your profile is ready!",
    accountReadySub: "Save this 6-digit personal code to load your shoulder progress anytime:",
    continueToPain: "Continue to Pain Check",
    sessionPostureTitle: "Today's Session Posture",
    sessionPostureSub: "Helps camera tracking when seated close to a laptop.",
    painLow: "0–3 · Mild",
    painMid: "4–6 · Moderate",
    painHigh: "7–10 · Severe",
    safetyRules: "Move gently, never into pain. Sharp pain, dizziness or shortness of breath: stop and press Pause. Your physiotherapist's advice comes first.",
    highPainTitle: "High pain reported",
    highPainBody: "Resting today is recommended. You can stop cleanly with Willy or continue gently within zero-pain limits.",
    stopToday: "Stop & Rest Today",
    continueGently: "Continue Gently",
    confirmPainBtn: "Confirm & Preview Exercise",
    confirmPostPainBtn: "Save & View Progress Summary",
    painBeforeEyebrow: "STEP 1 · DAILY CHECK-IN",
    painBeforeTitle: "Posture & shoulder pain check",
    painBeforeSub: "Select your pain level from 0 (none) to 10 (severe).",
    painAfterEyebrow: "ASSESSMENT COMPLETE · FINAL CHECK",
    painAfterTitle: "How does your shoulder feel now after both exercises?",
    painAfterSub: "Comparing before and after pain helps track safe recovery.",
    redoCheckinBtn: "Re-check Pain",
    finishLogoutBtn: "Finish Session",
    startExerciseBtn: "Start Exercise (2 Reps)",
    redoEx1Btn: "Redo Ex 1",
    gentleBadge: "Gentle Pace",
    mirrorBtn: "Mirror",
    calibratingBadge: "CALIBRATING POSTURE",
    calDoneToast: "Calibrated! Lift when ready",
    recordedToast: "Peak Recorded! Lower slowly",
    pauseBtn: "Pause",
    resumeBtn: "Resume",
    recalBtn: "Recalibrate",
    nextBtn: "Skip",
    hurtBtn: "Feel Pain",
    summaryEyebrow: "ASSESSMENT COMPLETE",
    exportPdfBtn: "Export PDF Report",
    newSessionBtn: "New Assessment",
    chartTitle: "Session-by-Session Progress Chart",
    chartSub: "Peak angle recorded over time",
    ex1Name: "Abduction",
    ex2Name: "Flexion",
    repWord: "Rep",
    noPriorRecord: "First baseline · Hold 1s at your comfortable max to record it",
    priorRecordPrefix: "Previous best:",
    goalBeat: "Goal: beat your last peak",
    firstBaseline: "Hold steady at max to record baseline",
    manLabel: "Man",
    womanLabel: "Woman",
    rightShort: "Right arm",
    leftShort: "Left arm",
    exportDone: "Report saved in:",
    bulletsAbduction: [
      "Sit or stand facing the camera with your shoulder and elbow visible.",
      "Raise your arm sideways to your comfortable max, hold 1s until recorded, then lower.",
    ],
    bulletsFlexion: [
      "Point your working shoulder toward the camera (a slight turn toward screen works).",
      "Raise your arm forward to your comfortable max, hold 1s until recorded, then lower.",
    ],
  },
  fr: {
    stepPain: "Douleur",
    stepEx1: "Exercice 1",
    stepEx2: "Exercice 2",
    stepSummary: "Bilan",
    switchUser: "Changer",
    authEyebrow: "RÉÉDUCATION DE L'ÉPAULE",
    authHeading: "Salut ! Connectez-vous pour commencer",
    authSub: "Choisissez un compte ou créez un nouveau profil patient à droite.",
    proto1: "1. Posture & Douleur",
    proto2: "2. Abduction (2 rép.)",
    proto3: "3. Flexion (2 rép.)",
    proto4: "4. Bilan",
    existingUserTab: "Patient existant (Code)",
    newUserTab: "Nouveau patient",
    enterCodeLabel: "Entrez votre code personnel à 6 chiffres",
    signInBtn: "Connexion",
    quickDemoLabel: "Comptes de test rapides",
    fullName: "Nom complet",
    age: "Âge",
    sexLabel: "Silhouette 3D / Sexe",
    sexMale: "Homme (Bleu)",
    sexFemale: "Femme (Rose)",
    armLabel: "Épaule travaillée",
    armRight: "Bras droit",
    armLeft: "Bras gauche",
    postureLabel: "Posture habituelle",
    seatedYes: "Assis",
    seatedNo: "Debout",
    reasonLabel: "Motif / Objectif (optionnel)",
    createProfileBtn: "Créer le profil et générer le code",
    accountReadyTitle: "Votre profil est prêt !",
    accountReadySub: "Conservez ce code personnel à 6 chiffres pour retrouver votre progression :",
    continueToPain: "Passer à la douleur",
    sessionPostureTitle: "Posture de la séance",
    sessionPostureSub: "Adapte le suivi caméra lorsque vous êtes assis près de l'écran.",
    painLow: "0–3 · Légère",
    painMid: "4–6 · Modérée",
    painHigh: "7–10 · Forte",
    safetyRules: "Bougez doucement, jamais jusqu'à la douleur. Douleur vive, vertige ou essoufflement : arrêtez-vous et appuyez sur Pause. Les conseils de votre kinésithérapeute passent en premier.",
    highPainTitle: "Douleur élevée signalée",
    highPainBody: "Il est conseillé de vous reposer aujourd'hui. Vous pouvez terminer avec Willy ou continuer doucement.",
    stopToday: "Arrêter pour aujourd'hui",
    continueGently: "Continuer doucement",
    confirmPainBtn: "Valider et voir l'exercice",
    confirmPostPainBtn: "Enregistrer et voir le bilan",
    painBeforeEyebrow: "ÉTAPE 1 · ACCUEIL SÉANCE",
    painBeforeTitle: "Posture et niveau de douleur",
    painBeforeSub: "Indiquez votre douleur de 0 (aucune) à 10 (intense).",
    painAfterEyebrow: "SÉANCE TERMINÉE · BILAN FINAL",
    painAfterTitle: "Comment est votre douleur après les deux exercices ?",
    painAfterSub: "Comparer avant et après permet de suivre votre tolérance.",
    redoCheckinBtn: "Revérifier la douleur",
    finishLogoutBtn: "Terminer la séance",
    startExerciseBtn: "Commencer l'exercice (2 rép.)",
    redoEx1Btn: "Refaire Ex 1",
    gentleBadge: "Mode Doux",
    mirrorBtn: "Miroir",
    calibratingBadge: "CALIBRAGE POSTURE",
    calDoneToast: "Calibrage prêt ! Levez quand vous voulez",
    recordedToast: "Maximum enregistré ! Redescendez",
    pauseBtn: "Pause",
    resumeBtn: "Reprendre",
    recalBtn: "Recalibrer",
    nextBtn: "Passer",
    hurtBtn: "J'ai mal",
    summaryEyebrow: "BILAN TERMINÉ",
    exportPdfBtn: "Exporter le bilan PDF",
    newSessionBtn: "Nouvelle séance",
    chartTitle: "Courbe de progression par séance",
    chartSub: "Angle maximal enregistré séance après séance",
    ex1Name: "Abduction",
    ex2Name: "Flexion",
    repWord: "Rép.",
    noPriorRecord: "Première référence · Tenez 1 s à votre maximum pour enregistrer",
    priorRecordPrefix: "Record précédent :",
    goalBeat: "Objectif : battre votre record",
    firstBaseline: "Maintenez au sommet pour enregistrer",
    manLabel: "Homme",
    womanLabel: "Femme",
    rightShort: "Bras droit",
    leftShort: "Bras gauche",
    exportDone: "Bilan enregistré dans :",
    bulletsAbduction: [
      "Placez-vous face à la caméra avec l'épaule et le coude visibles.",
      "Levez le bras sur le côté à votre max sans douleur, tenez 1 s, puis baissez.",
    ],
    bulletsFlexion: [
      "Pointez l'épaule travaillée vers la caméra (un léger angle vers l'écran fonctionne).",
      "Levez le bras devant vous à votre max, maintenez 1 s pour enregistrer, puis baissez.",
    ],
  },
};

let state = null;
let selectedPain = 2;
let sessionSeated = true;
let signupFormState = { sex: "male", arm: "right", seated: true };
let ws = null;
let chartInstance = null;
let lastChartSignature = "";
let lastIconKey = "";
let lastRepsKey = "";
let lastCameraKey = "";
let lastPreviewKey = "";
let lastSummaryKey = "";
let lastPainPostureSyncedStage = "";

function refreshIcons() {
  if (window.lucide && typeof window.lucide.createIcons === "function") {
    window.lucide.createIcons();
  }
}

async function post(url, body = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

function t(key) {
  const lang = state?.language === "fr" ? "fr" : "en";
  return I18N[lang][key] ?? I18N.en[key] ?? key;
}

function applyStaticTranslations() {
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.dataset.i18n;
    el.textContent = t(key);
  });
  document.getElementById("langLabel").textContent = state?.language === "fr" ? "EN" : "FR";
}

function updateWillySprites(b64) {
  if (!b64) return;
  const uri = `data:image/png;base64,${b64}`;
  document.querySelectorAll("[data-willy-img]").forEach((img) => {
    if (img.src !== uri) img.src = uri;
  });
}

function buildPainButtons() {
  const grid = document.getElementById("painScaleGrid");
  if (grid.children.length === 11) return;
  grid.innerHTML = "";
  for (let i = 0; i <= 10; i++) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.dataset.val = String(i);
    const cls = i <= 3 ? "low" : i <= 6 ? "mid" : "high";
    btn.className = `pain-btn ${cls}`;
    btn.textContent = String(i);
    btn.onclick = () => {
      selectedPain = i;
      syncPainButtonsSelection();
    };
    grid.appendChild(btn);
  }
}

function syncPainButtonsSelection() {
  const grid = document.getElementById("painScaleGrid");
  buildPainButtons();
  Array.from(grid.children).forEach((btn) => {
    btn.classList.toggle("selected", Number(btn.dataset.val) === selectedPain);
  });
}

function syncPainPostureSelection() {
  const group = document.getElementById("segPainPosture");
  group.querySelectorAll(".seg-btn").forEach((btn) => {
    btn.classList.toggle("active", (btn.dataset.val === "true") === Boolean(sessionSeated));
  });
}

function renderAccounts(accounts) {
  const grid = document.getElementById("demoAccountsGrid");
  grid.innerHTML = "";
  accounts.forEach((acc) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "demo-card";
    const sexTxt = acc.sex === "female" ? t("womanLabel") : t("manLabel");
    const armTxt = acc.arm === "left" ? t("leftShort") : t("rightShort");
    const abd = acc.abduction_best != null ? `${Math.round(acc.abduction_best)}°` : "--";
    const flx = acc.flexion_best != null ? `${Math.round(acc.flexion_best)}°` : "--";
    btn.innerHTML = `
      <div class="demo-code">#${acc.code}</div>
      <div class="demo-name">${acc.name}</div>
      <div class="demo-meta">${sexTxt} · ${armTxt} · ${abd} / ${flx}</div>
    `;
    btn.onclick = async () => {
      document.getElementById("codeInput").value = acc.code;
      try {
        renderState(await post("/api/auth/login", { code: acc.code }));
      } catch (e) {
        showLoginError(e.message);
      }
    };
    grid.appendChild(btn);
  });
}

function showLoginError(msg) {
  const el = document.getElementById("loginError");
  el.textContent = msg;
  el.classList.remove("hidden");
}

function renderProgressChart(history) {
  const sig = JSON.stringify((history && history.sessions) || []);
  if (sig === lastChartSignature) return;
  lastChartSignature = sig;

  const container = document.getElementById("progressChartContainer");
  if (!history || !history.sessions || history.sessions.length === 0) {
    if (chartInstance) { chartInstance.destroy(); chartInstance = null; }
    container.innerHTML = `<div style="padding:70px;text-align:center;color:#64748b">No sessions recorded yet.</div>`;
    return;
  }

  const abdPts = history.sessions.filter((s) => s.exercise === "abduction" && s.best_peak_deg != null);
  const flxPts = history.sessions.filter((s) => s.exercise === "flexion" && s.best_peak_deg != null);
  if (!abdPts.length && !flxPts.length) {
    if (chartInstance) { chartInstance.destroy(); chartInstance = null; }
    container.innerHTML = `<div style="padding:70px;text-align:center;color:#64748b">No completed repetitions recorded yet.</div>`;
    return;
  }

  const maxN = Math.max(abdPts.length, flxPts.length, 1);
  const labels = Array.from({ length: maxN }, (_, i) => `Session ${i + 1}`);

  if (window.Chart) {
    container.innerHTML = `<canvas id="progressChartCanvas"></canvas>`;
    const canvas = document.getElementById("progressChartCanvas");
    const ctx = canvas.getContext("2d");
    const gradTeal = ctx.createLinearGradient(0, 0, 0, 220);
    gradTeal.addColorStop(0, "rgba(15, 118, 110, 0.20)");
    gradTeal.addColorStop(1, "rgba(15, 118, 110, 0.0)");
    const gradIndigo = ctx.createLinearGradient(0, 0, 0, 220);
    gradIndigo.addColorStop(0, "rgba(67, 56, 202, 0.16)");
    gradIndigo.addColorStop(1, "rgba(67, 56, 202, 0.0)");

    if (chartInstance) chartInstance.destroy();
    chartInstance = new window.Chart(ctx, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: t("ex1Name"),
            data: abdPts.map((p) => Math.round(p.best_peak_deg)),
            borderColor: "#0f766e",
            backgroundColor: gradTeal,
            borderWidth: 3,
            pointRadius: 5,
            pointHoverRadius: 7,
            pointBackgroundColor: "#ffffff",
            pointBorderWidth: 3,
            tension: 0.35,
            fill: true,
          },
          {
            label: t("ex2Name"),
            data: flxPts.map((p) => Math.round(p.best_peak_deg)),
            borderColor: "#4338ca",
            backgroundColor: gradIndigo,
            borderWidth: 3,
            pointRadius: 5,
            pointHoverRadius: 7,
            pointBackgroundColor: "#ffffff",
            pointBorderWidth: 3,
            tension: 0.35,
            fill: true,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: "#0f172a",
            padding: 10,
            cornerRadius: 8,
            callbacks: { label: (ctx) => ` ${ctx.dataset.label}: ${ctx.parsed.y}°` },
          },
        },
        scales: {
          x: { grid: { display: false }, ticks: { color: "#64748b", font: { size: 11, weight: "600" } } },
          y: {
            min: 0,
            max: 165,
            grid: { color: "#e5ecef" },
            ticks: { stepSize: 40, color: "#64748b", callback: (v) => `${v}°` },
          },
        },
      },
    });
    return;
  }

  const W = 860, H = 210, padL = 44, padR = 20, padT = 18, padB = 28;
  const xPos = (i, count) => count <= 1 ? padL + (W - padL - padR) / 2 : padL + (i / (Math.max(maxN, 2) - 1)) * (W - padL - padR);
  const yPos = (deg) => H - padB - (Math.min(160, Math.max(0, deg)) / 160) * (H - padT - padB);
  const gridLines = [0, 40, 80, 120, 160].map((d) => {
    const y = yPos(d);
    return `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#e2e8f0" stroke-width="1"/>
            <text x="8" y="${y + 4}" font-size="11" fill="#64748b">${d}°</text>`;
  }).join("");
  const drawSeries = (pts, color) => {
    if (!pts.length) return "";
    const coords = pts.map((p, idx) => [xPos(idx, pts.length), yPos(p.best_peak_deg), p.best_peak_deg]);
    const path = coords.length > 1
      ? `<polyline fill="none" stroke="${color}" stroke-width="3" stroke-linecap="round" points="${coords.map((c) => `${c[0]},${c[1]}`).join(" ")}" />`
      : "";
    const dots = coords.map((c) => `<circle cx="${c[0]}" cy="${c[1]}" r="5" fill="#fff" stroke="${color}" stroke-width="3"/>
      <text x="${c[0]}" y="${c[1] - 10}" font-size="11" font-weight="700" text-anchor="middle" fill="${color}">${Math.round(c[2])}°</text>`).join("");
    return path + dots;
  };
  container.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" height="100%">${gridLines}${drawSeries(abdPts, "#0f766e")}${drawSeries(flxPts, "#4338ca")}</svg>`;
}

function renderState(next) {
  state = next;
  if (next.willy_png) {
    updateWillySprites(next.willy_png);
  }
  applyStaticTranslations();

  // Header
  const chip = document.getElementById("patientChip");
  const chipText = document.getElementById("patientChipText");
  const logoutBtn = document.getElementById("btnLogout");
  const stepper = document.getElementById("flowStepper");
  if (state.patient) {
    const armShort = state.patient.arm === "left" ? t("leftShort") : t("rightShort");
    const posShort = state.patient.seated ? t("seatedYes") : t("seatedNo");
    chipText.textContent = `${state.patient.name} · #${state.patient.code} · ${armShort} · ${posShort}`;
    chip.classList.remove("hidden");
    logoutBtn.classList.remove("hidden");
    stepper.classList.toggle("hidden", state.stage === "registered" || state.stage === "rest");
  } else {
    chip.classList.add("hidden");
    logoutBtn.classList.add("hidden");
    stepper.classList.add("hidden");
  }

  // Camera select sync (only mutate options when camera list changes)
  const camSel = document.getElementById("cameraSelect");
  const camSig = JSON.stringify(state.cameras);
  if (camSig !== lastCameraKey) {
    lastCameraKey = camSig;
    camSel.innerHTML = state.cameras.map((c) => `<option value="${c.index}">${c.label}</option>`).join("");
  }
  camSel.value = String(state.camera_index);

  // Sync mute & pause Lucide icons only on change
  const iconKey = `${state.stage}:${state.muted}:${state.paused}:${state.language}`;
  if (iconKey !== lastIconKey) {
    lastIconKey = iconKey;
    document.getElementById("btnMute").innerHTML = `<i data-lucide="${state.muted ? "volume-x" : "volume-2"}" class="icon-sm"></i>`;
    const pauseBtn = document.getElementById("btnPause");
    if (pauseBtn) {
      pauseBtn.innerHTML = `<i data-lucide="${state.paused ? "play" : "pause"}" class="icon-xs"></i><span id="pauseText">${state.paused ? t("resumeBtn") : t("pauseBtn")}</span>`;
    }
    refreshIcons();
  }

  // Stepper active states
  const stageStep = state.stage === "pain" ? "pain"
    : state.stage === "pain_after" || state.stage === "summary" ? "summary"
    : state.exercise?.index === 0 ? "ex1" : "ex2";
  const order = ["pain", "ex1", "ex2", "summary"];
  const activeIdx = order.indexOf(stageStep);
  document.querySelectorAll(".step-pill").forEach((pill) => {
    const pIdx = order.indexOf(pill.dataset.step);
    pill.classList.toggle("active", pIdx === activeIdx && state.stage !== "summary");
    pill.classList.toggle("done", pIdx < activeIdx || state.stage === "summary");
  });

  // View routing
  const views = {
    auth: "viewAuth",
    registered: "viewRegistered",
    pain: "viewPain",
    pain_after: "viewPain",
    rest: "viewRest",
    preview: "viewPreview",
    exercise: "viewExercise",
    summary: "viewSummary",
  };
  const targetId = views[state.stage] || "viewAuth";
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("hidden", v.id !== targetId));

  // Lazy start MJPEG stream URLs only when visible
  const demoImg = document.getElementById("demoStream");
  const liveImg = document.getElementById("liveStream");
  if (state.stage === "preview") {
    if (!demoImg.dataset.streaming) { demoImg.src = `/api/video/demo?t=${Date.now()}`; demoImg.dataset.streaming = "1"; }
  } else {
    if (demoImg.dataset.streaming) { demoImg.src = ""; demoImg.removeAttribute("src"); delete demoImg.dataset.streaming; }
  }
  if (state.stage === "exercise") {
    if (!liveImg.dataset.streaming) { liveImg.src = `/api/video/live?t=${Date.now()}`; liveImg.dataset.streaming = "1"; }
  } else {
    if (liveImg.dataset.streaming) { liveImg.src = ""; liveImg.removeAttribute("src"); delete liveImg.dataset.streaming; }
  }

  if (state.stage !== "summary") lastChartSignature = "";
  if (state.stage !== "summary") lastSummaryKey = "";
  if (state.stage !== "preview") lastPreviewKey = "";

  // Stage-specific renders
  if (state.stage === "registered") {
    document.getElementById("generatedCodeDisplay").textContent = state.just_registered_code || state.patient?.code || "";
  }

  if (state.stage === "pain" || state.stage === "pain_after") {
    const after = state.stage === "pain_after";
    if (lastPainPostureSyncedStage !== state.stage) {
      lastPainPostureSyncedStage = state.stage;
      sessionSeated = state.patient ? Boolean(state.patient.seated) : true;
    }
    const wb = state.willy_bubble || {};
    document.getElementById("painWillyTitle").textContent = wb.title || "";
    document.getElementById("painWillySub").textContent = wb.subtitle || "";

    const hist = state.history || {};
    const abd = hist.abduction_best != null ? `${t("ex1Name")}: ${Math.round(hist.abduction_best)}°` : `${t("ex1Name")}: --`;
    const flx = hist.flexion_best != null ? `${t("ex2Name")}: ${Math.round(hist.flexion_best)}°` : `${t("ex2Name")}: --`;
    document.getElementById("painRecordStrip").textContent = `${t("priorRecordPrefix")} ${abd} · ${flx}`;

    document.getElementById("painPostureRow").classList.toggle("hidden", after);
    syncPainPostureSelection();

    document.getElementById("painEyebrow").textContent = t(after ? "painAfterEyebrow" : "painBeforeEyebrow");
    document.getElementById("painHeading").textContent = t(after ? "painAfterTitle" : "painBeforeTitle");
    document.getElementById("painSub").textContent = t(after ? "painAfterSub" : "painBeforeSub");
    document.getElementById("btnSubmitPain").querySelector("span").textContent = t(after ? "confirmPostPainBtn" : "confirmPainBtn");
    document.getElementById("highPainAlert").classList.toggle("hidden", !state.high_pain_prompt || after);
    document.getElementById("painSubmitRow").classList.toggle("hidden", Boolean(state.high_pain_prompt && !after));
    syncPainButtonsSelection();
  } else {
    lastPainPostureSyncedStage = "";
  }

  if (state.stage === "rest") {
    const wb = state.willy_bubble || {};
    document.getElementById("restWillyTitle").textContent = wb.title || "Rest today";
    document.getElementById("restWillySub").textContent = wb.subtitle || "";
    const pScore = state.pain_before != null ? `${state.pain_before}/10` : "--";
    document.getElementById("restMetaPill").textContent = `${state.patient?.name || ""} (#${state.patient?.code || ""}) · Pain ${pScore} · Rest logged`;
  }

  if (state.stage === "preview") {
    const ex = state.exercise;
    const wb = state.willy_bubble || {};
    document.getElementById("previewCounter").textContent = `${t(ex.index === 0 ? "stepEx1" : "stepEx2").toUpperCase()} · ${ex.index + 1}/${ex.total}`;
    document.getElementById("previewRepsTag").textContent = `${ex.target_reps} ${t("repWord").toUpperCase()}`;
    document.getElementById("previewTitle").textContent = ex.name;
    document.getElementById("previewShoulderHint").textContent = ex.shoulder_hint;
    document.getElementById("previewGentlePill").classList.toggle("hidden", !state.gentle_mode);
    document.getElementById("previewWillyTip").textContent = wb.subtitle || wb.title || "";

    const ex1Badge = document.getElementById("previewEx1DoneBadge");
    const redoBtn = document.getElementById("btnPreviewRedoEx1");
    if (ex.index === 1) {
      redoBtn.classList.remove("hidden");
      if (state.ex1_record && state.ex1_record.best_now != null) {
        const d = state.ex1_record.delta;
        const deltaTxt = d != null && d > 0 ? ` (+${Math.round(d)}°)` : "";
        ex1Badge.textContent = `${t("ex1Name")}: ${Math.round(state.ex1_record.best_now)}° peak recorded${deltaTxt}`;
        ex1Badge.classList.remove("hidden");
      } else {
        ex1Badge.classList.add("hidden");
      }
    } else {
      redoBtn.classList.add("hidden");
      ex1Badge.classList.add("hidden");
    }

    const recEl = document.getElementById("previewRecordBanner");
    recEl.textContent = ex.previous_best != null
      ? `${t("priorRecordPrefix")} ${Math.round(ex.previous_best)}° · ${t("goalBeat")}`
      : t("noPriorRecord");

    const pKey = `${ex.id}:${state.language}`;
    if (pKey !== lastPreviewKey) {
      lastPreviewKey = pKey;
      const bullets = ex.side_view ? t("bulletsFlexion") : t("bulletsAbduction");
      document.getElementById("previewBullets").innerHTML = bullets.map((b) => `<li>${b}</li>`).join("");
    }
  }

  if (state.stage === "exercise" && state.live) {
    const L = state.live;
    const ex = state.exercise;
    document.getElementById("liveExLabel").textContent = `${ex.name.toUpperCase()} · ${L.reps_done}/${L.target_reps}`;
    document.getElementById("liveGentlePill").classList.toggle("hidden", !state.gentle_mode);

    const pill = document.getElementById("alignPill");
    if (state.error) {
      pill.textContent = state.error;
      pill.className = "status-pill warn";
    } else {
      pill.textContent = L.alignment_msg || L.status;
      pill.className = "status-pill" + (L.alignment_ok === true ? " ok" : L.alignment_ok === false ? " warn" : "");
    }

    document.getElementById("calOverlay").classList.toggle("hidden", !L.calibrating);
    if (L.calibrating) {
      document.getElementById("calPct").textContent = `${L.cal_progress}%`;
      document.getElementById("calBarFill").style.width = `${L.cal_progress}%`;
      document.getElementById("calSubtitle").textContent = L.subtitle;
    }
    document.getElementById("calDoneToast").classList.toggle("hidden", !L.cal_done_flash || Boolean(L.recorded_flash));
    document.getElementById("recordedToast").classList.toggle("hidden", !L.recorded_flash);

    const ang = L.angle;
    document.getElementById("liveAngle").textContent = ang != null ? `${Math.round(ang)}°` : "--°";
    const frac = ang != null ? Math.min(1, Math.max(0, ang / 150)) : 0;
    const arc = document.getElementById("gaugeArc");
    arc.style.strokeDashoffset = String(251.3 * (1 - frac));
    const beat = ex.previous_best != null && ang != null && ang >= ex.previous_best;
    arc.style.stroke = beat || L.phase === "HOLD" ? "#15803d" : "#0f766e";

    const deltaEl = document.getElementById("liveDeltaBadge");
    if (ex.previous_best != null && Math.max(ang || 0, L.session_best || 0) > ex.previous_best) {
      const d = Math.round(Math.max(ang || 0, L.session_best) - ex.previous_best);
      deltaEl.textContent = `+${d}°`;
      deltaEl.classList.remove("hidden");
    } else {
      deltaEl.classList.add("hidden");
    }

    document.getElementById("livePrevMeta").textContent = ex.previous_best != null
      ? `${t("priorRecordPrefix")} ${Math.round(ex.previous_best)}° · Best ${Math.round(L.session_best)}°`
      : t("firstBaseline");

    const tick = document.getElementById("gaugePrevTick");
    if (ex.previous_best != null) {
      const theta = Math.PI * (1 - Math.min(1, ex.previous_best / 150));
      tick.setAttribute("x1", String(100 + 66 * Math.cos(theta)));
      tick.setAttribute("y1", String(98 - 66 * Math.sin(theta)));
      tick.setAttribute("x2", String(100 + 90 * Math.cos(theta)));
      tick.setAttribute("y2", String(98 - 90 * Math.sin(theta)));
      tick.classList.remove("hidden");
    } else {
      tick.classList.add("hidden");
    }

    const rKey = `${ex.id}:${state.language}:${JSON.stringify(L.reps)}`;
    if (rKey !== lastRepsKey) {
      lastRepsKey = rKey;
      const slotsHtml = [];
      for (let i = 0; i < L.target_reps; i++) {
        const rep = L.reps[i];
        if (rep) {
          slotsHtml.push(`<div class="rep-slot done"><span class="rep-slot-lbl"><i data-lucide="check" class="icon-xxs"></i> ${t("repWord")} ${i + 1}</span><span>${Math.round(rep.peak_deg || 0)}°</span></div>`);
        } else {
          slotsHtml.push(`<div class="rep-slot"><span class="rep-slot-lbl">${t("repWord")} ${i + 1}</span><span>—</span></div>`);
        }
      }
      document.getElementById("repSlots").innerHTML = slotsHtml.join("");
      refreshIcons();
    }

    const cueCard = document.getElementById("cueCard");
    cueCard.className = "card willy-studio-panel"
      + ((L.warning || state.error) ? " warn" : "")
      + (L.willy_speaking ? " speaking" : "");
    document.getElementById("cueTitle").textContent = state.error ? "Camera Warning" : L.title;
    document.getElementById("cueSub").textContent = state.error || L.subtitle;
  }

  if (state.stage === "summary") {
    const cards = state.summary || [];
    const wb = state.willy_bubble || {};
    document.getElementById("summaryTitle").textContent = wb.title || "Your Mobility Summary";
    const painStr = `${state.pain_before ?? "-"}/10 → ${state.pain_after ?? state.pain_before ?? "-"}/10`;
    document.getElementById("summaryMetaLine").textContent = `${state.patient?.name || ""} (#${state.patient?.code || ""}) · Pain ${painStr}`;

    const sKey = `${state.language}:${JSON.stringify(cards)}`;
    if (sKey !== lastSummaryKey) {
      lastSummaryKey = sKey;
      document.getElementById("summaryCardsGrid").innerHTML = cards.map((c) => `
        <div class="card">
          <div class="ex-summary-head">
            <h3>${c.name}</h3>
            <span class="chip ${c.delta > 0 ? "chip-teal" : "chip-dark"}">
              ${c.best_now != null ? Math.round(c.best_now) + "° peak" : "Skipped"}
              ${c.delta != null ? (c.delta > 0 ? ` (+${Math.round(c.delta)}°)` : ` (prev ${Math.round(c.previous_best)}°)`) : ""}
            </span>
          </div>
          <div class="rep-list">
            ${c.reps.length ? c.reps.map((r) => `<div class="rep-row"><span>${t("repWord")} ${r.n}</span><span>${Math.round(r.peak_deg || 0)}° · ${r.quality}</span></div>`).join("") : `<div class="rep-row"><span>—</span><span>Skipped</span></div>`}
          </div>
        </div>
      `).join("");
    }

    renderProgressChart(state.history);
    const toast = document.getElementById("exportToast");
    if (state.last_export_folder) {
      toast.textContent = `${t("exportDone")} ${state.last_export_folder}`;
      toast.classList.remove("hidden");
    } else {
      toast.classList.add("hidden");
    }
  }
}

function bindEvents() {
  buildPainButtons();

  const tabExisting = document.getElementById("tabExisting");
  const tabNew = document.getElementById("tabNew");
  const panelExisting = document.getElementById("panelExisting");
  const panelSignup = document.getElementById("panelSignup");

  tabExisting.onclick = () => {
    tabExisting.classList.add("active"); tabNew.classList.remove("active");
    panelExisting.classList.remove("hidden"); panelSignup.classList.add("hidden");
  };
  tabNew.onclick = () => {
    tabNew.classList.add("active"); tabExisting.classList.remove("active");
    panelSignup.classList.remove("hidden"); panelExisting.classList.add("hidden");
  };

  [["segSex", "sex"], ["segArm", "arm"], ["segSeated", "seated"]].forEach(([id, key]) => {
    const group = document.getElementById(id);
    group.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.onclick = () => {
        group.querySelectorAll(".seg-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        signupFormState[key] = key === "seated" ? btn.dataset.val === "true" : btn.dataset.val;
      };
    });
  });

  document.getElementById("segPainPosture").querySelectorAll(".seg-btn").forEach((btn) => {
    btn.onclick = async () => {
      sessionSeated = btn.dataset.val === "true";
      syncPainPostureSelection();
      try {
        renderState(await post("/api/settings/posture", { seated: sessionSeated }));
      } catch (_) {}
    };
  });

  document.getElementById("btnLogin").onclick = async () => {
    const code = document.getElementById("codeInput").value;
    document.getElementById("loginError").classList.add("hidden");
    try { renderState(await post("/api/auth/login", { code })); }
    catch (e) { showLoginError(e.message); }
  };
  document.getElementById("codeInput").onkeydown = (e) => { if (e.key === "Enter") document.getElementById("btnLogin").click(); };

  panelSignup.onsubmit = async (e) => {
    e.preventDefault();
    const errEl = document.getElementById("signupError");
    errEl.classList.add("hidden");
    try {
      const data = await post("/api/auth/signup", {
        name: document.getElementById("regName").value,
        age: Number(document.getElementById("regAge").value),
        sex: signupFormState.sex,
        arm: signupFormState.arm,
        seated: signupFormState.seated,
        reason: document.getElementById("regReason").value,
        language: state?.language || "en",
      });
      renderState(data);
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  };

  document.getElementById("btnContinueRegistered").onclick = async () => renderState(await post("/api/auth/continue"));
  document.getElementById("btnLogout").onclick = async () => {
    renderState(await post("/api/auth/logout"));
    const accts = await fetch("/api/accounts").then((r) => r.json());
    renderAccounts(accts.accounts || []);
  };

  document.getElementById("btnSubmitPain").onclick = async () => {
    const url = state.stage === "pain_after" ? "/api/pain/after" : "/api/pain/before";
    const body = state.stage === "pain_after"
      ? { level: selectedPain }
      : { level: selectedPain, seated: sessionSeated };
    renderState(await post(url, body));
  };
  document.getElementById("btnStopHighPain").onclick = async () => {
    renderState(await post("/api/pain/rest", { level: selectedPain, seated: sessionSeated }));
  };
  document.getElementById("btnForceContinue").onclick = async () => {
    renderState(await post("/api/pain/before", { level: selectedPain, seated: sessionSeated, force_continue: true }));
  };

  document.getElementById("btnRestNewCheck").onclick = async () => renderState(await post("/api/assessment/restart"));
  document.getElementById("btnRestDoneLogout").onclick = async () => {
    renderState(await post("/api/auth/logout"));
    const accts = await fetch("/api/accounts").then((r) => r.json());
    renderAccounts(accts.accounts || []);
  };

  document.getElementById("btnStartExercise").onclick = async () => renderState(await post("/api/exercise/start"));
  document.getElementById("btnPreviewRedoEx1").onclick = async () => renderState(await post("/api/exercise/redo", { index: 0 }));
  document.getElementById("btnSummaryRedoEx1").onclick = async () => renderState(await post("/api/exercise/redo", { index: 0 }));
  document.getElementById("btnPause").onclick = async () => renderState(await post("/api/exercise/pause"));
  document.getElementById("btnRecal").onclick = async () => renderState(await post("/api/exercise/recalibrate"));
  document.getElementById("btnSkipEx").onclick = async () => renderState(await post("/api/exercise/finish"));
  document.getElementById("btnHurt").onclick = async () => renderState(await post("/api/exercise/hurt"));

  document.getElementById("btnNewAssessment").onclick = async () => renderState(await post("/api/assessment/restart"));
  document.getElementById("btnExportPdf").onclick = async () => {
    const out = await post("/api/export/pdf");
    if (out.state) renderState(out.state);
  };

  document.getElementById("cameraSelect").onchange = async (e) => {
    const nextState = await post("/api/settings/camera", { index: Number(e.target.value) });
    if (nextState.stage === "exercise") {
      const liveImg = document.getElementById("liveStream");
      liveImg.src = `/api/video/live?t=${Date.now()}`;
      liveImg.dataset.streaming = "1";
    }
    renderState(nextState);
  };
  document.getElementById("btnRefreshCams").onclick = async () => renderState(await post("/api/settings/cameras/refresh"));
  document.getElementById("btnLang").onclick = async () => renderState(await post("/api/settings/language", { language: state.language === "fr" ? "en" : "fr" }));
  document.getElementById("btnMute").onclick = async () => renderState(await post("/api/settings/mute"));
  document.getElementById("btnMirror").onclick = async () => renderState(await post("/api/settings/mirror"));

  document.getElementById("demoStream").onerror = () => {
    setTimeout(() => {
      if (state && state.stage === "preview") {
        const el = document.getElementById("demoStream");
        el.src = `/api/video/demo?t=${Date.now()}`;
        el.dataset.streaming = "1";
      }
    }, 350);
  };
  document.getElementById("liveStream").onerror = () => {
    setTimeout(() => {
      if (state && state.stage === "exercise") {
        const el = document.getElementById("liveStream");
        el.src = `/api/video/live?t=${Date.now()}`;
        el.dataset.streaming = "1";
      }
    }, 350);
  };
}

function connectWs() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  ws = new WebSocket(`${proto}//${location.host}/ws/state`);
  ws.onmessage = (ev) => {
    try { renderState(JSON.parse(ev.data)); } catch (_) {}
  };
  ws.onclose = () => setTimeout(connectWs, 800);
}

window.addEventListener("DOMContentLoaded", async () => {
  bindEvents();
  refreshIcons();
  const [stRes, accRes] = await Promise.all([
    fetch("/api/state").then((r) => r.json()),
    fetch("/api/accounts").then((r) => r.json()),
  ]);
  renderState(stRes);
  renderAccounts(accRes.accounts || []);
  connectWs();
});
