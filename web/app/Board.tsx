import { cellName, type Analysis, type Side } from "./api";

type Props = {
  size: number;
  cells: (Side | null)[];
  winningLine: number[] | null;
  lastMove: number | null;
  hint: number | null;
  analysis: Analysis | null;
  canPlay: boolean;
  onPlay: (cell: number) => void;
};

export function Mark({ side }: { side: Side }) {
  return (
    <svg viewBox="0 0 40 40" className={`mark mark-${side.toLowerCase()}`} aria-hidden>
      {side === "X" ? <path d="M8 8 32 32M32 8 8 32" /> : <circle cx="20" cy="20" r="13" />}
    </svg>
  );
}

export default function Board(props: Props) {
  const { size, cells, winningLine, lastMove, hint, analysis, canPlay, onPlay } = props;
  const scores = analysis ? Object.values(analysis.scores) : [];
  const low = Math.min(...scores);
  const high = Math.max(...scores);

  return (
    <div className="board" style={{ gridTemplateColumns: `repeat(${size}, 1fr)` }}>
      {cells.map((side, cell) => {
        const score = side ? undefined : analysis?.scores[cell];
        const label = score === undefined ? undefined : analysis?.labels[cell];
        const strength = score === undefined ? 0 : high > low ? (score - low) / (high - low) : 0.5;
        const classes = ["cell"];
        if (winningLine?.includes(cell)) classes.push("cell-won");
        if (cell === lastMove) classes.push("cell-last");
        if (cell === hint) classes.push("cell-hint");
        const name = cellName(cell, size);
        return (
          <button
            key={cell}
            className={classes.join(" ")}
            style={label ? { backgroundColor: `color-mix(in srgb, #1f5fa8 ${Math.round(strength * 35)}%, white)` } : undefined}
            aria-label={`${name}, ${side ?? "empty"}${cell === hint ? ", suggested" : ""}${label ? `, AI score ${label}` : ""}`}
            aria-disabled={!canPlay || side !== null}
            onClick={() => canPlay && !side && onPlay(cell)}
          >
            {side && <Mark side={side} />}
            {label && <span className="score">{label}</span>}
          </button>
        );
      })}
    </div>
  );
}
