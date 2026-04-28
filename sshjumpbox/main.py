import uuid
import asyncio
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn
from sshtunnel import SSHTunnelForwarder

from vnc_proxy import stream_relay

app = FastAPI()
active_sessions = {}


# We define a model that includes SSH details
class SessionRequest(BaseModel):
    vnc_host: str
    vnc_port: int
    ssh_host: str
    ssh_user: str
    ssh_pass: str  # Sent from the frontend


@app.get("/")
async def get_index():
    with open("index.html", "r") as f:
        return HTMLResponse(content=f.read())


@app.post("/session")
async def create_session(req: SessionRequest):
    token = str(uuid.uuid4())
    # Store everything needed to build the tunnel later
    active_sessions[token] = req.dict()
    return {"token": token}


@app.websocket("/ws/{token}")
async def vnc_websocket(websocket: WebSocket, token: str):
    await websocket.accept(subprotocol="binary")

    # Retrieve the credentials for this specific session
    config = active_sessions.pop(token, None)
    if not config:
        await websocket.close(code=1008)
        return

    try:
        print(f"[*] Initializing SSH Jump to {config['ssh_host']} for user {config['ssh_user']}...")

        with SSHTunnelForwarder(
                (config['ssh_host'], 22),
                ssh_username=config['ssh_user'],
                ssh_password=config['ssh_pass'],  # Used the password provided in the UI
                remote_bind_address=(config['vnc_host'], config['vnc_port'])
        ) as tunnel:

            print(f"[+] Tunnel Live: localhost:{tunnel.local_bind_port} -> {config['vnc_host']}:{config['vnc_port']}")

            reader, writer = await asyncio.open_connection('127.0.0.1', tunnel.local_bind_port)
            await stream_relay(reader, writer, websocket)

    except Exception as e:
        print(f"[!] SSH Tunnel Error: {e}")
        await websocket.close(code=1011)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)