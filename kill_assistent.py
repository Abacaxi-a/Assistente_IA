import subprocess

def matar_arvore_por_nome(nome_exe: str) -> None:
  """Encerra todas as instâncias de nome_exe e seus processos filhos."""
  subprocess.run(
      ["taskkill", "/IM", nome_exe, "/T", "/F"],
      capture_output=True,
      text=True,
      encoding="utf-8",
      errors="replace",
  )
  
matar_arvore_por_nome('ollama app.exe')
matar_arvore_por_nome('ollama.exe')
matar_arvore_por_nome('voicebox-server-cuda.exe')
matar_arvore_por_nome('voicebox.exe')
