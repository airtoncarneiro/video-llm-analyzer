# Video LLM Analyzer

Aplicacao Python para ler videos da pasta `video/`, comparar frame a frame e gravar na pasta `frames/` apenas os frames considerados diferentes.

## Estrutura

```text
.
├── frames/                  # Saida dos frames extraidos
├── video/                   # Entrada dos arquivos de video
├── src/video_llm_analyzer/  # Codigo da aplicacao
├── tests/                   # Testes
├── config.ini               # Valores padrao da aplicacao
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
- `--config`: caminho de um arquivo de configuracao alternativo.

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
```

Se voce informar um parametro no comando, ele sobrescreve o valor do arquivo apenas naquela execucao.

Quando `debug = true`, as imagens geradas permanecem em `frames/`.
Quando `debug = false`, as imagens sao excluidas depois que cada video termina de ser lido; assim, antes do proximo video e ao final do ultimo video, a pasta `frames/` fica sem imagens.
