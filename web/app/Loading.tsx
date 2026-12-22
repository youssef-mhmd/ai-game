import { Mark } from "./Board";

type Props = { percent: number; error: string | null; onRetry: () => void };

/** Shown until Python is running, so nobody clicks a board that can't answer. */
export default function Loading({ percent, error, onRetry }: Props) {
  return (
    <div className="loading">
      <div className="loading-marks">
        <Mark side="X" />
        <Mark side="O" />
      </div>
      {error !== null ? (
        <div role="alert" className="group">
          <h1>The game didn&apos;t load</h1>
          <p>Try again. If that doesn&apos;t help, reload the page.</p>
          <button className="button button-primary" onClick={onRetry}>Try again</button>
          <details>
            <summary>Error details</summary>
            <pre>{error}</pre>
          </details>
        </div>
      ) : (
        <>
          <h1>Loading the game</h1>
          <div className="loading-bar" role="progressbar" aria-label="Loading" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100}>
            <div style={{ transform: `scaleX(${percent / 100})` }} />
          </div>
          <p>{percent < 95 ? `${percent}%` : "Almost ready"}</p>
        </>
      )}
    </div>
  );
}
