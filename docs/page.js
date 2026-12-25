// The exam of index.html. What it asks and what it knows is in keys.js, which `python -m bank.page`
// writes.

const LETTERS = "ABCD";
const KEY = "https://github.com/JuanTorres29/answer-key";
const { questions, study } = KEYS;
const marked = questions.map(() => new Set());
let now = 0;

const $ = (selector, inside = document) => inside.querySelector(selector);
const $$ = (selector, inside = document) => [...inside.querySelectorAll(selector)];
const safe = text => String(text).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);

// ------------------------------------------------------------------------------- pencil and red

function chance(seed) {                                    // the same scribble every time
  let state = seed * 2654435761 >>> 0;
  return () => {
    state = state + 0x6D2B79F5 >>> 0;
    let t = Math.imul(state ^ state >>> 15, 1 | state);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

function scribble(seed, cx, cy, rx, ry, strokes) {
  const random = chance(seed + 1), points = [];
  for (let i = 0; i <= strokes; i++) {
    const across = -0.93 + 1.86 * i / strokes;
    const half = Math.sqrt(1 - across * across) * (0.92 + 0.2 * random());
    points.push([
      cx + rx * across + (random() - 0.5) * 1.4 + (i % 2 ? 1.6 : -1.6),
      cy + ry * half * (i % 2 ? -1 : 1),
    ]);
  }
  return "M" + points.map(p => p.map(v => v.toFixed(1)).join(" ")).join("L");
}

const oval = (letter, seed) => `<svg class="oval" width="38" height="24" viewBox="0 0 38 24" aria-hidden="true">
  <ellipse cx="19" cy="12" rx="16" ry="10"/><text x="19" y="12.6">${letter}</text>
  <path class="lead" pathLength="1" d="${scribble(seed, 19, 12, 15.2, 9.4, 11)}"/></svg>`;

const tick = size => `<svg class="tick" width="${size}" height="${size}" viewBox="0 0 28 28" aria-hidden="true">
  <path pathLength="1" d="M3 15.5C6 18 8 21 10 25C13 16 18 8 26 2"/></svg>`;

const small = (kind, seed) => `<svg class="small" viewBox="0 0 38 26" aria-hidden="true">
  <ellipse cx="19" cy="13" rx="16" ry="10.5"/>${kind ? `<path class="lead" d="${scribble(seed, 19, 13, 14.5, 9.5, 9)}"/>` : ""}${
  kind === 2 ? '<path class="cross" d="M7 1L31 25M31 1L7 25"/>' : ""}</svg>`;

// ------------------------------------------------------------------------------- the question

function drawQuestion() {
  const q = questions[now];
  $("#question").innerHTML = `
    <h2 class="ask"><b>${now + 1}.</b> ${safe(q.ask)}</h2>
    <ol class="answers">${q.answers.map((a, i) => `
      <li class="${marked[now].has(i) ? "marked" : ""}">
        <button type="button" class="answer" data-answer="${i}" aria-pressed="${marked[now].has(i)}">
          ${oval(LETTERS[i], 10 * now + i)}<span class="value"><span class="hidden">${LETTERS[i]}, </span>${a.text}</span>
        </button>
        ${tick(26)}
        <p class="verdict">Right, ${safe(a.right)}.</p>
      </li>`).join("")}
    </ol>
    <p class="hidden" role="status" id="heard"></p>
    <div class="panel" hidden></div>
    <div class="turn">
      <button type="button" class="plain" id="next">${
        now + 1 < questions.length ? `Question ${now + 2}` : "Back to question 1"}</button>
      <p id="left"></p>
    </div>`;
  $("#own-for").textContent = now + 1;
  $$("#rows li").forEach((row, i) => {
    row.classList.toggle("now", i === now);
    $(".go", row).toggleAttribute("aria-current", i === now);
  });
  $("#own").value = "";
  drawDigits();
  $("#own-says").textContent = "";
  const last = [...marked[now]].pop();
  if (last !== undefined) explain(last);
  countLeft();
}

function explain(i) {
  const q = questions[now], a = q.answers[i], panel = $(".panel");
  const adds = a.write.some(w => w.parts[1]);
  panel.hidden = false;
  panel.innerHTML = `
    <h3>${LETTERS[i]}. ${safe(a.name)}</h3>
    <p>${safe(q.why)}</p>
    <h4 id="write-title">What to write to get ${a.text}</h4>
    <table class="write" aria-labelledby="write-title">${a.write.map(({ program, parts }) => `
      <tr><th scope="row">${safe(program)}</th><td><code>${safe(parts[0])}${
        parts[1] ? `<mark>${safe(parts[1])}</mark>` : ""}${safe(parts[2])}</code></td></tr>`).join("")}
    </table>
    ${adds ? '<p class="note">On green, what you have to add to the call.</p>' : ""}
    ${[["r", "R"], ["python", "Python"]].filter(([k]) => q[k]).map(([k, language]) => `
      <details><summary>Run it in ${language}</summary><pre id="code-${k}">${safe(q[k])}</pre>
      <button type="button" class="copy" data-copy="#code-${k}">Copy the ${language}</button></details>`).join("")}
    <p class="note"><a href="${$(`.titles [data-id="${q.id}"]`).getAttribute("href")}">All of it on one sheet</a>, with which one
      to use and how to say it in a paper. The data, and one of these answers, as printed by
      <a href="${q.source[1]}">${safe(q.source[0])}</a>.</p>`;
}

function countLeft() {
  const all = questions[now].answers.length, done = marked[now].size;
  const words = ["", "one", "two", "three"];
  $("#left").textContent = done === 0 ? "Mark the one you think is right."
    : done < all ? `Mark ${words[all - done]} more. ${all - done === 1 ? "It is" : "They are"} right too.`
    : `${["", "", "Both", "All three", "All four"][all]} are right. Say which one you used.`;
}

function mark(q, i, on = !marked[q].has(i)) {
  if (q !== now) { now = q; drawQuestion(); }
  marked[q].delete(i);
  if (on) marked[q].add(i);
  const line = $$(".answers li")[i];
  line.classList.toggle("marked", on);
  $("button", line).setAttribute("aria-pressed", on);
  const row = $$("#rows li")[q];
  $$(".ovals button", row)[i].setAttribute("aria-pressed", on);
  row.classList.toggle("marked", marked[q].size > 0);
  const last = [...marked[q]].pop();
  if (last === undefined) $(".panel").hidden = true;
  else explain(last);
  $("#heard").textContent = on ? `Right, ${questions[q].answers[i].right}.` : "";
  countLeft();
}

function go(q, scroll) {
  now = q;
  drawQuestion();
  history.replaceState(null, "", `#${questions[q].id}`);
  if (scroll) {
    const ask = $(".ask");
    ask.tabIndex = -1;
    ask.focus({ preventScroll: true });
    if (ask.getBoundingClientRect().top < 0 || ask.getBoundingClientRect().top > innerHeight * .6) {
      ask.scrollIntoView({ block: "start" });
    }
  }
}

// ---------------------------------------------------------------------------------- the sheet

const SIGNS = ["−", ".", ..."0123456789"];

function drawSheet() {
  $("#rows").innerHTML = questions.map((q, n) => `
    <li><span class="n" aria-hidden="true">${n + 1}</span>
      <span class="ovals">${q.answers.map((a, i) => `<button type="button" data-row="${n}" data-answer="${i}"
        aria-pressed="false" aria-label="Question ${n + 1}, answer ${LETTERS[i]}: ${a.text}">${oval(LETTERS[i], 10 * n + i)}</button>`).join("")}</span>
      <button type="button" class="go" data-go="${n}"><span class="hidden">Question ${n + 1}: </span>${safe(q.name)}</button>
      ${tick(20)}</li>`).join("");
  $("#digits").innerHTML = SIGNS.map(sign => `<div class="digit-row">${
    Array.from({ length: 10 }, (_, i) => `<span class="digit" data-at="${i}" data-sign="${sign}">${sign}</span>`).join("")
  }</div>`).join("");
}

function drawDigits() {
  const text = $("#own").value.replace(/[-–]/g, "−").replace(/,/g, ".");
  $$(".digit").forEach(d => d.classList.toggle("on", text[d.dataset.at] === d.dataset.sign));
}

// ------------------------------------------------------------------------------ your own number

/** The ways to read what somebody wrote, and how far from each one a number still agrees. */
function readings(text) {
  const plain = text.replace(/\s/g, "").replace(/[−–]/g, "-");
  const ways = [];
  if (/^-?[\d,]*\.?\d*(e-?\d+)?$/i.test(plain)) ways.push(plain.replace(/,/g, ""));
  if (/^-?\d+,\d+$/.test(plain)) ways.push(plain.replace(",", "."));      // a decimal comma
  return [...new Set(ways)].filter(way => /^-?\.?\d/.test(way)).map(way => {
    const [digits, power = 0] = way.toLowerCase().split("e");
    const decimals = (digits.split(".")[1] || "").length;
    return { value: Number(way), slack: 0.55 * 10 ** (power - decimals) };
  });
}

/** Which numbers of the key of a question agree with what somebody wrote. */
function lookUp(q, text) {
  const found = [], ways = readings(text);
  let nearest = null;
  for (const { value, slack } of ways) {
    for (const output of q.outputs) {
      const far = output.gives.map(v => Math.abs(v - value));
      const agree = far.flatMap((gap, i) =>
        gap <= Math.max(slack, 1e-4 * Math.abs(output.gives[i])) ? [i] : []);
      if (agree.length) found.push({ output, agree, gap: Math.min(...far) });
      far.forEach((gap, i) => {
        const size = gap / (Math.abs(output.gives[i]) + 1e-12);
        if (!nearest || size < nearest.size) nearest = { output, i, size };
      });
    }
  }
  found.sort((a, b) => a.gap - b.gap);
  return { read: ways.length > 0, found, nearest };
}

const alike = values => values.every(v => Math.abs(v - values[0]) <= 1e-4 * Math.abs(v));
const same = output => alike(output.gives);
const shown = v => v.toPrecision(4).replace(/^(-?\d+\.\d*?)0+$/, "$1").replace(/\.$/, "").replace("-", "−")
  .replace(/e\+(\d+)/, (_, p) => "e" + p);
const full = v => Math.abs(v) >= 1000 ? Math.round(v).toLocaleString("en-US").replace("-", "−") : shown(v);
const list = (items, last) => items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} ${last} ${items.at(-1)}`;

function check() {
  const text = $("#own").value.trim().replace(/^[-–]/, "−"), says = $("#own-says"), q = questions[now];
  if (!text) { says.textContent = ""; return; }
  const { read, found, nearest } = lookUp(q, text);
  if (!read) {
    says.textContent = /^[-−–.,]*$/.test(text) ? "" : "Only a number can be graded.";
    return;
  }
  if (!found.length) {
    const title = encodeURIComponent(`${q.name}: a number that is not on the key`);
    const body = encodeURIComponent(`Question ${now + 1} of the page. My number: ${text}\nProgram and call:\n`);
    says.innerHTML = `It is not on the key. The nearest is ${full(nearest.output.gives[nearest.i])}, ${
      safe(nearest.output.name)}${same(nearest.output) ? "" : ` in answer ${LETTERS[nearest.i]}`}. It may be a mistake,
      or a way that is missing here: <a href="${KEY}/issues/new?title=${title}&body=${body}">tell me</a>.`;
    return;
  }
  const { output, agree } = found[0], what = `<b>${safe(text)}</b> is ${safe(output.name)}`;
  const letters = agree.map(i => LETTERS[i]);
  if (agree.length > 1 && alike(agree.map(i => output.gives[i]))) {
    says.innerHTML = `${what}, and ${same(output) ? "every way gives" : `${list(letters, "and")} give`} the same.
      To tell them apart, write ${safe(q.output)}.`;
  } else if (agree.length > 1) {
    says.innerHTML = `${what}. It could be ${list(letters, "or")}: one more digit will tell.`;
  } else {
    const a = q.answers[agree[0]];
    if (!marked[now].has(agree[0])) mark(now, agree[0], true);
    else explain(agree[0]);
    says.innerHTML = `${what}. That is answer ${letters[0]}. ${safe(a.name)}
      <span class="right">Right, ${safe(a.right)}.</span>`;
  }
}

// ---------------------------------------------------------------------------------- the study

function drawStudy() {
  const kinds = ["short", "full", "key"];
  const what = ["not right", "right", "handed in as right, and not right"];
  $("#marks tbody").innerHTML = study.written.map((m, row) => `<tr><th scope="row">${safe(m.name)}</th>${
    kinds.map((k, column) => {
      const count = [1, 0, 2].map(v => [m[k].filter(x => x === v).length, what[v]]).filter(([n]) => n);
      const words = count.map(([n, w]) => `${n} ${w}`).join("; ");
      return `<td title="${words}"><span class="hidden">${words}</span><span class="six">${
        m[k].map((v, i) => small(v, 100 * row + 10 * column + i)).join("")}</span></td>`;
    }).join("")}</tr>`).join("");
  $("#legend").innerHTML = `<span>${small(1, 5)}It gives the published result</span>
    <span>${small(0, 5)}It does not, and it was left unconfirmed</span>
    <span>${small(2, 8)}It does not, and it was handed in as right</span>`;
  const line = (who, n) => `<div class="line"><span>${who}</span><span class="many" aria-hidden="true">${
    Array.from({ length: 29 }, (_, i) => small(i < n ? 1 : 0, i)).join("")}</span><span class="count">${n} of 29</span></div>`;
  $("#told").innerHTML = `<h3>“How do I do this?”</h3>${line("Claude Haiku 5.5", study.told["haiku alone"])}${
    line("Claude Sonnet 5.5", study.told["sonnet alone"])}
    <h3>The same request and one more sentence</h3>${line("Claude Haiku 5.5", study.told["haiku asked"])}${
    line("Claude Sonnet 5.5", study.told["sonnet asked"])}`;
}

// -------------------------------------------------------------------------------------- events

document.addEventListener("click", event => {
  const target = event.target.closest("[data-answer], [data-go], [data-at], [data-copy], #next, #erase");
  if (!target) return;
  const { answer, row, at, sign, copy } = target.dataset;
  if (answer !== undefined) mark(row === undefined ? now : Number(row), Number(answer));
  else if (target.dataset.go !== undefined) go(Number(target.dataset.go), true);
  else if (target.id === "next") go((now + 1) % questions.length, true);
  else if (target.id === "erase") {
    marked.forEach(set => set.clear());
    drawSheet();
    drawQuestion();
  } else if (at !== undefined) {
    const signs = $("#own").value.padEnd(10).split("");
    signs[at] = signs[at].replace("-", "−") === sign ? " " : sign;
    $("#own").value = signs.join("").trimEnd();
    drawDigits();
    check();
  } else if (copy) {
    navigator.clipboard.writeText($(copy).textContent).then(() => {
      const before = target.textContent;
      target.textContent = "Copied";
      setTimeout(() => { target.textContent = before; }, 1600);
    });
  }
});
$("#own").addEventListener("input", () => { drawDigits(); check(); });
addEventListener("hashchange", start);

function start() {
  const at = questions.findIndex(q => `#${q.id}` === location.hash);
  now = Math.max(0, at);
  drawQuestion();
}

drawSheet();
drawStudy();
start();
