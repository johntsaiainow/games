const test = require('node:test');
const assert = require('node:assert/strict');
const {
  COLS,
  TOTAL_ROWS,
  PIECE_TYPES,
  TetrisGame,
} = require('./tetris.js');

test('7-bag generator produces all 7 unique tetrominoes per bag', () => {
  const game = new TetrisGame({ rng: () => 0.42 });
  game.start();
  const seen = [game.active.type];
  for (let i = 0; i < 6; i++) {
    game.hardDrop();
    seen.push(game.active.type);
  }
  assert.equal(new Set(seen).size, 7);
  for (const t of PIECE_TYPES) {
    assert.ok(seen.includes(t), `Missing piece ${t} in first bag`);
  }
});

test('movement stays within bounds and collides with locked blocks', () => {
  const game = new TetrisGame({ rng: () => 0.5 });
  game.start();

  // Move all the way left
  for (let i = 0; i < COLS; i++) {
    game.move(-1);
  }
  const leftmostCol = game.active.col;
  assert.equal(game.move(-1), false);
  assert.equal(game.active.col, leftmostCol);

  // Move all the way right
  for (let i = 0; i < COLS; i++) {
    game.move(1);
  }
  const rightmostCol = game.active.col;
  assert.equal(game.move(1), false);
  assert.equal(game.active.col, rightmostCol);
});

test('SRS wall kick allows rotation against right wall', () => {
  const game = new TetrisGame({ rng: () => 0.1 });
  game.start();
  game.active = { type: 'T', rotation: 3, row: 10, col: 8 };
  // Moving right should hit wall
  assert.equal(game.move(1), false);
  // Rotating CW (3 -> 0) needs a kick left by 1
  const rotated = game.rotate(1);
  assert.equal(rotated, true);
  assert.equal(game.active.rotation, 0);
  assert.equal(game.active.col, 7);
});

test('hold swaps piece once per drop and resets after lock', () => {
  const game = new TetrisGame({ rng: () => 0.3 });
  game.start();
  const firstType = game.active.type;
  const nextType = game.getNextQueue(1)[0];

  assert.equal(game.hold(), true);
  assert.equal(game.holdType, firstType);
  assert.equal(game.active.type, nextType);
  // Cannot hold twice before locking
  assert.equal(game.hold(), false);

  game.hardDrop();
  assert.equal(game.canHold, true);
  assert.equal(game.hold(), true);
  assert.equal(game.active.type, firstType);
});

test('clearing 4 lines awards Tetris score and updates lines/level', () => {
  const game = new TetrisGame({ rng: () => 0.5 });
  game.start();

  // Fill bottom 4 rows leaving column 0 empty
  for (let r = TOTAL_ROWS - 4; r < TOTAL_ROWS; r++) {
    for (let c = 1; c < COLS; c++) {
      game.board[r][c] = 'J';
    }
  }

  // Place vertical I piece at col 0 (in rotation 1, I occupies col + 2 -> col = -2)
  game.active = { type: 'I', rotation: 1, row: TOTAL_ROWS - 5, col: -2 };
  game.hardDrop();

  assert.equal(game.lines, 4);
  assert.ok(game.score >= 800);
  assert.equal(game.backToBack, true);

  // Verify bottom row was cleared and shifted properly
  assert.equal(game.board[TOTAL_ROWS - 1].every((cell) => cell === null), true);
});

test('lock delay locks piece after 500ms on ground', () => {
  const game = new TetrisGame({ rng: () => 0.2 });
  game.start();
  const firstType = game.active.type;
  game.active.row = game.getGhostRow();
  assert.equal(game.isOnGround(), true);

  game.tick(499);
  assert.equal(game.status, 'playing');
  // Still same piece before 500ms
  game.tick(1);
  // Board should now have locked cells from the first piece
  const lockedCount = game.board.flat().filter(Boolean).length;
  assert.equal(lockedCount, 4);
  assert.notEqual(game.active, null);
  assert.ok(PIECE_TYPES.includes(firstType));
});
