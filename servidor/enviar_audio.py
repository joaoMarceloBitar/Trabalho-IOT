import argparse
import asyncio

import av
from websockets.asyncio.client import connect

TAXA_AMOSTRAGEM = 16000
BYTES_POR_PACOTE = 1024

def ler_audio(caminho):
    audio = bytearray()
    conversor = av.AudioResampler(format="s16", layout="mono", rate=TAXA_AMOSTRAGEM)
    with av.open(caminho) as arquivo:
        for quadro in arquivo.decode(audio=0):
            for convertido in conversor.resample(quadro):
                audio += convertido.to_ndarray().tobytes()
    for convertido in conversor.resample(None):
        audio += convertido.to_ndarray().tobytes()
    return bytes(audio)

async def enviar(caminho, servidor, velocidade):
    audio = ler_audio(caminho)
    intervalo = BYTES_POR_PACOTE / 2 / TAXA_AMOSTRAGEM / velocidade
    print(f"Enviando {len(audio) / 2 / TAXA_AMOSTRAGEM:.1f} s de áudio para {servidor}")

    async with connect(servidor) as conexao:
        await conexao.send("inicio")
        for inicio in range(0, len(audio), BYTES_POR_PACOTE):
            await conexao.send(audio[inicio:inicio + BYTES_POR_PACOTE])
            await asyncio.sleep(intervalo)
        await conexao.send("fim")

    print("Envio concluído")

if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description="Envia um arquivo de áudio como se fosse o ESP32")
    argumentos.add_argument("arquivo", help="arquivo de áudio (mp3, wav, m4a...)")
    argumentos.add_argument("--servidor", default="ws://localhost:8000")
    argumentos.add_argument("--velocidade", type=float, default=1.0, help="1 = tempo real, 4 = quatro vezes mais rápido")
    args = argumentos.parse_args()
    asyncio.run(enviar(args.arquivo, args.servidor, args.velocidade))
