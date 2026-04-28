import asyncio

async def stream_relay(reader, writer, websocket):
    async def tcp_to_ws():
        try:
            while True:
                data = await reader.read(65536)
                if not data: break
                await websocket.send_bytes(data)
        except: pass

    async def ws_to_tcp():
        try:
            while True:
                data = await websocket.receive_bytes()
                writer.write(data)
                await writer.drain()
        except: pass
        finally:
            writer.close()

    await asyncio.gather(tcp_to_ws(), ws_to_tcp())