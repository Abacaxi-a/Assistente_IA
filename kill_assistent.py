import subprocess

def matar_arvore_por_nome() -> None:
  """Encerra todas as instâncias de nome_exe e seus processos filhos."""

  lista = ["ollama app.exe","ollama.exe","voicebox-server-cuda.exe","voicebox.exe"]

  for nome_exe in lista:
      subprocess.run(
          ["taskkill", "/IM", nome_exe, "/T", "/F"],
          capture_output=True,
          text=True,
          encoding="utf-8",
          errors="replace",
          creationflags=subprocess.CREATE_NO_WINDOW
        )
      
matar_arvore_por_nome()
