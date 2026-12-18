// The room of the current floor, drawn as top-down pixel art on a canvas.
// It is only a view: it tells the parent "the player talked to the guardian"
// or "the player walked through the door", and the parent calls the API.
// All graphics are drawn by code (rectangles), so there are no image files.

import { useEffect, useRef } from "react";

export type RoomMode =
  | "preparing" // the challenge is being generated
  | "guardian" // the guardian blocks the door and can be talked to
  | "thinking" // the tests are running
  | "open"; // the challenge is solved: the door is open

type Props = {
  floor: number;
  mode: RoomMode;
  onTalk: () => void;
  onEnterDoor: () => void;
};

const TILE = 16;
const COLS = 13;
const ROWS = 9;
const DOOR = { x: 6, y: 1 };
const START = { x: 6, y: 6 };
const STEP_MS = 150; // time to walk one tile

type Direction = "up" | "down" | "left" | "right";
const DELTA: Record<Direction, { dx: number; dy: number }> = {
  up: { dx: 0, dy: -1 },
  down: { dx: 0, dy: 1 },
  left: { dx: -1, dy: 0 },
  right: { dx: 1, dy: 0 },
};
const KEYS: Record<string, Direction> = {
  ArrowUp: "up", w: "up", W: "up",
  ArrowDown: "down", s: "down", S: "down",
  ArrowLeft: "left", a: "left", A: "left",
  ArrowRight: "right", d: "right", D: "right",
};

type Palette = { floorA: string; floorB: string; wall: string; wallDark: string; accent: string };
const PALETTES: Palette[] = [
  { floorA: "#3b3558", floorB: "#443d66", wall: "#6a5f8f", wallDark: "#4d4470", accent: "#f2c14e" }, // variables
  { floorA: "#2f4a48", floorB: "#365452", wall: "#5b8a80", wallDark: "#40655d", accent: "#ffb35c" }, // conditionals
  { floorA: "#3d4658", floorB: "#465066", wall: "#7a879f", wallDark: "#58647a", accent: "#7fd4ff" }, // loops
  { floorA: "#523a32", floorB: "#5e443a", wall: "#96705c", wallDark: "#6e5142", accent: "#ff7a59" }, // functions
  { floorA: "#3a3350", floorB: "#43395c", wall: "#8c6f4e", wallDark: "#664f36", accent: "#b8f27a" }, // lists
];

type DecorKind = "shelf" | "lantern" | "column" | "bench" | "books" | "crate";
type Decor = { kind: DecorKind; x: number; y: number };
const DECOR: Decor[][] = [
  [{ kind: "shelf", x: 2, y: 2 }, { kind: "shelf", x: 3, y: 2 }, { kind: "shelf", x: 9, y: 2 }, { kind: "shelf", x: 10, y: 2 }, { kind: "crate", x: 2, y: 6 }, { kind: "crate", x: 10, y: 5 }],
  [{ kind: "lantern", x: 3, y: 3 }, { kind: "lantern", x: 9, y: 3 }, { kind: "lantern", x: 2, y: 6 }, { kind: "lantern", x: 10, y: 6 }, { kind: "column", x: 6, y: 5 }],
  [{ kind: "column", x: 3, y: 3 }, { kind: "column", x: 9, y: 3 }, { kind: "column", x: 3, y: 6 }, { kind: "column", x: 9, y: 6 }, { kind: "lantern", x: 1, y: 2 }, { kind: "lantern", x: 11, y: 2 }],
  [{ kind: "bench", x: 2, y: 3 }, { kind: "bench", x: 3, y: 3 }, { kind: "bench", x: 9, y: 5 }, { kind: "bench", x: 10, y: 5 }, { kind: "crate", x: 10, y: 2 }, { kind: "lantern", x: 2, y: 6 }],
  [{ kind: "books", x: 1, y: 2 }, { kind: "books", x: 2, y: 2 }, { kind: "books", x: 3, y: 2 }, { kind: "books", x: 9, y: 2 }, { kind: "books", x: 10, y: 2 }, { kind: "books", x: 11, y: 2 }, { kind: "books", x: 2, y: 5 }, { kind: "books", x: 3, y: 5 }, { kind: "books", x: 9, y: 5 }, { kind: "books", x: 10, y: 5 }],
];

function guardianTile(mode: RoomMode) {
  // Once the challenge is solved the guardian steps aside and frees the way to the door.
  return mode === "open" ? { x: 7, y: 2 } : { x: 6, y: 2 };
}

function isBlocked(x: number, y: number, floor: number, mode: RoomMode): boolean {
  if (x === DOOR.x && y === DOOR.y) return mode !== "open";
  if (x <= 0 || x >= COLS - 1 || y <= 1 || y >= ROWS - 1) return true;
  const guardian = guardianTile(mode);
  if (x === guardian.x && y === guardian.y) return true;
  return DECOR[floor % DECOR.length].some((item) => item.x === x && item.y === y);
}

// ---------------------------------------------------------------- drawing

type Ctx = CanvasRenderingContext2D;

function rect(ctx: Ctx, color: string, x: number, y: number, w: number, h: number) {
  ctx.fillStyle = color;
  ctx.fillRect(Math.round(x), Math.round(y), w, h);
}

function drawRoom(ctx: Ctx, palette: Palette, mode: RoomMode, time: number) {
  for (let y = 0; y < ROWS; y++) {
    for (let x = 0; x < COLS; x++) {
      const px = x * TILE;
      const py = y * TILE;
      const isWall = x === 0 || x === COLS - 1 || y <= 1 || y === ROWS - 1;
      if (!isWall) {
        rect(ctx, (x + y) % 2 === 0 ? palette.floorA : palette.floorB, px, py, TILE, TILE);
        continue;
      }
      rect(ctx, palette.wallDark, px, py, TILE, TILE);
      if (y <= 1) {
        // bricks on the back wall
        const shift = y % 2 === 0 ? 0 : 4;
        rect(ctx, palette.wall, px, py + 1, TILE, 6);
        rect(ctx, palette.wall, px, py + 9, TILE, 6);
        rect(ctx, palette.wallDark, px + shift, py + 1, 1, 6);
        rect(ctx, palette.wallDark, px + ((shift + 8) % TILE), py + 9, 1, 6);
      } else {
        rect(ctx, palette.wall, px + 1, py + 1, TILE - 2, TILE - 2);
      }
    }
  }

  // door
  const dx = DOOR.x * TILE;
  const dy = DOOR.y * TILE;
  rect(ctx, "#1a1420", dx + 1, dy - 6, 14, 22);
  if (mode === "open") {
    const glow = 0.55 + 0.25 * Math.sin(time / 300);
    ctx.globalAlpha = glow;
    rect(ctx, palette.accent, dx + 3, dy - 3, 10, 19);
    ctx.globalAlpha = 1;
    rect(ctx, "#fff7d6", dx + 5, dy + 8, 6, 2);
    rect(ctx, "#fff7d6", dx + 6, dy + 3, 4, 2);
  } else {
    rect(ctx, "#6b4428", dx + 2, dy - 5, 12, 21);
    rect(ctx, "#573620", dx + 7, dy - 5, 2, 21);
    rect(ctx, palette.accent, dx + 6, dy + 5, 4, 4); // lock
    rect(ctx, "#1a1420", dx + 7, dy + 6, 2, 2);
  }
}

function drawDecor(ctx: Ctx, item: Decor, palette: Palette, time: number) {
  const x = item.x * TILE;
  const y = item.y * TILE;
  switch (item.kind) {
    case "shelf": {
      rect(ctx, "#5a3d28", x + 1, y - 4, 14, 19);
      rect(ctx, "#3b2718", x + 1, y + 4, 14, 2);
      const bottles = ["#e05a7a", "#5ac8e0", "#8be05a", "#e0c85a"];
      bottles.forEach((color, index) => {
        rect(ctx, color, x + 2 + index * 3, y - 1 + (index % 2), 2, 4);
        rect(ctx, color, x + 2 + ((index + 1) % 4) * 3, y + 8, 2, 4);
      });
      break;
    }
    case "books": {
      rect(ctx, "#5a3d28", x, y - 4, TILE, 19);
      const spines = ["#c0504d", "#4f81bd", "#9bbb59", "#8064a2", "#f79646"];
      for (let row = 0; row < 2; row++) {
        for (let book = 0; book < 5; book++) {
          rect(ctx, spines[(book + row * 2 + item.x) % spines.length], x + 1 + book * 3, y - 2 + row * 8, 2, 6);
        }
      }
      break;
    }
    case "lantern": {
      const flicker = Math.sin(time / 120 + item.x) > 0 ? 1 : 0;
      rect(ctx, "#2a2433", x + 7, y + 6, 2, 9);
      rect(ctx, "#2a2433", x + 5, y + 14, 6, 2);
      rect(ctx, palette.accent, x + 5, y + 1 - flicker, 6, 6 + flicker);
      rect(ctx, "#fff7d6", x + 7, y + 3, 2, 2);
      break;
    }
    case "column": {
      rect(ctx, "#00000055", x + 2, y + 13, 12, 3);
      rect(ctx, "#cfd3dc", x + 3, y - 6, 10, 20);
      rect(ctx, "#a9aebb", x + 10, y - 6, 3, 20);
      rect(ctx, "#e8ebf2", x + 2, y - 8, 12, 3);
      rect(ctx, "#e8ebf2", x + 2, y + 12, 12, 3);
      break;
    }
    case "bench": {
      rect(ctx, "#7a5234", x, y + 3, TILE, 6);
      rect(ctx, "#5a3d28", x + 1, y + 9, 2, 6);
      rect(ctx, "#5a3d28", x + 13, y + 9, 2, 6);
      rect(ctx, "#f4ecd8", x + 4, y + 1, 7, 4); // scroll
      rect(ctx, palette.accent, x + 4, y + 2, 1, 2);
      break;
    }
    case "crate": {
      rect(ctx, "#8a6238", x + 2, y + 3, 12, 12);
      rect(ctx, "#6b4a28", x + 2, y + 3, 12, 2);
      rect(ctx, "#6b4a28", x + 2, y + 13, 12, 2);
      rect(ctx, "#6b4a28", x + 7, y + 3, 2, 12);
      break;
    }
  }
}

function drawGuardian(ctx: Ctx, tile: { x: number; y: number }, palette: Palette, mode: RoomMode, time: number, still: boolean) {
  const bob = still ? 0 : Math.round(Math.sin(time / 400));
  const x = tile.x * TILE;
  const y = tile.y * TILE + bob;
  rect(ctx, "#00000055", x + 2, tile.y * TILE + 13, 12, 3);
  rect(ctx, "#7d8494", x + 2, y + 2, 12, 12); // stone body
  rect(ctx, "#5f6573", x + 2, y + 11, 12, 3);
  rect(ctx, "#9aa1b1", x + 3, y - 3, 10, 7); // head
  rect(ctx, "#5f6573", x + 1, y + 4, 2, 7); // arms
  rect(ctx, "#5f6573", x + 13, y + 4, 2, 7);
  const eyes = mode === "thinking" && Math.floor(time / 250) % 2 === 0 ? "#ffffff" : palette.accent;
  rect(ctx, eyes, x + 5, y, 2, 2);
  rect(ctx, eyes, x + 9, y, 2, 2);
  rect(ctx, palette.accent, x + 7, y + 6, 2, 3); // rune on the chest
}

function drawBubble(ctx: Ctx, tile: { x: number; y: number }, text: string) {
  const x = tile.x * TILE + 9;
  const y = tile.y * TILE - 15;
  const width = text.length * 4 + 5;
  rect(ctx, "#ffffff", x, y, width, 9);
  rect(ctx, "#ffffff", x + 1, y + 9, 2, 2);
  ctx.fillStyle = "#1a1420";
  ctx.font = "bold 7px monospace";
  ctx.textBaseline = "top";
  ctx.fillText(text, x + 2, y + 1);
}

function drawHero(ctx: Ctx, px: number, py: number, direction: Direction, walking: boolean, time: number) {
  const step = walking ? Math.floor(time / 110) % 2 : 0;
  rect(ctx, "#00000055", px + 3, py + 13, 10, 3);
  // legs
  rect(ctx, "#3a2a1c", px + 4, py + 11 + (step === 0 ? 0 : 1), 3, 4 - (step === 0 ? 0 : 1));
  rect(ctx, "#3a2a1c", px + 9, py + 11 + (step === 1 ? 0 : 1), 3, 4 - (step === 1 ? 0 : 1));
  // cloak
  rect(ctx, "#3f6fd1", px + 3, py + 5, 10, 7);
  rect(ctx, "#2c4f99", px + 3, py + 10, 10, 2);
  rect(ctx, "#f2c14e", px + 7, py + 5, 2, 2);
  // head
  rect(ctx, "#f1c9a5", px + 4, py - 2, 8, 7);
  rect(ctx, "#5b3a1e", px + 4, py - 3, 8, 3); // hair
  if (direction === "up") {
    rect(ctx, "#5b3a1e", px + 4, py - 3, 8, 7);
  } else if (direction === "down") {
    rect(ctx, "#1a1420", px + 5, py + 2, 2, 2);
    rect(ctx, "#1a1420", px + 9, py + 2, 2, 2);
  } else {
    const eyeX = direction === "left" ? px + 5 : px + 9;
    rect(ctx, "#1a1420", eyeX, py + 2, 2, 2);
    rect(ctx, "#5b3a1e", direction === "left" ? px + 10 : px + 4, py - 3, 2, 6);
  }
}

// -------------------------------------------------------------- component

export default function TowerRoom({ floor, mode, onTalk, onEnterDoor }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  // Latest props, readable from the animation loop without restarting it.
  const live = useRef({ floor, mode, onTalk, onEnterDoor });
  live.current = { floor, mode, onTalk, onEnterDoor };

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    ctx.imageSmoothingEnabled = false;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const hero = { x: START.x, y: START.y, fromX: START.x, fromY: START.y, direction: "up" as Direction, movingSince: 0, moving: false, left: false };
    const held: Direction[] = []; // keys currently pressed, most recent last

    function facing() {
      const { dx, dy } = DELTA[hero.direction];
      return { x: hero.x + dx, y: hero.y + dy };
    }

    function interact() {
      const guardian = guardianTile(live.current.mode);
      const target = facing();
      if (!hero.moving && live.current.mode === "guardian" && target.x === guardian.x && target.y === guardian.y) {
        live.current.onTalk();
      }
    }

    function onKeyDown(event: KeyboardEvent) {
      const direction = KEYS[event.key];
      if (direction) {
        event.preventDefault();
        if (!held.includes(direction)) held.push(direction);
      } else if (event.key === " " || event.key === "Enter" || event.key === "e" || event.key === "E") {
        event.preventDefault();
        interact();
      }
    }
    function onKeyUp(event: KeyboardEvent) {
      const direction = KEYS[event.key];
      if (direction && held.includes(direction)) held.splice(held.indexOf(direction), 1);
    }
    function onBlur() {
      held.length = 0;
    }

    canvas.addEventListener("keydown", onKeyDown);
    canvas.addEventListener("keyup", onKeyUp);
    canvas.addEventListener("blur", onBlur);
    canvas.focus({ preventScroll: true });

    let frame = 0;
    function tick(time: number) {
      const { floor: currentFloor, mode: currentMode } = live.current;
      const palette = PALETTES[currentFloor % PALETTES.length];

      // movement: one tile at a time, like classic top-down adventures
      if (hero.moving && time - hero.movingSince >= STEP_MS) {
        hero.moving = false;
        if (hero.x === DOOR.x && hero.y === DOOR.y && !hero.left) {
          hero.left = true; // tell the parent once; the room is replaced when the next floor arrives
          live.current.onEnterDoor();
        }
      }
      if (!hero.moving && !hero.left && held.length > 0) {
        hero.direction = held[held.length - 1];
        const target = facing();
        if (!isBlocked(target.x, target.y, currentFloor, currentMode)) {
          hero.fromX = hero.x;
          hero.fromY = hero.y;
          hero.x = target.x;
          hero.y = target.y;
          hero.moving = true;
          hero.movingSince = time;
        }
      }
      const progress = hero.moving ? Math.min(1, (time - hero.movingSince) / STEP_MS) : 1;
      const heroX = (hero.fromX + (hero.x - hero.fromX) * progress) * TILE;
      const heroY = (hero.fromY + (hero.y - hero.fromY) * progress) * TILE;

      const animationTime = reducedMotion ? 0 : time;
      drawRoom(ctx!, palette, currentMode, animationTime);
      DECOR[currentFloor % DECOR.length].forEach((item) => drawDecor(ctx!, item, palette, animationTime));
      const guardian = guardianTile(currentMode);
      drawGuardian(ctx!, guardian, palette, currentMode, animationTime, reducedMotion);
      if (!hero.left) drawHero(ctx!, heroX, heroY - 2, hero.direction, hero.moving, time);

      if (currentMode === "preparing" || currentMode === "thinking") {
        drawBubble(ctx!, guardian, ".".repeat(1 + (Math.floor(time / 400) % 3)));
      } else if (currentMode === "guardian") {
        drawBubble(ctx!, guardian, "!");
      }
      frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(frame);
      canvas.removeEventListener("keydown", onKeyDown);
      canvas.removeEventListener("keyup", onKeyUp);
      canvas.removeEventListener("blur", onBlur);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className="room"
      width={COLS * TILE}
      height={ROWS * TILE}
      tabIndex={0}
      role="img"
      aria-label="Stanza della Torre vista dall'alto. Muoviti con le frecce o WASD e premi Spazio davanti al guardiano. Le stesse azioni sono disponibili con i pulsanti accanto."
    />
  );
}
