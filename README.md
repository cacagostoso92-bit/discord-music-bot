# Discord Music Bot

Bot de musica do Discord em Python, adaptado para o Render.

## Comandos
- `.play <url>` — toca o audio de um video do YouTube no canal de voz.
- `.skip` — interrompe a musica atual (sem fila).
- `.stop` — para e desconecta o bot.
- `.ajuda` — mostra os comandos.

## Hospedagem no Render
1. Crie um Web Service usando este repositorio, runtime **Docker** e plano **Free**.
2. Em **Environment**, adicione a variavel secreta `TOKEN` com o token do bot criado no Discord Developer Portal. **Nunca coloque o token no codigo ou no GitHub.**
3. No Discord Developer Portal, abra **Bot** e habilite **Message Content Intent**.
4. Convide o bot ao seu servidor com permissoes View Channel, Send Messages, Connect e Speak.
5. O endpoint `/` retorna o status do servico e se o bot conectou ao Discord.

**Importante:** o Render Free pode suspender um Web Service ocioso, desconectando o bot; para funcionar 24/7, use hospedagem sempre ativa.

Se `TOKEN` estiver ausente, o servico web inicia, mas o bot nao se conecta ao Discord. O bot nao armazena nem baixa arquivos de audio; usa streams temporarios.
