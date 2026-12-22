"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  cellName, emptyGame, fetchMove, fetchState, startPython, watchLoading,
  type Analysis, type GameState, type Level, type Side, type Size,
} from "./api";
import Board from "./Board";
import Loading from "./Loading";

type Player = "human" | Level;
const PLAYERS: Player[] = ["human", "random", "easy", "medium", "hard"];
const SPECTATOR_DELAY = 600;
// A short pause so quick changes cancel the request before it is sent.
const REPLY_DELAY = 150;

const capitalise = (text: string) => text[0].toUpperCase() + text.slice(1);

export default function Home() {
  const [game, setGame] = useState<GameState>(emptyGame(4));
  const [players, setPlayers] = useState<Record<Side, Player>>({ X: "human", O: "hard" });
  const [tally, setTally] = useState({ X: 0, O: 0, draw: 0 });
  // The AI's reasons for each move, by move number. Human moves have none.
  const [analyses, setAnalyses] = useState<Record<number, Analysis | null>>({});
  const [hint, setHint] = useState<{ cell: number; analysis: Analysis | null } | null>(null);
  const [showScores, setShowScores] = useState(true);
  const [paused, setPaused] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [ready, setReady] = useState(false);
  const [percent, setPercent] = useState(0);
  const [loadError, setLoadError] = useState("");
  const [viewing, setViewing] = useState<number | null>(null); // null = the live position
  const request = useRef<AbortController | null>(null);

  const spectating = players.X !== "human" && players.O !== "human";
  const current = players[game.to_move];
  const humanTurn = !game.is_over && current === "human";

  /** Run one request at a time. Starting another, or cancelling, drops its answer. */
  const run = useCallback(async (work: (signal: AbortSignal) => Promise<void>) => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setFailed(false);
    try {
      await work(controller.signal);
    } catch {
      if (!controller.signal.aborted) setFailed(true);
    } finally {
      if (request.current === controller) setBusy(false);
    }
  }, []);

  const cancel = useCallback(() => {
    request.current?.abort();
    request.current = null;
    setBusy(false);
    setFailed(false);
    setHint(null);
  }, []);

  const accept = useCallback((next: GameState, analysis: Analysis | null) => {
    setGame(next);
    setAnalyses((old) => ({ ...old, [next.moves.length]: analysis }));
    setHint(null);
    if (next.is_over) {
      const key = next.winner ?? "draw";
      setTally((old) => ({ ...old, [key]: old[key] + 1 }));
    }
  }, []);

  // Load Python as soon as the page opens, and again after "Try again".
  useEffect(() => {
    if (ready || failed) return;
    let open = true;
    watchLoading(setPercent);
    startPython().then(
      () => open && setReady(true),
      (error: Error) => {
        if (!open) return;
        setLoadError(error.message);
        setFailed(true);
      },
    );
    return () => {
      open = false;
    };
  }, [ready, failed]);

  // Let the AI move whenever it is an AI's turn.
  useEffect(() => {
    if (!ready || game.is_over || current === "human" || failed || viewing !== null) return;
    if (spectating && paused) return;
    const timer = setTimeout(
      () =>
        run(async (signal) => {
          const reply = await fetchMove(game.size, game.moves, current, signal);
          if (!signal.aborted) accept(reply.state, reply.analysis);
        }),
      spectating ? SPECTATOR_DELAY : REPLY_DELAY,
    );
    return () => {
      clearTimeout(timer);
      request.current?.abort();
    };
  }, [ready, game, current, spectating, paused, failed, viewing, run, accept]);

  function newGame(size: Size) {
    cancel();
    setGame(emptyGame(size));
    setAnalyses({});
    setViewing(null);
  }

  function play(cell: number) {
    run(async (signal) => {
      const next = await fetchState(game.size, [...game.moves, cell], signal);
      if (!signal.aborted) accept(next, null);
    });
  }

  function askHint() {
    run(async (signal) => {
      const reply = await fetchMove(game.size, game.moves, "hard", signal);
      if (!signal.aborted) setHint({ cell: reply.move, analysis: reply.analysis });
    });
  }

  // Undo goes back to the last position where a human was to move.
  let undoTo = game.moves.length - 1;
  while (undoTo >= 0 && players[undoTo % 2 ? "O" : "X"] !== "human") undoTo--;
  const canUndo = undoTo >= 0 && !game.is_over;

  function undo() {
    const moves = game.moves.slice(0, undoTo);
    cancel();
    run(async (signal) => {
      const next = await fetchState(game.size, moves, signal);
      if (signal.aborted) return;
      setGame(next);
      setAnalyses((old) => Object.fromEntries(Object.entries(old).filter(([n]) => +n <= undoTo)));
    });
  }

  function changePlayer(side: Side, player: Player) {
    cancel();
    setPlayers((old) => ({ ...old, [side]: player }));
  }

  // What is on screen: the live game, or an earlier move of it.
  const shown = viewing ?? game.moves.length;
  const cells = game.cells.map((side, cell) => (game.moves.indexOf(cell) < shown ? side : null));
  const live = shown === game.moves.length;
  const lastMove = shown > 0 ? game.moves[shown - 1] : null;
  const analysis = (live && hint?.analysis) || analyses[shown] || (live && busy && analyses[shown - 1]) || null;
  const ranked = analysis
    ? Object.entries(analysis.scores).sort(([, a], [, b]) => b - a)
    : [];

  let status = `${game.to_move} to move`;
  if (viewing !== null) status = `Replay, move ${shown}`;
  else if (game.winner) status = `${game.winner} wins`;
  else if (game.is_over) status = "Draw";
  else if (busy && current !== "human") status = `${game.to_move} is thinking`;

  if (!ready) {
    return <Loading percent={percent} error={failed ? loadError : null} onRetry={() => { setPercent(0); setFailed(false); }} />;
  }

  return (
    <main>
      <header>
        <h1 role="status">{status}</h1>
        <dl className="tally">
          <div><dt>Move</dt><dd>{shown}</dd></div>
          <div><dt>X</dt><dd>{tally.X}</dd></div>
          <div><dt>O</dt><dd>{tally.O}</dd></div>
          <div><dt>Draws</dt><dd>{tally.draw}</dd></div>
        </dl>
      </header>

      <section aria-label="Board">
        <Board
          size={game.size}
          cells={cells}
          winningLine={live ? game.winning_line : null}
          lastMove={lastMove}
          hint={live ? (hint?.cell ?? null) : null}
          analysis={showScores ? analysis : null}
          canPlay={humanTurn && !busy && viewing === null}
          onPlay={play}
        />
        {failed && (
          <div className="error" role="alert">
            <p>The AI stopped unexpectedly.</p>
            <button className="button" onClick={() => setFailed(false)}>Try again</button>
          </div>
        )}
        <div className="replay">
          <button className="button" disabled={shown === 0} onClick={() => { cancel(); setViewing(shown - 1); }}>Back</button>
          <button className="button" disabled={live} onClick={() => setViewing(shown + 1 >= game.moves.length ? null : shown + 1)}>Forward</button>
          <button className="button" disabled={viewing === null} onClick={() => setViewing(null)}>Latest</button>
        </div>
        <ol className="moves" aria-label="Moves">
          {game.moves.map((cell, index) => (
            <li key={index}>
              <button
                className={index % 2 ? "move move-o" : "move move-x"}
                aria-current={shown === index + 1}
                aria-label={`Show move ${index + 1}, ${index % 2 ? "O" : "X"} ${cellName(cell, game.size)}`}
                onClick={() => { cancel(); setViewing(index + 1 === game.moves.length ? null : index + 1); }}
              >
                {cellName(cell, game.size)}
              </button>
            </li>
          ))}
        </ol>
      </section>

      <aside>
        <div className="group">
          <div className="pair" role="group" aria-label="Board size">
            {([4, 5] as Size[]).map((size) => (
              <button key={size} className="button" aria-pressed={game.size === size} onClick={() => newGame(size)}>
                {size} × {size}
              </button>
            ))}
          </div>
          <div className="pair">
            {(["X", "O"] as Side[]).map((side) => (
              <label key={side}>
                {side} is played by
                <select value={players[side]} onChange={(event) => changePlayer(side, event.target.value as Player)}>
                  {PLAYERS.map((player) => <option key={player} value={player}>{capitalise(player)}</option>)}
                </select>
              </label>
            ))}
          </div>
          <div className="pair">
            <button className="button button-primary" onClick={() => newGame(game.size)}>Restart</button>
            {spectating ? (
              <button className="button" onClick={() => setPaused(!paused)}>{paused ? "Resume" : "Pause"}</button>
            ) : (
              <button className="button" disabled={!canUndo || viewing !== null} onClick={undo}>Undo</button>
            )}
          </div>
          {!spectating && (
            <button className="button" disabled={!humanTurn || busy || viewing !== null} onClick={askHint}>
              {busy && humanTurn ? "Working" : "Hint"}
            </button>
          )}
        </div>

        <div className="group">
          <label className="check">
            <input type="checkbox" checked={showScores} onChange={(event) => setShowScores(event.target.checked)} />
            Show AI scores on the board
          </label>
          {analysis ? (
            <>
              <dl className="stats">
                <div><dt>AI&apos;s verdict</dt><dd>{analysis.verdict}</dd></div>
                <div><dt>Moves ahead</dt><dd>{analysis.depth}</dd></div>
                <div><dt>Positions searched</dt><dd>{analysis.nodes.toLocaleString("en")}</dd></div>
                <div><dt>Branches pruned</dt><dd>{analysis.cutoffs.toLocaleString("en")}</dd></div>
                <div><dt>Reused from memory</dt><dd>{analysis.table_hits.toLocaleString("en")}</dd></div>
                <div><dt>Time</dt><dd>{analysis.seconds.toFixed(2)} s</dd></div>
              </dl>
              <h2>Moves considered</h2>
              <ol className="considered">
                {ranked.map(([cell]) => (
                  <li key={cell}><span>{cellName(+cell, game.size)}</span><span>{analysis.labels[cell]}</span></li>
                ))}
              </ol>
            </>
          ) : (
            <p className="empty">The AI&apos;s reasoning appears here after it moves.</p>
          )}
        </div>
      </aside>
    </main>
  );
}
