"""Text-to-Speech con edge-tts (voces neuronales de Microsoft, gratis)."""

import asyncio
import tempfile
from pathlib import Path

import edge_tts
from pydub import AudioSegment
from pydub.playback import play


# Voces en español.
# es-ES-XimenaNeural   Female
# es-ES-AlvaroNeural   Male
# es-ES-ElviraNeural   Female
DEFAULT_VOICE = "es-ES-AlvaroNeural"


async def _synthesize(text: str, voice: str, out_path: Path) -> None:
    """Llama a edge-tts y guarda el MP3 resultante."""
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(str(out_path))


def synthesize_to_file(text: str, voice: str = DEFAULT_VOICE) -> Path:
    """Sintetiza texto a un fichero MP3 temporal y devuelve la ruta."""
    out = Path(tempfile.gettempdir()) / "tts_output.mp3"
    asyncio.run(_synthesize(text, voice, out))
    return out


def play_audio_file(path: Path | str) -> None:
    """Reproduce un fichero de audio (mp3/wav/aiff) por el altavoz."""
    audio = AudioSegment.from_file(str(path))
    play(audio)