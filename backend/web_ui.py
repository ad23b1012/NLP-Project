"""Self-contained interactive Story Council web app served at GET /."""

WEB_PLAYGROUND_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="icon" href="data:," />
  <title>The 5-Head Story Council — How AI Writes Stories</title>
  <style>
    :root {
      --bg: #f4f7ff;
      --card: #ffffff;
      --ink: #1b213a;
      --muted: #5a6482;
      --accent: #4263eb;
      --accent-soft: #e7edff;
      --gold: #f08c00;
      --green: #0ca678;
      --red: #e03131;
      --border: #dce3f5;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--ink);
      padding: 18px 20px 36px;
    }
    .wrap { max-width: 1180px; margin: 0 auto; }
    header {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
      gap: 12px; margin-bottom: 16px;
    }
    h1 { margin: 0; font-size: 1.65rem; letter-spacing: -0.02em; }
    .sub { color: var(--muted); font-size: 0.92rem; margin-top: 3px; }
    .pill-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .pill {
      background: var(--accent-soft); color: var(--accent); padding: 6px 12px;
      border-radius: 999px; font-weight: 700; font-size: 0.83rem;
    }
    .pill.gold { background: #fff3bf; color: #9c5700; }
    .pill.green { background: #e6fcf5; color: #087f5b; }
    .panel {
      background: var(--card); border: 2px solid var(--border); border-radius: 18px;
      padding: 16px 18px; margin-bottom: 16px; box-shadow: 0 6px 20px rgba(27,33,58,0.05);
    }
    .story-header {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
      gap: 8px; margin-bottom: 10px;
    }
    .story-box {
      font-size: 1.22rem; line-height: 1.8; min-height: 76px;
      background: #fffdf5; border: 2px dashed #ffd43b; border-radius: 14px; padding: 14px 16px;
    }
    .story-tok {
      display: inline-block; padding: 1px 4px; margin: 1px 1px; border-radius: 6px;
      transition: background-color 0.15s, opacity 0.2s, transform 0.1s;
    }
    .story-tok.punct { padding: 1px 1px; margin-left: -2px; }
    .story-tok.blind-past {
      opacity: 0.26; text-decoration: line-through; filter: grayscale(1);
    }
    .story-tok.blind-last {
      background: #ffe3e3; color: #a61e4d; font-weight: 800; padding: 1px 6px;
      border: 1.5px solid #ffa8a8;
    }
    .story-tok.focus-peak {
      outline: 2px solid #f08c00; font-weight: 700;
    }
    .controls {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px; margin-top: 14px; align-items: end;
    }
    label { display: block; font-size: 0.82rem; font-weight: 700; color: var(--muted); margin-bottom: 5px; }
    input[type="text"], select {
      width: 100%; padding: 9px 11px; border: 2px solid var(--border); border-radius: 10px;
      font-size: 0.92rem; background: #fff; color: var(--ink);
    }
    input[type="range"] { width: 100%; accent-color: var(--accent); }
    .btn-row { display: flex; flex-wrap: wrap; gap: 9px; margin-top: 14px; align-items: center; }
    button {
      border: 0; border-radius: 11px; padding: 9px 15px; font-weight: 700; font-size: 0.9rem;
      cursor: pointer; transition: transform 0.08s ease, opacity 0.15s;
    }
    button:active { transform: scale(0.97); }
    button:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-primary { background: var(--accent); color: #fff; }
    .btn-gold { background: var(--gold); color: #fff; }
    .btn-green { background: var(--green); color: #fff; }
    .btn-soft { background: #edf1ff; color: var(--ink); }
    .btn-outline { background: #fff; border: 2px solid var(--border); color: var(--ink); }
    .banner {
      margin-top: 12px; padding: 10px 12px; border-radius: 11px; font-size: 0.87rem;
      background: #f1f4ff; border: 1px solid #d5dffb; color: #364570;
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px;
    }
    .banner.warn { background: #fff5f5; border-color: #ffc9c9; color: #a51d24; }
    .heads-grid {
      display: grid; grid-template-columns: repeat(5, minmax(175px, 1fr));
      gap: 12px; margin-bottom: 16px;
    }
    @media (max-width: 980px) {
      .heads-grid { grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); }
    }
    .head-card {
      background: var(--card); border: 2px solid var(--border); border-radius: 16px;
      padding: 13px; position: relative; transition: 0.15s ease;
    }
    .head-card:hover { border-color: var(--accent); transform: translateY(-2px); }
    .head-card.sleeping { opacity: 0.6; background: #f3f5fb; border-style: dashed; }
    .head-card.winner { border-color: var(--green); box-shadow: 0 0 0 3px rgba(12,166,120,0.16); }
    .head-top {
      display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;
    }
    .head-title { font-weight: 800; font-size: 0.92rem; }
    .nap-btn {
      font-size: 0.74rem; padding: 3px 8px; border-radius: 999px;
      background: #edf1ff; color: var(--accent); border: 1px solid #cfd9ff;
    }
    .head-card.sleeping .nap-btn { background: #ffe3e3; color: #c92a2a; border-color: #ffc9c9; }
    .bubble {
      background: #eef2ff; border-radius: 11px; padding: 8px 10px; font-weight: 800;
      font-size: 1.05rem; display: flex; justify-content: space-between; align-items: center;
    }
    .bar-bg { height: 7px; background: #edf0f7; border-radius: 99px; margin: 8px 0; overflow: hidden; }
    .bar-fill { height: 100%; background: var(--accent); border-radius: 99px; width: 0%; transition: width 0.25s; }
    .clue { font-size: 0.81rem; color: var(--muted); min-height: 20px; }
    .mini-cands { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 8px; }
    .bet-chip {
      font-size: 0.77rem; padding: 3px 8px; border-radius: 999px;
      background: #f8f9ff; border: 1px solid var(--border); color: var(--ink);
    }
    .bet-chip.bet-active {
      background: #fff3bf; border-color: #f08c00; color: #8c4a00; font-weight: 800;
    }
    .two-col { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
    .chip {
      display: inline-block; background: #f1f4ff; border: 1px solid var(--border);
      border-radius: 999px; padding: 5px 11px; margin: 4px 4px 0 0; font-size: 0.85rem; font-weight: 600;
      cursor: pointer;
    }
    .chip.active-bet { background: #fff3bf; border-color: #f08c00; color: #8c4a00; }
    .guess-feedback {
      margin-top: 8px; font-size: 0.88rem; font-weight: 700; min-height: 22px;
    }
    svg.scatter {
      width: 100%; height: 220px; background: #fafbff; border: 1.5px solid var(--border);
      border-radius: 12px; margin-top: 10px;
    }
  </style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>The 5-Head Story Council</h1>
      <div class="sub">From-Scratch 5-Head Transformer &amp; <i>LLMs Unplugged</i> Interactive Lab</div>
    </div>
    <div class="pill-row">
      <div id="headsBadge" class="pill green">5 / 5 Heads Awake</div>
      <div id="scoreBadge" class="pill gold">Guess Score: 0</div>
      <div id="statusPill" class="pill">Checking model...</div>
    </div>
  </header>

  <section class="panel">
    <div class="story-header">
      <div>
        <b>Story Book</b>
        <span style="font-size:0.82rem; color:var(--muted); margin-left:8px;">
          (Hover any Head Card below to see which story words it looks at!)
        </span>
      </div>
      <label style="display:flex; align-items:center; gap:6px; margin:0; cursor:pointer; font-size:0.82rem;">
        <input id="allowBlindChk" type="checkbox" onchange="updateUIState()" />
        Allow Blind 1-Word Mode (when all 5 heads sleep)
      </label>
    </div>

    <div id="storyBox" class="story-box"></div>

    <div class="controls">
      <div>
        <label for="starterSelect">Story Starter (Demo Cases)</label>
        <select id="starterSelect" onchange="resetStory()">
          <option value="Once upon a time, a little dog">Once upon a time, a little dog</option>
          <option value="Lily wanted to eat a big red">Lily wanted to eat a big red (Head 1 "eat" demo!)</option>
          <option value="One sunny morning, a tiny rabbit hopped through the">One sunny morning, a tiny rabbit hopped through the</option>
          <option value="Deep in the ocean, a blue fish">Deep in the ocean, a blue fish</option>
        </select>
      </div>
      <div>
        <label for="customPrompt">Or Edit Story Directly</label>
        <div style="display:flex; gap:6px;">
          <input id="customPrompt" type="text" value="Once upon a time, a little dog" />
          <button class="btn-outline" onclick="applyCustomPrompt()">Set</button>
        </div>
      </div>
      <div>
        <label for="modeSelect">AI Brain Mode</label>
        <select id="modeSelect" onchange="previewCouncil()">
          <option value="transformer">5-Head Transformer</option>
          <option value="ngram">Dice Book (N-Gram)</option>
        </select>
      </div>
      <div>
        <label for="tempRange">Creativity (Temperature): <span id="tempVal">0.8</span></label>
        <input id="tempRange" type="range" min="0" max="1.5" step="0.1" value="0.8"
               oninput="document.getElementById('tempVal').textContent=this.value" onchange="previewCouncil()" />
      </div>
      <div>
        <label for="repRange">No-Echo Guard (Rep. Penalty): <span id="repVal">1.2</span></label>
        <input id="repRange" type="range" min="1.0" max="1.8" step="0.1" value="1.2"
               oninput="document.getElementById('repVal').textContent=this.value" onchange="previewCouncil()" />
      </div>
    </div>

    <div class="btn-row">
      <button class="btn-outline" onclick="previewCouncil()">Ask 5 Heads (Preview)</button>
      <button id="rollBtn" class="btn-primary" onclick="commitNextWord()">Add Most-Likely Word</button>
      <button id="write6Btn" class="btn-gold" onclick="autoWrite(6)">Write 6 Words</button>
      <button class="btn-green" onclick="readAloud()">Dramatic Reading</button>
      <button class="btn-soft" onclick="resetStory()">New Story</button>
      <button class="btn-soft" onclick="wakeAll()">Wake All Heads</button>
    </div>

    <div id="tipBanner" class="banner">
      <span>Loading Council...</span>
    </div>
    <div id="guessFeedback" class="guess-feedback"></div>
  </section>

  <section class="heads-grid" id="headsGrid"></section>

  <div class="two-col">
    <section class="panel">
      <b>Council Decision &amp; Layer-by-Layer X-Ray (Logit Lens)</b>
      <div style="font-size:0.83rem; color:var(--muted); margin-top:4px;">
        Click a candidate chip below (or on any Head Card) to test your next-word prediction.
      </div>
      <div id="overallTop" style="margin-top:8px;"></div>
      <div id="layerXray" style="margin-top:12px; font-size:0.9rem; color:var(--ink);"></div>
    </section>

    <section class="panel">
      <b>Word Friends (Trained Embeddings &amp; 2D Map)</b>
      <div style="display:flex; gap:8px; margin-top:8px;">
        <input id="friendInput" type="text" value="dog" placeholder="Type a word (e.g. dog, apple, rabbit, happy)" />
        <button class="btn-primary" onclick="findFriends()">Find</button>
      </div>
      <div id="friendsOut" style="margin-top:8px;"></div>
      <svg id="friendsSvg" class="scatter" viewBox="-170 -115 340 230"></svg>
    </section>
  </div>
</div>

<script>
const HEAD_TITLES = [
  "Head 1 (Student A)",
  "Head 2 (Student B)",
  "Head 3 (Student C)",
  "Head 4 (Student D)",
  "Head 5 (Student E)"
];

let currentStory = "Once upon a time, a little dog";
let lastPreview = null;
let hoveredHead = null;
let selectedBet = null;
let score = 0;
let streak = 0;
const muted = new Set();

function formatTok(tok) {
  if (tok === ".") return "End .";
  if (tok === ",") return "Comma ,";
  if (tok === "!") return "Wow !";
  if (tok === "?") return "Ask ?";
  return tok;
}

function esc(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function updateUIState() {
  const activeCount = 5 - muted.size;
  const badge = document.getElementById("headsBadge");
  badge.textContent = `${activeCount} / 5 Heads Awake`;
  badge.className = activeCount === 0 ? "pill" : "pill green";
  if (activeCount === 0) {
    badge.style.background = "#ffe3e3";
    badge.style.color = "#c92a2a";
  } else {
    badge.style.background = "";
    badge.style.color = "";
  }

  const allowBlind = document.getElementById("allowBlindChk").checked;
  const allSleeping = activeCount === 0;
  document.getElementById("rollBtn").disabled = allSleeping && !allowBlind;
  document.getElementById("write6Btn").disabled = allSleeping && !allowBlind;

  const banner = document.getElementById("tipBanner");
  if (allSleeping) {
    banner.className = "banner warn";
    banner.innerHTML = allowBlind
      ? `<span><b>Blind 1-Word Mode Active (0/5 Attention Heads):</b> Every faded word in the Story Book is invisible! Only the highlighted last word goes through the Embeddings + MLPs (so it acts like a 1-word Markov chain and loses the plot).</span>`
      : `<span><b>All 5 Attention Heads are sleeping!</b> Story generation is paused so you don't lose context. Wake at least 1 head, or tick <b>Allow Blind 1-Word Mode</b> above to observe 0-attention behavior.</span>`;
  } else if (muted.size > 0) {
    banner.className = "banner";
    banner.innerHTML = `<span><b>Nap Time Active:</b> ${muted.size} head(s) are muted across all 4 Transformer layers. Notice how changing the active computation can change the full model's prediction.</span>`;
  } else {
    banner.className = "banner";
    banner.innerHTML = `<span>Tip: Try <b>"Lily wanted to eat a big red"</b>, then click <b>Sleep</b> on Head 1 to watch the AI forget about eating and guess <b>"ball"</b> instead of <b>"apple"</b>!</span>`;
  }

  renderStoryTokens();
}

function renderStoryTokens() {
  const box = document.getElementById("storyBox");
  const toks = (lastPreview && lastPreview.context_tokens && lastPreview.context_tokens.length)
    ? lastPreview.context_tokens
    : currentStory.split(/\s+/);
  const allSleeping = muted.size >= 5;

  let attnArr = null;
  let peakIdx = -1;
  if (!allSleeping && hoveredHead !== null && lastPreview && lastPreview.heads) {
    const hObj = lastPreview.heads.find(h => h.head === hoveredHead);
    if (hObj && !hObj.sleeping && Array.isArray(hObj.token_attentions)) {
      attnArr = hObj.token_attentions;
      peakIdx = hObj.looked_at_index;
    }
  }

  box.innerHTML = toks.map((tok, i) => {
    const isPunct = /^[.,!?;:]$/.test(tok);
    let cls = "story-tok" + (isPunct ? " punct" : "");
    let style = "";
    let title = "";
    if (allSleeping) {
      if (i < toks.length - 1) {
        cls += " blind-past";
        title = "Invisible (all attention heads sleeping)";
      } else {
        cls += " blind-last";
        title = "Only visible token (no attention)";
      }
    } else if (attnArr && i < attnArr.length) {
      const w = attnArr[i];
      const alpha = Math.min(0.85, (w / 45.0));
      if (w > 2) {
        style = `background: rgba(66, 99, 235, ${alpha.toFixed(2)}); color: ${alpha > 0.45 ? "#fff" : "#1b213a"};`;
      }
      if (i === peakIdx) cls += " focus-peak";
      title = `Head ${hoveredHead} attention: ${w}%`;
    }
    const display = i === 0 ? tok.charAt(0).toUpperCase() + tok.slice(1) : tok;
    return `<span class="${cls}" style="${style}" title="${esc(title)}">${esc(display)}</span>`;
  }).join(" ");
}

async function fetchStep() {
  const payload = {
    prompt: currentStory,
    temperature: parseFloat(document.getElementById("tempRange").value),
    repetition_penalty: parseFloat(document.getElementById("repRange").value),
    mode: document.getElementById("modeSelect").value,
    muted_heads: Array.from(muted),
    // The displayed full-model leader is the word this normal UI will add.
    // Weighted sampling is reserved for callers that explicitly opt into it.
    selection_mode: "most_likely"
  };
  const res = await fetch("/step", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  return await res.json();
}

async function previewCouncil() {
  lastPreview = await fetchStep();
  updateUIState();
  renderHeads(lastPreview);
  renderDetails(lastPreview);
}

async function commitNextWord() {
  if (muted.size >= 5 && !document.getElementById("allowBlindChk").checked) {
    updateUIState();
    return;
  }
  const stepData = await fetchStep();
  const winner = stepData.chosen_word;

  const fb = document.getElementById("guessFeedback");
  if (selectedBet !== null) {
    const top3 = (stepData.overall_top || []).slice(0, 3).map(c => c.word);
    if (selectedBet === winner) {
      score += 10;
      streak += 1;
      fb.style.color = "#087f5b";
      fb.textContent = `Bullseye! You bet "${selectedBet}" and "${winner}" won! (+10 pts, Streak: ${streak})`;
    } else if (top3.includes(selectedBet)) {
      score += 5;
      streak += 1;
      fb.style.color = "#b36b00";
      fb.textContent = `Close! The full model chose "${winner}", and your bet "${selectedBet}" was in the Top 3! (+5 pts)`;
    } else {
      streak = 0;
      fb.style.color = "#c92a2a";
      fb.textContent = `The full model chose "${winner}" instead of "${selectedBet}". Try another prediction!`;
    }
    document.getElementById("scoreBadge").textContent = `Guess Score: ${score}`;
    selectedBet = null;
  } else {
    fb.style.color = "#364570";
    fb.textContent = `Added "${formatTok(winner)}" to the story! (Click any candidate chip to bet on the next word.)`;
  }

  currentStory = stepData.updated_story;
  document.getElementById("customPrompt").value = currentStory;
  await previewCouncil();
}

async function autoWrite(n) {
  for (let i = 0; i < n; i++) {
    if (muted.size >= 5 && !document.getElementById("allowBlindChk").checked) break;
    await commitNextWord();
    await new Promise(r => setTimeout(r, 140));
  }
}

function toggleHead(h) {
  if (muted.has(h)) muted.delete(h); else muted.add(h);
  previewCouncil();
}

function wakeAll() {
  muted.clear();
  previewCouncil();
}

function resetStory() {
  currentStory = document.getElementById("starterSelect").value;
  document.getElementById("customPrompt").value = currentStory;
  selectedBet = null;
  document.getElementById("guessFeedback").textContent = "";
  previewCouncil();
}

function applyCustomPrompt() {
  const val = document.getElementById("customPrompt").value.trim();
  if (!val) return;
  currentStory = val;
  selectedBet = null;
  previewCouncil();
}

function placeBet(word) {
  selectedBet = (selectedBet === word) ? null : word;
  document.getElementById("guessFeedback").style.color = "#9c5700";
  document.getElementById("guessFeedback").textContent = selectedBet
    ? `Prediction locked on "${formatTok(selectedBet)}" — click "Add Most-Likely Word" to check it!`
    : "";
  if (lastPreview) {
    renderHeads(lastPreview);
    renderDetails(lastPreview);
  }
}

function renderHeads(data) {
  const grid = document.getElementById("headsGrid");
  const heads = (data && data.heads) || [];
  const topWinner = (data && data.overall_top && data.overall_top[0]) ? data.overall_top[0].word : null;

  grid.innerHTML = heads.map((h, i) => {
    const isSleep = h.sleeping;
    const matchesFullModel = !isSleep && h.top_word === topWinner;
    const candsHtml = isSleep ? "" : (h.top_candidates || []).map(c => {
      const betCls = selectedBet === c.word ? "bet-chip bet-active" : "bet-chip";
      return `<button class="${betCls}" onclick="event.stopPropagation(); placeBet('${esc(c.word)}')">${esc(formatTok(c.word))} ${c.probability}%</button>`;
    }).join("");

    return `<div class="head-card ${isSleep ? "sleeping" : ""} ${matchesFullModel ? "winner" : ""}"
                 onmouseenter="hoveredHead=${h.head}; renderStoryTokens();"
                 onmouseleave="hoveredHead=null; renderStoryTokens();">
      <div class="head-top">
        <div class="head-title">${HEAD_TITLES[i] || h.name}</div>
        <button class="nap-btn" onclick="toggleHead(${h.head})">${isSleep ? "Wake" : "Sleep"}</button>
      </div>
      <div class="bubble">
        <span>${esc(formatTok(h.top_word))}</span>
        <span>head score ${h.probability}%</span>
      </div>
      <div class="bar-bg"><div class="bar-fill" style="width:${Math.min(100, h.probability)}%"></div></div>
      <div class="clue">${isSleep ? "Sleeping across all 4 layers" : `Looked at: <b>"${esc(h.looked_at_word)}"</b> (${h.attention_strength}%)`}</div>
      <div class="mini-cands">${isSleep ? "" : "<small>This head's ideas</small>"}${candsHtml}</div>
    </div>`;
  }).join("");
}

function renderDetails(data) {
  const topEl = document.getElementById("overallTop");
  topEl.innerHTML = (data.overall_top || []).filter(c => c.probability > 0).map(c => {
    const cls = selectedBet === c.word ? "chip active-bet" : "chip";
    return `<span class="${cls}" onclick="placeBet('${esc(c.word)}')">${esc(formatTok(c.word))} (${c.probability}%)</span>`;
  }).join("");

  const layerEl = document.getElementById("layerXray");
  if (data.layers && data.layers.length) {
    layerEl.innerHTML = "<b>Layer-by-Layer Thinking:</b><br/>" + data.layers.map(l =>
      `<span class="chip" style="cursor:default;">Layer ${l.layer}: ${esc(formatTok(l.top_word))} (${l.probability}%)</span>`
    ).join("");
  } else {
    layerEl.innerHTML = "<i>Dice Book (N-Gram) counts word followers directly without neural layers.</i>";
  }
}

async function findFriends(wordOverride) {
  const input = document.getElementById("friendInput");
  const word = (wordOverride || input.value).trim().toLowerCase();
  if (!word) return;
  input.value = word;
  const res = await fetch(`/neighbors?word=${encodeURIComponent(word)}&top_k=6`);
  const data = await res.json();
  const out = document.getElementById("friendsOut");
  const svg = document.getElementById("friendsSvg");

  if (!data.friends.length) {
    out.innerHTML = `No friends found for "<b>${esc(word)}</b>" in vocabulary.`;
    svg.innerHTML = "";
    return;
  }

  out.innerHTML = `<div style="font-size:0.8rem; color:var(--muted);">Source: <code>${esc(data.source)}</code> (click any word to jump)</div>` +
    data.friends.map(f => `<span class="chip" onclick="findFriends('${esc(f.word)}')">${esc(f.word)} (${f.similarity}%)</span>`).join("");

  // Plot 2D PCA coordinates from trained embeddings.
  const pts = data.friends.map(f => {
    const sx = ((typeof f.x === "number") ? f.x : 0) * 0.95;
    const sy = ((typeof f.y === "number") ? f.y : 0) * 0.65;
    return { ...f, sx, sy };
  });
  svg.innerHTML = `
    <line x1="-165" y1="0" x2="165" y2="0" stroke="#e5e9f5" stroke-dasharray="3,3"/>
    <line x1="0" y1="-110" x2="0" y2="110" stroke="#e5e9f5" stroke-dasharray="3,3"/>
    ${pts.map(p => `<line x1="0" y1="0" x2="${p.sx}" y2="${p.sy}" stroke="#bac8ff" stroke-width="1.5"/>`).join("")}
    <circle cx="0" cy="0" r="8" fill="#f08c00" stroke="#fff" stroke-width="2"/>
    <text x="0" y="-12" text-anchor="middle" font-size="12" font-weight="800" fill="#9c5700">${esc(word)}</text>
    ${pts.map(p => `
      <g style="cursor:pointer;" onclick="findFriends('${esc(p.word)}')">
        <circle cx="${p.sx}" cy="${p.sy}" r="6" fill="#4263eb" stroke="#fff" stroke-width="1.5"/>
        <text x="${p.sx}" y="${p.sy - 9}" text-anchor="middle" font-size="11" font-weight="700" fill="#1b213a">${esc(p.word)} (${p.similarity}%)</text>
      </g>
    `).join("")}
  `;
}

function readAloud() {
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(currentStory);
    utter.rate = 0.95;
    window.speechSynthesis.speak(utter);
  }
}

async function init() {
  try {
    const res = await fetch("/health");
    const data = await res.json();
    document.getElementById("statusPill").textContent = data.transformer_ready
      ? `5-Head Model (${(data.transformer_params/1e6).toFixed(2)}M params)`
      : `Dice Book Sample Mode`;
  } catch (e) {
    document.getElementById("statusPill").textContent = "Server offline";
  }
  await previewCouncil();
  await findFriends("dog");
}

init();
</script>
</body>
</html>
"""
