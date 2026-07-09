Claro! Aqui está um prompt otimizado e profissional, ideal para enviar a uma API de LLM, que instrui o modelo a realizar a análise das imagens e gerar o JSON conforme solicitado:

---

**Prompt para LLM:**

Você é um analista de segurança cibernética e processamento de imagens. Sua tarefa é analisar uma série de imagens (frames de um vídeo) que mostram uma sessão de terminal Windows (PowerShell ou Command Prompt) em execução. Cada imagem representa um momento específico da sessão.

Você deve realizar as seguintes ações para cada imagem:

1.  **Identifique a janela do terminal** e, se possível, **capture a data e hora** retornada pela execução do comando `Get-Date` (ou equivalente). Atenção: o comando pode ter sido executado em diferentes momentos, e você deve extrair o valor exato exibido naquele frame.

2.  **Verifique o estado da janela do terminal**. Observe se a janela permanece aberta (exibindo o prompt e aguardando entrada) ou se foi fechada (não exibindo mais o prompt ou o terminal não está ativo).

3.  **Gere um JSON** com as informações extraídas. O JSON deve seguir este formato estrito:

    ```json
    [
        {
            "imagem": "nome_da_imagem_sem_numeracao",
            "get-date": "valor_da_data_e_hora_exibida",
            "terminal_aberto": true  // ou false
        }
    ]
    ```

    - O campo `"imagem"` deve conter o nome da imagem sem a numeração (ex: `"terminal_analise_1"`, `"terminal_analise_2"`, etc.).
    - O campo `"get-date"` deve conter o valor exato da data e hora exibido na imagem.
    - O campo `"terminal_aberto"` deve ser `true` se a janela do terminal estiver aberta e visível na imagem, ou `false` se a janela estiver fechada.

**Importante:** A ordem das entradas no JSON deve corresponder à ordem das imagens, do primeiro frame (número mais baixo) ao último (número mais alto). Se houver mais de uma imagem, processe todas.

**Saída esperada:** Um único JSON com uma lista de objetos, seguindo exatamente o formato acima.

---

Este prompt fornece instruções claras, especifica o formato exato de saída e orienta o modelo a seguir uma sequência lógica, o que o torna ideal para uso em APIs de LLM.