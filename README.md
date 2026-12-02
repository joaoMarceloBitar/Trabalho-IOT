# TRABALHO IOT

## Identificação

- **Projeto:** Speaker para produção de material didático automático
- **Integrantes:**
  - João Marcelo Bitar Duarte
- **Entrega:** online pelo Blackboard, 01/12

---

## Descrição

O projeto é um gravador de aula conectado à internet. O professor aperta um botão no dispositivo para começar a gravar a explicação de um assunto e aperta de novo para parar. O áudio vai para um servidor, que transforma a fala em texto e, a partir desse texto, gera automaticamente uma página de estudo para os alunos.

**Objetivo:** transformar o que o professor fala em sala em material didático, sem que ele precise escrever nada.

**Utilidade:**

- Os alunos recebem, logo depois da explicação, um resumo organizado com os conceitos, exemplos, um glossário e um teste com correção automática.
- Quem faltou ou se distraiu tem como recuperar o conteúdo.
- O professor controla o que vira material: só é gravado o que ele escolhe, apertando o botão.

---

## Componentes e ferramentas

### Componentes (simulados no Wokwi)

| Componente | Ligação no ESP32 | Função |
|---|---|---|
| ESP32 DevKitC V4 | — | Placa de desenvolvimento com Wi-Fi: lê o microfone, controla os LEDs e envia o áudio |
| Potenciômetro | SIG no GPIO 34, VCC no 3V3, GND no GND | Faz o papel do microfone analógico (o Wokwi não tem microfone): gera uma tensão de 0 a 3,3 V que o ESP32 lê |
| LED vermelho + resistor de 220 Ω | GPIO 2 | Aceso enquanto grava |
| LED verde + resistor de 220 Ω | GPIO 18 | Aceso quando conectado ao servidor; pisca enquanto conecta |
| LED amarelo + resistor de 220 Ω | GPIO 19 | Acende quando o microfone capta som |
| Botão | GPIO 4 e GND | Começa e para a gravação |

### Ferramentas

| Ferramenta | Uso no projeto |
|---|---|
| [Wokwi](https://wokwi.com/) | Simulador do ESP32 e do circuito |
| Arduino (C++) + biblioteca WebSockets (Markus Sattler) | Programa do ESP32 |
| Python 3 + biblioteca `websockets` | Servidor que recebe o áudio |
| Whisper (biblioteca `faster-whisper`) | Transforma a fala em texto, rodando no próprio computador |
| OpenRouter + NVIDIA Nemotron 3.5 Super (gratuito) | Modelo de IA que gera o material didático a partir do texto |
| ngrok | Cria um endereço público para o Wokwi, que roda na internet, alcançar o servidor no computador |

---

## Funcionamento

1. **Gravar:** o professor aperta o botão. O ESP32 avisa o servidor que uma gravação começou e passa a ler o microfone 16 mil vezes por segundo. A cada 512 leituras (32 milésimos de segundo de som), envia um pacote pela internet usando WebSocket.
2. **Receber e transcrever:** o servidor salva o áudio num arquivo `.wav` e, a cada 30 segundos de áudio, usa o Whisper para transformar a fala em texto.
3. **Gerar o material:** quando o professor aperta o botão de novo, o servidor termina a transcrição e, se houver pelo menos 50 palavras, envia o texto para o modelo de IA junto com as instruções do arquivo `prompt.txt`. O modelo devolve uma página HTML com resumo, explicação dos conceitos, diagrama, glossário e um teste com correção automática.
4. **Indicar o estado:** durante todo o processo, os LEDs mostram se o ESP32 está conectado (verde), gravando (vermelho) e captando som (amarelo).

```
[microfone] → ESP32 → Wi-Fi → ngrok → servidor → Whisper (texto) → IA (material HTML)
```

---

## Como testar

O ESP32 roda simulado no Wokwi e manda o áudio para o servidor, que roda no seu computador. O ngrok faz a ponte entre os dois.

**Link do projeto no Wokwi:** https://wokwi.com/projects/482246146577462273

**Você precisa de:** Python 3.10 ou mais novo, uma conta grátis no [ngrok](https://dashboard.ngrok.com/signup) e uma conta grátis no [OpenRouter](https://openrouter.ai/) para gerar os materiais.

### 1. Ligar o servidor

Abra um terminal (PowerShell) na pasta do projeto e rode, uma única vez, para instalar:

```
cd servidor
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
```

Crie uma chave em [openrouter.ai/keys](https://openrouter.ai/keys), abra o arquivo `servidor/.env` e coloque a chave na linha `OPENROUTER_API_KEY=`. Depois ligue o servidor, sempre de dentro da pasta `servidor`:

```
.venv\Scripts\python servidor.py
```

O `.venv\Scripts\python` usa o Python do ambiente do projeto, onde as bibliotecas foram instaladas. Rodar só `python servidor.py`, sem ele, dá o erro `No module named ...`.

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
3. Clique no botão verde ▶ e espere o LED verde ficar aceso. Pode levar até 1 minuto. Se o LED verde continuar piscando por mais de 1 minuto, pare e inicie a simulação de novo: é uma instabilidade do próprio Wokwi.

Quando o ESP32 conecta, o monitor serial do Wokwi mostra `conectado ao servidor` e o terminal do servidor mostra `Dispositivo conectado`.

### 4. Gravar

O ESP32 só grava quando o professor manda. **Aperte o botão azul** para começar a gravar e **aperte de novo** para parar.

Os LEDs mostram o que está acontecendo:

| LED | Aceso | Piscando |
|---|---|---|
| 🟢 Conexão | Conectado ao servidor | Conectando (Wi-Fi ou servidor) |
| 🔴 Gravando | Gravando e enviando o áudio | Botão apertado, mas sem conexão: nada está sendo gravado |
| 🟡 Som | O microfone está captando som | — |

O que conferir:

- **No Wokwi**, depois de apertar o botão: `--gravando` e, a cada 2 segundos, `Volume [....] | enviado: X KB`. Ao apertar de novo: `--gravação encerrada`.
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
.venv\Scripts\python enviar_audio.py exemplos\aula_mqtt.mp3 --velocidade 4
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

## Evidências

**Vídeo de demonstração do circuito:** https://drive.google.com/file/d/1lvoSfpLF2uIEJPPYeElSRip2i7yczrhv/view?usp=sharing

**Projeto no Wokwi:** https://wokwi.com/projects/482246146577462273

### Foto de artefato gerado a partir do exemplo em audio
![Material didático gerado a partir do áudio de exemplo](image.png)

---

## Resultados obtidos

**Funcionou:**

- ✅ O ESP32 simulado conecta ao servidor pela internet e envia o áudio.
- ✅ O botão liga e desliga a gravação, e os LEDs mostram o estado certo.
- ✅ O servidor salva o áudio sem perder nenhum dado.
- ✅ O Whisper transcreveu a aula de exemplo com 7% de palavras erradas, quase todas em siglas.
- ✅ A IA gerou o material em 1 a 2 minutos, com resumo, glossário e quiz, e corrigiu as siglas erradas.

**Não deu para testar, por falta de microfone:**

O Wokwi não tem microfone, e o potenciômetro gera um valor parado, não som. Por isso, **nenhuma voz de verdade passou pelo ESP32**. A voz foi testada mandando um arquivo de áudio direto para o servidor, pulando o hardware. Ficou sem testar:

- a qualidade do som captado por um microfone real, com o barulho de uma sala de aula;
- a transcrição com a voz de um professor, já que o teste usou voz sintética;
- o efeito de o ESP32 perder parte do áudio enquanto envia (cerca de 30% no simulador).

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
| `servidor/dados/` | Criada ao rodar: guarda os `.wav`, `.txt` e `.html` de cada gravação (não vai para o Git) |
| `image.png` | Foto de um material gerado, usada nas evidências |

O código do ESP32 está na seção [Código-fonte](#código-fonte-sketch) e, junto com o circuito, no [projeto do Wokwi](https://wokwi.com/projects/482246146577462273).
