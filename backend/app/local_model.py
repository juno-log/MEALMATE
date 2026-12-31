"""Start the project-local Windows installation only when a model is present."""
from contextlib import asynccontextmanager
import os
from pathlib import Path
import subprocess

from . import ai_providers as ai
from .services import chat


def start():
    root=Path(__file__).resolve().parents[1]/'data'/'ollama'
    exe=root/'ollama.exe'
    manifest=root/'models'/'manifests'/'registry.ollama.ai'/'library'/'qwen3'/'4b'
    if os.name!='nt' or not chat.ENABLED or not exe.is_file() or not manifest.is_file():
        return None
    try:
        # Never pass the app's .env credentials to the model server.
        if ai.local_ready():
            return None
        env={k:v for k,v in os.environ.items() if k.upper() in {
            'SYSTEMROOT','WINDIR','PATH','TEMP','TMP','PROGRAMDATA','PROGRAMFILES','LOCALAPPDATA','APPDATA'}}
        env.update(USERPROFILE=str(root),HOME=str(root),OLLAMA_HOST='127.0.0.1:11439',
                   OLLAMA_MODELS=str(root/'models'),OLLAMA_NO_CLOUD='1',OLLAMA_CONTEXT_LENGTH='2048',
                   OLLAMA_NUM_PARALLEL='1')
        return subprocess.Popen([str(exe),'serve'],cwd=root,env=env,stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    except OSError:
        return None


@asynccontextmanager
async def lifespan(app):
    server=start()
    try:
        yield
    finally:
        if server and server.poll() is None:
            server.terminate()
            server.wait(timeout=5)
