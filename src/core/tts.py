from __future__ import annotations

import subprocess
import shutil
from enum import Enum, auto
from typing import Optional


class TTSState(Enum):
    IDLE = auto()
    PLAYING = auto()
    PAUSED = auto()


class TTSEngine:
    def __init__(self) -> None:
        self._state: TTSState = TTSState.IDLE
        self._process: Optional[subprocess.Popen] = None
        self._voice: str = ""
        self._rate: int = 160
        self._available: Optional[bool] = None

    @property
    def state(self) -> TTSState:
        return self._state

    @property
    def is_available(self) -> bool:
        if self._available is None:
            self._available = self._check_available()
        return self._available

    @property
    def voice(self) -> str:
        return self._voice

    @voice.setter
    def voice(self, value: str) -> None:
        self._voice = value

    @property
    def rate(self) -> int:
        return self._rate

    @rate.setter
    def rate(self, value: int) -> None:
        self._rate = max(80, min(400, value))

    def speak(self, text: str) -> bool:
        if not self.is_available:
            return False
        self.stop()
        clean_text = self._clean_text(text)
        if not clean_text:
            return False
        try:
            self._process = subprocess.Popen(
                [
                    "spd-say",
                    "-r", str(self._rate),
                    "-t", "male3" if not self._voice else self._voice,
                    clean_text,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._state = TTSState.PLAYING
            return True
        except FileNotFoundError:
            try:
                self._process = subprocess.Popen(
                    [
                        "espeak",
                        "-s", str(self._rate),
                        "-v", self._voice or "en",
                        clean_text,
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                self._state = TTSState.PLAYING
                return True
            except FileNotFoundError:
                return False

    def stop(self) -> None:
        if self._process is not None:
            try:
                self._process.terminate()
                self._process.wait(timeout=2)
            except Exception:
                try:
                    self._process.kill()
                except Exception:
                    pass
            self._process = None
        self._state = TTSState.IDLE

    def pause(self) -> None:
        if self._state == TTSState.PLAYING and self._process is not None:
            try:
                self._process.send_signal(subprocess.signal.SIGSTOP)
                self._state = TTSState.PAUSED
            except Exception:
                pass

    def resume(self) -> None:
        if self._state == TTSState.PAUSED and self._process is not None:
            try:
                self._process.send_signal(subprocess.signal.SIGCONT)
                self._state = TTSState.PLAYING
            except Exception:
                pass

    def get_voices(self) -> list[str]:
        if not self.is_available:
            return []
        try:
            result = subprocess.run(
                ["spd-say", "-V", ""],
                capture_output=True,
                text=True,
                timeout=5,
            )
            voices = []
            for line in result.stdout.strip().split("\n"):
                line = line.strip()
                if line and not line.startswith("("):
                    voices.append(line.split()[0])
            return voices[:20]
        except Exception:
            return ["en", "de", "fr", "es", "it", "ja"]

    def _check_available(self) -> bool:
        return shutil.which("spd-say") is not None or shutil.which("espeak") is not None

    def _clean_text(self, text: str) -> str:
        import re
        text = re.sub(r'<[^>]+>', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()[:5000]
