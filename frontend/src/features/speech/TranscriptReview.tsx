import { useState } from "react";
import { corrections, type Utterance } from "./corrections";
import "./review.css";

type Props = {
  input: Utterance;
  draft: string;
  onChange: (text: string) => void;
  onDismiss: () => void;
};

export function TranscriptReview({ input, draft, onChange, onDismiss }: Props) {
  const [notice, setNotice] = useState("");
  const [suggestion, setSuggestion] = useState(() => {
    try { return corrections(localStorage).suggest(input); } catch { return undefined; }
  });
  const edited = draft.trim() !== input.heard;
  function save() {
    try {
      corrections(localStorage).save(input, draft);
      setSuggestion(draft.trim());
      setNotice("Saved in this browser. Clear saved corrections in Tools.");
    } catch { setNotice("Could not save in this browser."); }
  }
  return <aside className="transcript-review" aria-label="Review dictation">
    <span>Heard “{input.heard}”</span>
    {!edited && suggestion && <button type="button" onClick={() => onChange(suggestion)}>
      Use “{suggestion}”
    </button>}
    {edited && draft.trim() && draft.length <= 200 && draft.trim() !== suggestion &&
      <button type="button" onClick={save}>Remember correction on this device</button>}
    <button type="button" onClick={onDismiss}>Dismiss</button>
    {notice && <span role="status">{notice}</span>}
  </aside>;
}
