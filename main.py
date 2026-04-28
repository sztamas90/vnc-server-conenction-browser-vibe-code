import uuid
import asyncio
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn

from vnc_proxy import stream_relay

app = FastAPI()
active_sessions = {}

class SessionRequest(BaseModel):
    server_host: str
    server_port: int

@app.get("/")
async def get_index():
    with open("index.html", "r") as f:
        return HTMLResponse(content=f.read())

@app.post("/session")
async def create_session(req: SessionRequest):
    token = str(uuid.uuid4())
    active_sessions[token] = {"host": req.server_host, "port": req.server_port}
    return {"token": token}


@app.websocket("/ws/{token}")
async def vnc_websocket(websocket: WebSocket, token: str):
    await websocket.accept(subprotocol="binary")

    session = active_sessions.pop(token, None)

    if not session:
        print(f"[!] Token {token} not found in active_sessions")
        await websocket.close(code=1008)
        return

    try:
        print(f"[*] Attempting TCP connection to {session['host']}:{session['port']}...")
        # Use a timeout so it doesn't hang forever
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(session["host"], session["port"]),
            timeout=5.0
        )
        print(f"[+] Connected to VNC Server. Starting relay...")
        await stream_relay(reader, writer, websocket)

    except asyncio.TimeoutError:
        print(f"[!] Error: Connection to {session['host']} timed out.")
        await websocket.close(code=1011)
    except ConnectionRefusedError:
        print(f"[!] Error: {session['host']} refused the connection. Is VNC running?")
        await websocket.close(code=1011)
    except Exception as e:
        print(f"[!] Unexpected Error: {e}")
        await websocket.close(code=1011)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)