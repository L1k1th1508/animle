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
  const animeSelect = document.getElementById("anime-select");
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

  // Initialize
  async function init() {
    setupEventListeners();
    await loadCategories();
  }

  // Load all available anime categories
  async function loadCategories() {
    try {
      const res = await fetch(`${API_BASE}/puzzles`);
      if (!res.ok) throw new Error("Failed to fetch puzzles");
      const puzzles = await res.json();

      animeSelect.innerHTML = "";
      puzzles.forEach((p, idx) => {
        const opt = document.createElement("option");
        opt.value = p.anime;
        opt.textContent = `${p.anime} (${p.character_count} chars)${p.beta ? " [Beta]" : ""}`;
        animeSelect.appendChild(opt);
      });

      // Default to One Piece or first option
      const savedAnime = localStorage.getItem("animle_selected_anime");
      const defaultAnime = (savedAnime && puzzles.some(p => p.anime === savedAnime))
        ? savedAnime
        : (puzzles.find(p => p.anime === "One Piece")?.anime || puzzles[0].anime);

      animeSelect.value = defaultAnime;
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

  // Event Listeners
  function setupEventListeners() {
    animeSelect.addEventListener("change", (e) => {
      selectAnime(e.target.value);
    });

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
  }

  // Run on DOM load
  document.addEventListener("DOMContentLoaded", init);
})();
