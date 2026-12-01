import shutil
import requests
from pathlib import Path
import time
import sqlite3
import os
from dotenv import load_dotenv
load_dotenv

class VoiceBox:
    def __init__(self):
        self.url = os.getenv('voicebox_api')
        self.headers = {
                    "Content-Type": "application/json",
                    "X-Voicebox-Client-Id": 'teste',
                }
        
        pass

    def limpa_pasta_audios(self):
        pasta = Path(os.getenv('voicebox_generations'))
        # total = sum(1 for _ in pasta.iterdir())
        # if total >= 5:
        self.limpa_tables_audios()
        for item in pasta.iterdir():
            if item.is_dir():
                shutil.rmtree(item)  # Remove subpasta e tudo que há dentro dela
            else:
                item.unlink()  # Remove arquivo

    def limpa_tables_audios(self):
        with sqlite3.connect(Path(os.getenv('voicebox_db'))) as con:
            con.execute('delete from generations;')
            con.execute('delete from generation_versions;')


    def _envio_texto_api(self,resposta):
        resp = requests.post(f"{self.url}/speak",headers=self.headers,
        json={
            "text": resposta,
            "profile": 'teste_',  # aceita nome ou ID do perfil
            "language": "pt"
        },
        timeout=120,
        )

        resp.raise_for_status()
        
        return resp

    def _consulta_status_texto_api(self,id_audio):
        time.sleep(1.5)
        resp_monitors = requests.get(f"{self.url}/history/{id_audio}",headers=self.headers,timeout=15).json()
        status_audio = resp_monitors.get('status')
        return status_audio

    def execute(self,resposta):
        info_audio = self._envio_texto_api(resposta)
        if 200 <= info_audio.status_code <= 299 and info_audio.json() is not None:
            info = info_audio.json() 
            id_audio = info.get('id')
            while True:
                status_audio = self._consulta_status_texto_api(id_audio)
                if status_audio == 'completed':
                    break
                else:
                    pass