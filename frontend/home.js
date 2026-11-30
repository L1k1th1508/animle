const catalog = [
  ["Death Note", ["strategy", "mystery"]],
  ["Haikyu!!", ["rivalry", "teamwork", "pace"]],
  ["Erased", ["mystery", "pace"]],
  ["Chihayafuru", ["rivalry", "teamwork", "strategy"]],
  ["Dr. Stone", ["strategy", "teamwork"]],
  ["Detective Conan", ["mystery", "strategy"]],
  ["Kuroko’s Basketball", ["rivalry", "pace", "teamwork"]],
  ["Hikaru no Go", ["strategy", "rivalry"]],
  ["Astra Lost in Space", ["mystery", "teamwork", "pace"]]
];
const reactions = [
  ["strategy", "Loved the mind games", /mind games?|strateg(y|ic)|outsmart/i],
  ["rivalry", "Loved the rivalry", /rival(?:ry|ries|s)?/i],
  ["teamwork", "Loved the teamwork", /teamwork|friendship/i],
  ["mystery", "Loved the mystery", /myster(y|ies)|detective/i],
  ["pace", "Wanted a faster pace", /too slow|dragged|faster|fast.paced/i]
];
const show = document.querySelector("#show");
const note = document.querySelector("#note");
const results = document.querySelector("#results");
for (const [title] of catalog) show.add(new Option(title, title));
for (const [key, label] of reactions) {
  const choice = document.createElement("label");
  const box = document.createElement("input");
  box.type = "checkbox";
  box.value = key;
  choice.append(box, label);
  document.querySelector("#chips").append(choice);
}
let history = {};
try {
  const saved = JSON.parse(localStorage.getItem("animle.reactions") || "{}");
  for (const [title] of catalog) {
    if (Array.isArray(saved?.[title])) history[title] = saved[title];
  }
} catch { /* Storage can be unavailable. */ }
const puzzleTheme = new URLSearchParams(location.search).get("theme");
if (reactions.some(([tag]) => tag === puzzleTheme)) {
  showRecommendations(new Set([puzzleTheme]));
}
document.querySelector("form").addEventListener("submit", event => {
  event.preventDefault();
  const tags = new Set(Array.from(document.querySelectorAll(":checked"), box => box.value));
  for (const clause of note.value.split(/[,.;!?]|\bbut\b/i)) {
    if (/dislike|hate|didn.t like|boring|too much|not into/i.test(clause)) continue;
    for (const [tag, , pattern] of reactions) if (pattern.test(clause)) tags.add(tag);
  }
  results.replaceChildren();
  if (!tags.size) {
    results.textContent = "Choose a reaction or describe a rivalry, mystery, strategy, friendship, or a pace you enjoyed.";
    return;
  }
  history[show.value] = [...tags];
  try { localStorage.setItem("animle.reactions", JSON.stringify(history)); } catch { /* Session only. */ }
  showRecommendations(tags);
});
function showRecommendations(tags) {
  results.replaceChildren();
  const previous = [...Object.values(history).flat(), ...tags];
  const ranked = catalog.filter(([title]) => !(title in history)).map(([title, traits]) => {
    const matches = traits.filter(tag => previous.includes(tag));
    const score = matches.reduce((sum, tag) => sum + previous.filter(t => t === tag).length + (tags.has(tag) ? previous.length : 0), 0);
    return { title, matches, score };
  }).filter(item => item.score).sort((a,b) => b.score - a.score);
  const heading = document.createElement("h2");
  heading.textContent = ranked.length ? "Your next watch" : "You’ve explored every matching show in this catalog.";
  results.append(heading);
  for (const {title, matches} of ranked.slice(0,3)) {
    const entry = document.createElement("article");
    const name = document.createElement("h3");
    name.textContent = title;
    const reason = document.createElement("p");
    reason.textContent = "Matches your interest in " + matches.map(tag => tag === "pace" ? "a brisk pace" : tag).join(" and ") + ".";
    entry.append(name, reason);
    results.append(entry);
  }
}
