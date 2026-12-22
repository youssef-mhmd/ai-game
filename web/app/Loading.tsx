import { Mark } from "./Board";

type Props = { percent: number; failed: boolean; onRetry: () => void };

/** Shown until Python is running, so nobody clicks a board that can't answer. */
export default function Loading({ percent, failed, onRetry }: Props) {
  return (
    <div className="loading">
      <div className="loading-marks">
        <Mark side="X" />
        <Mark side="O" />
      </div>
      {failed ? (
        <div role="alert" className="group">
          <h1>The game didn&apos;t load</h1>
          <p>Check your connection, then try again.</p>
          <button className="button button-primary" onClick={onRetry}>Try again</button>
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
