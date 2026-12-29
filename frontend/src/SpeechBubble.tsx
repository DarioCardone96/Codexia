// Comic-style balloon placed inside the scene. Two looks:
//  - "speech": a balloon with a tail, used when the guardian talks
//  - "caption": a narration box, used for the Game Master's story
// The text appears one letter at a time; a button can reveal it all at once.

import { CSSProperties, ReactNode, useEffect, useState } from "react";

type Props = {
  speaker: string;
  text: string;
  variant: "speech" | "caption";
  style?: CSSProperties; // position inside the scene
  children?: ReactNode; // buttons shown under the text
};

const LETTER_MS = 16;

export default function SpeechBubble({ speaker, text, variant, style, children }: Props) {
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
    <div className={`bubble ${variant}`} style={style}>
      <span className="speaker">{speaker}</span>
      {/* Screen readers get the full sentence at once, not letter by letter. */}
      <p className="sr-only" aria-live="polite">
        {speaker}: {text}
      </p>
      <p id="bubble-dialogue" aria-hidden="true">
        {text.slice(0, shown)}
        {typing ? <span className="caret">▌</span> : null}
      </p>
      {typing && (
        <button
          type="button"
          className="bubble-skip"
          aria-controls="bubble-dialogue"
          onClick={() => setShown(text.length)}
        >
          Mostra tutto
        </button>
      )}
      {!typing && children && <div className="actions">{children}</div>}
    </div>
  );
}
