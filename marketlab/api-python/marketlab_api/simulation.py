from __future__ import annotations

import asyncio
import json
import math
import os
import random
import statistics
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import SimulationConfig

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Account:
    cash: float = 0.0
    position: int = 0


@dataclass
class Simulation:
    id: str
    config: SimulationConfig
    status: str = "queued"
    updates: list[dict[str, Any]] = field(default_factory=list)
    result: dict[str, Any] | None = None
    error: str | None = None
    subscribers: set[asyncio.Queue] = field(default_factory=set)

    async def publish(self, message: dict[str, Any]) -> None:
        self.updates.append(message)
        for queue in list(self.subscribers):
            await queue.put(message)


class SimulationManager:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root
        self.simulations: dict[str, Simulation] = {}

    def create(self, config: SimulationConfig) -> Simulation:
        sim = Simulation(str(uuid.uuid4()), config)
        self.simulations[sim.id] = sim
        asyncio.create_task(self._run(sim))
        return sim

    def get(self, simulation_id: str) -> Simulation | None:
        return self.simulations.get(simulation_id)

    def _binary(self, env_name: str, candidates: list[Path]) -> Path:
        override = os.environ.get(env_name)
        if override:
            return Path(override)
        for candidate in candidates:
            if candidate.exists():
                return candidate
        raise FileNotFoundError(f"{env_name} binary not found; run `make build`")

    async def _run(self, sim: Simulation) -> None:
        engine = agents = None
        try:
            engine_path = self._binary("MARKETLAB_ENGINE", [
                self.root / "engine-cpp/build/marketlab-engine",
                self.root / "engine-cpp/build-direct/marketlab-engine",
            ])
            agent_path = self._binary("MARKETLAB_AGENTS", [
                self.root / "agents-ocaml/_build/default/bin/main.exe",
                self.root / "agents-ocaml/_build/install/default/bin/marketlab-agents",
            ])
            mix = sim.config.mix
            mix_arg = f"{mix.market_maker},{mix.momentum},{mix.noise}"
            engine = await asyncio.create_subprocess_exec(
                str(engine_path), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            agents = await asyncio.create_subprocess_exec(
                str(agent_path), "--agents", str(sim.config.agent_count), "--mix", mix_arg,
                "--seed", str(sim.config.seed), stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            sim.status = "running"
            await sim.publish({"type": "status", "status": "running"})
            await self._ticks(sim, engine, agents)
        except Exception as exc:
            sim.status = "failed"
            sim.error = str(exc)
            await sim.publish({"type": "error", "message": sim.error})
        finally:
            for process in (engine, agents):
                if process and process.returncode is None:
                    process.terminate()
                    try:
                        await asyncio.wait_for(process.wait(), timeout=2)
                    except asyncio.TimeoutError:
                        process.kill()

    async def _ticks(self, sim: Simulation, engine, agents) -> None:
        rng = random.Random(sim.config.seed)
        price = 100.0
        prices = [price]
        total_volume = total_trades = 0
        accounts: dict[str, Account] = {}

        for tick in range(sim.config.tick_count):
            reference = max(0.01, price + rng.gauss(0, sim.config.volatility))
            tick_message = {"type": "tick", "tick": tick, "price": reference,
                            "volatility": sim.config.volatility}
            agents.stdin.write((json.dumps(tick_message) + "\n").encode())
            await agents.stdin.drain()
            line = await asyncio.wait_for(agents.stdout.readline(), timeout=5)
            if not line:
                stderr = (await agents.stderr.read()).decode().strip()
                raise RuntimeError(f"agent process exited: {stderr}")
            intents = json.loads(line)["orders"]
            book: dict[str, Any] = {"bids": [], "asks": []}
            tick_volume = 0
            for order in intents:
                engine.stdin.write((json.dumps(order) + "\n").encode())
                await engine.stdin.drain()
                while True:
                    event_line = await asyncio.wait_for(engine.stdout.readline(), timeout=5)
                    if not event_line:
                        stderr = (await engine.stderr.read()).decode().strip()
                        raise RuntimeError(f"matching engine exited: {stderr}")
                    event = json.loads(event_line)
                    if event["type"] == "error":
                        raise RuntimeError(event["message"])
                    if event["type"] == "trade":
                        price = float(event["price"])
                        qty = int(event["quantity"])
                        total_trades += 1
                        total_volume += qty
                        tick_volume += qty
                        taker_is_buy = order["side"] == "buy"
                        buyer = event["taker_agent_id"] if taker_is_buy else event["maker_agent_id"]
                        seller = event["maker_agent_id"] if taker_is_buy else event["taker_agent_id"]
                        value = price * qty
                        accounts.setdefault(buyer, Account()).cash -= value
                        accounts[buyer].position += qty
                        accounts.setdefault(seller, Account()).cash += value
                        accounts[seller].position -= qty
                    if event["type"] == "book":
                        book = event
                        break

            if not math.isfinite(price):
                price = reference
            elif tick_volume == 0:
                price = reference
            bid = book["bids"][0][0] if book["bids"] else None
            ask = book["asks"][0][0] if book["asks"] else None
            spread = round(ask - bid, 6) if bid is not None and ask is not None else None
            prices.append(price)
            update = {"type": "tick", "tick": tick, "price": round(price, 6),
                      "spread": spread, "volume": tick_volume,
                      "cumulative_volume": total_volume}
            await sim.publish(update)
            await asyncio.sleep(0.015)

        returns = [(b - a) / a for a, b in zip(prices, prices[1:]) if a]
        realized_vol = statistics.pstdev(returns) if len(returns) > 1 else 0.0
        pnl = []
        for index in range(1, sim.config.agent_count + 1):
            agent_id = f"agent-{index}"
            account = accounts.get(agent_id, Account())
            pnl.append({"agent_id": agent_id, "position": account.position,
                        "pnl": round(account.cash + account.position * price, 4)})
        sim.result = {"final_price": round(price, 6), "realized_volatility": round(realized_vol, 8),
                      "total_trades": total_trades, "total_volume": total_volume, "agent_pnl": pnl}
        sim.status = "completed"
        await sim.publish({"type": "complete", "result": sim.result})
