<div align="center">
  <a href="README.md">English</a> | 
  <a href="README.pt-br.md">Português</a> | 
  <a href="README.es.md">Español</a>
</div>

# AutoManager

Jogo manager simples de automobilismo, com interface no estilo Windows 9x (Python + Tkinter).

## Requisitos

- Python 3.10 ou superior, com Tkinter (no Windows já vem junto; no Linux: `sudo apt install python3-tk`)
- Pillow (`pip install pillow`) para as imagens (fotos, logotipos e pistas). Sem ela o jogo funciona, mas só
  mostra imagens PNG sem redimensionar e o editor não converte as fotos da Wikipedia (que vêm em JPG)

## Como executar

```bash
python main.py               # o jogo
python evento_prototipo.py   # protótipo da tela de evento (isolado do jogo)
python -m unittest discover tests
```

O importador da Wikipedia (Editor > Importar da Wikipedia) e a busca de imagens precisam de acesso à internet.
O jogo em si só usa arquivos locais.

## Pacotes (.zip, .dmg, .tar.gz, .deb)

Gerados no GitHub Actions (`.github/workflows/build.yml`), com PyInstaller, nas máquinas Windows, macOS e Linux
do GitHub:

- Manualmente: aba **Actions** > **Build** > **Run workflow**. Ao terminar, os arquivos ficam em **Artifacts**, na
  página da execução.
- Criando uma tag `v*` (ex.: `v0.1` em Releases > Draft a new release): além disso, publica uma Release com os
  arquivos.

Os testes rodam antes; se falharem, nada é gerado. O `.zip` (Windows), o `.dmg` (macOS) e o `.tar.gz` (Linux) trazem
uma pasta `AutoManager` com o programa e uma pasta `database` ao lado (no macOS, copie a pasta inteira, ex.: para
Aplicativos). É o modo portátil: a database, os jogos salvos, as ligas, as configurações e as imagens baixadas ficam
nessa pasta, fácil de achar e editar. Se não der para gravar nela (ex.: Program Files) ou se ela não tiver a pasta
`database`, e no `.deb` (instalado em `/opt`), vão para a pasta do usuário (Windows: `%APPDATA%\AutoManager`; macOS:
`~/Library/Application Support/AutoManager`; Linux: `~/.local/share/automanager`). A database que vem com o jogo é
copiada para lá na 1ª execução (numa versão nova, só os arquivos novos). Rodando pelo código (`python main.py`),
tudo continua na pasta do jogo. Os programas não são assinados: o Windows (SmartScreen) e o macOS (Gatekeeper)
avisam na 1ª vez (no macOS: botão direito no app > Abrir). O `.dmg` é para Macs com chip Apple (M1 ou mais novo).

## Idiomas

Português, inglês e espanhol: escolha no menu inicial ("Idioma / Language / Idioma"). A escolha fica em
`config.json`. As traduções estão em `lang/en.json` e `lang/es.json` ({"texto em português": "tradução"});
mensagens com valores usam modelos (`"{0} vence o {1}."`). Nomes da database (pilotos, equipes, pistas) não
são traduzidos; países, pneus, clima e sessões são.

## Multijogador (por arquivos)

Um **comissário** e vários **jogadores**; cada semana é um turno.

1. Comissário: menu inicial > *Multijogador – comissário* > *Criar uma liga nova*: escolhe as categorias,
   cadastra os jogadores (nome, equipe, senha) e a política para quem não mandar o arquivo (IA joga o turno /
   repetir as últimas ordens / bloquear o turno). São gravados, em `ligas/<nome>/`, o arquivo do comissário
   (`…_comissario.json`, não distribuir) e o arquivo para os jogadores (`…_<ano>_sNN_liga.json`).
2. Jogador: *Multijogador – jogador* > abre o arquivo da liga > escolhe o nome e digita a senha. Toma as
   decisões da semana como no jogo de um jogador (propostas a pilotos, chassis/motor, patrocínios, empréstimos,
   desenvolvimento) e, se houver evento, define o *Plano do evento* (acerto, pneus, ordens e paradas por piloto,
   para treinos, classificação e corrida). *Salvar ordens* gera o arquivo assinado com a senha para mandar ao
   comissário (pode salvar de novo; vale o último importado).
3. Comissário: *Importar ordens...*, eventualmente *Pular jogador*, e *Rodar semana*. A liga é salva e o novo
   arquivo para os jogadores é gerado na pasta da liga.

Na primeira vez, o jogo mostra um **guia passo a passo** (jogador e comissário; depois em *Ajuda > Guia do multijogador*), e a tela do jogador tem o quadro **Próximos passos desta semana** (decisões, plano do evento, ordens salvas/entregues).

Ordens alteradas, de outra liga/semana ou de outro jogador são recusadas. A ordem em que os jogadores agem no
mercado é sorteada a cada semana. Equipes sem jogador ficam com a IA.

### Caixa de entrada e pasta compartilhada

- **Pasta compartilhada** (Google Drive, Dropbox, OneDrive, Syncthing...): na tela do comissário, *Caixa de entrada
  da liga > Pasta compartilhada...*. A cada semana o jogo publica nela o `liga.json` (versão dos jogadores), uma cópia
  em `semanas/` e o `status.json`. O jogador abre o `liga.json` dessa pasta: *Salvar ordens* entrega direto em
  `ordens/<jogador>.json`, a barra de baixo mostra o prazo e se o comissário recebeu (ou recusou, com o motivo) as
  ordens, e o jogo avisa quando a semana nova é publicada (abre sem pedir a senha de novo). O comissário importa
  sozinho (a cada 5 s). O arquivo do comissário nunca vai para a pasta compartilhada.
- **Ordens cifradas**: o arquivo de ordens é cifrado com a chave do jogador (derivada da senha); na pasta
  compartilhada, no Discord ou por e-mail os outros jogadores só veem de quem e de que semana ele é. Só o jogo do
  comissário (e o do próprio jogador, para continuar editando) abre. Arquivos antigos, sem cifra, continuam aceitos.
- **Rodar sozinha**: quando chegarem todas as ordens e/ou no prazo (o jogo do comissário precisa estar aberto).
- **Prazo da semana**, **Importar todas de uma pasta...** (com o motivo de cada recusa) e **Histórico de envios**.

### Bot do Discord (opcional)

`python -m automanager.bot_discord <pasta compartilhada> --config bot_discord.json` (requer
`pip install -r requirements-bot.txt` e o token em `DISCORD_TOKEN`). Os jogadores mandam o arquivo de ordens no canal
da liga (ou em mensagem privada); o bot grava na pasta compartilhada, publica cada semana nova com o arquivo da liga,
responde `!status`, `!liga`, `!prazo`, `!ajuda` e lembra quem falta antes do prazo. Com `pasta_ordens` na
configuração, o bot grava as ordens numa pasta privada fora da pasta compartilhada (o comissário aponta a mesma pasta
em *Pasta privada do bot...*). Passo a passo:
[docs/BOT_DISCORD.md](docs/BOT_DISCORD.md).

## Estrutura

```
main.py                     jogo
evento_prototipo.py         protótipo do evento
database/<ano>/*.json       categorias (uma por arquivo: <categoria>_<ano>.json)
database/<ano>/novos_pilotos_<ano>.json   pilotos que entram no mercado naquele ano (opcional)
database/nomes.json         nomes para pilotos e patrocinadores fictícios
database/imagens/           fotos de pilotos, logotipos (equipes, chassis, motores), pistas e bandeiras (PNG)
lang/                       traduções (en, es)
ligas/                      ligas multijogador (criadas pelo comissário)
saves/                      jogos salvos
docs/CONTROLE.md            o que já está definido, feito, suposto ou pendente
tests/                      testes automáticos (inclui uma página da Wikipedia salva para o importador)
docs/DATABASE.md            referência de todos os campos da database
docs/GUIA_DATABASE.md       guia de edição da database (editor e todas as opções)
automanager/
  db.py                     leitura, busca e validação da database
  state.py                  estado do jogo, criação de equipe, save/load
  routines.py               rotinas semanais (corridas, finanças, nova temporada)
  mercado.py                pilotos (tiers), chassis/motores, patrocinadores
  desenvolvimento.py        carro desta temporada / da próxima, IA
  campeonato.py             resultados, classificação e histórico
  carreira.py               curva de habilidades, aposentadoria e novos pilotos
  imagens.py                leitura das imagens (database/imagens) e importação de pasta local
  multiplayer.py            liga, senhas, arquivos de ordens, rodar semana, políticas de ausência
  acoes.py                  ações de gestão (gravadas no arquivo de ordens do jogador)
  i18n.py                   idiomas (tradução de tudo o que a interface mostra)
  paises.py                 nomes de países (inglês/português) e bandeiras
  economia.py               orçamento do PC, empréstimos e falência
  contratos.py              contratos por temporadas ou por corridas
  editor/                   leitura de tabelas HTML e importador da Wikipedia
  ratings.py                notas de piloto/chassis/motor pela matriz de ponderação
  event/                    simulação de evento (clima, modelo de volta, sessões)
  ui/                       telas (tema Win9x, menu, novo jogo, gestão, evento, mercado,
                            desenvolvimento, histórico, editor)
tools/gerar_db_exemplo.py   gera as categorias fictícias de exemplo
```

As duas categorias de exemplo (Fórmula Alfa e Fórmula Beta) são fictícias e têm regras diferentes:
chassis próprio × chassis comprado, pilotos de teste, reabastecimento, formato do evento.
Elas servem para testar a maleabilidade da estrutura.
