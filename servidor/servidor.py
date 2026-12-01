import asyncio
import os
import wave
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosedError

import material
import transcricao

load_dotenv()
PORTA = os.getenv("PORTA")
WHISPER_MODELO = os.getenv("WHISPER_MODELO")
SEGUNDOS_POR_TRECHO = int(os.getenv("SEGUNDOS_POR_TRECHO"))
LLM_MODELO = os.getenv("LLM_MODELO")
MINIMO_PALAVRAS = int(os.getenv("MINIMO_PALAVRAS"))

PASTA_AUDIOS = Path(__file__).parent / "dados"
TAXA_AMOSTRAGEM = 16000
BYTES_POR_AMOSTRA = 2
BYTES_POR_TRECHO = SEGUNDOS_POR_TRECHO * TAXA_AMOSTRAGEM * BYTES_POR_AMOSTRA

fila_transcricao = asyncio.Queue()
fila_materiais = asyncio.Queue()
titulos_gerados = []


class Gravacao:
    def __init__(self):
        PASTA_AUDIOS.mkdir(exist_ok=True)
        self.caminho = PASTA_AUDIOS / f"{datetime.now():%Y-%m-%d_%H-%M-%S}.wav"
        self.arquivo = wave.open(str(self.caminho), "wb")
        self.arquivo.setnchannels(1)
        self.arquivo.setsampwidth(BYTES_POR_AMOSTRA)
        self.arquivo.setframerate(TAXA_AMOSTRAGEM)
        self.trecho = bytearray()
        self.total = 0
        print(f"Gravação iniciada: {self.caminho.name}")

    async def adicionar(self, pacote):
        self.arquivo.writeframes(pacote)
        self.trecho += pacote
        self.total += len(pacote)
        if len(self.trecho) >= BYTES_POR_TRECHO:
            await self.transcrever_trecho()

    async def transcrever_trecho(self):
        if self.trecho:
            await fila_transcricao.put((self.caminho.with_suffix(".txt"), bytes(self.trecho)))
            self.trecho.clear()

    async def encerrar(self):
        self.arquivo.close()
        await self.transcrever_trecho()
        await fila_transcricao.put((self.caminho.with_suffix(".txt"), None))
        segundos = self.total / BYTES_POR_AMOSTRA / TAXA_AMOSTRAGEM
        print(f"Gravação encerrada ({segundos:.1f} s)")


async def receber(conexao):
    print("Dispositivo conectado")
    gravacao = None

    try:
        async for mensagem in conexao:
            if mensagem == "inicio":
                if gravacao:
                    await gravacao.encerrar()
                gravacao = Gravacao()
            elif mensagem == "fim":
                if gravacao:
                    await gravacao.encerrar()
                    gravacao = None
            elif isinstance(mensagem, bytes):
                if gravacao is None:
                    gravacao = Gravacao()
                await gravacao.adicionar(mensagem)
    except ConnectionClosedError:
        pass
    finally:
        if gravacao:
            await gravacao.encerrar()

    print("Dispositivo desconectado")


async def transcrever_fila():
    while True:
        caminho_texto, audio = await fila_transcricao.get()
        if audio is None:
            await fila_materiais.put(caminho_texto)
            continue

        texto = await asyncio.to_thread(transcricao.transcrever, audio)
        if texto:
            print(f"Transcrição: {texto}")
            with open(caminho_texto, "a", encoding="utf-8") as arquivo:
                arquivo.write(texto + "\n")


async def gerar_materiais():
    while True:
        caminho_texto = await fila_materiais.get()
        texto = caminho_texto.read_text(encoding="utf-8") if caminho_texto.exists() else ""
        palavras = len(texto.split())
        if palavras < MINIMO_PALAVRAS:
            print(f"Gravação com {palavras} palavras: curta demais, material não gerado")
            continue

        print("Gerando material didático...")
        try:
            titulo, pagina = await material.gerar(texto, LLM_MODELO, titulos_gerados)
        except Exception as erro:
            print(f"Erro ao gerar material: {erro}")
            continue

        caminho_html = caminho_texto.with_suffix(".html")
        caminho_html.write_text(pagina, encoding="utf-8")
        titulos_gerados.append(titulo)
        print(f"Material gerado: {caminho_html.name} ({titulo})")


async def main():
    print(f"Carregando o Whisper (modelo {WHISPER_MODELO})...")
    await asyncio.to_thread(transcricao.carregar, WHISPER_MODELO)
    asyncio.create_task(transcrever_fila())
    asyncio.create_task(gerar_materiais())

    async with serve(receber, "0.0.0.0", PORTA) as servidor:
        print(f"Servidor rodando na porta {PORTA}")
        await servidor.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
