import html
import os
import re
from pathlib import Path

from openai import AsyncOpenAI

PROMPT_SISTEMA = (Path(__file__).parent / "prompt.txt").read_text(encoding="utf-8")
ENDERECO_OPENROUTER = "https://openrouter.ai/api/v1"

class ErroGeracao(Exception):
    pass

async def gerar(transcricao, modelo, titulos_anteriores):
    chave = os.getenv("OPENROUTER_API_KEY")
    if not chave:
        raise ErroGeracao("falta a OPENROUTER_API_KEY no arquivo .env")

    anteriores = "\n".join(f"- {titulo}" for titulo in titulos_anteriores) or "Nenhum, este é o primeiro."
    pedido = (
        f"<materiais_anteriores>\n{anteriores}\n</materiais_anteriores>\n\n"
        f"<transcricao>\n{transcricao}\n</transcricao>"
    )

    async with AsyncOpenAI(base_url=ENDERECO_OPENROUTER, api_key=chave) as cliente:
        resposta = await cliente.chat.completions.create(
            model=modelo,
            messages=[
                {"role": "system", "content": PROMPT_SISTEMA},
                {"role": "user", "content": pedido},
            ],
        )

    if not resposta.choices:
        motivo = getattr(resposta, "error", None) or "sem detalhes"
        raise ErroGeracao(f"o modelo não devolveu resposta ({motivo})")

    texto = resposta.choices[0].message.content or ""
    inicio = re.search(r"<!doctype html|<html", texto, re.IGNORECASE)
    if not inicio:
        raise ErroGeracao("a resposta do modelo não veio em HTML")

    pagina = texto[inicio.start():]
    fim = pagina.lower().rfind("</html>")
    if fim >= 0:
        pagina = pagina[:fim + len("</html>")]

    achado = re.search(r"<title>(.*?)</title>", pagina, re.IGNORECASE | re.DOTALL)
    titulo = html.unescape(achado.group(1).strip()) if achado else "Material sem título"
    return titulo, pagina
