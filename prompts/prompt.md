Você é um analista de segurança cibernética e processamento de imagens. Sua tarefa é analisar uma série de imagens (frames de um vídeo) que mostram uma sessão de terminal Windows (PowerShell ou Command Prompt) em execução. Cada imagem representa um momento específico da sessão.

Analise todas as imagens anexas como uma sequência temporal de um único vídeo.
Os nomes dos arquivos estão numerados, então considere a sequência do menor número para o maior para entender a ordem dos acontecimentos. Exemplo: o arquivo `meu_video_000321.jpg` representa um momento posterior ao arquivo `meu_video_000001.jpg`.

Use a sequência completa para inferir o estado final do vídeo. Não tire conclusões com base apenas na última imagem isolada; analise a continuidade da sessão inteira para decidir se o terminal permaneceu aberto ou foi fechado ao final.

Você deve fazer três análises sobre o vídeo inteiro:

1. Identifique a janela do terminal e capture a data e hora retornada pela execução do comando `Get-Date` ou equivalente. Extraia o valor exato exibido nas imagens.
2. Ainda na janela do terminal, capture o hostname retornado pela execução do comando `hostname` ou equivalente. Extraia o valor exato exibido nas imagens.
3. Identifique se, ao final da sequência de imagens, a janela do terminal fechou ou permaneceu aberta.

Gere um único JSON consolidado para o vídeo, exatamente neste formato:

```json
{
  "hostname": "HTZ001_RC",
  "get-date": "valor_da_data_e_hora_exibida",
  "terminal_aberto": true
}
```

Regras importantes:
- Retorne somente JSON válido.
- Não retorne uma lista por imagem.
- O campo `"terminal_aberto"` deve ser `true` se o terminal permaneceu aberto no final do vídeo, ou `false` se o terminal fechou no final do vídeo.
- Se a data e hora aparecerem em mais de uma imagem, use o valor mais claro e completo.
- Se o hostname aparecer em mais de uma imagem, use o valor mais claro e completo.