// Choice of the hero on the start screen: two small drawings to pick from.
// The hero is only a matter of looks, so it is saved in the browser and the server knows nothing about it.

import { useEffect, useRef } from "react";
import { HeroLook, drawHero } from "./TowerRoom";

const SAVED_LOOK_KEY = "codexia.look";

const FEMALE_NAMES = ["alice", "beatrice", "irene", "matilde", "adele", "rachele", "agnese", "carmen", "ester", "noemi", "miriam", "nicole", "ines", "iris", "zoe", "chloe", "isabel", "rachel", "sarah", "jennifer", "elisabeth", "matilde", "clarissa", "dafne", "selene", "cloe", "emily", "sophie", "marie", "ruth", "liz", "meg", "nives", "ambra"];
const MALE_NAMES_ENDING_IN_A = ["andrea", "luca", "nicola", "mattia", "elia", "tobia", "enea", "gianluca", "zaccaria", "battista", "isaia", "geremia", "joshua", "gianmaria", "giosua", "barnaba", "noa"];

/** A first guess from the name (most Italian female names end in "a"). The player can always change it. */
export function guessLook(name: string): HeroLook {
  const first = name.trim().toLowerCase().split(/\s+/)[0] ?? "";
  if (FEMALE_NAMES.includes(first)) return "girl";
  if (first.endsWith("a") && !MALE_NAMES_ENDING_IN_A.includes(first)) return "girl";
  return "boy";
}

export function loadLook(): HeroLook {
  return localStorage.getItem(SAVED_LOOK_KEY) === "girl" ? "girl" : "boy";
}

export function saveLook(look: HeroLook) {
  localStorage.setItem(SAVED_LOOK_KEY, look);
}

function Portrait({ look }: { look: HeroLook }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const ctx = canvasRef.current?.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, 160, 200);
    ctx.setTransform(1.6, 0, 0, 1.6, 0, 0);
    drawHero(ctx, 50, 116, "down", false, 0, look);
  }, [look]);
  return <canvas ref={canvasRef} width={160} height={200} aria-hidden="true" />;
}

type Props = { value: HeroLook; onChange: (look: HeroLook) => void };

export default function HeroPicker({ value, onChange }: Props) {
  const options: Array<{ look: HeroLook; label: string }> = [
    { look: "girl", label: "Maga" },
    { look: "boy", label: "Mago" },
  ];
  return (
    <fieldset className="heroes">
      <legend>Scegli il tuo personaggio</legend>
      {options.map((option) => (
        <label key={option.look} className={value === option.look ? "selected" : ""}>
          <input type="radio" name="look" className="sr-only" checked={value === option.look} onChange={() => onChange(option.look)} />
          <Portrait look={option.look} />
          {option.label}
        </label>
      ))}
    </fieldset>
  );
}
