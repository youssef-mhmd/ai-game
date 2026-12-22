export type Side = "X" | "O";
export type Level = "random" | "easy" | "medium" | "hard";
export type Size = 4 | 5;

export type GameState = {
  size: Size;
  moves: number[];
  cells: (Side | null)[];
  to_move: Side;
  winner: Side | null;
  winning_line: number[] | null;
  is_over: boolean;
};

export type Analysis = {
  verdict: string;
  scores: Record<string, number>;
  labels: Record<string, string>;
  depth: number;
  nodes: number;
  cutoffs: number;
  table_hits: number;
  seconds: number;
  solved: boolean;
};

export type AiMove = { move: number; analysis: Analysis | null; state: GameState };

type Reply = { type: "progress" | "ready" | "failed" | "answer"; percent?: number; result?: unknown; error?: string };

let python: Promise<Worker> | null = null;

let onProgress: (percent: number) => void = () => {};

/** Report loading progress, 0 to 100, to the page. */
export function watchLoading(listener: (percent: number) => void) {
  onProgress = listener;
}

/** Start Python in the background. Safe to call again: it only starts once. */
export function startPython(): Promise<Worker> {
  python ??= new Promise<Worker>((resolve, reject) => {
    const base = process.env.NEXT_PUBLIC_BASE_PATH ?? "";
    const worker = new Worker(`${base}/worker.mjs?v=${process.env.NEXT_PUBLIC_WORKER_VERSION}`, { type: "module" });
    const fail = (reason: string) => {
      worker.terminate();
      python = null; // so the next attempt starts fresh
      reject(new Error(reason));
    };
    worker.onerror = (event) => fail(event.message || "The Python worker did not load");
    worker.onmessage = ({ data }: MessageEvent<Reply>) => {
      if (data.type === "progress") onProgress(data.percent ?? 0);
      else if (data.type === "ready") resolve(worker);
      else fail(data.error ?? "Python did not start");
    };
  });
  return python;
}

// Python answers one question at a time, so questions wait in line.
let line: Promise<unknown> = Promise.resolve();

function ask<T>(name: "state" | "move", request: object, signal: AbortSignal): Promise<T> {
  const answer = line.then(async () => {
    signal.throwIfAborted(); // cancelled while waiting: skip the work
    const worker = await startPython();
    signal.throwIfAborted();
    return new Promise<T>((resolve, reject) => {
      worker.onmessage = ({ data }: MessageEvent<Reply>) =>
        data.error ? reject(new Error(data.error)) : resolve(data.result as T);
      worker.postMessage({ name, request: JSON.stringify(request) });
    });
  });
  line = answer.catch(() => {});
  return answer;
}

export const fetchState = (size: Size, moves: number[], signal: AbortSignal) =>
  ask<GameState>("state", { size, moves }, signal);

export const fetchMove = (size: Size, moves: number[], level: Level, signal: AbortSignal) =>
  ask<AiMove>("move", { size, moves, level }, signal);

export function emptyGame(size: Size): GameState {
  return {
    size,
    moves: [],
    cells: Array(size * size).fill(null),
    to_move: "X",
    winner: null,
    winning_line: null,
    is_over: false,
  };
}

/** Column letter and row number, like a chess square: B3. */
export const cellName = (cell: number, size: number) =>
  `${"ABCDE"[cell % size]}${Math.floor(cell / size) + 1}`;
