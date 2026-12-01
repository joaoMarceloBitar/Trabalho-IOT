# TRABALHO IOT
### Speaker para produção de material didático automático

#### A ideia principal é usar o ESP32 junto com um captador de audio(simulado no projeto pelo potenciômetro) para enviar o som para um servidor que converte o som analógico em texto, e acopla a um system prompt usado por uma LLM para produzir material didático de forma automática de acordo com o que foi falado

---

## Como testar

O ESP32 roda simulado no Wokwi e manda o áudio para o servidor, que roda no seu computador. O ngrok faz a ponte entre os dois.

**Link do projeto no Wokwi:** https://wokwi.com/projects/482246146577462273

**Você precisa de:** Python 3.10 ou mais novo, uma conta grátis no [ngrok](https://dashboard.ngrok.com/signup) e uma conta grátis no [OpenRouter](https://openrouter.ai/) para gerar os materiais.

### 1. Ligar o servidor

Abra um terminal na pasta do projeto e rode:

```
cd servidor
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Crie uma chave em [openrouter.ai/keys](https://openrouter.ai/keys), abra o arquivo `servidor/.env` e coloque a chave na linha `OPENROUTER_API_KEY=`. Depois ligue o servidor:

```
python servidor.py
```

Na primeira vez o servidor baixa o modelo do Whisper (cerca de 150 MB). Ele está pronto quando aparece `Servidor rodando na porta 8000`.

### 2. Ligar o ngrok

1. Instale o ngrok: `winget install Ngrok.Ngrok`
2. Copie o seu **authtoken** no painel do ngrok e rode: `ngrok config add-authtoken SEU_AUTHTOKEN`
3. Copie o seu domínio grátis no painel, em **Domains**.
4. Em outro terminal, rode: `ngrok http 8000 --url http://SEU-DOMINIO`

### 3. Rodar o ESP32 no Wokwi

1. Abra o projeto no Wokwi.
2. No `sketch.ino`, coloque o seu domínio na linha `SERVIDOR` (sem `http://`):
   ```cpp
   const char* SERVIDOR = "SEU-DOMINIO";
   ```
3. Clique no botão verde ▶ e espere o LED verde ficar aceso. Pode levar até 1 minuto. Se o monitor serial ficar parado em `Conectando no Wi-Fi.....` por mais de 1 minuto, pare e inicie a simulação de novo: é uma instabilidade do próprio Wokwi.

Quando o ESP32 conecta, o terminal do servidor mostra `Dispositivo conectado`.

### 4. Gravar

O ESP32 só grava quando o professor manda. **Aperte o botão azul** para começar a gravar e **aperte de novo** para parar.

Os LEDs mostram o que está acontecendo:

| LED | Aceso | Piscando |
|---|---|---|
| 🟢 Conexão | Conectado ao servidor | Conectando (Wi-Fi ou servidor) |
| 🔴 Gravando | Gravando e enviando o áudio | Botão apertado, mas sem conexão: nada está sendo gravado |
| 🟡 Som | O microfone está captando som | — |

O que conferir:

- **No Wokwi**, depois de apertar o botão: `>> Gravação INICIADA` e, a cada 2 segundos, `Volume [....] | enviado: X KB`.
- **No servidor**: `Gravação iniciada: <data-hora>.wav`. Ao apertar o botão de novo: `Gravação encerrada (N s)`.
- **Em `servidor/dados/`**: um arquivo `.wav` para cada gravação.

Para testar o circuito durante a gravação:

- **Gire o potenciômetro até uma das pontas:** a barra de volume enche e o LED amarelo acende.
- **Volte o potenciômetro para o meio:** o volume vai para perto de zero e o LED amarelo apaga.

O potenciômetro gera um valor parado, não uma onda sonora, então o `.wav` soa como silêncio ou um estalo e não gera transcrição. Por isso, ao parar a gravação, o servidor mostra `Gravação com 0 palavras: curta demais, material não gerado`. Isso é o esperado. A voz é testada no passo 5.

### 5. Testar a transcrição (voz)

O Wokwi não tem microfone, então a voz é testada com o `enviar_audio.py`. Ele lê um arquivo de áudio e envia para o servidor do mesmo jeito que o ESP32 faz: pacotes de 1024 bytes, 16 kHz, 16 bits, mono. O exemplo `aula_mqtt.mp3` é uma aula curta sobre o protocolo MQTT, gravada com voz sintética.

Com o servidor ligado, abra outro terminal na pasta `servidor` e rode:

```
.venv\Scripts\activate
python enviar_audio.py exemplos/aula_mqtt.mp3 --velocidade 4
```

O `--velocidade 4` envia 4 vezes mais rápido que o tempo real. Sem ele, os 82 segundos do exemplo levam 82 segundos.

O script faz o mesmo que o ESP32: avisa o início da gravação, envia o áudio e avisa o fim.

No terminal do servidor aparecem `Gravação iniciada`, as linhas `Transcrição: Bom dia, turma. Hoje vamos falar sobre o protocolo...` (uma a cada 30 segundos de áudio) e `Gravação encerrada`. O texto também fica salvo em `servidor/dados/`, num `.txt` com o mesmo nome do `.wav`. ✅

Você também pode gravar a própria voz no celular e enviar o arquivo (mp3, m4a, wav...) do mesmo jeito.

### 6. Ver o material gerado

Quando a gravação termina e a transcrição fica pronta, o servidor manda o texto para um modelo de IA (por padrão, o Nemotron da NVIDIA, gratuito no OpenRouter), que cria uma página de estudo. No terminal aparece:

```
Gerando material didático...
Material gerado: <data-hora>.html (título do material)
```

Abra esse `.html` de `servidor/dados/` no navegador. Ele traz o resumo, a explicação dos conceitos, o glossário e um teste com correção automática. A geração pode levar alguns minutos. ✅

Gravações com menos de 50 palavras não geram material (o limite fica em `MINIMO_PALAVRAS` no `.env`). O estilo do material pode ser ajustado editando o arquivo `servidor/prompt.txt`, e o modelo pode ser trocado na linha `LLM_MODELO` do `.env`.

Os modelos gratuitos do OpenRouter têm um limite de pedidos por dia e podem ficar lentos em horários de pico. Se aparecer `Erro ao gerar material`, espere um pouco e tente de novo. Se o erro falar em *data policy*, ative o uso de modelos gratuitos em **Settings → Privacy** no site do OpenRouter.

---

## Arquivos do projeto

| Arquivo | O que faz |
|---|---|
| `servidor/servidor.py` | Recebe o áudio do ESP32, grava um `.wav` por gravação e coordena a transcrição e a geração do material |
| `servidor/transcricao.py` | Transforma o áudio em texto com o Whisper |
| `servidor/material.py` | Envia a transcrição para o modelo de IA no OpenRouter e recebe a página HTML |
| `servidor/prompt.txt` | As instruções de como o material didático deve ser |
| `servidor/enviar_audio.py` | Envia um arquivo de áudio como se fosse o ESP32, para testar a voz |
| `servidor/exemplos/aula_mqtt.mp3` | Áudio de exemplo para o teste |
| `servidor/.env.example` | Modelo do arquivo de configuração (`.env`) |
| `servidor/dados/` | Criada ao rodar: guarda os `.wav`, `.txt` e `.html` de cada gravação |

O código do ESP32 e o circuito ficam no [projeto do Wokwi](https://wokwi.com/projects/482246146577462273).
