"""The local Hindi narrator and its on-disk audio cache."""

import hashlib
import io
import shutil
import wave
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.request import urlopen

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".reel-cache"
NARRATOR = "hm_omega"
SPEED = 0.97
MODEL_RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL_FILES = {
    "kokoro-v1.0.int8.onnx": "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def store_stream(path, stream, expected_digest=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with temporary.open("wb") as destination:
            shutil.copyfileobj(stream, destination)
        if expected_digest:
            with temporary.open("rb") as downloaded:
                if hashlib.file_digest(downloaded, "sha256").hexdigest() != expected_digest:
                    raise ValueError(f"The downloaded voice file {path.name} failed its checksum.")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def model_file(filename, digest):
    path = CACHE / "kokoro" / filename
    if path.is_file():
        with path.open("rb") as cached:
            if hashlib.file_digest(cached, "sha256").hexdigest() == digest:
                return path
    print(f"Downloading the local Hindi voice: {filename}", flush=True)
    try:
        with urlopen(MODEL_RELEASE + filename, timeout=60) as response:
            store_stream(path, response, digest)
    except (URLError, TimeoutError) as error:
        raise RuntimeError(f"Could not download the local Hindi voice file {filename}: {error}") from error
    return path


class Narrator:
    label = "Omega (Kokoro Hindi, local)"

    def __init__(self):
        self.model = None

    def take(self, line):
        key = hashlib.sha256(f"kokoro-1.0-int8/{NARRATOR}/{SPEED}/{line}".encode()).hexdigest()
        path = CACHE / "voice" / f"{key}.wav"
        if path.is_file():
            return path
        if self.model is None:
            from kokoro_onnx import Kokoro

            model, voices = (model_file(name, digest) for name, digest in MODEL_FILES.items())
            self.model = Kokoro(str(model), str(voices))
        audio, rate = self.model.create(line, voice=NARRATOR, lang="hi", speed=SPEED)
        if not audio.size or not np.isfinite(audio).all():
            raise ValueError(f"The narrator could not read this line: {line}")
        data = io.BytesIO()
        with wave.open(data, "wb") as stream:
            stream.setparams((1, 2, rate, 0, "NONE", ""))
            stream.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
        data.seek(0)
        store_stream(path, data)
        return path
