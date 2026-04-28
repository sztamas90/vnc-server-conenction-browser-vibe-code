import asyncio

async def stream_relay(reader, writer, websocket):
    async def tcp_to_ws():
        try:
            while True:
                data = await reader.read(65536)
                if not data:
                    break
                await websocket.send_bytes(data)
        except Exception as e:
            print(f"TCP -> WS Error: {e}")

    async def ws_to_tcp():
        try:
            while True:
                data = await websocket.receive_bytes()
                writer.write(data)
                await writer.drain()
        except Exception as e:
            print(f"WS -> TCP Error: {e}")
        finally:
            writer.close()
            await writer.wait_closed()

    # Start both tasks
    await asyncio.gather(tcp_to_ws(), ws_to_tcp())