(() => {
  const GRID_SIZE = 9;
  const PERSONA_LABELS = {
    sports_fan: "Sports fan (3 misses)",
    entertainment_fan: "Entertainment fan (4 misses)",
    current_affairs_fan: "Current affairs fan (6 misses)",
  };
  const MISS_LIMITS = {
    sports_fan: 3,
    entertainment_fan: 4,
    current_affairs_fan: 6,
  };

  const state = {
    overview: null,
    puzzle: null,
    wordsById: {},
    cellWords: {},
    startNums: {},
    userGrid: [],
    selectedCell: null,
    direction: "across",
    activeWordId: null,
    checked: false,
    replayPersona: "sports_fan",
    replayStep: 0,
  };

  const $ = (sel) => document.querySelector(sel);
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  function cellKey(r, c) {
    return `${r},${c}`;
  }

  function wordCells(word) {
    const cells = [];
    const dr = word.direction === "down" ? 1 : 0;
    const dc = word.direction === "across" ? 1 : 0;
    for (let i = 0; i < word.answer.length; i += 1) {
      cells.push([word.row - 1 + dr * i, word.col - 1 + dc * i]);
    }
    return cells;
  }

  function initPuzzleMeta(puzzle) {
    state.puzzle = puzzle;
    state.wordsById = {};
    state.cellWords = {};
    state.startNums = {};
    state.userGrid = Array.from({ length: GRID_SIZE }, () => Array(GRID_SIZE).fill(""));
    state.checked = false;
    state.replayStep = 0;

    for (const w of puzzle.words) {
      state.wordsById[w.id] = w;
      const num = w.id.replace(/[AD]$/, "");
      state.startNums[cellKey(w.row - 1, w.col - 1)] = num;
      for (const [r, c] of wordCells(w)) {
        const k = cellKey(r, c);
        if (!state.cellWords[k]) state.cellWords[k] = [];
        state.cellWords[k].push(w.id);
      }
    }

    const first = puzzle.words.find((w) => w.direction === "across") || puzzle.words[0];
    state.direction = first.direction;
    state.activeWordId = first.id;
    state.selectedCell = [first.row - 1, first.col - 1];
    state.replayPersona = (puzzle.plays[0] && puzzle.plays[0].persona) || "sports_fan";
  }

  function renderBanner() {
    const p = state.puzzle;
    $("#puzzle-title").textContent = `${p.puzzle_id} — ${p.news_date}`;
    const scoreText = (p.plays || [])
      .map((pl) => `${pl.persona}: ${pl.words_solved}/8`)
      .join(" · ");
    $("#puzzle-meta").textContent = `${p.words.length} connected words · 9×9 grid · ${scoreText}`;
  }

  function updateActiveClue() {
    const w = state.wordsById[state.activeWordId];
    if (!w) return;
    $("#active-clue-id").textContent = w.id;
    $("#active-clue-text").textContent = `${w.clue} (${w.answer.length})`;
  }

  function renderPlayGrid() {
    const gridEl = $("#grid");
    gridEl.textContent = "";
    const activeCells = new Set(
      state.activeWordId ? wordCells(state.wordsById[state.activeWordId]).map(([r, c]) => cellKey(r, c)) : []
    );

    for (let r = 0; r < GRID_SIZE; r += 1) {
      for (let c = 0; c < GRID_SIZE; c += 1) {
        const solCh = state.puzzle.grid[r][c];
        const cell = el("div", "cell");
        if (solCh === "#") {
          cell.classList.add("block");
          gridEl.appendChild(cell);
          continue;
        }

        const k = cellKey(r, c);
        if (activeCells.has(k)) cell.classList.add("in-word");
        if (state.selectedCell && state.selectedCell[0] === r && state.selectedCell[1] === c) {
          cell.classList.add("focused");
        }
        const val = state.userGrid[r][c];
        if (state.checked && val) {
          cell.classList.add(val === solCh ? "correct" : "wrong");
        }

        if (state.startNums[k]) {
          cell.appendChild(el("span", "cell-num", state.startNums[k]));
        }

        const input = el("input");
        input.type = "text";
        input.maxLength = 1;
        input.value = val;
        input.dataset.r = String(r);
        input.dataset.c = String(c);
        input.setAttribute("aria-label", `Row ${r + 1} Column ${c + 1}`);
        input.addEventListener("click", () => handleCellClick(r, c));
        input.addEventListener("focus", () => selectCell(r, c, false));
        input.addEventListener("keydown", (e) => handleKeyDown(e, r, c));
        input.addEventListener("input", (e) => handleInput(e, r, c));
        cell.appendChild(input);
        gridEl.appendChild(cell);
      }
    }

    updateActiveClue();
    renderClueLists();
  }

  function focusCellInput(r, c) {
    const inp = document.querySelector(`#grid input[data-r="${r}"][data-c="${c}"]`);
    if (inp) inp.focus();
  }

  function selectCell(r, c, toggleIfSame) {
    const k = cellKey(r, c);
    const ids = state.cellWords[k] || [];
    if (!ids.length) return;
    if (toggleIfSame && state.selectedCell && state.selectedCell[0] === r && state.selectedCell[1] === c && ids.length > 1) {
      const other = ids.find((id) => id !== state.activeWordId);
      if (other) {
        state.activeWordId = other;
        state.direction = state.wordsById[other].direction;
      }
    } else {
      const matchingDir = ids.find((id) => state.wordsById[id].direction === state.direction);
      state.activeWordId = matchingDir || ids[0];
      state.direction = state.wordsById[state.activeWordId].direction;
    }
    state.selectedCell = [r, c];
    syncGridHighlight();
  }

  function handleCellClick(r, c) {
    selectCell(r, c, true);
  }

  function syncGridHighlight() {
    const activeCells = new Set(
      state.activeWordId ? wordCells(state.wordsById[state.activeWordId]).map(([r, c]) => cellKey(r, c)) : []
    );
    document.querySelectorAll("#grid input").forEach((inp) => {
      const r = Number(inp.dataset.r);
      const c = Number(inp.dataset.c);
      const cell = inp.parentElement;
      const k = cellKey(r, c);
      cell.classList.toggle("in-word", activeCells.has(k));
      cell.classList.toggle(
        "focused",
        Boolean(state.selectedCell && state.selectedCell[0] === r && state.selectedCell[1] === c)
      );
    });
    updateActiveClue();
    document.querySelectorAll(".clue-item").forEach((li) => {
      li.classList.toggle("active", li.dataset.wordId === state.activeWordId);
    });
  }

  function moveWithinWord(r, c, delta) {
    const w = state.wordsById[state.activeWordId];
    if (!w) return;
    const cells = wordCells(w);
    const idx = cells.findIndex(([cr, cc]) => cr === r && cc === c);
    const next = cells[idx + delta];
    if (next) {
      state.selectedCell = next;
      focusCellInput(next[0], next[1]);
      syncGridHighlight();
    }
  }

  function handleInput(e, r, c) {
    const ch = (e.target.value || "").replace(/[^a-zA-Z]/g, "").toUpperCase().slice(-1);
    e.target.value = ch;
    state.userGrid[r][c] = ch;
    state.checked = false;
    e.target.parentElement.classList.remove("correct", "wrong");
    $("#status-line").textContent = "";
    if (ch) moveWithinWord(r, c, 1);
  }

  function handleKeyDown(e, r, c) {
    if (e.key === "Backspace" && !state.userGrid[r][c]) {
      e.preventDefault();
      moveWithinWord(r, c, -1);
      return;
    }
    if (e.key === "Backspace") {
      state.userGrid[r][c] = "";
      e.target.value = "";
      state.checked = false;
      e.target.parentElement.classList.remove("correct", "wrong");
      return;
    }
    const moves = {
      ArrowRight: [0, 1],
      ArrowLeft: [0, -1],
      ArrowDown: [1, 0],
      ArrowUp: [-1, 0],
    };
    if (moves[e.key]) {
      e.preventDefault();
      const [dr, dc] = moves[e.key];
      let nr = r + dr;
      let nc = c + dc;
      while (nr >= 0 && nr < GRID_SIZE && nc >= 0 && nc < GRID_SIZE) {
        if (state.puzzle.grid[nr][nc] !== "#") {
          state.selectedCell = [nr, nc];
          focusCellInput(nr, nc);
          syncGridHighlight();
          break;
        }
        nr += dr;
        nc += dc;
      }
    }
  }

  function renderClueLists() {
    const acrossEl = $("#clues-across");
    const downEl = $("#clues-down");
    acrossEl.textContent = "";
    downEl.textContent = "";

    const sorted = [...state.puzzle.words].sort((a, b) => {
      const na = Number(a.id.replace(/[AD]$/, ""));
      const nb = Number(b.id.replace(/[AD]$/, ""));
      return na - nb;
    });

    for (const w of sorted) {
      const li = el("li", `clue-item${w.id === state.activeWordId ? " active" : ""}`);
      li.dataset.wordId = w.id;

      const btn = el("button");
      btn.type = "button";
      const strong = el("strong", "", `${w.id}. `);
      btn.appendChild(strong);
      btn.appendChild(document.createTextNode(`${w.clue} (${w.answer.length})`));
      btn.addEventListener("click", () => {
        state.activeWordId = w.id;
        state.direction = w.direction;
        state.selectedCell = [w.row - 1, w.col - 1];
        focusCellInput(w.row - 1, w.col - 1);
        syncGridHighlight();
      });
      li.appendChild(btn);

      const meta = el("div", "clue-meta");
      meta.appendChild(el("span", "topic-tag", `${w.topic.replace("_", " ")} · ${w.source.published_date}`));
      if (w.source.url && w.source.url.startsWith("http")) {
        const a = el("a", "", "Source ↗");
        a.href = w.source.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        meta.appendChild(a);
      }
      li.appendChild(meta);

      (w.direction === "across" ? acrossEl : downEl).appendChild(li);
    }
  }

  function checkGrid() {
    state.checked = true;
    let total = 0;
    let right = 0;
    for (let r = 0; r < GRID_SIZE; r += 1) {
      for (let c = 0; c < GRID_SIZE; c += 1) {
        const solCh = state.puzzle.grid[r][c];
        if (solCh === "#") continue;
        total += 1;
        if (state.userGrid[r][c] === solCh) right += 1;
      }
    }
    renderPlayGrid();
    $("#status-line").textContent =
      right === total ? `Solved! ${right}/${total} letters correct.` : `${right}/${total} letters match the solution.`;
  }

  function revealWord() {
    const w = state.wordsById[state.activeWordId];
    if (!w) return;
    wordCells(w).forEach(([r, c], i) => {
      state.userGrid[r][c] = w.answer[i];
    });
    state.checked = true;
    renderPlayGrid();
  }

  function revealAll() {
    for (let r = 0; r < GRID_SIZE; r += 1) {
      for (let c = 0; c < GRID_SIZE; c += 1) {
        if (state.puzzle.grid[r][c] !== "#") state.userGrid[r][c] = state.puzzle.grid[r][c];
      }
    }
    state.checked = true;
    renderPlayGrid();
    $("#status-line").textContent = "Solution revealed.";
  }

  function clearGrid() {
    state.userGrid = Array.from({ length: GRID_SIZE }, () => Array(GRID_SIZE).fill(""));
    state.checked = false;
    $("#status-line").textContent = "";
    renderPlayGrid();
  }

  function renderReplay() {
    const p = state.puzzle;
    const sw = $("#persona-switch");
    sw.textContent = "";
    for (const pl of p.plays || []) {
      const btn = el(
        "button",
        `btn btn-persona${pl.persona === state.replayPersona ? " active" : ""}`,
        pl.persona.replace(/_/g, " ")
      );
      btn.type = "button";
      btn.addEventListener("click", () => {
        state.replayPersona = pl.persona;
        state.replayStep = pl.attempts.length;
        renderReplay();
      });
      sw.appendChild(btn);
    }

    const play = (p.plays || []).find((pl) => pl.persona === state.replayPersona);
    if (!play) return;
    const attempts = play.attempts || [];
    state.replayStep = Math.max(0, Math.min(state.replayStep, attempts.length));

    const revealed = Array.from({ length: GRID_SIZE }, () => Array(GRID_SIZE).fill(""));
    let streak = 0;
    const solvedSet = new Set();
    for (let i = 0; i < state.replayStep; i += 1) {
      const att = attempts[i];
      const w = state.wordsById[att.word];
      if (!w) continue;
      if (att.guess === w.answer) {
        streak = 0;
        solvedSet.add(w.id);
        wordCells(w).forEach(([r, c], idx) => {
          revealed[r][c] = w.answer[idx];
        });
      } else {
        streak += 1;
      }
    }

    const limit = MISS_LIMITS[play.persona] || 3;
    const metrics = $("#persona-metrics");
    metrics.textContent = "";
    metrics.appendChild(el("span", "metric-chip", PERSONA_LABELS[play.persona] || play.persona));
    const scoreChip = el(
      "span",
      `metric-chip ${solvedSet.size >= 5 && solvedSet.size <= 6 ? "good" : ""}`,
      `Solved: ${solvedSet.size}/8`
    );
    metrics.appendChild(scoreChip);
    metrics.appendChild(
      el("span", `metric-chip ${streak >= limit ? "bad" : ""}`, `Miss streak: ${streak}/${limit}`)
    );
    metrics.appendChild(el("span", "metric-chip", `Final gave_up: ${play.gave_up ? "true" : "false"}`));

    const gridEl = $("#replay-grid");
    gridEl.textContent = "";
    const curAtt = state.replayStep > 0 ? attempts[state.replayStep - 1] : null;
    const curCells = new Set(
      curAtt && state.wordsById[curAtt.word] ? wordCells(state.wordsById[curAtt.word]).map(([r, c]) => cellKey(r, c)) : []
    );

    for (let r = 0; r < GRID_SIZE; r += 1) {
      for (let c = 0; c < GRID_SIZE; c += 1) {
        const ch = p.grid[r][c];
        const cell = el("div", "cell");
        if (ch === "#") {
          cell.classList.add("block");
          gridEl.appendChild(cell);
          continue;
        }
        const k = cellKey(r, c);
        if (curCells.has(k)) {
          const isOk = curAtt && state.wordsById[curAtt.word] && curAtt.guess === state.wordsById[curAtt.word].answer;
          cell.classList.add(isOk ? "correct" : "wrong");
        } else if (revealed[r][c]) {
          cell.classList.add("in-word");
        }
        if (state.startNums[k]) cell.appendChild(el("span", "cell-num", state.startNums[k]));
        if (revealed[r][c]) cell.appendChild(el("span", "cell-letter", revealed[r][c]));
        gridEl.appendChild(cell);
      }
    }

    $("#step-indicator").textContent = `Step ${state.replayStep} / ${attempts.length}`;

    const logEl = $("#attempt-log");
    logEl.textContent = "";
    attempts.forEach((att, idx) => {
      const w = state.wordsById[att.word];
      const ok = w && att.guess === w.answer;
      const row = el(
        "li",
        `attempt-row ${ok ? "ok" : "miss"}${idx + 1 === state.replayStep ? " current" : ""}${
          idx >= state.replayStep ? " future" : ""
        }`
      );
      const left = el("span", "", "");
      left.appendChild(el("span", "attempt-word", `${idx + 1}. ${att.word} `));
      left.appendChild(document.createTextNode(`→ ${att.guess || "<empty>"}`));
      row.appendChild(left);
      row.appendChild(el("span", "", ok ? "Solved" : "Miss"));
      row.addEventListener("click", () => {
        state.replayStep = idx + 1;
        renderReplay();
      });
      logEl.appendChild(row);
    });
  }

  function renderLearning() {
    const ov = state.overview;
    if (!ov) return;
    const pol = ov.policy;
    const logs = ov.improvement_log || [];

    $("#policy-summary").textContent = pol
      ? `Policy rev ${pol.metadata.revision} · difficulty=${pol.difficulty.word_familiarity.toFixed(2)}`
      : "No policy yet";

    const lessonsEl = $("#policy-lessons");
    lessonsEl.textContent = "";
    const lessons = (pol && pol.lessons) || [];
    if (!lessons.length) {
      lessonsEl.appendChild(el("li", "muted", "No lessons recorded yet."));
    } else {
      for (const l of lessons) lessonsEl.appendChild(el("li", "", l));
    }

    const paramsEl = $("#policy-params");
    paramsEl.textContent = "";
    if (pol) {
      const pairs = [
        ["Revision", String(pol.metadata.revision)],
        ["Word familiarity", pol.difficulty.word_familiarity.toFixed(2)],
        ["Clue directness", pol.difficulty.clue_directness.toFixed(2)],
        ["Clue specificity", pol.difficulty.clue_specificity.toFixed(2)],
      ];
      for (const [k, v] of pairs) {
        paramsEl.appendChild(el("dt", "", k));
        paramsEl.appendChild(el("dd", "", v));
      }
    }

    renderScoreChart(logs);

    const tbody = $("#round-tbody");
    tbody.textContent = "";
    logs.forEach((entry, idx) => {
      const tr = el("tr");
      tr.appendChild(el("td", "", `R${idx + 1}`));
      tr.appendChild(el("td", "", entry.news_date));
      for (const pid of ["sports_fan", "entertainment_fan", "current_affairs_fan"]) {
        const val = entry.persona_solved[pid];
        const td = el("td");
        const cls = val >= 5 && val <= 6 ? "target" : val <= 4 ? "hard" : "easy";
        td.appendChild(el("span", `score-pill ${cls}`, `${val}/8`));
        tr.appendChild(td);
      }
      const ch = (entry.changed_fields || [])[0];
      tr.appendChild(el("td", "", ch ? `${ch.old_value.toFixed(2)} → ${ch.new_value.toFixed(2)}` : "unchanged"));
      const tdLessons = el("td");
      const ul = el("ul", "lesson-list");
      for (const ls of entry.lessons_learned || []) ul.appendChild(el("li", "", ls));
      tdLessons.appendChild(ul);
      tr.appendChild(tdLessons);
      tbody.appendChild(tr);
    });
  }

  function renderScoreChart(logs) {
    const wrap = $("#score-chart");
    wrap.textContent = "";
    if (!logs.length) {
      wrap.appendChild(el("p", "muted", "No training rounds logged yet."));
      return;
    }

    const svgNS = "http://www.w3.org/2000/svg";
    const W = 720;
    const H = 230;
    const padL = 42;
    const padR = 24;
    const padT = 18;
    const padB = 34;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const xPos = (i) => (logs.length === 1 ? padL + plotW / 2 : padL + (i / (logs.length - 1)) * plotW);
    const yPos = (v) => padT + ((8 - v) / 8) * plotH;

    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Persona solve counts across training rounds");

    // Target 5-6 band
    const band = document.createElementNS(svgNS, "rect");
    band.setAttribute("x", String(padL));
    band.setAttribute("y", String(yPos(6)));
    band.setAttribute("width", String(plotW));
    band.setAttribute("height", String(yPos(5) - yPos(6)));
    band.setAttribute("fill", "#dcfce7");
    svg.appendChild(band);

    for (let y = 0; y <= 8; y += 2) {
      const line = document.createElementNS(svgNS, "line");
      line.setAttribute("x1", String(padL));
      line.setAttribute("x2", String(W - padR));
      line.setAttribute("y1", String(yPos(y)));
      line.setAttribute("y2", String(yPos(y)));
      line.setAttribute("stroke", "#e6e0d6");
      svg.appendChild(line);

      const lbl = document.createElementNS(svgNS, "text");
      lbl.setAttribute("x", String(padL - 8));
      lbl.setAttribute("y", String(yPos(y) + 4));
      lbl.setAttribute("text-anchor", "end");
      lbl.setAttribute("font-size", "11");
      lbl.setAttribute("fill", "#5c5851");
      lbl.textContent = String(y);
      svg.appendChild(lbl);
    }

    logs.forEach((entry, i) => {
      const lbl = document.createElementNS(svgNS, "text");
      lbl.setAttribute("x", String(xPos(i)));
      lbl.setAttribute("y", String(H - 12));
      lbl.setAttribute("text-anchor", "middle");
      lbl.setAttribute("font-size", "11");
      lbl.setAttribute("fill", "#5c5851");
      lbl.textContent = `R${i + 1} (${entry.news_date.slice(5)})`;
      svg.appendChild(lbl);
    });

    const series = [
      { id: "sports_fan", color: "#1d4ed8" },
      { id: "entertainment_fan", color: "#b45309" },
      { id: "current_affairs_fan", color: "#15803d" },
    ];
    for (const s of series) {
      const pts = logs.map((e, i) => `${xPos(i)},${yPos(e.persona_solved[s.id])}`).join(" ");
      const poly = document.createElementNS(svgNS, "polyline");
      poly.setAttribute("fill", "none");
      poly.setAttribute("stroke", s.color);
      poly.setAttribute("stroke-width", "2.5");
      poly.setAttribute("points", pts);
      svg.appendChild(poly);

      logs.forEach((e, i) => {
        const dot = document.createElementNS(svgNS, "circle");
        dot.setAttribute("cx", String(xPos(i)));
        dot.setAttribute("cy", String(yPos(e.persona_solved[s.id])));
        dot.setAttribute("r", "4");
        dot.setAttribute("fill", s.color);
        svg.appendChild(dot);
      });
    }

    wrap.appendChild(svg);
  }

  async function loadPuzzle(id) {
    const resp = await fetch(`/api/puzzle/${encodeURIComponent(id)}`);
    if (!resp.ok) return;
    const data = await resp.json();
    initPuzzleMeta(data);
    renderBanner();
    renderPlayGrid();
    renderReplay();
  }

  function wireTabs() {
    document.querySelectorAll(".tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        const view = tab.dataset.view;
        document.querySelectorAll(".tab").forEach((t) => {
          const active = t === tab;
          t.classList.toggle("active", active);
          t.setAttribute("aria-selected", active ? "true" : "false");
        });
        document.querySelectorAll(".view").forEach((sec) => {
          const show = sec.id === `view-${view}`;
          sec.classList.toggle("active", show);
          sec.hidden = !show;
        });
      });
    });
  }

  async function boot() {
    wireTabs();
    $("#btn-check").addEventListener("click", checkGrid);
    $("#btn-reveal-word").addEventListener("click", revealWord);
    $("#btn-reveal-all").addEventListener("click", revealAll);
    $("#btn-reset").addEventListener("click", clearGrid);
    $("#btn-step-start").addEventListener("click", () => {
      state.replayStep = 0;
      renderReplay();
    });
    $("#btn-step-prev").addEventListener("click", () => {
      state.replayStep -= 1;
      renderReplay();
    });
    $("#btn-step-next").addEventListener("click", () => {
      state.replayStep += 1;
      renderReplay();
    });
    $("#btn-step-end").addEventListener("click", () => {
      const play = (state.puzzle.plays || []).find((pl) => pl.persona === state.replayPersona);
      state.replayStep = play ? play.attempts.length : 0;
      renderReplay();
    });

    const resp = await fetch("/api/overview");
    state.overview = await resp.json();
    const sel = $("#puzzle-select");
    sel.textContent = "";
    for (const p of state.overview.puzzles) {
      const opt = el("option", "", `${p.group}: ${p.id} (${p.news_date})`);
      opt.value = p.id;
      sel.appendChild(opt);
    }
    sel.addEventListener("change", () => loadPuzzle(sel.value));
    renderLearning();

    if (state.overview.puzzles.length) {
      await loadPuzzle(state.overview.puzzles[0].id);
    }
  }

  boot();
})();
