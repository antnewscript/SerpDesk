# SerpDesk

Um "sistema" de computador em um arquivo HTML, que abre no navegador e se adapta a telas menores.

Tem notas, câmera, editor de código, terminal, servidor local, informações do sistema, calculadora, desenho, jogo da cobrinha, piano (com gravação em MP3), xadrez, cronômetro, fotos, ajustes e um assistente-gato que conversa com um modelo local.

## Baixar para PC

Baixe o [pacote do SerpDesk para PC](https://github.com/antnewscript/SerpDesk/releases/download/serpdesk-pc-v4.0.0-alpha.1/SerpDesk-PC.zip), extraia o ZIP e abra **Abrir-SerpDesk.bat** no Windows. Ele inicia o servidor local e abre o app no navegador. Não abra o link `raw.githubusercontent.com` diretamente: ele mostra o código-fonte como texto.

Para o gatinho responder, instale o Python 3 e o Ollama e baixe um modelo, conforme os passos abaixo. O pacote também contém o HTML para abrir manualmente.

## Assistente de IA local

O assistente usa o [Ollama](https://ollama.com/) no próprio PC. Não precisa criar conta nem configurar uma chave de API; as mensagens são processadas pelo modelo local, não por uma API na nuvem. O primeiro modelo precisa ser baixado e ocupa espaço em disco. O modelo usa a memória e o processador (ou GPU) do PC.

1. Instale o Python 3 e o Ollama no PC.
2. No terminal, baixe um modelo: `ollama pull qwen2.5:3b`.
3. Deixe `SerpDesk.html` e `serpdesk_local.py` na mesma pasta.
4. Nessa pasta, execute `python serpdesk_local.py` (no Windows, também pode usar `py -3 serpdesk_local.py`).
5. Abra `http://127.0.0.1:8765/SerpDesk.html`, abra **Assistente**, escolha o modelo e toque em **Conectar modelo**.

O modo tarefas ajuda a planejar, mas não controla o computador nem acessa arquivos ou calendário. As conversas são salvas no armazenamento local do navegador.

Para limitar o uso de recursos do PC, o assistente responde uma mensagem por vez, usa até as últimas 10 mensagens da conversa e limita cada resposta a 512 tokens.

### Usar pelo celular

O PC e o celular precisam estar na mesma rede Wi-Fi. No PC, inicie `python serpdesk_local.py --lan`. Abra no celular o endereço e o código temporário que aparecem no terminal. Mantenha o PC ligado enquanto conversa. Use somente uma rede confiável: essa conexão local não é criptografada. Se o firewall perguntar, permita o acesso apenas em redes privadas.

## Outros recursos

Notas, câmera, editor de código, terminal, servidor local, informações do sistema, calculadora, desenho, cobrinha, piano (com gravação em MP3), xadrez, cronômetro, fotos e ajustes.

Opcional: **SerpDesk.ico** é o ícone para um atalho no Windows.

Versão 4. A interface funciona em navegadores de PC e celular. A câmera e o microfone foram testados só com dispositivos simulados.

O MP3 é gerado com a biblioteca [lamejs](https://github.com/gideonstele/lamejs) (LGPL-3.0).
