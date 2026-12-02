# Bot de música para Discord — Deezer

Hospedado no Render por Docker. Reproduz **prévias de até 30 segundos**, disponibilizadas pela API do Deezer, e não faixas completas.

## Comandos
- `.play nome da música` — procura no Deezer e toca a prévia
- `.play https://www.deezer.com/br/track/ID` — toca a prévia de uma faixa
- `.stop` — interrompe a reprodução e desconecta
- `.skip` — interrompe a prévia atual
- `.ajuda` — exibe a ajuda

## Configuração
- No Render, crie um Web Service com runtime Docker usando este repositório
- Na opção Environment, cadastre a variável secreta `TOKEN` com o token de bot do Discord
- No Discord Developer Portal, ative **Message Content Intent**
- Permissões do bot: Ver Canal, Enviar Mensagens, Conectar e Falar

## Limitações
- Prévia dura aproximadamente 30 segundos, sujeita à disponibilidade e às condições do Deezer
- A API pode recusar requisições; o serviço depende de rede e disponibilidade
- O plano gratuito Render pode suspender o serviço por inatividade
- Não inclui reprodução de música completa, extração de stream protegido nem fila
