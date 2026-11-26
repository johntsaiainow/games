(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.TetrisEngine = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const COLS = 10;
  const VISIBLE_ROWS = 20;
  const BUFFER_ROWS = 2;
  const TOTAL_ROWS = VISIBLE_ROWS + BUFFER_ROWS;
  const LOCK_DELAY_MS = 500;
  const MAX_LOCK_RESETS = 15;
  const NEXT_QUEUE_SIZE = 3;

  const PIECE_TYPES = ['I', 'O', 'T', 'S', 'Z', 'J', 'L'];

  const COLORS = {
    I: '#00f0f0',
    O: '#f0f000',
    T: '#a000f0',
    S: '#00f000',
    Z: '#f00000',
    J: '#0060f0',
    L: '#f0a000',
  };

  // 4 rotation states (0: spawn, 1: R, 2: 2, 3: L) in a local bounding box
  // Using standard SRS coordinates (row increases downward, col increases rightward)
  const SHAPES = {
    I: [
      [
        [0, 0, 0, 0],
        [1, 1, 1, 1],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
      ],
      [
        [0, 0, 1, 0],
        [0, 0, 1, 0],
        [0, 0, 1, 0],
        [0, 0, 1, 0],
      ],
      [
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [1, 1, 1, 1],
        [0, 0, 0, 0],
      ],
      [
        [0, 1, 0, 0],
        [0, 1, 0, 0],
        [0, 1, 0, 0],
        [0, 1, 0, 0],
      ],
    ],
    O: [
      [
        [0, 1, 1, 0],
        [0, 1, 1, 0],
        [0, 0, 0, 0],
      ],
      [
        [0, 1, 1, 0],
        [0, 1, 1, 0],
        [0, 0, 0, 0],
      ],
      [
        [0, 1, 1, 0],
        [0, 1, 1, 0],
        [0, 0, 0, 0],
      ],
      [
        [0, 1, 1, 0],
        [0, 1, 1, 0],
        [0, 0, 0, 0],
      ],
    ],
    T: [
      [
        [0, 1, 0],
        [1, 1, 1],
        [0, 0, 0],
      ],
      [
        [0, 1, 0],
        [0, 1, 1],
        [0, 1, 0],
      ],
      [
        [0, 0, 0],
        [1, 1, 1],
        [0, 1, 0],
      ],
      [
        [0, 1, 0],
        [1, 1, 0],
        [0, 1, 0],
      ],
    ],
    S: [
      [
        [0, 1, 1],
        [1, 1, 0],
        [0, 0, 0],
      ],
      [
        [0, 1, 0],
        [0, 1, 1],
        [0, 0, 1],
      ],
      [
        [0, 0, 0],
        [0, 1, 1],
        [1, 1, 0],
      ],
      [
        [1, 0, 0],
        [1, 1, 0],
        [0, 1, 0],
      ],
    ],
    Z: [
      [
        [1, 1, 0],
        [0, 1, 1],
        [0, 0, 0],
      ],
      [
        [0, 0, 1],
        [0, 1, 1],
        [0, 1, 0],
      ],
      [
        [0, 0, 0],
        [1, 1, 0],
        [0, 1, 1],
      ],
      [
        [0, 1, 0],
        [1, 1, 0],
        [1, 0, 0],
      ],
    ],
    J: [
      [
        [1, 0, 0],
        [1, 1, 1],
        [0, 0, 0],
      ],
      [
        [0, 1, 1],
        [0, 1, 0],
        [0, 1, 0],
      ],
      [
        [0, 0, 0],
        [1, 1, 1],
        [0, 0, 1],
      ],
      [
        [0, 1, 0],
        [0, 1, 0],
        [1, 1, 0],
      ],
    ],
    L: [
      [
        [0, 0, 1],
        [1, 1, 1],
        [0, 0, 0],
      ],
      [
        [0, 1, 0],
        [0, 1, 0],
        [0, 1, 1],
      ],
      [
        [0, 0, 0],
        [1, 1, 1],
        [1, 0, 0],
      ],
      [
        [1, 1, 0],
        [0, 1, 0],
        [0, 1, 0],
      ],
    ],
  };

  // SRS Wall Kick tables in [dx, dy] where dy is downward (+1 = down, -1 = up)
  // Standard SRS defines y-up, so we negate dy here for row-down coordinates.
  const JLSTZ_KICKS = {
    '0->1': [[0, 0], [-1, 0], [-1, -1], [0, 2], [-1, 2]],
    '1->0': [[0, 0], [1, 0], [1, 1], [0, -2], [1, -2]],
    '1->2': [[0, 0], [1, 0], [1, 1], [0, -2], [1, -2]],
    '2->1': [[0, 0], [-1, 0], [-1, -1], [0, 2], [-1, 2]],
    '2->3': [[0, 0], [1, 0], [1, -1], [0, 2], [1, 2]],
    '3->2': [[0, 0], [-1, 0], [-1, 1], [0, -2], [-1, -2]],
    '3->0': [[0, 0], [-1, 0], [-1, 1], [0, -2], [-1, -2]],
    '0->3': [[0, 0], [1, 0], [1, -1], [0, 2], [1, 2]],
  };

  const I_KICKS = {
    '0->1': [[0, 0], [-2, 0], [1, 0], [-2, 1], [1, -2]],
    '1->0': [[0, 0], [2, 0], [-1, 0], [2, -1], [-1, 2]],
    '1->2': [[0, 0], [-1, 0], [2, 0], [-1, -2], [2, 1]],
    '2->1': [[0, 0], [1, 0], [-2, 0], [1, 2], [-2, -1]],
    '2->3': [[0, 0], [2, 0], [-1, 0], [2, -1], [-1, 2]],
    '3->2': [[0, 0], [-2, 0], [1, 0], [-2, 1], [1, -2]],
    '3->0': [[0, 0], [1, 0], [-2, 0], [1, 2], [-2, -1]],
    '0->3': [[0, 0], [-1, 0], [2, 0], [-1, -2], [2, 1]],
  };

  function createEmptyBoard() {
    return Array.from({ length: TOTAL_ROWS }, () => Array(COLS).fill(null));
  }

  function createBag(rng) {
    const bag = PIECE_TYPES.slice();
    for (let i = bag.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      const tmp = bag[i];
      bag[i] = bag[j];
      bag[j] = tmp;
    }
    return bag;
  }

  function getGravityMs(level) {
    // Tetris Guideline gravity curve: seconds = (0.8 - ((level - 1) * 0.007))^(level - 1)
    const clampedLevel = Math.min(Math.max(level, 1), 20);
    const seconds = Math.pow(0.8 - (clampedLevel - 1) * 0.007, clampedLevel - 1);
    return Math.max(16, Math.round(seconds * 1000));
  }

  class TetrisGame {
    constructor(options = {}) {
      this.rng = typeof options.rng === 'function' ? options.rng : Math.random;
      this.startLevel = Math.max(1, options.startLevel || 1);
      this.reset();
    }

    reset() {
      this.board = createEmptyBoard();
      this.score = 0;
      this.lines = 0;
      this.level = this.startLevel;
      this.combo = -1;
      this.backToBack = false;

      this.bag = [];
      this.queue = [];
      this.refillQueue();

      this.holdType = null;
      this.canHold = true;

      this.active = null;
      this.status = 'idle'; // 'idle' | 'playing' | 'paused' | 'gameover'

      this.gravityElapsedMs = 0;
      this.lockElapsedMs = 0;
      this.lockResets = 0;
      this.lastMoveWasRotation = false;
      this.lastKickIndex = 0;
      this.lastEvents = [];

      this.spawnPiece();
    }

    start() {
      if (this.status === 'gameover') {
        this.reset();
      }
      this.status = 'playing';
      return this.status;
    }

    togglePause() {
      if (this.status === 'playing') {
        this.status = 'paused';
      } else if (this.status === 'paused') {
        this.status = 'playing';
      }
      return this.status;
    }

    refillQueue() {
      while (this.queue.length < NEXT_QUEUE_SIZE + 7) {
        if (this.bag.length === 0) {
          this.bag = createBag(this.rng);
        }
        this.queue.push(this.bag.shift());
      }
    }

    getNextQueue(count = NEXT_QUEUE_SIZE) {
      return this.queue.slice(0, count);
    }

    createPieceState(type) {
      const matrix = SHAPES[type][0];
      const spawnCol = Math.floor((COLS - matrix[0].length) / 2);
      // Spawn at top of buffer (row 0 for I/O/T/etc., putting visible top around row 2)
      const spawnRow = type === 'I' ? 0 : 1;
      return {
        type,
        rotation: 0,
        row: spawnRow,
        col: spawnCol,
      };
    }

    spawnPiece(forcedType = null) {
      let type = forcedType;
      if (!type) {
        this.refillQueue();
        type = this.queue.shift();
        this.refillQueue();
      }
      const piece = this.createPieceState(type);
      this.gravityElapsedMs = 0;
      this.lockElapsedMs = 0;
      this.lockResets = 0;
      this.lastMoveWasRotation = false;
      this.lastKickIndex = 0;

      if (!this.isValidPosition(piece.type, piece.rotation, piece.row, piece.col)) {
        this.active = piece;
        this.status = 'gameover';
        this.pushEvent({ type: 'gameover' });
        return false;
      }

      this.active = piece;
      return true;
    }

    pushEvent(event) {
      this.lastEvents.push(event);
    }

    consumeEvents() {
      const events = this.lastEvents;
      this.lastEvents = [];
      return events;
    }

    getShape(type, rotation) {
      return SHAPES[type][((rotation % 4) + 4) % 4];
    }

    isValidPosition(type, rotation, row, col) {
      const shape = this.getShape(type, rotation);
      for (let r = 0; r < shape.length; r++) {
        for (let c = 0; c < shape[r].length; c++) {
          if (!shape[r][c]) continue;
          const boardRow = row + r;
          const boardCol = col + c;
          if (boardCol < 0 || boardCol >= COLS || boardRow >= TOTAL_ROWS) {
            return false;
          }
          if (boardRow >= 0 && this.board[boardRow][boardCol] !== null) {
            return false;
          }
        }
      }
      return true;
    }

    isOnGround() {
      if (!this.active) return false;
      return !this.isValidPosition(
        this.active.type,
        this.active.rotation,
        this.active.row + 1,
        this.active.col
      );
    }

    resetLockDelayIfGrounded() {
      if (this.isOnGround() && this.lockResets < MAX_LOCK_RESETS) {
        this.lockElapsedMs = 0;
        this.lockResets += 1;
      }
    }

    move(dCol) {
      if (this.status !== 'playing' || !this.active) return false;
      const nextCol = this.active.col + dCol;
      if (!this.isValidPosition(this.active.type, this.active.rotation, this.active.row, nextCol)) {
        return false;
      }
      this.active.col = nextCol;
      this.lastMoveWasRotation = false;
      this.resetLockDelayIfGrounded();
      this.pushEvent({ type: 'move', dir: dCol });
      return true;
    }

    rotate(dir = 1) {
      if (this.status !== 'playing' || !this.active) return false;
      const piece = this.active;
      if (piece.type === 'O') {
        // O rotates in place without moving cells, still counts as an action visually
        return false;
      }

      const oldRot = piece.rotation;
      const newRot = ((oldRot + dir) % 4 + 4) % 4;
      const key = `${oldRot}->${newRot}`;
      const kickTable = piece.type === 'I' ? I_KICKS : JLSTZ_KICKS;
      const kicks = kickTable[key] || [[0, 0]];

      for (let i = 0; i < kicks.length; i++) {
        const [dx, dy] = kicks[i];
        const nextCol = piece.col + dx;
        const nextRow = piece.row + dy;
        if (this.isValidPosition(piece.type, newRot, nextRow, nextCol)) {
          piece.rotation = newRot;
          piece.col = nextCol;
          piece.row = nextRow;
          this.lastMoveWasRotation = true;
          this.lastKickIndex = i;
          this.resetLockDelayIfGrounded();
          this.pushEvent({ type: 'rotate', dir });
          return true;
        }
      }
      return false;
    }

    softDrop() {
      if (this.status !== 'playing' || !this.active) return false;
      if (this.isValidPosition(this.active.type, this.active.rotation, this.active.row + 1, this.active.col)) {
        this.active.row += 1;
        this.score += 1;
        this.gravityElapsedMs = 0;
        this.lastMoveWasRotation = false;
        this.pushEvent({ type: 'softDrop' });
        return true;
      }
      return false;
    }

    getGhostRow() {
      if (!this.active) return 0;
      let ghostRow = this.active.row;
      while (this.isValidPosition(this.active.type, this.active.rotation, ghostRow + 1, this.active.col)) {
        ghostRow += 1;
      }
      return ghostRow;
    }

    hardDrop() {
      if (this.status !== 'playing' || !this.active) return 0;
      const startRow = this.active.row;
      const targetRow = this.getGhostRow();
      const distance = targetRow - startRow;
      this.active.row = targetRow;
      if (distance > 0) {
        this.score += distance * 2;
        this.lastMoveWasRotation = false;
      }
      this.pushEvent({ type: 'hardDrop', distance });
      this.lockActivePiece();
      return distance;
    }

    hold() {
      if (this.status !== 'playing' || !this.active || !this.canHold) return false;
      const currentType = this.active.type;
      this.canHold = false;
      if (this.holdType === null) {
        this.holdType = currentType;
        this.spawnPiece();
      } else {
        const swappedType = this.holdType;
        this.holdType = currentType;
        this.spawnPiece(swappedType);
      }
      this.pushEvent({ type: 'hold', piece: currentType });
      return true;
    }

    detectTSpin() {
      if (!this.active || this.active.type !== 'T' || !this.lastMoveWasRotation) {
        return 'none';
      }
      // Center of 3x3 T bounding box is (row + 1, col + 1)
      const centerRow = this.active.row + 1;
      const centerCol = this.active.col + 1;
      const corners = [
        [centerRow - 1, centerCol - 1], // top-left
        [centerRow - 1, centerCol + 1], // top-right
        [centerRow + 1, centerCol - 1], // bottom-left
        [centerRow + 1, centerCol + 1], // bottom-right
      ];

      const isOccupied = (r, c) => {
        if (c < 0 || c >= COLS || r >= TOTAL_ROWS) return true;
        if (r < 0) return false;
        return this.board[r][c] !== null;
      };

      const filledCorners = corners.map(([r, c]) => isOccupied(r, c));
      const filledCount = filledCorners.filter(Boolean).length;
      if (filledCount < 3) return 'none';

      // Front corners depend on rotation (0: top, 1: right, 2: bottom, 3: left)
      const frontCornerIndices = {
        0: [0, 1],
        1: [1, 3],
        2: [2, 3],
        3: [0, 2],
      }[this.active.rotation];

      const frontFilled =
        filledCorners[frontCornerIndices[0]] && filledCorners[frontCornerIndices[1]];

      if (frontFilled || this.lastKickIndex === 4) {
        return 'full';
      }
      return 'mini';
    }

    lockActivePiece() {
      if (!this.active) return;
      const tSpin = this.detectTSpin();
      const shape = this.getShape(this.active.type, this.active.rotation);
      let allAboveVisible = true;

      for (let r = 0; r < shape.length; r++) {
        for (let c = 0; c < shape[r].length; c++) {
          if (!shape[r][c]) continue;
          const br = this.active.row + r;
          const bc = this.active.col + c;
          if (br >= 0 && br < TOTAL_ROWS && bc >= 0 && bc < COLS) {
            this.board[br][bc] = this.active.type;
          }
          if (br >= BUFFER_ROWS) {
            allAboveVisible = false;
          }
        }
      }

      if (allAboveVisible) {
        this.active = null;
        this.status = 'gameover';
        this.pushEvent({ type: 'gameover' });
        return;
      }

      // Check cleared lines
      const clearedRows = [];
      for (let r = 0; r < TOTAL_ROWS; r++) {
        if (this.board[r].every((cell) => cell !== null)) {
          clearedRows.push(r);
        }
      }

      if (clearedRows.length > 0) {
        // Remove cleared rows from bottom to top
        const remaining = this.board.filter((_, idx) => !clearedRows.includes(idx));
        while (remaining.length < TOTAL_ROWS) {
          remaining.unshift(Array(COLS).fill(null));
        }
        this.board = remaining;
      }

      const linesCleared = clearedRows.length;
      this.applyScoring(linesCleared, tSpin, clearedRows);

      this.canHold = true;
      this.spawnPiece();
    }

    applyScoring(linesCleared, tSpin, clearedRows) {
      let basePoints = 0;
      let isDifficult = false;
      let label = null;

      if (tSpin === 'full') {
        const table = [400, 800, 1200, 1600];
        basePoints = table[linesCleared] || 0;
        isDifficult = linesCleared > 0;
        const names = ['T-SPIN', 'T-SPIN SINGLE', 'T-SPIN DOUBLE', 'T-SPIN TRIPLE'];
        label = names[linesCleared];
      } else if (tSpin === 'mini') {
        const table = [100, 200, 400];
        basePoints = table[linesCleared] || 400;
        isDifficult = linesCleared > 0;
        label = linesCleared > 0 ? 'T-SPIN MINI' : 'T-SPIN MINI';
      } else if (linesCleared > 0) {
        const table = [0, 100, 300, 500, 800];
        basePoints = table[linesCleared] || 0;
        isDifficult = linesCleared === 4;
        if (linesCleared === 4) label = 'TETRIS!';
        else if (linesCleared === 3) label = 'TRIPLE';
        else if (linesCleared === 2) label = 'DOUBLE';
      }

      let b2bBonus = false;
      if (isDifficult) {
        if (this.backToBack) {
          basePoints = Math.round(basePoints * 1.5);
          b2bBonus = true;
        }
        this.backToBack = true;
      } else if (linesCleared > 0) {
        this.backToBack = false;
      }

      let pointsEarned = basePoints * this.level;

      if (linesCleared > 0) {
        this.combo += 1;
        if (this.combo > 0) {
          pointsEarned += 50 * this.combo * this.level;
        }
      } else {
        this.combo = -1;
      }

      this.score += pointsEarned;

      if (linesCleared > 0) {
        const prevLevel = this.level;
        this.lines += linesCleared;
        this.level = Math.max(this.startLevel, Math.floor(this.lines / 10) + 1);
        this.pushEvent({
          type: 'lineClear',
          lines: linesCleared,
          clearedRows,
          tSpin,
          b2b: b2bBonus,
          combo: this.combo,
          label,
          points: pointsEarned,
        });
        if (this.level > prevLevel) {
          this.pushEvent({ type: 'levelUp', level: this.level });
        }
      } else if (tSpin !== 'none') {
        this.pushEvent({
          type: 'tSpin',
          tSpin,
          label,
          points: pointsEarned,
        });
      } else {
        this.pushEvent({ type: 'lock' });
      }
    }

    tick(deltaMs) {
      if (this.status !== 'playing' || !this.active) return;

      const gravityMs = getGravityMs(this.level);

      if (this.isOnGround()) {
        this.lockElapsedMs += deltaMs;
        if (this.lockElapsedMs >= LOCK_DELAY_MS) {
          this.lockActivePiece();
        }
      } else {
        this.lockElapsedMs = 0;
        this.gravityElapsedMs += deltaMs;
        while (this.gravityElapsedMs >= gravityMs) {
          this.gravityElapsedMs -= gravityMs;
          if (
            this.isValidPosition(
              this.active.type,
              this.active.rotation,
              this.active.row + 1,
              this.active.col
            )
          ) {
            this.active.row += 1;
            this.lastMoveWasRotation = false;
          } else {
            this.gravityElapsedMs = 0;
            break;
          }
        }
      }
    }
  }

  return {
    COLS,
    VISIBLE_ROWS,
    BUFFER_ROWS,
    TOTAL_ROWS,
    LOCK_DELAY_MS,
    MAX_LOCK_RESETS,
    NEXT_QUEUE_SIZE,
    PIECE_TYPES,
    COLORS,
    SHAPES,
    getGravityMs,
    TetrisGame,
  };
});
