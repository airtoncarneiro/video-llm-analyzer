# Video LLM Analyzer

Aplicacao Python para ler videos da pasta `video/`, comparar frame a frame e gravar na pasta `frames/` apenas os frames considerados diferentes.

## Estrutura

```text
.
├── frames/                  # Saida dos frames extraidos
├── output/                  # JSONs gerados pelo LLM
├── prompts/                 # Prompts adicionais usados pela aplicacao
├── video/                   # Entrada dos arquivos de video
├── src/video_llm_analyzer/  # Codigo da aplicacao
├── tests/                   # Testes
├── config.ini               # Valores padrao da aplicacao
├── prompts/prompt.md       # Prompt para analise frame a frame
├── prompts/synthesis_prompt.md  # Prompt para sintese final do JSON
├── pyproject.toml
└── README.md
```

## Instalacao

```bash
python -m venv .venv
.venv/bin/pip install -e .
```

## Uso

Coloque seus videos em `video/` e execute:

```bash
.venv/bin/video-frame-extractor
```

Sem parametros no comando, a aplicacao le os valores de `config.ini`.

Ou:

```bash
.venv/bin/python -m video_llm_analyzer
```

## Parametros principais

```bash
.venv/bin/video-frame-extractor \
  --video-dir video \
  --frames-dir frames \
  --min-change-ratio 0.005 \
  --pixel-threshold 20
```

- `--min-change-ratio`: porcentagem minima de pixels alterados para salvar um novo frame. Exemplo: `0.02` significa 2%.
- `--pixel-threshold`: diferenca minima de intensidade para considerar que um pixel mudou. Valores menores deixam a comparacao mais sensivel.
- `--image-ext`: formato da imagem salva, como `jpg` ou `png`.
- `--skip-first-frame`: nao salva automaticamente o primeiro frame de cada video.
- `--debug` / `--no-debug`: mantem ou exclui as imagens ao terminar cada video.
- `--llm` / `--skip-llm`: ativa ou desativa a analise das imagens pelo LLM.
- `--llm-api-url`: URL da API local compativel com OpenAI.
- `--llm-model`: modelo usado na chamada ao LLM.
- `--prompt-file`: arquivo de prompt enviado ao LLM.
- `--output-file`: caminho do JSON agregado gerado ao final.
- `--config`: caminho de um arquivo de configuracao alternativo.

A aplicacao tambem aceita os seguintes caminhos de configuracao via `config.ini`:
- `synthesis_prompt_file`: prompt usado para sintetizar o JSON final.
- `synthesized_output_file`: arquivo JSON sintetizado gerado ao final do processo.
- `log_level`: nivel de log (`INFO`, `DEBUG`, `WARNING`, `ERROR`).
- `log_file`: arquivo onde os logs serao gravados.

Por padrao, o primeiro frame de cada video e salvo, e os frames seguintes sao comparados com o ultimo frame salvo.

## Configuracao

Os valores padrao ficam em `config.ini`:

```ini
[extraction]
video_dir = video
frames_dir = frames
min_change_ratio = 0.005
pixel_threshold = 20
image_ext = jpg
save_first_frame = true
debug = true

[llm]
enabled = true
api_url = http://localhost:1234/api/v1/chat
model = qwen/qwen3-vl-8b
prompt_file = prompts/prompt.md
output_file = output/analysis.json
synthesis_prompt_file = prompts/synthesis_prompt.md
synthesized_output_file = output/analysis_synthesized.json
log_level = INFO
log_file = output/app.log
system_prompt = Responda somente com JSON valido.
timeout_seconds = 300
```

Se voce informar um parametro no comando, ele sobrescreve o valor do arquivo apenas naquela execucao.

Quando `debug = true`, as imagens geradas permanecem em `frames/`.
Quando `debug = false`, as imagens sao excluidas depois que cada video termina de ser lido; assim, antes do proximo video e ao final do ultimo video, a pasta `frames/` fica sem imagens.

## Fluxo com LLM

Para cada video, a aplicacao:

1. Extrai os frames diferentes para `frames/`.
2. Envia cada frame extraido ao LLM junto com o conteudo de `prompts/prompt.md` para obter a analise por imagem.
3. Agrupa as analises em um JSON detalhado por video, salvo em `output/analysis.json`.
4. Envia esse JSON detalhado ao LLM novamente, usando `prompts/synthesis_prompt.md`, para gerar uma sintese consolidada por video.
5. Salva o JSON sintetizado em `output/analysis_synthesized.json`.

O JSON detalhado usa este formato:

```json
{
  "videos": [
    {
      "video": "video1_pegou.mp4",
      "total_frames": 512,
      "frames_enviados_llm": 5,
      "analysis": {
        "get-date": "Wednesday, July 1, 2026 3:32:45 PM",
        "terminal_aberto": false
      }
    }
  ]
}
```

- `total_frames`: total de frames lidos do video original.
- `frames_enviados_llm`: quantidade de frames diferentes extraidos e enviados ao LLM.

O JSON sintetizado final usa este formato:

```json
{
  "video1_pegou.mp4": {
    "get-date": "Wednesday, July 1, 2026 3:32:45 PM",
    "terminal_aberto": false,
    "total_frames": 693,
    "frames_enviados_llm": 5
  }
}
```

Os logs da aplicacao aparecem no terminal e tambem sao gravados em `output/app.log`, conforme configurado em `config.ini`.

Para testar apenas a extracao sem chamar o LLM:

```bash
.venv/bin/video-frame-extractor --skip-llm
```
