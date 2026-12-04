<div align="center">
  <a href="README.md">English</a> | 
  <a href="README.pt-br.md">Português</a> | 
  <a href="README.es.md">Español</a>
</div>

# AutoManager

Jogo manager simples de automobilismo, com interface no estilo Windows 9x (Python + Tkinter).

## Recursos do jogo

### Modos de jogo
- **Individual**: uma categoria ou várias ao mesmo tempo (busca automática por ano ou seleção manual). Escolha
  uma equipe existente ou crie a sua (nome, país, cores, orçamento sorteado de 0,7 a 1,2 × a média da categoria).
  Você pode dirigir **uma equipe por categoria** e trocar o foco na tela principal.
- **Multijogador (por arquivos)**: um comissário e vários jogadores, uma semana por turno (veja abaixo).
- **Carreira de diretor de equipe** (opcional, ligada por padrão): a cada temporada a diretoria define uma meta
  de posição; sua reputação (0–100) sobe e desce com os resultados e os títulos. A partir da semana 40 há uma
  janela com vagas abertas, ofertas e candidaturas; duas temporadas ruins seguidas levam à demissão (com uma vaga
  numa categoria inferior).
- Cada jogo novo tem semente própria: carreiras e temporadas mudam de um jogo para outro. O tempo passa uma
  semana por vez (**Continuar**), 52 semanas por temporada, com a semana atual e uma linha do tempo de corridas e
  testes na tela principal.

### Fim de semana de corrida
- Jogue os eventos da sua equipe ao vivo (as outras categorias são simuladas em segundo plano) ou simule o evento
  inteiro. Dá para salvar no meio do evento e continuar exatamente do mesmo ponto.
- **Sessões**: treinos livres, classificação em vários formatos (por tempo ou voltas, com ou sem eliminação, várias
  partes, grupos, volta única, corrida classificatória, grid pelo campeonato – normal ou invertido, etapas
  combinadas, grid invertido opcional na corrida) e corrida (voltas com tempo máximo).
- **Modelo de volta**: carro (aerodinâmica/chassis, motor), nota do piloto ponderada pelas características da pista,
  acerto, pneus, combustível, ordens, emborrachamento, aprendizado, fadiga, forma do fim de semana, dano e lastro
  de sucesso. A chuva aumenta a diferença entre pilotos/carros bons e ruins.
- **Acerto** por componente (aerodinâmica, câmbio, suspensão, freios) com feedback do piloto (a precisão depende do
  atributo de acerto), nota do acerto e um deslocamento escondido por evento; o engenheiro pode acertar por você.
- **Ordens** (agressividade, uso do motor, uso do carro), estratégia automática liga/desliga e chamada ao box em
  todas as sessões para mudar acerto e pneus.
- **Pneus**: 7 compostos com ritmo, degradação, aquecimento, vida e cliff; estratégias de 0 a 3 paradas, equipes
  do PC escolhem planos variados perto do ótimo. Regras opcionais: parada obrigatória, reabastecimento, sem troca de
  pneus, dois compostos secos, compostos disponíveis.
- **Corrida**: ar sujo, ultrapassagens pelo traçado e pelo ritmo, bandeira azul, dano persistente e reparos,
  safety car / VSC, desgaste do motor com cota e punição de grid, bandeira vermelha, batidas graves, oval parado
  pela chuva.
- **Ovais**: vácuo e pelotão no superspeedway, ovais intermediários e curtos, amarelas, o "Big One", largada lançada
  e relargada em fila dupla.
- **Clima**: seco, chuva leve, chuva forte – estável mas mudando durante as sessões, pela chance de chuva da pista.
- **Testes coletivos**: simulados ou jogados na tela do evento, com resultados nas notícias e no Histórico.

### Gestão da equipe
- **Mercado de pilotos**: propostas (salário por corrida, duração, principal ou de testes, agora ou próxima
  temporada), respondidas na semana seguinte e disputando com as do PC. A pretensão do piloto fica escondida (só
  aparece uma faixa estimada). Compre pilotos com contrato (multa), dispense os seus, promova o piloto de testes,
  contrate substitutos para lesionados. Pilotos circulam entre categorias pelo tier.
- **Contratos** por temporadas ou por corridas (pilotos, chassis, motores, patrocínios), incluindo revezamento com
  lista de etapas. O total do contrato aparece enquanto você digita.
- **Chassis e motores**: construa os seus (quando a categoria permite) ou compre de fornecedores ou de outras
  equipes, exclusividade de motor, troca no meio do ano com multa, negociação de preço opcional. Quem vende peças
  recebe o que os clientes pagam. Peças de fornecedores evoluem todo ano, com modelos novos de vez em quando.
- **Desenvolvimento**: carro desta temporada (os pontos valem na hora) e da próxima (manter o atual com perda ou
  começar um projeto do zero).
- **Estrutura (instalações)** melhora com obras pagas e precisa de manutenção anual, senão se desgasta; afeta o
  desenvolvimento.
- **Patrocinadores** procuram equipes pelo carro, pelos pilotos e pelos resultados; ofertas em Mercado >
  Patrocinadores. Preços por carro.
- **Finanças**: previsão da temporada, prêmios por carro, TV pela posição no campeonato, inflação, empréstimos com
  juros e quitação antecipada. A falência encerra o jogo (equipes do PC deixam a categoria).

### O mundo ao redor
- **Carreira dos pilotos**: habilidades seguem uma curva de idade até o pico e caem depois; aposentadorias (e alguns
  retornos), novos pilotos da database, dos tiers inferiores ou fictícios; limite de idade e preferência por jovens
  nas categorias de base.
- **Lesões e mortes** em batidas graves (chances pequenas, definidas por categoria).
- **Mudanças de regulamento** anunciadas no meio da temporada: grandes mudanças (chassis, motor ou os dois),
  congelamento ou limite de desenvolvimento, mudança na importância do carro.
- Os tempos de volta das pistas melhoram com os anos; equipes e patrocinadores fecham e surgem, corridas entram e
  saem do calendário.
- **Equipes do PC** planejam o orçamento, desenvolvem, contratam pilotos, escolhem peças, fazem empréstimos e
  promovem reservas.
- **Notícias** de resultados, campeões, transferências, regulamento e alertas da sua equipe.
- **Histórico**: temporada atual de todas as categorias, temporadas anteriores, testes coletivos, regulamento e
  hall da fama de todas as temporadas (títulos, vitórias, pódios).
- **Exportar para HTML**: um pequeno site estático (classificação, calendário, resultados, equipes, pilotos, suas
  finanças, notícias) que abre em qualquer navegador.

### Database e editor
- Cada categoria é um arquivo JSON em `database/<ano>/` – as regras são flexíveis (pontuação, pneus, pit stops,
  formato do evento, clima, desenvolvimento, economia, regulamento...). Guia completo:
  [docs/GUIA_DATABASE.md](docs/GUIA_DATABASE.md); referência dos campos: [docs/DATABASE.md](docs/DATABASE.md).
- **Editor** com formulários explicados, busca e filtros, referências pelo nome, IDs automáticos, validação por
  campo e árvore no modo avançado; novo arquivo, duplicar para outro ano.
- **Importador da Wikipedia** pela página da temporada (equipes, pilotos, chassis, motores, calendário, pontuação,
  etapas de cada piloto), testado com F1, F2, IndyCar, Fórmula E e BTCC; atributos estimados pela classificação
  final.
- **Imagens**: fotos de pilotos, logotipos de equipes/chassis/motores, pistas e bandeiras (da Wikipedia ou de uma
  pasta local); cores das equipes em todo o jogo.
- **Mapa da pista**: percentuais de retas e curvas calculados pelo mapa do circuito.
- **Países e bandeiras**, incluindo países extintos da Wikipedia e países criados por você.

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
docs/BOT_DISCORD.md         bot do Discord passo a passo
automanager/
  db.py                     leitura, busca e validação da database
  state.py                  estado do jogo, criação de equipe, save/load
  routines.py               rotinas semanais (corridas, finanças, nova temporada)
  mercado.py                pilotos (tiers), chassis/motores, patrocinadores
  desenvolvimento.py        carro desta temporada / da próxima, IA
  estrutura.py              estrutura das equipes (obras, manutenção, desgaste)
  carros.py                 preços de chassis/motor e patrocínios por carro
  fornecedores.py           evolução anual de chassis/motores de fornecedores
  regulamento.py            mudanças de regulamento ao longo das temporadas
  tempo_base.py             tempo base das pistas ao longo das temporadas
  campeonato.py             resultados, classificação e histórico
  carreira.py               curva de habilidades, aposentadoria e novos pilotos
  saude.py                  lesões e falecimentos em batidas graves
  gerencia.py               carreira de diretor de equipe (diretoria, reputação, vagas)
  imagens.py                leitura das imagens (database/imagens) e importação de pasta local
  cores.py                  cores das equipes
  multiplayer.py            liga, senhas, arquivos de ordens, rodar semana, políticas de ausência
  caixa_liga.py             pasta compartilhada e caixa de entrada do comissário
  calendario_liga.py        calendário da próxima temporada definido pelo comissário
  bot_discord.py            bot do Discord da liga (opcional)
  acoes.py                  ações de gestão (gravadas no arquivo de ordens do jogador)
  exportar_html.py          exportação do jogo para um site HTML estático
  i18n.py                   idiomas (tradução de tudo o que a interface mostra)
  paises.py                 nomes de países (inglês/português) e bandeiras
  economia.py               orçamento do PC, empréstimos e falência
  contratos.py              contratos por temporadas ou por corridas
  util.py                   caminhos, formatação de dinheiro e de tempo
  editor/                   importador da Wikipedia (temporada, imagens, mapa da pista, países)
  ratings.py                notas de piloto/chassis/motor pela matriz de ponderação
  event/                    simulação de evento (clima, modelo de volta, sessões, planos, salvar)
  ui/                       telas (tema Win9x, menu, novo jogo, gestão, evento, mercado,
                            desenvolvimento, finanças, histórico, carreira, editor, países, mapa da pista,
                            multijogador, calendário da liga, exportar HTML)
tools/gerar_db_exemplo.py   gera as categorias fictícias de exemplo
tools/analise_*.py          análises: atributos na corrida, temporadas, carreiras
packaging/build_deb.sh      pacote .deb do Linux (usado no build)
.github/workflows/build.yml testes + instaladores (Windows, macOS, Linux)
requirements-bot.txt        dependências do bot do Discord
```

As duas categorias de exemplo (Fórmula Alfa e Fórmula Beta) são fictícias e têm regras diferentes:
chassis próprio × chassis comprado, pilotos de teste, reabastecimento, formato do evento.
Elas servem para testar a maleabilidade da estrutura.
