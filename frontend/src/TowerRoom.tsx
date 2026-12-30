// The room of the current floor, drawn top-down on a 16:9 canvas.
// It is only a view: it tells the parent "the player talked to the guardian"
// or "the player walked through the door", and the parent calls the API.
// All graphics are drawn by code (shapes, gradients, shadows): there are no image files.

import { useEffect, useRef } from "react";

export type RoomMode =
  | "preparing" // the challenge is being generated
  | "guardian" // the guardian blocks the door and can be talked to
  | "thinking" // the tests are running
  | "open"; // the challenge is solved: the door is open

type Props = {
  floor: number;
  mode: RoomMode;
  attention: boolean; // show the "!" over the guardian
  onTalk: () => void;
  onEnterDoor: () => void;
  look: HeroLook; // which hero to draw
};

// Logical size of the scene. The canvas is rendered at RENDER_SCALE times this size to stay sharp on large screens.
export const SCENE_WIDTH = 1280;
export const SCENE_HEIGHT = 720;
export const TILE = 80;
const RENDER_SCALE = 1.5;
const COLS = 16;
const ROWS = 9;
const DOOR = { x: 3, y: 1 };
const START = { x: 3, y: 6 };
const STEP_MS = 170; // time to walk one tile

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

type Palette = { floorA: string; floorB: string; wall: string; wallShade: string; rug: string; accent: string };
const PALETTES: Palette[] = [
  { floorA: "#4a4470", floorB: "#514b7a", wall: "#8479b0", wallShade: "#5d5488", rug: "#7a3550", accent: "#f2c14e" }, // variables
  { floorA: "#35595a", floorB: "#3b6162", wall: "#74a79b", wallShade: "#4d7b72", rug: "#8a4b2c", accent: "#ffb35c" }, // conditionals
  { floorA: "#47536b", floorB: "#4e5b75", wall: "#93a2bd", wallShade: "#66748f", rug: "#2f5d8a", accent: "#7fd4ff" }, // loops
  { floorA: "#63463b", floorB: "#6c4e42", wall: "#b08a72", wallShade: "#83624f", rug: "#3f5a3a", accent: "#ff8a5c" }, // functions
  { floorA: "#463d63", floorB: "#4d446c", wall: "#a8875f", wallShade: "#7a6042", rug: "#2f6a5a", accent: "#b8f27a" }, // lists
];

type DecorKind = "shelf" | "lantern" | "column" | "bench" | "books" | "crate";
type Decor = { kind: DecorKind; x: number; y: number };
const DECOR: Decor[][] = [
  [{ kind: "shelf", x: 1, y: 2 }, { kind: "shelf", x: 6, y: 2 }, { kind: "shelf", x: 7, y: 2 }, { kind: "shelf", x: 12, y: 2 }, { kind: "shelf", x: 13, y: 2 }, { kind: "crate", x: 1, y: 6 }, { kind: "crate", x: 12, y: 5 }, { kind: "crate", x: 13, y: 5 }, { kind: "lantern", x: 9, y: 4 }],
  [{ kind: "lantern", x: 1, y: 3 }, { kind: "lantern", x: 7, y: 3 }, { kind: "lantern", x: 11, y: 3 }, { kind: "lantern", x: 13, y: 6 }, { kind: "lantern", x: 6, y: 6 }, { kind: "column", x: 9, y: 5 }, { kind: "crate", x: 14, y: 2 }],
  [{ kind: "column", x: 1, y: 3 }, { kind: "column", x: 6, y: 3 }, { kind: "column", x: 10, y: 3 }, { kind: "column", x: 14, y: 3 }, { kind: "column", x: 6, y: 6 }, { kind: "column", x: 10, y: 6 }, { kind: "lantern", x: 8, y: 2 }, { kind: "lantern", x: 12, y: 2 }],
  [{ kind: "bench", x: 6, y: 3 }, { kind: "bench", x: 7, y: 3 }, { kind: "bench", x: 11, y: 5 }, { kind: "bench", x: 12, y: 5 }, { kind: "crate", x: 14, y: 2 }, { kind: "crate", x: 1, y: 6 }, { kind: "lantern", x: 9, y: 2 }, { kind: "shelf", x: 12, y: 2 }],
  [{ kind: "books", x: 1, y: 2 }, { kind: "books", x: 6, y: 2 }, { kind: "books", x: 7, y: 2 }, { kind: "books", x: 8, y: 2 }, { kind: "books", x: 11, y: 2 }, { kind: "books", x: 12, y: 2 }, { kind: "books", x: 13, y: 2 }, { kind: "books", x: 7, y: 5 }, { kind: "books", x: 8, y: 5 }, { kind: "books", x: 11, y: 5 }, { kind: "books", x: 12, y: 5 }, { kind: "lantern", x: 14, y: 6 }],
];

/** Where the guardian stands. Once the challenge is solved it steps aside and frees the way to the door. */
export function guardianTile(mode: RoomMode) {
  return mode === "open" ? { x: 4, y: 2 } : { x: 3, y: 2 };
}

function isBlocked(x: number, y: number, floor: number, mode: RoomMode): boolean {
  if (x === DOOR.x && y === DOOR.y) return mode !== "open";
  if (x <= 0 || x >= COLS - 1 || y <= 1 || y >= ROWS - 1) return true;
  const guardian = guardianTile(mode);
  if (x === guardian.x && y === guardian.y) return true;
  return DECOR[floor % DECOR.length].some((item) => item.x === x && item.y === y);
}

// ---------------------------------------------------------------- drawing helpers

type Ctx = CanvasRenderingContext2D;

function box(ctx: Ctx, fill: string | CanvasGradient, x: number, y: number, w: number, h: number, radius: number | number[] = 0) {
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, radius);
  ctx.fill();
}

function oval(ctx: Ctx, fill: string | CanvasGradient, cx: number, cy: number, rx: number, ry: number) {
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
  ctx.fill();
}

function vertical(ctx: Ctx, y0: number, y1: number, top: string, bottom: string) {
  const gradient = ctx.createLinearGradient(0, y0, 0, y1);
  gradient.addColorStop(0, top);
  gradient.addColorStop(1, bottom);
  return gradient;
}

function horizontal(ctx: Ctx, x0: number, x1: number, stops: string[]) {
  const gradient = ctx.createLinearGradient(x0, 0, x1, 0);
  stops.forEach((color, index) => gradient.addColorStop(index / (stops.length - 1), color));
  return gradient;
}

function glow(ctx: Ctx, cx: number, cy: number, radius: number, color: string, strength: number) {
  const gradient = ctx.createRadialGradient(cx, cy, 0, cx, cy, radius);
  gradient.addColorStop(0, color);
  gradient.addColorStop(1, "rgba(0,0,0,0)");
  ctx.globalAlpha = strength;
  oval(ctx, gradient, cx, cy, radius, radius);
  ctx.globalAlpha = 1;
}

function shadow(ctx: Ctx, cx: number, cy: number, rx: number) {
  oval(ctx, "rgba(0,0,0,0.32)", cx, cy, rx, rx * 0.36);
}

const WOOD = ["#5b3b22", "#8a5c36", "#6e4628"];

// ---------------------------------------------------------------- room

function drawRoom(ctx: Ctx, p: Palette, mode: RoomMode, time: number) {
  const left = TILE;
  const right = SCENE_WIDTH - TILE;
  const wallBottom = TILE * 2;
  const floorBottom = SCENE_HEIGHT - TILE;

  box(ctx, "#0d0b14", 0, 0, SCENE_WIDTH, SCENE_HEIGHT);

  // floor tiles
  for (let y = 2; y < ROWS - 1; y++) {
    for (let x = 1; x < COLS - 1; x++) {
      box(ctx, (x + y) % 2 === 0 ? p.floorA : p.floorB, x * TILE, y * TILE, TILE, TILE);
      ctx.strokeStyle = "rgba(255,255,255,0.05)";
      ctx.lineWidth = 2;
      ctx.strokeRect(x * TILE + 3, y * TILE + 3, TILE - 6, TILE - 6);
      ctx.strokeStyle = "rgba(0,0,0,0.18)";
      ctx.strokeRect(x * TILE, y * TILE, TILE, TILE);
    }
  }

  // carpet leading to the door
  const rugX = DOOR.x * TILE + 8;
  box(ctx, p.rug, rugX, wallBottom, TILE - 16, floorBottom - wallBottom - 20, 6);
  ctx.strokeStyle = p.accent;
  ctx.globalAlpha = 0.7;
  ctx.lineWidth = 3;
  ctx.strokeRect(rugX + 7, wallBottom + 6, TILE - 30, floorBottom - wallBottom - 33);
  ctx.globalAlpha = 0.35;
  for (let y = wallBottom + 40; y < floorBottom - 50; y += 60) {
    ctx.beginPath();
    ctx.moveTo(rugX + (TILE - 16) / 2, y - 14);
    ctx.lineTo(rugX + (TILE - 16) / 2 + 12, y);
    ctx.lineTo(rugX + (TILE - 16) / 2, y + 14);
    ctx.lineTo(rugX + (TILE - 16) / 2 - 12, y);
    ctx.closePath();
    ctx.stroke();
  }
  ctx.globalAlpha = 1;

  // back wall with stone blocks
  box(ctx, vertical(ctx, 0, wallBottom, p.wall, p.wallShade), left, 0, right - left, wallBottom);
  ctx.strokeStyle = "rgba(0,0,0,0.2)";
  ctx.lineWidth = 2;
  for (let row = 0; row < 4; row++) {
    const y = row * 40;
    ctx.beginPath();
    ctx.moveTo(left, y);
    ctx.lineTo(right, y);
    ctx.stroke();
    for (let x = left + (row % 2 === 0 ? 0 : 50); x < right; x += 100) {
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x, y + 40);
      ctx.stroke();
    }
  }
  box(ctx, "rgba(0,0,0,0.35)", left, 0, right - left, 10);
  box(ctx, "rgba(0,0,0,0.3)", left, wallBottom - 12, right - left, 12);
  box(ctx, vertical(ctx, wallBottom, wallBottom + 46, "rgba(0,0,0,0.38)", "rgba(0,0,0,0)"), left, wallBottom, right - left, 46);

  // arched windows with light falling on the floor
  for (const column of [9, 12]) {
    const cx = column * TILE + TILE / 2;
    ctx.fillStyle = "rgba(0,0,0,0.4)";
    ctx.beginPath();
    ctx.roundRect(cx - 30, 22, 60, 104, [30, 30, 4, 4]);
    ctx.fill();
    ctx.fillStyle = vertical(ctx, 28, 120, "#1d2b52", "#5876b8");
    ctx.beginPath();
    ctx.roundRect(cx - 24, 28, 48, 92, [24, 24, 2, 2]);
    ctx.fill();
    box(ctx, "rgba(0,0,0,0.4)", cx - 2, 28, 4, 92);
    box(ctx, "rgba(0,0,0,0.4)", cx - 24, 74, 48, 4);
    ctx.fillStyle = "rgba(190,215,255,0.07)";
    ctx.beginPath();
    ctx.moveTo(cx - 24, wallBottom);
    ctx.lineTo(cx + 24, wallBottom);
    ctx.lineTo(cx + 110, wallBottom + 250);
    ctx.lineTo(cx - 70, wallBottom + 250);
    ctx.closePath();
    ctx.fill();
  }

  // wall torches
  for (const column of [1.5, 5.5, 7.5, 14.5]) {
    const cx = column * TILE;
    const flicker = Math.sin(time / 130 + column * 3) * 3;
    glow(ctx, cx, 78, 120 + flicker * 3, p.accent, 0.22);
    box(ctx, "#2a2433", cx - 4, 86, 8, 30, 3);
    box(ctx, "#2a2433", cx - 12, 82, 24, 8, 3);
    oval(ctx, p.accent, cx, 70 - flicker / 2, 9, 15 + flicker);
    oval(ctx, "#fff4c9", cx, 74, 4, 7);
  }

  // side and bottom walls, seen from above
  for (const x of [0, right]) {
    box(ctx, horizontal(ctx, x, x + TILE, x === 0 ? ["#17131f", p.wallShade] : [p.wallShade, "#17131f"]), x, 0, TILE, SCENE_HEIGHT);
    box(ctx, "rgba(255,255,255,0.1)", x === 0 ? TILE - 6 : right, 0, 6, floorBottom);
  }
  box(ctx, vertical(ctx, floorBottom, SCENE_HEIGHT, p.wallShade, "#17131f"), 0, floorBottom, SCENE_WIDTH, TILE);
  box(ctx, "rgba(255,255,255,0.1)", left - 6, floorBottom, right - left + 12, 6);

  // door
  const dx = DOOR.x * TILE;
  const arch = [34, 34, 0, 0];
  ctx.fillStyle = "#3a3445";
  ctx.beginPath();
  ctx.roundRect(dx - 2, 24, TILE + 4, wallBottom - 24, [42, 42, 0, 0]);
  ctx.fill();
  ctx.beginPath();
  ctx.roundRect(dx + 8, 34, TILE - 16, wallBottom - 34, arch);
  if (mode === "open") {
    const pulse = 0.75 + 0.25 * Math.sin(time / 320);
    ctx.fillStyle = "#120e18";
    ctx.fill();
    ctx.globalAlpha = pulse;
    ctx.fillStyle = vertical(ctx, 34, wallBottom, "#fffbe6", p.accent);
    ctx.fill();
    ctx.globalAlpha = 1;
    for (let step = 0; step < 4; step++) box(ctx, "rgba(0,0,0,0.14)", dx + 12 + step * 4, wallBottom - 14 - step * 22, TILE - 24 - step * 8, 5);
    glow(ctx, dx + TILE / 2, wallBottom + 30, 170, p.accent, 0.3 * pulse);
  } else {
    ctx.fillStyle = horizontal(ctx, dx + 8, dx + TILE - 8, WOOD);
    ctx.fill();
    ctx.strokeStyle = "rgba(0,0,0,0.3)";
    ctx.lineWidth = 2;
    for (const offset of [24, 40, 56]) {
      ctx.beginPath();
      ctx.moveTo(dx + offset, 40);
      ctx.lineTo(dx + offset, wallBottom);
      ctx.stroke();
    }
    box(ctx, "#2a2433", dx + 8, 72, TILE - 16, 7);
    box(ctx, "#2a2433", dx + 8, 126, TILE - 16, 7);
    oval(ctx, p.accent, dx + TILE - 22, 104, 6, 6);
    oval(ctx, "#2a2433", dx + TILE - 22, 104, 2.5, 2.5);
  }
}

// ---------------------------------------------------------------- furniture

function drawDecor(ctx: Ctx, item: Decor, p: Palette, time: number) {
  const x = item.x * TILE;
  const y = item.y * TILE;
  const cx = x + TILE / 2;
  switch (item.kind) {
    case "shelf":
    case "books": {
      const top = y - 78;
      shadow(ctx, cx, y + TILE - 6, 36);
      box(ctx, horizontal(ctx, x + 4, x + TILE - 4, WOOD), x + 4, top, TILE - 8, TILE + 72, 6);
      box(ctx, "rgba(0,0,0,0.45)", x + 10, top + 8, TILE - 20, TILE + 54, 3);
      for (let row = 0; row < 3; row++) {
        const shelfY = top + 12 + row * 46;
        if (item.kind === "books") {
          const spines = ["#c0504d", "#4f81bd", "#9bbb59", "#8064a2", "#f79646", "#d9c36a"];
          for (let book = 0; book < 6; book++) {
            const height = 30 + ((book * 7 + row * 5 + item.x * 3) % 9);
            box(ctx, spines[(book + row * 2 + item.x) % spines.length], x + 12 + book * 9.5, shelfY + 38 - height, 8, height, 1.5);
            box(ctx, "rgba(255,255,255,0.25)", x + 13 + book * 9.5, shelfY + 42 - height, 2, height - 8);
          }
        } else {
          const liquids = ["#e05a7a", "#5ac8e0", "#8be05a", "#e0c85a", "#b07ae0"];
          for (let bottle = 0; bottle < 3; bottle++) {
            const bx = x + 20 + bottle * 20;
            const color = liquids[(bottle + row * 2 + item.x) % liquids.length];
            box(ctx, "rgba(255,255,255,0.35)", bx - 3, shelfY + 6, 6, 10, 2);
            oval(ctx, color, bx, shelfY + 26, 8, 10);
            oval(ctx, "rgba(255,255,255,0.55)", bx - 3, shelfY + 22, 2, 3.5);
          }
        }
        box(ctx, WOOD[1], x + 8, shelfY + 38, TILE - 16, 6, 2);
      }
      break;
    }
    case "lantern": {
      const flicker = Math.sin(time / 140 + item.x * 2 + item.y) * 3;
      glow(ctx, cx, y + 26, 150 + flicker * 4, p.accent, 0.26);
      shadow(ctx, cx, y + TILE - 8, 22);
      box(ctx, "#2a2433", cx - 4, y + 34, 8, 38, 3);
      box(ctx, "#2a2433", cx - 16, y + 66, 32, 8, 4);
      oval(ctx, "#3a3445", cx, y + 34, 20, 9);
      oval(ctx, p.accent, cx, y + 20 - flicker / 2, 11, 18 + flicker);
      oval(ctx, "#fff4c9", cx, y + 25, 5, 9);
      break;
    }
    case "column": {
      shadow(ctx, cx, y + TILE - 6, 34);
      box(ctx, horizontal(ctx, x + 16, x + TILE - 16, ["#9aa0af", "#eef0f5", "#a9aebb"]), x + 16, y - 70, TILE - 32, TILE + 62);
      for (const fluteX of [x + 28, x + 40, x + 52]) box(ctx, "rgba(0,0,0,0.08)", fluteX, y - 60, 3, TILE + 44);
      box(ctx, horizontal(ctx, x + 8, x + TILE - 8, ["#b9bdc9", "#ffffff", "#b9bdc9"]), x + 8, y - 82, TILE - 16, 16, 5);
      box(ctx, horizontal(ctx, x + 8, x + TILE - 8, ["#9aa0af", "#e3e6ee", "#9aa0af"]), x + 8, y + TILE - 22, TILE - 16, 16, 5);
      break;
    }
    case "bench": {
      shadow(ctx, cx, y + TILE - 6, 40);
      box(ctx, WOOD[0], x + 6, y + 40, 8, 34, 2);
      box(ctx, WOOD[0], x + TILE - 14, y + 40, 8, 34, 2);
      box(ctx, horizontal(ctx, x, x + TILE, WOOD), x, y + 16, TILE, 30, 5);
      box(ctx, "rgba(255,255,255,0.12)", x + 3, y + 18, TILE - 6, 4, 2);
      box(ctx, "#f4ecd8", x + 16, y + 6, 44, 26, 3); // parchment
      for (const lineY of [13, 19, 25]) box(ctx, "rgba(60,40,20,0.45)", x + 22, y + lineY, 32, 2);
      oval(ctx, p.accent, x + 64, y + 26, 5, 5); // wax seal
      break;
    }
    case "crate": {
      shadow(ctx, cx, y + TILE - 6, 36);
      box(ctx, horizontal(ctx, x + 8, x + TILE - 8, WOOD), x + 8, y + 10, TILE - 16, TILE - 20, 5);
      ctx.strokeStyle = "rgba(0,0,0,0.35)";
      ctx.lineWidth = 5;
      ctx.strokeRect(x + 14, y + 16, TILE - 28, TILE - 32);
      ctx.beginPath();
      ctx.moveTo(x + 14, y + 16);
      ctx.lineTo(x + TILE - 14, y + TILE - 16);
      ctx.stroke();
      box(ctx, "rgba(255,255,255,0.14)", x + 10, y + 12, TILE - 20, 4, 2);
      break;
    }
  }
}

// ---------------------------------------------------------------- characters

const OUTLINE = "#221a2b";
const SKIN = "#f4cfae";

/** Fills a shape and draws a dark outline around it, as in cartoons. */
function inked(ctx: Ctx, fill: string | CanvasGradient, trace: () => void, width = 2.5) {
  ctx.beginPath();
  trace();
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.strokeStyle = OUTLINE;
  ctx.lineWidth = width;
  ctx.lineJoin = "round";
  ctx.stroke();
}

function drawGuardian(ctx: Ctx, tile: { x: number; y: number }, p: Palette, mode: RoomMode, attention: boolean, time: number) {
  const cx = tile.x * TILE + TILE / 2;
  const base = tile.y * TILE + TILE - 8;
  const y = base + Math.sin(time / 450) * 2.5; // slow breathing
  const stone = horizontal(ctx, cx - 34, cx + 34, ["#69707f", "#b4bbcb", "#6f7686"]);
  const darkStone = "#596070";

  shadow(ctx, cx, base, 38);

  // feet, arms and fists
  for (const side of [-1, 1]) {
    inked(ctx, darkStone, () => ctx.roundRect(cx + side * 17 - 12, y - 22, 24, 20, 7));
    inked(ctx, "#8a91a2", () => ctx.ellipse(cx + side * 38, y - 64, 12, 24, side * 0.15, 0, Math.PI * 2));
    inked(ctx, darkStone, () => ctx.arc(cx + side * 41, y - 38, 13, 0, Math.PI * 2));
    box(ctx, "rgba(255,255,255,0.18)", cx + side * 41 - 7, y - 47, 9, 4, 2);
  }

  // body
  inked(ctx, stone, () => ctx.roundRect(cx - 32, y - 90, 64, 74, [22, 22, 14, 14]));
  ctx.strokeStyle = "rgba(0,0,0,0.28)";
  ctx.lineWidth = 2;
  ctx.beginPath(); // cracks in the stone
  ctx.moveTo(cx - 24, y - 40);
  ctx.lineTo(cx - 16, y - 32);
  ctx.lineTo(cx - 19, y - 24);
  ctx.moveTo(cx + 26, y - 70);
  ctx.lineTo(cx + 18, y - 62);
  ctx.lineTo(cx + 21, y - 54);
  ctx.stroke();
  box(ctx, "rgba(0,0,0,0.16)", cx - 30, y - 30, 60, 12, [0, 0, 12, 12]);

  // shoulders
  for (const side of [-1, 1]) {
    inked(ctx, "#c3c9d8", () => ctx.ellipse(cx + side * 31, y - 86, 15, 11, 0, 0, Math.PI * 2));
  }

  // head with a dark visor
  inked(ctx, horizontal(ctx, cx - 25, cx + 25, ["#7a8191", "#cbd1df", "#7f8696"]), () => ctx.roundRect(cx - 25, y - 134, 50, 48, [18, 18, 12, 12]));
  box(ctx, "#565d6c", cx - 22, y - 121, 44, 7, 3); // brow
  box(ctx, "#1b1622", cx - 19, y - 114, 38, 15, 7);
  box(ctx, "rgba(0,0,0,0.25)", cx - 9, y - 93, 18, 3, 1.5); // mouth

  // moss
  for (const [mx, my, size] of [[-22, -88, 10], [17, -132, 8], [26, -22, 7]]) {
    oval(ctx, "#4f7d3f", cx + mx, y + my, size, size * 0.55);
    oval(ctx, "#86b866", cx + mx - 2, y + my - 1, size * 0.45, size * 0.25);
  }

  // glowing eyes and crystal
  const blinking = mode === "thinking" && Math.floor(time / 260) % 2 === 0;
  const light = blinking ? "#ffffff" : p.accent;
  ctx.shadowColor = p.accent;
  ctx.shadowBlur = 18;
  oval(ctx, light, cx - 9, y - 106.5, 5, 5);
  oval(ctx, light, cx + 9, y - 106.5, 5, 5);
  ctx.fillStyle = light;
  ctx.beginPath();
  ctx.moveTo(cx, y - 74);
  ctx.lineTo(cx + 11, y - 58);
  ctx.lineTo(cx, y - 42);
  ctx.lineTo(cx - 11, y - 58);
  ctx.closePath();
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.strokeStyle = OUTLINE;
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.fillStyle = "rgba(255,255,255,0.6)";
  ctx.beginPath();
  ctx.moveTo(cx, y - 70);
  ctx.lineTo(cx + 6, y - 58);
  ctx.lineTo(cx, y - 58);
  ctx.closePath();
  ctx.fill();

  if (attention) {
    const hop = Math.abs(Math.sin(time / 260)) * 8;
    inked(ctx, "#ffffff", () => ctx.arc(cx, y - 164 - hop, 15, 0, Math.PI * 2));
    ctx.fillStyle = "#c2342b";
    ctx.font = "bold 24px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("!", cx, y - 163 - hop);
  }
}

export type HeroLook = "boy" | "girl";
export type Direction = "up" | "down" | "left" | "right";

const LOOKS: Record<HeroLook, { hair: string; hairLight: string; top: string[]; trim: string; legs: string }> = {
  boy: { hair: "#5b3a1e", hairLight: "#8a5c33", top: ["#2a4a94", "#5288ee", "#2a4a94"], trim: "#f2c14e", legs: "#3b4260" },
  girl: { hair: "#a8452c", hairLight: "#d9744e", top: ["#8a2c68", "#de68b2", "#8a2c68"], trim: "#ffe08a", legs: "#6a4a8a" },
};

export function drawHero(ctx: Ctx, cx: number, base: number, direction: Direction, walking: boolean, time: number, lookName: HeroLook) {
  const look = LOOKS[lookName];
  const girl = lookName === "girl";
  const stride = walking ? Math.sin(time / 75) : 0;
  const y = base - Math.abs(stride) * 2.5;
  const side = direction === "left" ? -1 : direction === "right" ? 1 : 0;
  const back = direction === "up";
  const hx = cx + side * 3;
  const hy = y - 82;
  const cloth = horizontal(ctx, cx - 22, cx + 22, look.top);

  shadow(ctx, cx, base, 24);

  // long hair falling behind the shoulders
  if (girl && !back) inked(ctx, look.hair, () => ctx.roundRect(hx - 26 - side * 5, hy - 12, 52, 54, [10, 10, 18, 18]));

  // legs and boots
  for (const leg of [-1, 1]) {
    const lift = Math.max(0, leg * stride) * 7;
    const lx = cx + leg * 9;
    inked(ctx, look.legs, () => ctx.roundRect(lx - 7, y - 26 - lift, 14, 18, 4));
    inked(ctx, "#5a3a22", () => ctx.roundRect(lx - 9 + side * 2, y - 13 - lift, 18, 13, [5, 5, 7, 7]));
  }

  // tunic (a short dress for the girl)
  if (girl) {
    inked(ctx, cloth, () => {
      ctx.moveTo(cx - 15, y - 58);
      ctx.lineTo(cx + 15, y - 58);
      ctx.lineTo(cx + 25, y - 22);
      ctx.quadraticCurveTo(cx, y - 13, cx - 25, y - 22);
      ctx.closePath();
    });
  } else {
    inked(ctx, cloth, () => ctx.roundRect(cx - 19, y - 58, 38, 40, [12, 12, 7, 7]));
  }
  box(ctx, "#3a2a1c", cx - 18, y - 36, 36, 5, 2); // belt
  if (!back) box(ctx, look.trim, cx - 4 + side * 9, y - 37.5, 8, 8, 2);

  // arms swinging while walking
  for (const arm of [-1, 1]) {
    const swing = -arm * stride * 6;
    const ax = cx + arm * (side === 0 ? 23 : 13);
    inked(ctx, look.top[0], () => ctx.roundRect(ax - 6, y - 56 + swing * 0.3, 12, 25, 6));
    inked(ctx, SKIN, () => ctx.arc(ax, y - 29 + swing, 6, 0, Math.PI * 2), 2);
  }
  inked(ctx, look.trim, () => ctx.roundRect(cx - 14, y - 62, 28, 10, 5), 2); // scarf

  // head
  inked(ctx, SKIN, () => ctx.arc(hx, hy, 24, 0, Math.PI * 2));

  if (back) {
    inked(ctx, look.hair, () => ctx.arc(hx, hy, 25, 0, Math.PI * 2));
    if (girl) inked(ctx, look.hair, () => ctx.roundRect(hx - 26, hy - 6, 52, 48, [6, 6, 18, 18]));
  } else {
    if (side !== 0) inked(ctx, look.hair, () => ctx.ellipse(hx - side * 15, hy + 2, 12, 21, 0, 0, Math.PI * 2));
    // hair: the top of the head plus a fringe
    const shift = side * 6;
    inked(ctx, look.hair, () => {
      ctx.arc(hx, hy, 25.5, Math.PI * 0.95, Math.PI * 2.05);
      ctx.quadraticCurveTo(hx + 17 + shift, hy - 3, hx + 7 + shift, hy - 11);
      ctx.quadraticCurveTo(hx - 1 + shift, hy + 1, hx - 11 + shift, hy - 10);
      ctx.quadraticCurveTo(hx - 19, hy - 2, hx - 25, hy + 4);
      ctx.closePath();
    });
    // face
    const eyes = side === 0 ? [-9, 9] : [side * 4, side * 15];
    for (const offset of eyes) {
      oval(ctx, "#2b1d14", hx + offset, hy + 4, 3.6, 5.4);
      oval(ctx, "#ffffff", hx + offset + 1.2, hy + 2, 1.5, 1.8);
    }
    if (side === 0) {
      oval(ctx, "rgba(230,110,110,0.45)", hx - 15, hy + 12, 4.5, 2.8);
      oval(ctx, "rgba(230,110,110,0.45)", hx + 15, hy + 12, 4.5, 2.8);
    }
    ctx.strokeStyle = "#8a4a3a";
    ctx.lineWidth = 2;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.arc(hx + side * 9, hy + 11, 4, Math.PI * 0.2, Math.PI * 0.8);
    ctx.stroke();
  }
  oval(ctx, look.hairLight, hx - 8, hy - 16, 9, 4); // shine on the hair

  if (girl) {
    // ribbon
    const bx = hx + (side === 0 ? 15 : -side * 12);
    const by = hy - 21;
    for (const wing of [-1, 1]) {
      inked(ctx, look.trim, () => {
        ctx.moveTo(bx, by);
        ctx.lineTo(bx + wing * 12, by - 8);
        ctx.lineTo(bx + wing * 12, by + 8);
        ctx.closePath();
      }, 2);
    }
    inked(ctx, look.trim, () => ctx.arc(bx, by, 4, 0, Math.PI * 2), 2);
  }
}

// -------------------------------------------------------------- component

export default function TowerRoom({ floor, mode, attention, onTalk, onEnterDoor, look }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  // Latest props, readable from the animation loop without restarting it.
  const live = useRef({ floor, mode, attention, onTalk, onEnterDoor, look });
  live.current = { floor, mode, attention, onTalk, onEnterDoor, look };

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    ctx.setTransform(RENDER_SCALE, 0, 0, RENDER_SCALE, 0, 0);

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const hero = { x: START.x, y: START.y, fromX: START.x, fromY: START.y, direction: "up" as Direction, movingSince: 0, moving: false, left: false };
    const held: Direction[] = []; // keys currently pressed, most recent last
    let wantsToInteract = false; // Space pressed during a step: handled as soon as the step ends

    function facing() {
      const { dx, dy } = DELTA[hero.direction];
      return { x: hero.x + dx, y: hero.y + dy };
    }

    /** The direction to turn to in order to face a tile next to the hero, or null if the tile is not adjacent. */
    function directionTowards(tile: { x: number; y: number }): Direction | null {
      const found = (Object.keys(DELTA) as Direction[]).find(
        (direction) => hero.x + DELTA[direction].dx === tile.x && hero.y + DELTA[direction].dy === tile.y,
      );
      return found ?? null;
    }

    // Space works from any of the four tiles around the guardian: the hero turns to face it.
    // Once the door is open, it also works in front of the door.
    function interact() {
      const { mode } = live.current;
      if (mode === "thinking" || hero.left) return;
      if (hero.moving) {
        wantsToInteract = true;
        return;
      }
      const direction = directionTowards(guardianTile(mode)) ?? (mode === "open" ? directionTowards(DOOR) : null);
      if (!direction) return;
      hero.direction = direction;
      live.current.onTalk();
    }

    /** True while the player is typing, or is on a button or link that Space and Enter must activate. */
    function isTyping(target: EventTarget | null, forInteraction: boolean) {
      if (!(target instanceof HTMLElement)) return false;
      if (target.isContentEditable || ["TEXTAREA", "INPUT", "SELECT"].includes(target.tagName)) return true;
      return forInteraction && ["BUTTON", "A"].includes(target.tagName);
    }

    function onKeyDown(event: KeyboardEvent) {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const direction = KEYS[event.key];
      if (direction) {
        if (isTyping(event.target, false)) return;
        event.preventDefault();
        if (!held.includes(direction)) held.push(direction);
      } else if (event.key === " " || event.key === "Enter" || event.key === "e" || event.key === "E") {
        if (isTyping(event.target, true)) return;
        event.preventDefault();
        if (!event.repeat) interact();
      }
    }
    function onKeyUp(event: KeyboardEvent) {
      const direction = KEYS[event.key];
      if (direction && held.includes(direction)) held.splice(held.indexOf(direction), 1);
    }
    function onBlur() {
      held.length = 0;
    }

    // The keys are heard on the whole page, not only on the scene: after a click on a button of a
    // speech bubble the keyboard focus is no longer on the canvas, and the hero must still answer.
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    window.addEventListener("blur", onBlur);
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
        if (wantsToInteract) {
          wantsToInteract = false;
          interact();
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
      const heroX = (hero.fromX + (hero.x - hero.fromX) * progress) * TILE + TILE / 2;
      const heroBase = (hero.fromY + (hero.y - hero.fromY) * progress) * TILE + TILE - 8;

      const animationTime = reducedMotion ? 0 : time;
      drawRoom(ctx!, palette, currentMode, animationTime);

      // Things nearer to the bottom of the screen are drawn later, so they cover what is behind them.
      const guardian = guardianTile(currentMode);
      const things: Array<{ depth: number; draw: () => void }> = DECOR[currentFloor % DECOR.length].map((item) => ({
        depth: (item.y + 1) * TILE,
        draw: () => drawDecor(ctx!, item, palette, animationTime),
      }));
      things.push({
        depth: (guardian.y + 1) * TILE - 1,
        draw: () => drawGuardian(ctx!, guardian, palette, currentMode, live.current.attention, animationTime),
      });
      if (!hero.left) {
        things.push({ depth: heroBase + 8, draw: () => drawHero(ctx!, heroX, heroBase, hero.direction, hero.moving && !reducedMotion, time, live.current.look) });
      }
      things.sort((a, b) => a.depth - b.depth).forEach((thing) => thing.draw());

      // soft darkening towards the corners
      const vignette = ctx!.createRadialGradient(SCENE_WIDTH / 2, SCENE_HEIGHT / 2, 300, SCENE_WIDTH / 2, SCENE_HEIGHT / 2, 780);
      vignette.addColorStop(0, "rgba(0,0,0,0)");
      vignette.addColorStop(1, "rgba(0,0,0,0.45)");
      box(ctx!, vignette, 0, 0, SCENE_WIDTH, SCENE_HEIGHT);

      frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      window.removeEventListener("blur", onBlur);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className="room"
      width={SCENE_WIDTH * RENDER_SCALE}
      height={SCENE_HEIGHT * RENDER_SCALE}
      tabIndex={0}
      role="img"
      aria-label="Stanza della Torre vista dall'alto. Muoviti con le frecce o WASD e premi Spazio davanti al guardiano. Le stesse azioni sono disponibili con i pulsanti nei fumetti."
    />
  );
}
