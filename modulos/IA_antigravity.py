import asyncio
import os
from dotenv import load_dotenv
from google.antigravity import (
    Agent,
    GeminiAPIEndpoint,
    GeminiModelOptions,
    LocalAgentConfig,
    ModelTarget,
    ThinkingLevel,
)
from google.antigravity.policy import allow, ask_user, deny
load_dotenv()



class PermissaoNegadaError(Exception):
    """Interrompe imediatamente a execução quando o usuário nega o comando."""

class JarvisAntigravity:
    def __init__(self, pedir_confirmacao=None):
        self.pedir_confirmacao = pedir_confirmacao
        self._permissao = False
        self.config = LocalAgentConfig(
            system_instructions=(
                "Você é um executor silencioso de tarefas no sistema. "
                "Execute a tarefa usando suas ferramentas e responda APENAS com "
                "'[JARVIS]FEITO: <resumo curto>' ou '[JARVIS]FALHA: <motivo curto>'."
                "Se uma ferramenta for negada pelo usuário, não tente ferramentas alternativas; encerre imediatamente."
            ),
        model=ModelTarget(
            name="gemini-4-hydrogen",
            endpoint=GeminiAPIEndpoint(
                api_key=os.getenv('antigravity_api_key'),
                options=GeminiModelOptions(thinking_level=ThinkingLevel.LOW),
            ),
        ),
        api_key=os.getenv('antigravity_api_key'),
        # Adicione aqui suas ferramentas locais (limpar_temporarios, gerar_3d) e policies
        policies=[
            ask_user(
                "run_command",
                handler=self.confirmar_comando,
                reason="Confirmação manual antes de rodar comando no shell.",
            ),
            deny('*'),
            # allow("view_file"),
        ],
    )

    def confirmar_comando(self, tool_call, reason: str = "") -> bool:
        args = (
            getattr(tool_call, "args", None)
            or getattr(tool_call, "arguments", None)
            or tool_call
        )
        print(f"\n[Confirmar comando] {args}")
        if self.pedir_confirmacao is not None:
            self._permissao = bool(self.pedir_confirmacao('Jarvis', args))
        else:
            self._permissao = False
        if not self._permissao:
            raise PermissaoNegadaError("Usuário negou a execução do comando.")
        return self._permissao

    def executar_tarefa_antigravity(self, tarefa: str) -> str:
        print("antigravity chamado")
        """Executa uma tarefa complexa no sistema, como limpar arquivos ou gerar modelos 3D.

        Args:
            tarefa: Descrição completa e objetiva do que deve ser executado no sistema.
        """
        async def _rodar() -> str:
          async with Agent(self.config) as agent:
            inicio_chat = await agent.chat(tarefa)
            resposta = await inicio_chat.text()
            if self._permissao:
                return (resposta).strip()
            else:
                return f'A permissão foi negada na execucao da tarefa: {tarefa}'
        try:
          return asyncio.run(_rodar())
        except PermissaoNegadaError:
          return f"A permissão foi negada na execucao da tarefa: {tarefa}"
        except Exception as erro:
          return f"FALHA: {erro}"

# a = JarvisAntigravity().executar_tarefa_antigravity('listar_area_de_trabalho')