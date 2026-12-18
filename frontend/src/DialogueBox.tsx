// Speech box in the style of 2D adventure games: who is speaking, and the text
// appearing one letter at a time. Click (or Enter) shows the whole text at once.

import { ReactNode, useEffect, useState } from "react";

type Props = {
  speaker: string;
  text: string;
  children?: ReactNode; // buttons shown under the text
};

const LETTER_MS = 18;

export default function DialogueBox({ speaker, text, children }: Props) {
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [shown, setShown] = useState(reducedMotion ? text.length : 0);

  // A new line of dialogue starts typing from the beginning.
  useEffect(() => {
    if (reducedMotion) {
      setShown(text.length);
      return;
    }
    setShown(0);
    const timer = setInterval(() => {
      setShown((count) => {
        if (count >= text.length) clearInterval(timer);
        return Math.min(text.length, count + 1);
      });
    }, LETTER_MS);
    return () => clearInterval(timer);
  }, [text, reducedMotion]);

  const typing = shown < text.length;

  return (
    <div className="dialogue" onClick={() => setShown(text.length)}>
      <span className="speaker">{speaker}</span>
      {/* Screen readers get the full sentence at once, not letter by letter. */}
      <p className="sr-only" aria-live="polite">
        {speaker}: {text}
      </p>
      <p aria-hidden="true">
        {text.slice(0, shown)}
        {typing ? <span className="caret">▌</span> : null}
      </p>
      {!typing && children && <div className="actions">{children}</div>}
    </div>
  );
}
