"""A Snapmaker U1 (ports 80 and 7125) and the camera of a Bambu P1S (port 6000) for the live test."""
import asyncio
import json
import pathlib
import shlex
import ssl
import struct
import sys

from aiohttp import web

sys.path.insert(0, "tests")
PICTURE = pathlib.Path(__file__).parent / "test.jpg"
JPEG = PICTURE.read_bytes()
light = [0.0]
printing = [True]
heads = {"filament_type": ["PLA"] * 4, "filament_vendor": ["Generic"] * 4, "filament_sub_type": ["NONE"] * 4,
         "filament_color_rgba": ["6667ABFF"] * 4, "filament_official": [False, False, False, True]}
NOZZLE = {"temperature": 220.0, "nozzle_diameter": 0.4, "nozzle_volume_type": "standard"}
watching = []


async def status(_request):
    return web.json_response({"result": {"status": {
        "print_stats": {"state": "printing" if printing[0] else "standby", "filename": "benchy.gcode", "print_duration": 600,
                        "info": {"current_layer": 5, "total_layer": 50}},
        "display_status": {"progress": 0.25}, "webhooks": {"state": "ready"},
        "heater_bed": {"temperature": 60.1}, "extruder": NOZZLE, "extruder1": NOZZLE, "extruder2": NOZZLE, "extruder3": NOZZLE,
        "machine_state_manager": {"main_state": "PRINTING" if printing[0] else "IDLE"},
        "led cavity_led": {"color_data": [[0, 0, 0, light[0]]]},
        "print_task_config": heads}}})


async def stop_print(_request):
    printing[0] = False
    return web.Response()


async def table(_request):
    return web.json_response({"generic_PLA_generic_vol_speed": 1, "Snapmaker_PLA_SnapSpeed_vol_speed": 1})


async def script(request):
    text = (await request.json())["script"]
    if text.startswith("SET_LED"):
        light[0] = float(text.rpartition("=")[2])
    else:
        print(text, flush=True)
        words = dict(word.split("=", 1) for word in shlex.split(text)[1:])
        head = int(words["CONFIG_EXTRUDER"])
        assert not printing[0] and not heads["filament_official"][head]
        for name, key in (("filament_vendor", "VENDOR"), ("filament_type", "FILAMENT_TYPE"),
                          ("filament_sub_type", "FILAMENT_SUBTYPE"), ("filament_color_rgba", "FILAMENT_COLOR_RGBA")):
            heads[name][head] = words[key]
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
    return web.FileResponse(PICTURE)


async def camera(reader, writer):
    packet = await reader.readexactly(80)
    assert packet[16:20] == b"bblp" and packet[48:56] == b"Test1234", packet
    while True:
        frame = JPEG
        writer.write(struct.pack("<IIII", len(frame), 0, 0, 0) + frame)
        await writer.drain()
        await asyncio.sleep(0.5)


async def main():
    app = web.Application()
    app.add_routes([web.get("/printer/objects/query", status), web.post("/printer/gcode/script", script),
                    web.get("/websocket", socket), web.get("/stop", stop_print),
                    web.get("/server/files/config/snapmaker/filament_para_standard_04.json", table), web.get("/server/files/camera/monitor.jpg", picture),
                    web.get("/server/files/metadata", meta), web.get("/server/files/gcodes/.thumbs/b.png", thumb)])
    runner = web.AppRunner(app)
    await runner.setup()
    for port in (80, 7125):
        await web.TCPSite(runner, "127.0.0.2", port).start()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(sys.argv[1] + "/server.crt", sys.argv[1] + "/server.key")
    await (await asyncio.start_server(camera, "127.0.0.3", 6000, ssl=context)).serve_forever()


asyncio.run(main())
