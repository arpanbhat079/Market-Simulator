# marketlab

MarketLab is a one-screen market simulator backed by three small, independently runnable processes. A C++ price-time-priority order book matches orders, OCaml agents produce typed strategy decisions, and Python/FastAPI supervises both while presenting a single REST/WebSocket interface to the browser.

## Architecture

```text
Browser (form, canvas chart, results)
       │ REST + WebSocket
       ▼
FastAPI orchestrator ── tick JSONL ──► OCaml strategy process
       │                                  │ order-intent batch
       └──────── order JSONL ─────────────┘
                    │
                    ▼
          C++ matching engine
        trades + book snapshots
```

The Python service is the only public component. Each simulation receives isolated C++ and OCaml subprocesses. It forwards agent intents, aggregates trades and positions, calculates mark-to-market P&L and realized return volatility, and streams replay-safe live events. The frontend has no Node build step or external runtime dependency; FastAPI serves its HTML, CSS, and JavaScript.

## Quick start

Requirements: a C++17 compiler (`g++`), OCaml with `dune` and `yojson`, and Python 3.10+ with `pip`.

```bash
cd marketlab
make demo
```

Then visit <http://127.0.0.1:8000>. `make demo` compiles both native programs, installs Python packages into the isolated `.python-packages/` directory, and starts the API and frontend together. Subsequent starts can use `make run`.

### Build each part

```bash
# C++ through the supplied CMake project
cmake -S engine-cpp -B engine-cpp/build
cmake --build engine-cpp/build
ctest --test-dir engine-cpp/build

# C++ fallback when CMake is unavailable
make build-cpp

# OCaml
cd agents-ocaml && dune build && dune runtest && cd ..

# Python
python3 -m pip install --target .python-packages -r api-python/requirements.txt
PYTHONPATH=api-python:.python-packages python3 -m uvicorn marketlab_api.main:app --reload
```

The API documentation is available at `/docs`. Create a run with `POST /api/simulations`, inspect it with `GET /api/simulations/{id}`, and stream it from `/ws/simulations/{id}`.

## Strategies

- **Market maker:** emits a bid and ask around the current reference price each tick.
- **Momentum:** buys after a flat/rising observation and sells after a falling observation, using market orders.
- **Noise:** randomly selects direction and market versus randomized limit placement.

The seed controls both Python's reference-price shocks and OCaml's strategy RNG, making identical configurations deterministic.

## IPC protocol

All native IPC is newline-delimited JSON over stdin/stdout. The engine accepts `submit`, `cancel`, and `snapshot`; it emits `accepted`, `trade`, `cancelled`, `book`, or `error`. It executes at the resting order's price, uses FIFO within a price level, and never rests the unfilled part of a market order. The agent process accepts one `tick` and returns one `intents` batch.

The complete field reference and examples are in [protocol/README.md](protocol/README.md).

## Tests

```bash
make test
```

This runs the C++ order-book unit executable, OCaml strategy tests, FastAPI request/validation tests, and an end-to-end test. The last test launches a real Uvicorn server, starts both native subprocesses through the API, consumes all ticks over a real WebSocket, and verifies the final summary.

## Repository map

```text
engine-cpp/    CMake project, matching library, JSONL executable, unit test
agents-ocaml/  dune project, strategy ADTs, JSONL executable, unit test
api-python/    FastAPI application, subprocess orchestration, API tests
frontend/      single-page HTML/CSS/JavaScript UI and canvas chart
protocol/      shared wire-protocol documentation
tests/         full-stack integration test
```
