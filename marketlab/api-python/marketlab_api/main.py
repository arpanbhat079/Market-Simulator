from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .models import SimulationConfig, SimulationCreated
from .simulation import ROOT, SimulationManager

app = FastAPI(title="MarketLab API", version="0.1.0")
manager = SimulationManager()
frontend = ROOT / "frontend"


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/simulations", response_model=SimulationCreated, status_code=202)
async def create_simulation(config: SimulationConfig):
    sim = manager.create(config)
    return SimulationCreated(id=sim.id, status=sim.status)


@app.get("/api/simulations/{simulation_id}")
async def get_simulation(simulation_id: str):
    sim = manager.get(simulation_id)
    if not sim:
        raise HTTPException(404, "simulation not found")
    return {"id": sim.id, "status": sim.status, "config": sim.config,
            "result": sim.result, "error": sim.error}


@app.websocket("/ws/simulations/{simulation_id}")
async def simulation_stream(websocket: WebSocket, simulation_id: str):
    sim = manager.get(simulation_id)
    if not sim:
        await websocket.close(code=4404)
        return
    await websocket.accept()
    queue = __import__("asyncio").Queue()
    replay = list(sim.updates)
    sim.subscribers.add(queue)
    try:
        for update in replay:
            await websocket.send_json(update)
        if replay and replay[-1]["type"] in {"complete", "error"}:
            return
        while True:
            message = await queue.get()
            await websocket.send_json(message)
            if message["type"] in {"complete", "error"}:
                return
    except WebSocketDisconnect:
        pass
    finally:
        sim.subscribers.discard(queue)


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(frontend / "index.html")

app.mount("/static", StaticFiles(directory=frontend), name="static")
