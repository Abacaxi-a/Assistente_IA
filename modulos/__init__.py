import os
import faster_whisper
from pathlib import Path
import subprocess
from dotenv import load_dotenv
load_dotenv()

def _processo_esta_rodando(nome_exe: str) -> bool:
  """Retorna True se um processo com o nome informado estiver ativo."""
  resultado = subprocess.run(
      ["tasklist", "/FI", f"IMAGENAME eq {nome_exe}", "/FO", "CSV", "/NH"],
      capture_output=True,
      text=True,
      encoding="utf-8",
      errors="replace",
  )
  # Quando não encontra o processo, o tasklist retorna mensagem informativa sem CSV do executável
  return nome_exe.lower() in resultado.stdout.lower()

def ligando_LLM():
    import time
    voicebox = [os.getenv('voicebox_exe')]
    ollama = [os.getenv('ollama_exe')]
    if not _processo_esta_rodando("voicebox.exe"):
        subprocess.Popen(voicebox,creationflags=subprocess.CREATE_NO_WINDOW)

    if not _processo_esta_rodando("ollama app.exe") and not _processo_esta_rodando(
      "ollama.exe"
    ):
        subprocess.Popen(ollama,creationflags=subprocess.CREATE_NO_WINDOW)

def registrar_dlls_nvidia():
    # Registra as pastas */bin dos pacotes nvidia-* no Windows 11 antes de importar WhisperModel
    site_packages = Path(faster_whisper.__file__).resolve().parent.parent
    nvidia_dir = site_packages / "nvidia"

    if nvidia_dir.exists():
        for bin_dir in nvidia_dir.glob("*/bin"):
            if bin_dir.is_dir():
                os.add_dll_directory(str(bin_dir))
                os.environ["PATH"] = f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"

registrar_dlls_nvidia()
ligando_LLM()