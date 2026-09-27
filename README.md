# Animle — Daily Anime Character Guessing Game

Single-player, no-login, browser-based daily puzzle game (Loldle / Wordle style). Each day, per anime category, one target character is deterministically selected based on the UTC calendar date.

Players type guesses with real-time autocomplete and fuzzy typo matching. Each guess returns attribute-by-attribute feedback against the hidden target character. After 3 wrong guesses, players unlock a relationship-graph hint generated via Breadth-First Search (BFS).

---

## 🎮 How to Play

1. **Pick an Anime Category**: Choose from the available rosters (Demon Slayer, Blue Lock, One Piece, Black Clover, My Hero Academia, Haikyuu, Death Note).
2. **Type a Character Name**: Autocomplete suggests matching names and aliases. Fuzzy matching absorbs common typos.
3. **Analyze Attribute Feedback**:
   - **Anime**: 🟩 Match / 🟥 Mismatch
   - **Role**: 🟩 Match / 🟥 Mismatch
   - **Power Tier**: 🟩 Match / 🟨 Higher (⬆️) or Lower (⬇️)
   - **Abilities**: 🟩 Exact match / 🟨 Partial overlap / ⬛ No overlap
4. **Relationship Hint**: After 3 wrong guesses, an optional BFS hint reveals a connected character (e.g., mentor, rival, teammate, or family member).
5. **Win or Lose**: Solve the target character within 6 guesses and share your Wordle-style emoji score grid!

---

## 🏗️ Repository Structure

```text
animle/
├── README.md                # Documentation & setup guide
├── requirements.txt         # Core dependencies
├── pyproject.toml           # Project packaging configuration
├── .gitignore               # Git ignore rules
├── LICENSE                  # MIT License
├── data/
│   ├── characters.json      # Roster dataset (115 characters across 7 anime)
│   └── relationship.json    # Character relationship graph edges
├── engine/                  # Core game logic package
│   ├── __init__.py
│   ├── normalize.py         # Whitespace trimming & Unicode case folding
│   ├── levenshtein.py       # Dynamic programming edit distance algorithm
│   ├── closest_match.py     # Fuzzy autocomplete & typo matching
│   ├── bfs.py               # BFS graph traversal for tiered hints
│   ├── target_selection.py  # Deterministic daily target selection per UTC date
│   └── compare.py           # Attribute comparison engine
├── api/
│   ├── __init__.py
│   ├── main.py              # FastAPI application & static frontend mount
│   ├── store.py             # SQLite persistence layer (targets & guesses)
│   ├── limiter.py           # Rolling-window rate limiter
│   ├── data_loader.py       # Cached data loader & anime resolution
│   ├── schema.sql           # Database schema (daily_target, guess_history)
│   └── routes/
│       ├── __init__.py
│       ├── puzzle.py        # GET /puzzle/{anime}, GET /puzzles
│       ├── guess.py         # POST /guess
│       └── hint.py          # GET /hint/{anime}
├── frontend/                # Static frontend (no build step)
│   ├── index.html           # Accessible semantic markup
│   ├── style.css            # Dark mode anime-themed styling
│   └── app.js               # Autocomplete, game loop, share score generator
├── tests/                   # Pytest test suite
│   ├── test_levenshtein.py
│   ├── test_closest_match.py
│   ├── test_bfs.py
│   ├── test_target_selection.py
│   ├── test_compare.py
│   └── test_api.py
└── scripts/
    └── validate_data.py     # Data hygiene & graph consistency validator
```

---

## 🚀 Quickstart & Local Development

### 1. Prerequisites
- Python 3.9+ installed.

### 2. Set Up a Virtual Environment (Recommended)

Creating an isolated virtual environment prevents dependency conflicts:

**On Windows (PowerShell):**
```powershell
# Create virtual environment
python -m venv .venv

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# If PowerShell script execution policy blocks activation, run once:
# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**On Windows (Command Prompt):**
```cmd
python -m venv .venv
.\.venv\Scripts\activate.bat
```

**On macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

When activated, your terminal prompt will display `(.venv)`. To exit the virtual environment later, simply run `deactivate`.

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the Server
```bash
python -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```
Open [http://localhost:8000](http://localhost:8000) in your browser. The frontend is served directly alongside the API.

---

## 🧪 Running Tests & Validation

### Run Pytest Suite
```bash
python -m pytest tests/
```

### Validate Data Hygiene
Checks that all characters have required fields, IDs are unique, relationship graph references contain zero dangling IDs, and audits roster sizes:
```bash
python scripts/validate_data.py
```

---

## 📡 API Reference

### `GET /puzzles`
Returns all available anime categories, character counts, and beta status.

### `GET /puzzle/{anime}`
Returns puzzle metadata, character count, guess limit (6), and autocomplete candidate names. **Never reveals the daily answer.**

### `POST /guess`
**Request Body:**
```json
{
  "anime": "One Piece",
  "guess_string": "Zoro",
  "session_id": "client-uuid"
}
```
**Response:**
Returns attribute comparison row (`anime_match`, `role_match`, `power_tier_delta`, `power_tier_direction`, `ability_overlap`), `guesses_used`, `guesses_remaining`, and win/loss state. Reveals the target only upon game over.

### `GET /hint/{anime}?session_id={session_id}`
Returns a BFS relationship graph hint if and only if the player has made at least 3 wrong guesses recorded server-side in `guess_history`.

---

## ➕ How to Add a New Character or Anime

1. **Add Character to `data/characters.json`:**
   ```json
   {
     "id": "anime_charname",
     "name": "Full Name",
     "guess_names": ["Nickname", "Alternative Spelling"],
     "anime_source": "Anime Name",
     "role": "protagonist",
     "power_tier": 4,
     "abilities": ["Ability One", "Ability Two"],
     "arc_introduced": "Arc Name"
   }
   ```
2. **Add Relationships to `data/relationship.json`:**
   ```json
   {
     "character_a": "anime_charname",
     "character_b": "anime_othername",
     "relationship_type": "teammate",
     "weight": 5
   }
   ```
3. **Run Data Validator:**
   ```bash
   python scripts/validate_data.py
   ```

---

## 🚢 Deployment

- **Single Service (Recommended for v1)**: Deploy the FastAPI app to [Render](https://render.com) or [Fly.io]. The static frontend is automatically served from the root path `/`.
- **Separated Frontend**: Deploy `frontend/` as static assets to Vercel, Netlify, or GitHub Pages, and configure `API_BASE` in `frontend/app.js` to point to your hosted backend URL.

---

## 📄 License
MIT License.
