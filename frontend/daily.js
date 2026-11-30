const mysteries = [
  ["Roronoa Zoro", "One Piece", "rivalry", ["Zoro", "Zolo", "Roronoa Zolo"], [
    "A childhood promise still shapes my dream.", "I hunted pirates before I joined a pirate crew.", "I fight with three swords, including one held between my teeth."]],
  ["Shoyo Hinata", "Haikyu!!", "teamwork", ["Hinata", "Shouyou Hinata", "Hinata Shoyo"], [
    "Someone I saw on television made me want to compete.", "An opponent from middle school became the teammate I rely on most.", "At Karasuno, my quick attack depends on Kageyama’s set."]],
  ["Senku Ishigami", "Dr. Stone", "strategy", ["Senku", "Senkuu", "Ishigami Senku"], [
    "I kept track of time when I could barely move.", "Rebuilding everyday inventions takes up most of my waking hours.", "My Kingdom of Science wants to bring a petrified world back to life."]],
  ["Conan Edogawa", "Detective Conan", "mystery", ["Conan", "Edogawa Conan", "Shinichi Kudo", "Kudo Shinichi", "Jimmy Kudo"], [
    "Strangers underestimate me because of how young I look.", "I often let someone else take credit for my deductions.", "I wear a bow tie that changes my voice so a sleeping detective can speak."]],
  ["Tetsuya Kuroko", "Kuroko’s Basketball", "teamwork", ["Kuroko", "Kuroko Tetsuya"], [
    "My teammates benefit when people forget I’m there.", "Passing is where I make my presence felt.", "I was the phantom sixth man alongside the Generation of Miracles."]],
  ["Hikaru Shindo", "Hikaru no Go", "rivalry", ["Hikaru", "Shindo Hikaru", "Hikaru Shindou"], [
    "An unexpected teacher drew me into competition.", "A board in my grandfather’s attic changed my life.", "Sai guides me as I learn to place black and white stones."]],
  ["Chihaya Ayase", "Chihayafuru", "pace", ["Chihaya", "Ayase Chihaya"], [
    "Two childhood friends helped me find my own ambition.", "My hearing gives me an edge before my opponent can move.", "I reach for a karuta card as a reader recites a poem."]]
];
const normalize = value => value.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase().replace(/[^a-z0-9]/g, "");
const day = new Date().toISOString().slice(0, 10);
const dayNumber = Date.parse(day) / 86400000;
const [name, series, theme, aliases, clues] = mysteries[dayNumber % mysteries.length];
const key = "animle.daily." + day;
const el = id => document.getElementById(id);
let progress = { count: 1, outcome: "", guesses: [] };
try {
  const saved = JSON.parse(localStorage.getItem(key));
  if (saved && [1,2,3].includes(saved.count) && ["","won","revealed"].includes(saved.outcome) && Array.isArray(saved.guesses)) progress = saved;
} catch { /* A round also works without storage. */ }
function render(message = "") {
  el("date").textContent = "Daily mystery · " + day + " UTC";
  el("clues").replaceChildren(...clues.slice(0, progress.count).map(clue => {
    const li = document.createElement("li");
    li.textContent = clue;
    return li;
  }));
  el("round").hidden = Boolean(progress.outcome);
  el("next").textContent = progress.count === clues.length ? "Reveal answer" : "Next clue";
  el("ending").hidden = !progress.outcome;
  el("message").textContent = progress.outcome ? name + " · " + series : message;
  el("score").textContent = progress.outcome === "won" ? "Solved in " + progress.count + " of 3 clues." : "Answer revealed after 3 clues.";
  el("discover").href = "./?theme=" + theme;
  el("discover").textContent = "Find anime with " + (theme === "pace" ? "a brisk pace" : theme);
}
function save(message) {
  try { localStorage.setItem(key, JSON.stringify(progress)); } catch { /* Session only. */ }
  render(message);
}
function currentDay() {
  if (new Date().toISOString().startsWith(day)) return true;
  location.reload();
  return false;
}
function advance(message) {
  if (progress.count < clues.length) progress.count++;
  else progress.outcome = "revealed";
  save(message);
}
el("round").onsubmit = event => {
  event.preventDefault();
  if (!currentDay() || progress.outcome) return;
  const guess = normalize(el("answer").value);
  if (!guess || progress.guesses.includes(guess)) return render("Enter a different character name.");
  progress.guesses.push(guess);
  el("answer").value = "";
  if ([name, ...aliases].some(alias => normalize(alias) === guess)) {
    progress.outcome = "won";
    save();
  } else advance("That guess missed. Read the next clue and try again.");
};
el("next").onclick = () => { if (currentDay() && !progress.outcome) advance(""); };
el("share").onclick = async () => {
  const summary = "Animle · " + day + " · " + el("score").textContent;
  try { await navigator.clipboard.writeText(summary); el("share").textContent = "Copied"; }
  catch { el("score").textContent = summary; }
};
render();
