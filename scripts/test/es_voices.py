import asyncio, edge_tts

async def main():
    voices = await edge_tts.list_voices()
    for v in voices:
        if v["Locale"].startswith("es-ES"):
            print(f"{v['ShortName']:35s}  {v['Gender']}")

asyncio.run(main())