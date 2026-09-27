// Animle Frontend Application Logic

(function () {
  const API_BASE = ""; // Same origin for FastAPI static mount or reverse proxy
  
  // State
  let sessionId = localStorage.getItem("animle_session_id");
  if (!sessionId) {
    sessionId = "animle_" + Math.random().toString(36).substring(2, 12) + "_" + Date.now();
    localStorage.setItem("animle_session_id", sessionId);
  }

  let currentAnime = "";
  let puzzleData = null;
  let candidateList = [];
  let guessesHistory = []; // list of comparison results for this anime today
  let isGameOver = false;

  // DOM Elements
  const headerAnimeBadge = document.getElementById("header-anime-badge");
  const currentAnimeName = document.getElementById("current-anime-name");
  const guessCounter = document.getElementById("guess-counter");
  const rosterSize = document.getElementById("roster-size");
  const betaNotice = document.getElementById("beta-notice");

  const hintBody = document.getElementById("hint-body");
  const hintStatusText = document.getElementById("hint-status-text");
  const unlockHintBtn = document.getElementById("unlock-hint-btn");
  const revealedHint = document.getElementById("revealed-hint");

  const guessForm = document.getElementById("guess-form");
  const guessInput = document.getElementById("guess-input");
  const autocompleteList = document.getElementById("autocomplete-list");
  const submitGuessBtn = document.getElementById("submit-guess-btn");
  const feedbackMsg = document.getElementById("feedback-msg");

  const resultsBody = document.getElementById("results-body");
  const emptyState = document.getElementById("empty-state");

  const modalOverlay = document.getElementById("game-over-overlay");
  const modalStatusIcon = document.getElementById("modal-status-icon");
  const modalTitle = document.getElementById("modal-title");
  const modalDesc = document.getElementById("modal-desc");
  const targetRevealBox = document.getElementById("target-reveal-box");
  const targetName = document.getElementById("target-name");
  const targetDetails = document.getElementById("target-details");
  const sharePreview = document.getElementById("share-preview");
  const shareBtn = document.getElementById("share-btn");
  const copyConfirmation = document.getElementById("copy-confirmation");
  const closeModalBtn = document.getElementById("close-modal-btn");

  // Wheel Modal Elements
  const openWheelBtn = document.getElementById("open-wheel-btn");
  const wheelModalOverlay = document.getElementById("wheel-modal-overlay");
  const closeWheelBtn = document.getElementById("close-wheel-btn");
  const wheelCanvas = document.getElementById("wheel-canvas");
  const spinWheelBtn = document.getElementById("spin-wheel-btn");
  const wheelResultBanner = document.getElementById("wheel-result-banner");
  const wheelResultAnime = document.getElementById("wheel-result-anime");
  const playSelectedBtn = document.getElementById("play-selected-btn");

  // Wheel State & 20-minute Spin Cooldown
  const SPIN_COOLDOWN_MS = 20 * 60 * 1000; // 20 minutes
  let wheelCategories = [];
  let currentWheelAngle = 0;
  let isWheelSpinning = false;
  let lastTickSlice = -1;

  const ANIME_PALETTE = {
    "One Piece": "#ea580c",
    "Demon Slayer": "#9333ea",
    "Blue Lock": "#0284c7",
    "Black Clover": "#ca8a04",
    "My Hero Academia": "#16a34a",
    "Haikyuu": "#dc2626",
    "Death Note": "#475569"
  };

  const FALLBACK_COLORS = ["#8b5cf6", "#ec4899", "#06b6d4", "#f97316", "#10b981", "#6366f1"];

  // Cooldown Helpers
  function getCooldownRemaining() {
    const nextSpinTime = parseInt(localStorage.getItem("animle_next_spin_time") || "0", 10);
    return Math.max(0, nextSpinTime - Date.now());
  }

  function setSpinCooldown() {
    localStorage.setItem("animle_next_spin_time", (Date.now() + SPIN_COOLDOWN_MS).toString());
  }

  function formatTime(ms) {
    const totalSecs = Math.ceil(ms / 1000);
    const mins = Math.floor(totalSecs / 60);
    const secs = totalSecs % 60;
    return `${mins}m ${secs < 10 ? '0' : ''}${secs}s`;
  }

  function updateCooldownUI() {
    const remaining = getCooldownRemaining();
    const wheelSubtitle = document.querySelector(".wheel-subtitle");

    if (remaining > 0) {
      if (openWheelBtn) {
        openWheelBtn.innerHTML = `⏳ Next Spin: ${formatTime(remaining)}`;
        openWheelBtn.style.opacity = "0.85";
      }
      if (spinWheelBtn && !isWheelSpinning) {
        spinWheelBtn.disabled = true;
        spinWheelBtn.style.fontSize = "0.75rem";
        spinWheelBtn.style.lineHeight = "1.2";
        spinWheelBtn.innerHTML = `WAIT<br>${formatTime(remaining)}`;
      }
      if (wheelSubtitle) {
        wheelSubtitle.innerHTML = `You get 1 spin! Next spin resumes in: <strong style="color: #f59e0b;">${formatTime(remaining)}</strong>`;
      }
    } else {
      if (openWheelBtn) {
        openWheelBtn.innerHTML = "🎡 Spin Wheel (1 Ready)";
        openWheelBtn.style.opacity = "1";
      }
      if (spinWheelBtn && !isWheelSpinning) {
        spinWheelBtn.disabled = false;
        spinWheelBtn.style.fontSize = "0.95rem";
        spinWheelBtn.innerHTML = "SPIN";
      }
      if (wheelSubtitle) {
        wheelSubtitle.innerHTML = "You have <strong>1 spin</strong>! Spin to decide which anime character you must guess.";
      }
    }
  }

  // Initialize
  async function init() {
    setupEventListeners();
    await loadCategories();
    updateCooldownUI();
    setInterval(updateCooldownUI, 1000);
  }

  // Load all available anime categories
  async function loadCategories() {
    try {
      const res = await fetch(`${API_BASE}/puzzles`);
      if (!res.ok) throw new Error("Failed to fetch puzzles");
      const puzzles = await res.json();

      initWheel(puzzles);

      // Default to One Piece or saved anime
      const savedAnime = localStorage.getItem("animle_selected_anime");
      const defaultAnime = (savedAnime && puzzles.some(p => p.anime === savedAnime))
        ? savedAnime
        : (puzzles.find(p => p.anime === "One Piece")?.anime || puzzles[0].anime);

      await selectAnime(defaultAnime);
    } catch (err) {
      console.error(err);
      feedback("Failed to load anime categories. Please refresh.", "error");
    }
  }

  // Select an anime category
  async function selectAnime(anime) {
    currentAnime = anime;
    localStorage.setItem("animle_selected_anime", anime);
    if (headerAnimeBadge) headerAnimeBadge.textContent = anime;

    guessesHistory = [];
    isGameOver = false;
    resultsBody.innerHTML = "";
    emptyState.style.display = "block";
    feedbackMsg.textContent = "";
    revealedHint.style.display = "none";
    modalOverlay.style.display = "none";

    try {
      const res = await fetch(`${API_BASE}/puzzle/${encodeURIComponent(anime)}`);
      if (!res.ok) throw new Error("Puzzle metadata error");
      puzzleData = await res.json();

      currentAnimeName.textContent = puzzleData.anime;
      rosterSize.textContent = `${puzzleData.character_count} chars`;
      betaNotice.style.display = puzzleData.beta ? "inline-block" : "none";
      updateGuessCounter(0, puzzleData.guess_limit);

      candidateList = puzzleData.candidates || [];
      await checkHintStatus();
    } catch (err) {
      console.error(err);
      feedback(`Could not load puzzle for ${anime}`, "error");
    }
  }

  // Check hint unlock status
  async function checkHintStatus() {
    try {
      const res = await fetch(`${API_BASE}/hint/${encodeURIComponent(currentAnime)}?session_id=${encodeURIComponent(sessionId)}`);
      if (!res.ok) return;
      const data = await res.json();

      if (data.unlocked) {
        unlockHintBtn.disabled = false;
        unlockHintBtn.textContent = "Show Hint";
        hintStatusText.textContent = "Hint is ready to be unlocked!";
        unlockHintBtn.onclick = () => {
          revealedHint.textContent = data.message;
          revealedHint.style.display = "block";
          unlockHintBtn.style.display = "none";
        };
      } else {
        unlockHintBtn.disabled = true;
        unlockHintBtn.style.display = "inline-block";
        const needed = data.needed_guesses || 3;
        hintStatusText.textContent = `Hint unlocks after ${needed} more wrong guess${needed === 1 ? "" : "es"}.`;
      }
    } catch (err) {
      console.warn("Hint status error:", err);
    }
  }

  // Autocomplete Setup
  let activeFocusIndex = -1;

  function handleAutocomplete() {
    const query = guessInput.value.trim().toLowerCase();
    autocompleteList.innerHTML = "";
    activeFocusIndex = -1;

    if (!query || isGameOver) return;

    const matches = [];
    for (const char of candidateList) {
      const name = char.name;
      const aliases = char.guess_names || [];

      if (name.toLowerCase().includes(query)) {
        matches.push({ name, matchedAlias: null });
      } else {
        const foundAlias = aliases.find(a => a.toLowerCase().includes(query));
        if (foundAlias) {
          matches.push({ name, matchedAlias: foundAlias });
        }
      }
      if (matches.length >= 8) break; // Limit suggestions
    }

    matches.forEach((item, index) => {
      const div = document.createElement("div");
      div.className = "autocomplete-item";
      div.innerHTML = `
        <span class="autocomplete-name">${escapeHtml(item.name)}</span>
        ${item.matchedAlias ? `<span class="autocomplete-alias">alias: ${escapeHtml(item.matchedAlias)}</span>` : ""}
      `;
      div.addEventListener("click", () => {
        guessInput.value = item.name;
        autocompleteList.innerHTML = "";
        submitGuess(item.name);
      });
      autocompleteList.appendChild(div);
    });
  }

  // Submit a guess
  async function submitGuess(guessName) {
    if (isGameOver) return;
    const name = guessName || guessInput.value.trim();
    if (!name) return;

    submitGuessBtn.disabled = true;
    feedbackMsg.textContent = "";

    try {
      const res = await fetch(`${API_BASE}/guess`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          anime: currentAnime,
          guess_string: name,
          session_id: sessionId
        })
      });

      const data = await res.json();
      if (!res.ok) {
        feedback(data.detail || "Error submitting guess", "error");
        submitGuessBtn.disabled = false;
        return;
      }

      // Successful guess
      guessInput.value = "";
      autocompleteList.innerHTML = "";
      emptyState.style.display = "none";

      guessesHistory.push(data);
      appendResultRow(data);
      updateGuessCounter(data.guesses_used, puzzleData.guess_limit);
      await checkHintStatus();

      if (data.game_over) {
        isGameOver = true;
        guessInput.disabled = true;
        submitGuessBtn.disabled = true;
        showGameOverModal(data);
      }
    } catch (err) {
      console.error(err);
      feedback("Network error submitting guess", "error");
    } finally {
      if (!isGameOver) submitGuessBtn.disabled = false;
    }
  }

  // Append a result row into table
  function appendResultRow(data) {
    const comp = data.result;
    const char = comp.character;
    const tr = document.createElement("tr");

    // 1. Character Name
    const nameTd = document.createElement("td");
    nameTd.innerHTML = `<strong>${escapeHtml(char.name)}</strong>`;
    tr.appendChild(nameTd);

    // 2. Anime Source
    const animeTd = document.createElement("td");
    animeTd.innerHTML = `
      <div class="cell-box ${comp.anime_match ? 'cell-match' : 'cell-mismatch'}">
        ${escapeHtml(char.anime_source)}
      </div>
    `;
    tr.appendChild(animeTd);

    // 3. Role
    const roleTd = document.createElement("td");
    roleTd.innerHTML = `
      <div class="cell-box ${comp.role_match ? 'cell-match' : 'cell-mismatch'}">
        ${capitalize(char.role || "Unknown")}
      </div>
    `;
    tr.appendChild(roleTd);

    // 4. Power Tier
    const tierTd = document.createElement("td");
    let tierClass = "cell-mismatch";
    let arrow = "";
    if (comp.power_tier_match) {
      tierClass = "cell-match";
    } else {
      tierClass = "cell-partial";
      arrow = comp.power_tier_direction === "higher" ? "⬆️ Higher" : "⬇️ Lower";
    }
    tierTd.innerHTML = `
      <div class="cell-box ${tierClass}">
        <span>Tier ${char.power_tier}</span>
        ${arrow ? `<span class="direction-indicator">${arrow}</span>` : ""}
      </div>
    `;
    tr.appendChild(tierTd);

    // 5. Abilities
    const abilitiesTd = document.createElement("td");
    let abilityClass = "cell-mismatch";
    if (comp.ability_status === "exact") {
      abilityClass = "cell-match";
    } else if (comp.ability_status === "partial") {
      abilityClass = "cell-partial";
    }
    
    let abilityText = "No overlap";
    if (comp.ability_overlap && comp.ability_overlap.length > 0) {
      abilityText = comp.ability_overlap.join(", ");
    } else if (comp.ability_status === "exact") {
      abilityText = "Exact match";
    }

    abilitiesTd.innerHTML = `
      <div class="cell-box ${abilityClass}">
        <span class="abilities-list" title="${escapeHtml(abilityText)}">${escapeHtml(abilityText)}</span>
      </div>
    `;
    tr.appendChild(abilitiesTd);

    resultsBody.appendChild(tr);
  }

  function updateGuessCounter(used, limit) {
    guessCounter.textContent = `${used} / ${limit}`;
  }

  // Show Game Over Modal
  function showGameOverModal(data) {
    const isWin = data.won;
    modalStatusIcon.textContent = isWin ? "🎉" : "💀";
    modalTitle.textContent = isWin ? "Victory!" : "Defeat!";
    modalDesc.textContent = isWin
      ? `Brilliant! You identified the character in ${data.guesses_used}/${puzzleData.guess_limit} attempts.`
      : `You've run out of guesses for today's puzzle.`;

    if (data.target) {
      targetRevealBox.style.display = "block";
      targetName.textContent = data.target.name;
      targetDetails.textContent = `${capitalize(data.target.role)} • Power Tier ${data.target.power_tier} • ${data.target.anime_source}`;
    }

    // Generate Share Grid Text
    const shareText = generateShareText(data);
    sharePreview.textContent = shareText;

    shareBtn.onclick = () => {
      navigator.clipboard.writeText(shareText).then(() => {
        copyConfirmation.style.display = "inline-block";
        setTimeout(() => { copyConfirmation.style.display = "none"; }, 2500);
      });
    };

    modalOverlay.style.display = "flex";
  }

  function generateShareText(lastGuessData) {
    const scoreStr = lastGuessData.won ? `${lastGuessData.guesses_used}/${puzzleData.guess_limit}` : `X/${puzzleData.guess_limit}`;
    const today = lastGuessData.date || new Date().toISOString().split("T")[0];

    let grid = `Animle — ${currentAnime} (${today})\nGuesses: ${scoreStr}\n\n`;

    guessesHistory.forEach(g => {
      const c = g.result;
      const animeEmoji = c.anime_match ? "🟩" : "🟥";
      const roleEmoji = c.role_match ? "🟩" : "🟥";
      const tierEmoji = c.power_tier_match ? "🟩" : (c.power_tier_direction === "higher" ? "⬆️" : "⬇️");
      const abilityEmoji = c.ability_status === "exact" ? "🟩" : (c.ability_status === "partial" ? "🟨" : "⬛");
      grid += `${animeEmoji} ${roleEmoji} ${tierEmoji} ${abilityEmoji}\n`;
    });

    grid += `\nPlay at: https://github.com/L1k1th1508/animle`;
    return grid;
  }

  function feedback(text, type) {
    feedbackMsg.textContent = text;
    feedbackMsg.className = `feedback-msg ${type}`;
  }

  function capitalize(str) {
    if (!str) return "";
    return str.charAt(0).toUpperCase() + str.slice(1);
  }

  function escapeHtml(str) {
    if (!str) return "";
    return str.replace(/&/g, "&amp;")
              .replace(/</g, "&lt;")
              .replace(/>/g, "&gt;")
              .replace(/"/g, "&quot;")
              .replace(/'/g, "&#039;");
  }

  // --- Picker Wheel Logic ---
  function playTickSound() {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(650, ctx.currentTime);
      gain.gain.setValueAtTime(0.06, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.035);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + 0.035);
    } catch (e) {
      // Audio playback might be restricted before user gesture
    }
  }

  function initWheel(puzzles) {
    wheelCategories = puzzles.map(p => p.anime);
    drawWheel();
  }

  function drawWheel() {
    if (!wheelCanvas) return;
    const ctx = wheelCanvas.getContext("2d");
    const numSlices = wheelCategories.length || 7;
    const sliceAngle = (2 * Math.PI) / numSlices;
    const centerX = wheelCanvas.width / 2;
    const centerY = wheelCanvas.height / 2;
    const radius = centerX - 12;

    ctx.clearRect(0, 0, wheelCanvas.width, wheelCanvas.height);

    // Draw slices
    for (let i = 0; i < numSlices; i++) {
      const angle = currentWheelAngle + i * sliceAngle;
      const anime = wheelCategories[i] || `Anime ${i + 1}`;
      const color = ANIME_PALETTE[anime] || FALLBACK_COLORS[i % FALLBACK_COLORS.length];

      // Slice sector
      ctx.beginPath();
      ctx.moveTo(centerX, centerY);
      ctx.arc(centerX, centerY, radius, angle, angle + sliceAngle);
      ctx.closePath();
      ctx.fillStyle = color;
      ctx.fill();

      // Border between slices
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = 2.5;
      ctx.stroke();

      // Text label
      ctx.save();
      ctx.translate(centerX, centerY);
      ctx.rotate(angle + sliceAngle / 2);
      ctx.textAlign = "right";
      ctx.fillStyle = "#ffffff";
      ctx.font = "bold 13px 'Plus Jakarta Sans', sans-serif";
      ctx.shadowColor = "rgba(0, 0, 0, 0.75)";
      ctx.shadowBlur = 4;
      ctx.shadowOffsetX = 1;
      ctx.shadowOffsetY = 1;

      // Fit or abbreviate labels cleanly
      let label = anime;
      if (label === "My Hero Academia") label = "My Hero";
      ctx.fillText(label, radius - 20, 5);
      ctx.restore();
    }

    // Outer rim border
    ctx.beginPath();
    ctx.arc(centerX, centerY, radius, 0, 2 * Math.PI);
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 4;
    ctx.stroke();

    // Pegs on outer rim
    for (let i = 0; i < numSlices * 2; i++) {
      const pegAngle = currentWheelAngle + (i * Math.PI / numSlices);
      const pegX = centerX + Math.cos(pegAngle) * (radius - 2);
      const pegY = centerY + Math.sin(pegAngle) * (radius - 2);

      ctx.beginPath();
      ctx.arc(pegX, pegY, 3.5, 0, 2 * Math.PI);
      ctx.fillStyle = "#fef08a";
      ctx.shadowColor = "#f59e0b";
      ctx.shadowBlur = 5;
      ctx.fill();
    }
  }

  function spinWheel() {
    if (isWheelSpinning || getCooldownRemaining() > 0 || wheelCategories.length === 0) return;
    isWheelSpinning = true;
    spinWheelBtn.disabled = true;
    wheelResultBanner.style.display = "none";

    const numSlices = wheelCategories.length;
    const sliceAngle = (2 * Math.PI) / numSlices;
    const startAngle = currentWheelAngle;
    
    // 5 to 8 full rotations + random destination angle
    const extraRounds = (5 + Math.random() * 3) * (2 * Math.PI);
    const randomOffset = Math.random() * (2 * Math.PI);
    const targetAngle = startAngle + extraRounds + randomOffset;
    const totalDelta = targetAngle - startAngle;

    const duration = 4200; // 4.2 seconds
    const startTime = performance.now();

    function animate(now) {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      // Smooth quartic ease-out
      const ease = 1 - Math.pow(1 - progress, 4);

      currentWheelAngle = startAngle + totalDelta * ease;

      // Pointer is fixed at top center (angle: 3*PI/2)
      const topPointerAngle = (3 * Math.PI / 2 - (currentWheelAngle % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
      const currentSlice = Math.floor(topPointerAngle / sliceAngle) % numSlices;
      if (currentSlice !== lastTickSlice) {
        lastTickSlice = currentSlice;
        playTickSound();
      }

      drawWheel();

      if (progress < 1) {
        requestAnimationFrame(animate);
      } else {
        // Spin finished: lock spin for 20 minutes
        isWheelSpinning = false;
        setSpinCooldown();
        updateCooldownUI();

        const winningSlice = currentSlice;
        const winnerAnime = wheelCategories[winningSlice];

        wheelResultAnime.textContent = winnerAnime;
        wheelResultBanner.style.display = "flex";

        const applySelection = () => {
          selectAnime(winnerAnime);
          wheelModalOverlay.style.display = "none";
        };

        playSelectedBtn.onclick = applySelection;

        // Auto close and start game after 2.5 seconds
        setTimeout(() => {
          if (wheelModalOverlay.style.display !== "none") {
            applySelection();
          }
        }, 2500);
      }
    }

    requestAnimationFrame(animate);
  }

  // Event Listeners
  function setupEventListeners() {
    guessInput.addEventListener("input", handleAutocomplete);

    guessInput.addEventListener("keydown", (e) => {
      const items = autocompleteList.getElementsByClassName("autocomplete-item");
      if (e.key === "ArrowDown") {
        activeFocusIndex = (activeFocusIndex + 1) % items.length;
        highlightActive(items);
        e.preventDefault();
      } else if (e.key === "ArrowUp") {
        activeFocusIndex = (activeFocusIndex - 1 + items.length) % items.length;
        highlightActive(items);
        e.preventDefault();
      } else if (e.key === "Enter") {
        if (activeFocusIndex > -1 && items[activeFocusIndex]) {
          items[activeFocusIndex].click();
          e.preventDefault();
        }
      }
    });

    function highlightActive(items) {
      for (let i = 0; i < items.length; i++) {
        items[i].classList.remove("active");
      }
      if (items[activeFocusIndex]) {
        items[activeFocusIndex].classList.add("active");
        items[activeFocusIndex].scrollIntoView({ block: "nearest" });
      }
    }

    document.addEventListener("click", (e) => {
      if (!guessForm.contains(e.target)) {
        autocompleteList.innerHTML = "";
      }
    });

    guessForm.addEventListener("submit", (e) => {
      e.preventDefault();
      submitGuess();
    });

    closeModalBtn.addEventListener("click", () => {
      modalOverlay.style.display = "none";
    });

    // Wheel Modal Listeners
    if (openWheelBtn) {
      openWheelBtn.addEventListener("click", () => {
        wheelModalOverlay.style.display = "flex";
        wheelResultBanner.style.display = "none";
        drawWheel();
      });
    }

    if (closeWheelBtn) {
      closeWheelBtn.addEventListener("click", () => {
        if (!isWheelSpinning) wheelModalOverlay.style.display = "none";
      });
    }

    if (wheelModalOverlay) {
      wheelModalOverlay.addEventListener("click", (e) => {
        if (e.target === wheelModalOverlay && !isWheelSpinning) {
          wheelModalOverlay.style.display = "none";
        }
      });
    }

    if (spinWheelBtn) {
      spinWheelBtn.addEventListener("click", spinWheel);
    }
  }

  // Run on DOM load
  document.addEventListener("DOMContentLoaded", init);
})();
