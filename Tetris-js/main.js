(function () {
  'use strict';

  const {
    COLS,
    VISIBLE_ROWS,
    BUFFER_ROWS,
    COLORS,
    SHAPES,
    TetrisGame,
  } = window.TetrisEngine;

  const CELL_SIZE = 32;
  const BEST_SCORE_KEY = 'tetris_best_score_v1';
  const DAS_MS = 145;
  const ARR_MS = 40;
  const SOFT_DROP_MS = 45;

  const boardCanvas = document.getElementById('board-canvas');
  const boardCtx = boardCanvas.getContext('2d');
  const holdCanvas = document.getElementById('hold-canvas');
  const holdCtx = holdCanvas.getContext('2d');
  const nextCanvas = document.getElementById('next-canvas');
  const nextCtx = nextCanvas.getContext('2d');

  const scoreEl = document.getElementById('stat-score');
  const bestEl = document.getElementById('stat-best');
  const levelEl = document.getElementById('stat-level');
  const linesEl = document.getElementById('stat-lines');

  const overlay = document.getElementById('overlay');
  const overlayTitle = document.getElementById('overlay-title');
  const overlaySubtitle = document.getElementById('overlay-subtitle');
  const overlayStats = document.getElementById('overlay-stats');
  const finalScoreEl = document.getElementById('final-score');
  const finalLinesEl = document.getElementById('final-lines');
  const finalLevelEl = document.getElementById('final-level');
  const overlayActionBtn = document.getElementById('overlay-action');

  const btnSound = document.getElementById('btn-sound');
  const btnPause = document.getElementById('btn-pause');
  const btnRestart = document.getElementById('btn-restart');
  const calloutLayer = document.getElementById('callout-layer');

  class SoundFX {
    constructor() {
      this.enabled = true;
      this.ctx = null;
    }

    ensureContext() {
      if (!this.enabled) return null;
      if (!this.ctx) {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (AudioCtx) {
          this.ctx = new AudioCtx();
        }
      }
      if (this.ctx && this.ctx.state === 'suspended') {
        this.ctx.resume().catch(() => {});
      }
      return this.ctx;
    }

    tone(freq, duration, type = 'triangle', gainVal = 0.06, slideTo = null) {
      const ctx = this.ensureContext();
      if (!ctx) return;

      const now = ctx.currentTime;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, now);
      if (slideTo) {
        osc.frequency.exponentialRampToValueAtTime(slideTo, now + duration);
      }

      gain.gain.setValueAtTime(gainVal, now);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);

      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + duration);
    }

    playEvent(ev) {
      if (!this.enabled) return;
      switch (ev.type) {
        case 'move':
          this.tone(240, 0.035, 'sine', 0.03);
          break;
        case 'rotate':
          this.tone(420, 0.055, 'triangle', 0.05, 560);
          break;
        case 'hardDrop':
          this.tone(160, 0.09, 'triangle', 0.08, 70);
          break;
        case 'hold':
          this.tone(330, 0.07, 'sine', 0.045, 440);
          break;
        case 'lineClear':
          if (ev.lines === 4) {
            this.tone(523.25, 0.12, 'triangle', 0.08);
            setTimeout(() => this.tone(659.25, 0.12, 'triangle', 0.08), 70);
            setTimeout(() => this.tone(783.99, 0.16, 'triangle', 0.08), 140);
            setTimeout(() => this.tone(1046.5, 0.24, 'triangle', 0.09), 210);
          } else {
            this.tone(440 + ev.lines * 80, 0.14, 'triangle', 0.07, 660 + ev.lines * 90);
          }
          break;
        case 'levelUp':
          this.tone(587.33, 0.1, 'sine', 0.06);
          setTimeout(() => this.tone(880, 0.18, 'sine', 0.07), 90);
          break;
        case 'gameover':
          this.tone(260, 0.18, 'sawtooth', 0.05, 180);
          setTimeout(() => this.tone(175, 0.3, 'sawtooth', 0.05, 95), 160);
          break;
        default:
          break;
      }
    }
  }

  const game = new TetrisGame();
  const sfx = new SoundFX();

  let bestScore = loadBestScore();
  let flashEffect = null; // { rows: number[], alpha: number }
  let lastFrameTime = performance.now();

  const keysHeld = new Set();
  const repeatState = {
    dir: 0, // -1 or 1
    dasElapsed: 0,
    arrElapsed: 0,
    softDropElapsed: 0,
  };

  function loadBestScore() {
    try {
      const val = parseInt(localStorage.getItem(BEST_SCORE_KEY) || '0', 10);
      return Number.isFinite(val) ? val : 0;
    } catch {
      return 0;
    }
  }

  function saveBestScore(val) {
    try {
      localStorage.setItem(BEST_SCORE_KEY, String(val));
    } catch {
      // Ignore storage errors
    }
  }

  function showCallout(text, subtext = null) {
    calloutLayer.innerHTML = '';
    if (text) {
      const el = document.createElement('div');
      el.className = 'callout';
      el.textContent = text;
      calloutLayer.appendChild(el);
    }
    if (subtext) {
      const subEl = document.createElement('div');
      subEl.className = 'callout sub';
      subEl.textContent = subtext;
      calloutLayer.appendChild(subEl);
    }
  }

  function processGameEvents() {
    const events = game.consumeEvents();
    for (const ev of events) {
      sfx.playEvent(ev);
      if (ev.type === 'lineClear') {
        flashEffect = {
          rows: ev.clearedRows.filter((r) => r >= BUFFER_ROWS),
          alpha: 1,
        };
        const subParts = [];
        if (ev.b2b) subParts.push('BACK-TO-BACK');
        if (ev.combo > 0) subParts.push(`COMBO x${ev.combo}`);
        if (ev.label || subParts.length > 0) {
          showCallout(ev.label || '', subParts.join(' · ') || null);
        }
      } else if (ev.type === 'tSpin') {
        showCallout(ev.label || 'T-SPIN');
      } else if (ev.type === 'levelUp') {
        showCallout(`LEVEL ${ev.level}`);
      }
    }
  }

  function updateUI() {
    if (game.score > bestScore) {
      bestScore = game.score;
      saveBestScore(bestScore);
    }

    scoreEl.textContent = game.score.toLocaleString();
    bestEl.textContent = bestScore.toLocaleString();
    levelEl.textContent = String(game.level);
    linesEl.textContent = String(game.lines);

    btnPause.textContent = game.status === 'paused' ? 'Resume' : 'Pause';
    btnPause.disabled = game.status === 'idle' || game.status === 'gameover';

    if (game.status === 'playing') {
      overlay.classList.remove('visible');
    } else {
      overlay.classList.add('visible');
      if (game.status === 'idle') {
        overlayTitle.textContent = 'TETRIS';
        overlaySubtitle.textContent = '7-bag SRS · Ghost Piece · Hold · Combos';
        overlayStats.classList.add('hidden');
        overlayActionBtn.textContent = 'Start Game';
      } else if (game.status === 'paused') {
        overlayTitle.textContent = 'PAUSED';
        overlaySubtitle.textContent = 'Press P or click below to resume.';
        overlayStats.classList.add('hidden');
        overlayActionBtn.textContent = 'Resume';
      } else if (game.status === 'gameover') {
        overlayTitle.textContent = 'GAME OVER';
        overlaySubtitle.textContent =
          game.score >= bestScore && game.score > 0 ? 'New High Score!' : 'Better luck next round.';
        finalScoreEl.textContent = game.score.toLocaleString();
        finalLinesEl.textContent = String(game.lines);
        finalLevelEl.textContent = String(game.level);
        overlayStats.classList.remove('hidden');
        overlayActionBtn.textContent = 'Play Again';
      }
    }
  }

  function drawCell(ctx, x, y, size, color, alpha = 1) {
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.fillStyle = color;
    ctx.fillRect(x + 1, y + 1, size - 2, size - 2);

    // Top-left bevel highlight
    ctx.fillStyle = 'rgba(255, 255, 255, 0.28)';
    ctx.fillRect(x + 1, y + 1, size - 2, 4);
    ctx.fillRect(x + 1, y + 1, 4, size - 2);

    // Bottom-right bevel shadow
    ctx.fillStyle = 'rgba(0, 0, 0, 0.28)';
    ctx.fillRect(x + 1, y + size - 5, size - 2, 4);
    ctx.fillRect(x + size - 5, y + 1, 4, size - 2);
    ctx.restore();
  }

  function drawGhostCell(ctx, x, y, size, color) {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.globalAlpha = 0.45;
    ctx.lineWidth = 2;
    ctx.strokeRect(x + 2.5, y + 2.5, size - 5, size - 5);
    ctx.fillStyle = color;
    ctx.globalAlpha = 0.1;
    ctx.fillRect(x + 3, y + 3, size - 6, size - 6);
    ctx.restore();
  }

  function drawBoard() {
    boardCtx.clearRect(0, 0, boardCanvas.width, boardCanvas.height);

    // Subtle grid lines
    boardCtx.strokeStyle = 'rgba(255, 255, 255, 0.045)';
    boardCtx.lineWidth = 1;
    for (let c = 1; c < COLS; c++) {
      const x = c * CELL_SIZE + 0.5;
      boardCtx.beginPath();
      boardCtx.moveTo(x, 0);
      boardCtx.lineTo(x, boardCanvas.height);
      boardCtx.stroke();
    }
    for (let r = 1; r < VISIBLE_ROWS; r++) {
      const y = r * CELL_SIZE + 0.5;
      boardCtx.beginPath();
      boardCtx.moveTo(0, y);
      boardCtx.lineTo(boardCanvas.width, y);
      boardCtx.stroke();
    }

    // Locked blocks
    for (let r = BUFFER_ROWS; r < game.board.length; r++) {
      const visRow = r - BUFFER_ROWS;
      for (let c = 0; c < COLS; c++) {
        const type = game.board[r][c];
        if (type) {
          drawCell(
            boardCtx,
            c * CELL_SIZE,
            visRow * CELL_SIZE,
            CELL_SIZE,
            COLORS[type]
          );
        }
      }
    }

    // Active & ghost pieces
    if (game.active && game.status !== 'gameover') {
      const shape = game.getShape(game.active.type, game.active.rotation);
      const color = COLORS[game.active.type];
      const ghostRow = game.getGhostRow();

      // Ghost piece
      if (ghostRow > game.active.row) {
        for (let r = 0; r < shape.length; r++) {
          for (let c = 0; c < shape[r].length; c++) {
            if (!shape[r][c]) continue;
            const visRow = ghostRow + r - BUFFER_ROWS;
            if (visRow < 0) continue;
            drawGhostCell(
              boardCtx,
              (game.active.col + c) * CELL_SIZE,
              visRow * CELL_SIZE,
              CELL_SIZE,
              color
            );
          }
        }
      }

      // Active piece
      for (let r = 0; r < shape.length; r++) {
        for (let c = 0; c < shape[r].length; c++) {
          if (!shape[r][c]) continue;
          const visRow = game.active.row + r - BUFFER_ROWS;
          if (visRow < 0) continue;
          drawCell(
            boardCtx,
            (game.active.col + c) * CELL_SIZE,
            visRow * CELL_SIZE,
            CELL_SIZE,
            color
          );
        }
      }
    }

    // Line-clear flash overlay
    if (flashEffect && flashEffect.alpha > 0) {
      boardCtx.save();
      boardCtx.fillStyle = `rgba(255, 255, 255, ${flashEffect.alpha * 0.6})`;
      for (const row of flashEffect.rows) {
        const visRow = row - BUFFER_ROWS;
        boardCtx.fillRect(0, visRow * CELL_SIZE, boardCanvas.width, CELL_SIZE);
      }
      boardCtx.restore();
    }
  }

  function drawMiniPiece(ctx, type, centerX, centerY, cellSize, alpha = 1) {
    if (!type) return;
    const shape = SHAPES[type][0];
    let minR = shape.length;
    let maxR = -1;
    let minC = shape[0].length;
    let maxC = -1;
    for (let r = 0; r < shape.length; r++) {
      for (let c = 0; c < shape[r].length; c++) {
        if (shape[r][c]) {
          minR = Math.min(minR, r);
          maxR = Math.max(maxR, r);
          minC = Math.min(minC, c);
          maxC = Math.max(maxC, c);
        }
      }
    }
    const pieceW = (maxC - minC + 1) * cellSize;
    const pieceH = (maxR - minR + 1) * cellSize;
    const offsetX = centerX - pieceW / 2;
    const offsetY = centerY - pieceH / 2;

    for (let r = minR; r <= maxR; r++) {
      for (let c = minC; c <= maxC; c++) {
        if (shape[r][c]) {
          drawCell(
            ctx,
            offsetX + (c - minC) * cellSize,
            offsetY + (r - minR) * cellSize,
            cellSize,
            COLORS[type],
            alpha
          );
        }
      }
    }
  }

  function drawHold() {
    holdCtx.clearRect(0, 0, holdCanvas.width, holdCanvas.height);
    if (game.holdType) {
      drawMiniPiece(
        holdCtx,
        game.holdType,
        holdCanvas.width / 2,
        holdCanvas.height / 2,
        22,
        game.canHold ? 1 : 0.4
      );
    }
  }

  function drawNext() {
    nextCtx.clearRect(0, 0, nextCanvas.width, nextCanvas.height);
    const nextPieces = game.getNextQueue();
    const slotHeight = nextCanvas.height / nextPieces.length;
    nextPieces.forEach((type, idx) => {
      drawMiniPiece(
        nextCtx,
        type,
        nextCanvas.width / 2,
        slotHeight * idx + slotHeight / 2,
        21,
        1
      );
    });
  }

  function handleHorizontalRepeat(deltaMs) {
    const leftHeld = keysHeld.has('ArrowLeft');
    const rightHeld = keysHeld.has('ArrowRight');
    let targetDir = 0;
    if (leftHeld && !rightHeld) targetDir = -1;
    else if (rightHeld && !leftHeld) targetDir = 1;

    if (targetDir === 0) {
      repeatState.dir = 0;
      repeatState.dasElapsed = 0;
      repeatState.arrElapsed = 0;
      return;
    }

    if (repeatState.dir !== targetDir) {
      repeatState.dir = targetDir;
      repeatState.dasElapsed = 0;
      repeatState.arrElapsed = 0;
      return;
    }

    repeatState.dasElapsed += deltaMs;
    if (repeatState.dasElapsed >= DAS_MS) {
      repeatState.arrElapsed += deltaMs;
      while (repeatState.arrElapsed >= ARR_MS) {
        repeatState.arrElapsed -= ARR_MS;
        game.move(targetDir);
      }
    }
  }

  function handleSoftDropRepeat(deltaMs) {
    if (!keysHeld.has('ArrowDown')) {
      repeatState.softDropElapsed = 0;
      return;
    }
    repeatState.softDropElapsed += deltaMs;
    while (repeatState.softDropElapsed >= SOFT_DROP_MS) {
      repeatState.softDropElapsed -= SOFT_DROP_MS;
      game.softDrop();
    }
  }

  function frame(now) {
    const deltaMs = Math.min(now - lastFrameTime, 100);
    lastFrameTime = now;

    if (game.status === 'playing') {
      handleHorizontalRepeat(deltaMs);
      handleSoftDropRepeat(deltaMs);
      game.tick(deltaMs);
      processGameEvents();
    }

    if (flashEffect) {
      flashEffect.alpha -= deltaMs / 180;
      if (flashEffect.alpha <= 0) flashEffect = null;
    }

    drawBoard();
    drawHold();
    drawNext();
    updateUI();

    requestAnimationFrame(frame);
  }

  function startOrResume() {
    sfx.ensureContext();
    if (game.status === 'idle' || game.status === 'gameover') {
      game.start();
    } else if (game.status === 'paused') {
      game.togglePause();
    }
    updateUI();
  }

  function restartGame() {
    sfx.ensureContext();
    game.reset();
    game.start();
    calloutLayer.innerHTML = '';
    updateUI();
  }

  document.addEventListener('keydown', (e) => {
    const key = e.key;
    const code = e.code;

    if (
      ['ArrowLeft', 'ArrowRight', 'ArrowDown', 'ArrowUp', 'Space'].includes(code) ||
      ['ArrowLeft', 'ArrowRight', 'ArrowDown', 'ArrowUp', ' '].includes(key)
    ) {
      e.preventDefault();
    }

    if (key === 'm' || key === 'M') {
      sfx.enabled = !sfx.enabled;
      btnSound.textContent = sfx.enabled ? 'Sound: ON' : 'Sound: OFF';
      return;
    }

    if (key === 'r' || key === 'R') {
      restartGame();
      return;
    }

    if (key === 'p' || key === 'P' || key === 'Escape') {
      if (game.status === 'playing' || game.status === 'paused') {
        game.togglePause();
        updateUI();
      }
      return;
    }

    if (game.status === 'idle' && (code === 'Space' || key === 'Enter')) {
      startOrResume();
      return;
    }

    if (game.status === 'gameover' && (code === 'Space' || key === 'Enter')) {
      restartGame();
      return;
    }

    if (game.status !== 'playing') return;

    if (e.repeat) return;

    sfx.ensureContext();

    if (code === 'ArrowLeft') {
      keysHeld.add('ArrowLeft');
      repeatState.dir = -1;
      repeatState.dasElapsed = 0;
      repeatState.arrElapsed = 0;
      game.move(-1);
    } else if (code === 'ArrowRight') {
      keysHeld.add('ArrowRight');
      repeatState.dir = 1;
      repeatState.dasElapsed = 0;
      repeatState.arrElapsed = 0;
      game.move(1);
    } else if (code === 'ArrowDown') {
      keysHeld.add('ArrowDown');
      repeatState.softDropElapsed = 0;
      game.softDrop();
    } else if (code === 'ArrowUp' || key === 'x' || key === 'X') {
      game.rotate(1);
    } else if (key === 'z' || key === 'Z') {
      game.rotate(-1);
    } else if (code === 'Space') {
      game.hardDrop();
    } else if (key === 'c' || key === 'C' || key === 'Shift') {
      game.hold();
    }

    processGameEvents();
  });

  document.addEventListener('keyup', (e) => {
    if (e.code === 'ArrowLeft') keysHeld.delete('ArrowLeft');
    if (e.code === 'ArrowRight') keysHeld.delete('ArrowRight');
    if (e.code === 'ArrowDown') keysHeld.delete('ArrowDown');
  });

  window.addEventListener('blur', () => {
    keysHeld.clear();
  });

  overlayActionBtn.addEventListener('click', () => {
    if (game.status === 'gameover') {
      restartGame();
    } else {
      startOrResume();
    }
  });

  btnPause.addEventListener('click', () => {
    if (game.status === 'playing' || game.status === 'paused') {
      game.togglePause();
      updateUI();
    }
  });

  btnRestart.addEventListener('click', restartGame);

  btnSound.addEventListener('click', () => {
    sfx.enabled = !sfx.enabled;
    btnSound.textContent = sfx.enabled ? 'Sound: ON' : 'Sound: OFF';
  });

  document.querySelectorAll('.touch-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (game.status === 'idle') {
        startOrResume();
      }
      if (game.status !== 'playing') return;
      sfx.ensureContext();
      const action = btn.dataset.action;
      if (action === 'left') game.move(-1);
      else if (action === 'right') game.move(1);
      else if (action === 'down') game.softDrop();
      else if (action === 'rotateCW') game.rotate(1);
      else if (action === 'rotateCCW') game.rotate(-1);
      else if (action === 'hardDrop') game.hardDrop();
      else if (action === 'hold') game.hold();
      processGameEvents();
    });
  });

  updateUI();
  requestAnimationFrame(frame);
})();
