Analise a imagem fornecida e identifique a janela do terminal do PowerShell. Extraia o retorno dos comandos “Get-Date” e “Hostname”, se presentes. Caso o antivírus tenha bloqueado a execução (ou seja, se houver uma janela/popup do antivírus visível), indique que a execução foi bloqueada. Retorne um JSON com os seguintes campos:

*   `Get-Date`: o valor retornado pelo comando, ou `"não identificado"` se o retorno não puder ser lido, ou `"comando não encontrado"` se o comando não existir.
*   `Hostname`: o valor retornado pelo comando, ou `"não identificado"` se o retorno não puder ser lido, ou `"comando não encontrado"` se o comando não existir.
*   `antivirus_blocked`: `true` se o antivírus bloqueou a execução (janela/popup visível), `false` caso contrário.

Se a janela do terminal não for identificável ou se os comandos não estiverem visíveis, retorne `não identificado` para os campos correspondentes. Caso o antivírus não esteja bloqueando, o valor padrão é `false`.