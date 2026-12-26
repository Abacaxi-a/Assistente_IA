import ollama
import re
import threading
from modulos.IA_antigravity import JarvisAntigravity
from modulos.interface.utils import UtilsUI

class LlamaIALocal(UtilsUI):
    def __init__(self, app):
        def _pedir_autorizacao(ia: str, comando) -> bool:
            evento = threading.Event()
            resultado = {"valor": False}

            def _abrir_tela():
                try:
                    resp = self._tela_autorizacao(app, ia, comando)
                    resultado["valor"] = resp == "s" or resp is True
                finally:
                    evento.set()

            app.after(0, _abrir_tela)
            evento.wait()
            return resultado["valor"]

        self.jarvis = JarvisAntigravity(pedir_confirmacao=_pedir_autorizacao)

        def executar_tarefa_antigravity(tarefa: str) -> str:
            """Executa uma tarefa complexa no sistema, como limpar arquivos ou gerar modelos 3D.

            Args:
                tarefa: Descrição completa e objetiva do que deve ser executado no sistema.
            """
            return self.jarvis.executar_tarefa_antigravity(tarefa=tarefa)

        self.jarvis_tools = [executar_tarefa_antigravity]
        self.historico_conversa = [
            {
                "role": "system",
                "content": (
                    "Você é uma assistente de voz prática e direta. Responda sempre em "
                    "português e com frases curtas, pois sua resposta será lida em voz alta, "
                    "sem markdown. Considere sempre que 'Jarvis' (ou variações de voz como "
                    "'jarvis', 'peça pro jarvis', 'peçoa pra jarvis') refere-se a uma tool"
                    "que usa o Antigravity quando o usuário pedir algo explicitamente para o Jarvis "
                    "fazer que exija execução no sistema ou automação"
                    "externa e/ou ainda não tiver pedido ao Jarvis, pergunte "
                    "exatamente: É possível usar o Jarvis nesse caso, você quer que "
                    "eu use? Se o usuário pedir "
                    "ou confirmar após a sua pergunta"
                ),
            }
        ]

    def _limpar_gatilho(self, texto: str) -> str:
        def _analise_resposta(texto: str) -> bool:
                """Analisa o texto do STT para verificar se aciona as ferramentas do Jarvis."""
                texto_limpo = re.sub(r"[^\w\s]", " ", texto.lower())
                palavras = texto_limpo.split()
            
                # Exige pelo menos 3 palavras para evitar só o gatilho isolado
                if len(palavras) < 3:
                    return False
            
                texto_normalizado = " ".join(palavras)
                padrao = r"^(?:ei|ok|oi)?\s*(?:usa|use|chama|aciona)?\s*(?:o|a|os|as)?\s*jarvis\b"
                return bool(re.match(padrao, texto_normalizado))
        
        padrao = r"^\s*(?:ei|ok|oi)?\s*(?:usa|use|chama|aciona)?\s*(?:o|a|os|as)?\s*jarvis\b[\s,:-]*"
        resultado = _analise_resposta(texto)
        if resultado is True:
            return resultado, re.sub(padrao, "", texto, flags=re.IGNORECASE).strip()
        else:
            return resultado,texto

    def _call_jarvis(self,call_tool):
        for i in call_tool:
            nome_funcao = i["function"]["name"]
            tarefa_pedida = i['function']['arguments']
            if nome_funcao == 'executar_tarefa_antigravity':
                tarefa_pedida = tarefa_pedida.get('tarefa')
                result = self.jarvis.executar_tarefa_antigravity(tarefa=tarefa_pedida)
                return result
            else:
                return f"Ferramenta desconhecida: {nome_funcao}"
         

    def perguntar_ia(self, texto_do_stt: str):
        usar_ferramentas,texto_do_stt = self._limpar_gatilho(texto_do_stt)
        print(f"Acionar tools: {usar_ferramentas}") # Vai imprimir True ou False

        self.historico_conversa.append({"role": "user", "content": texto_do_stt})

        # Identifica se foi pedido para usar ferramenta no pedido
        resposta = ollama.chat(model="llama3.2", messages=self.historico_conversa,tools=self.jarvis_tools if usar_ferramentas else None)

        if resposta['message'].get('tool_calls'):
            resultado_jarvis = self._call_jarvis(resposta['message']['tool_calls'])
            if 'FALHA:' in resultado_jarvis:
                self.historico_conversa.append({
                        "role": "tool",
                        "content": f'Resuma detalhadamente esse resultado: {str(resultado_jarvis)}'
                    })
                resposta_erro = ollama.chat(model="llama3.2", messages=self.historico_conversa)
                resultado_jarvis = resposta_erro["message"]["content"]

            texto_resposta = resultado_jarvis
            self.historico_conversa.append({"role": "assistant", "content": texto_resposta})
            return texto_resposta
        else:
            texto_resposta = resposta["message"]["content"]
            self.historico_conversa.append({"role": "assistant", "content": texto_resposta})
            return texto_resposta
