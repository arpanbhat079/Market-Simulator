import asyncio
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_ready(port):
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health") as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.1)
    raise AssertionError("API did not start")


async def consume(url):
    ticks = 0
    async with websockets.connect(url) as websocket:
        async for raw in websocket:
            event = json.loads(raw)
            ticks += event["type"] == "tick"
            if event["type"] == "complete":
                return ticks, event["result"]
            if event["type"] == "error":
                raise AssertionError(event["message"])
    raise AssertionError("stream ended without a result")


def test_full_stack():
    assert (ROOT / "engine-cpp/build-direct/marketlab-engine").exists(), "run make build first"
    assert (ROOT / "agents-ocaml/_build/default/bin/main.exe").exists(), "run make build first"
    port = free_port()
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "api-python"), str(ROOT / ".python-packages")])
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "marketlab_api.main:app", "--host", "127.0.0.1",
         "--port", str(port), "--log-level", "error"],
        cwd=ROOT / "api-python", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    try:
        wait_ready(port)
        payload = json.dumps({"agent_count": 8, "tick_count": 12, "volatility": 0.1, "seed": 9,
                              "mix": {"market_maker": 50, "momentum": 25, "noise": 25}}).encode()
        request = urllib.request.Request(f"http://127.0.0.1:{port}/api/simulations", data=payload,
                                         headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request) as response:
            created = json.load(response)
        ticks, result = asyncio.run(asyncio.wait_for(
            consume(f"ws://127.0.0.1:{port}/ws/simulations/{created['id']}"), timeout=20))
        assert ticks == 12
        assert result["final_price"] > 0
        assert result["total_trades"] >= 0
        assert "agent_pnl" in result
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=5)
