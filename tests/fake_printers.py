"""A Snapmaker U1 (ports 80 and 7125) and the camera of a Bambu P1S (port 6000) for the live test."""
import asyncio
import json
import ssl
import struct
import sys

from aiohttp import web

sys.path.insert(0, "tests")
JPEG = b"\xff\xd8" + b"u1" * 2000 + b"\xff\xd9"
light = [0.0]
watching = []


async def status(_request):
    return web.json_response({"result": {"status": {
        "print_stats": {"state": "printing", "filename": "benchy.gcode", "print_duration": 600,
                        "info": {"current_layer": 5, "total_layer": 50}},
        "display_status": {"progress": 0.25}, "webhooks": {"state": "ready"},
        "heater_bed": {"temperature": 60.1}, "extruder": {"temperature": 220.0},
        "led cavity_led": {"color_data": [[0, 0, 0, light[0]]]},
        "print_task_config": {"filament_type": ["PLA"] * 4, "filament_vendor": ["Generic"] * 4,
                              "filament_sub_type": ["NONE"] * 4, "filament_color_rgba": ["6667ABFF"] * 4}}}})


async def script(request):
    light[0] = float((await request.json())["script"].rpartition("=")[2])
    return web.json_response({"result": "ok"})


async def socket(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    async for message in ws:
        call = message.json()
        assert call["method"] == "camera.start_monitor"
        watching.append(1)
        await ws.send_json({"id": call["id"], "result": "ok"})
    return ws


async def picture(_request):
    return web.Response(body=JPEG) if watching else web.Response(status=404)


async def meta(_request):
    return web.json_response({"result": {"thumbnails": [
        {"width": 32, "height": 32, "relative_path": ".thumbs/s.png"},
        {"width": 300, "height": 300, "relative_path": ".thumbs/b.png"}]}})


async def thumb(_request):
    return web.Response(body=b"\x89PNG big")


async def camera(reader, writer):
    packet = await reader.readexactly(80)
    assert packet[16:20] == b"bblp" and packet[48:56] == b"Test1234", packet
    while True:
        frame = b"\xff\xd8" + b"p1" * 2000 + b"\xff\xd9"
        writer.write(struct.pack("<IIII", len(frame), 0, 0, 0) + frame)
        await writer.drain()
        await asyncio.sleep(0.5)


async def main():
    app = web.Application()
    app.add_routes([web.get("/printer/objects/query", status), web.post("/printer/gcode/script", script),
                    web.get("/websocket", socket), web.get("/server/files/camera/monitor.jpg", picture),
                    web.get("/server/files/metadata", meta), web.get("/server/files/gcodes/.thumbs/b.png", thumb)])
    runner = web.AppRunner(app)
    await runner.setup()
    for port in (80, 7125):
        await web.TCPSite(runner, "127.0.0.2", port).start()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(sys.argv[1] + "/server.crt", sys.argv[1] + "/server.key")
    await (await asyncio.start_server(camera, "127.0.0.3", 6000, ssl=context)).serve_forever()


asyncio.run(main())
