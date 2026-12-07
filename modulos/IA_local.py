import ollama

class LlamaIALocal:
    def __init__(self):
        self.historico_conversa = [
            {
                "role": "system",
                "content": (
                    " Você é uma assistente de voz prática e direta. Responda sempre em"
                    " português e com frases curtas, pois sua resposta será lida em voz alta, sem markdown."
                    """ Quando o usuário pedir algo que exija execução no sistema, código ou automação externa 
                        e ainda não tiver pedido o Antigravity, pergunte exatamente: É possível usar o Antigravity nesse caso, você quer que eu use?"""
                ),
            }
        ]


    def perguntar_ia(self,texto_do_stt):
        # Adiciona o que você falou ao histórico
        self.historico_conversa.append({"role": "user", "content": texto_do_stt})

        # Envia para o Ollama rodando localmente
        resposta = ollama.chat(model="llama3.2", messages=self.historico_conversa)

        texto_resposta = resposta["message"]["content"]

        # Salva a resposta da IA no histórico
        self.historico_conversa.append({"role": "assistant", "content": texto_resposta})

        return texto_resposta
