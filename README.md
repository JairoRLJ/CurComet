# CurComet

Rastro luminoso que acompanha o cursor do mouse. Um arquivo Python, sem licença, sem ativação.

## Como ter o .exe

**Actions → build → Run workflow.** Quando terminar, o `.exe` está em **Artifacts**,
como `CurComet-windows-x64`. Para gerar um download com link fixo, crie uma tag:

```
git tag v2.0.0 && git push --tags
```

O workflow anexa o binário a um Release.

## Como rodar sem compilar nada

Precisa de Python 3.10 ou mais novo:

```
pip install PySide6
pythonw curcomet.py
```

`pythonw` em vez de `python` evita a janela preta de console atrás do programa.

## O que mudou na versão 2.9.1

- **O cursor não volta mais sozinho ao do Windows.** Quando outro programa recarrega os
  cursores (o "Achar o cursor" do WinGlass, por exemplo), o CurComet reaplica o dele em
  cerca de meio segundo.

## O que mudou na versão 2.9

- **Som do clique** (Efeitos): Suave, Mecânico ou Estalo, com volume. Desligado por
  padrão. Toca a cada clique esquerdo, mesmo com o efeito "Sem efeito"; ao escolher um
  som, ele toca uma vez para você ouvir.
- **Botão Testar** ao lado do efeito do clique: mostra o efeito e toca o som em cima do
  botão, sem precisar clicar fora.

## O que mudou na versão 2.8.1

- **Atualização pelo app:** depois de trocar o `.exe`, o CurComet reabria com o erro
  "Failed to load Python DLL". A troca em si dava certo: bastava abrir o programa de novo.
  A correção vale para as próximas atualizações, feitas a partir da 2.8.1.

## O que mudou na versão 2.8

- **Snippets (página nova):** digite um gatilho, como `;email`, e ele vira o texto
  guardado, depois de espaço, Tab ou Enter ou na hora. Cada snippet tem nome, pasta,
  maiúsculas/minúsculas e som opcional. Variáveis: `{{date}}`, `{{time}}`,
  `{{datetime}}`, `{{clipboard}}`, com formato (`{{date:yyyy-MM-dd}}`) e fuso
  (`{{date-tz(America/New_York):HH:mm}}`). Ctrl+Shift+Espaço abre um menu com busca que
  digita o snippet escolhido onde está o cursor de texto. Não funciona em janelas abertas
  como administrador.
- **Menu radial:** a página foi reorganizada, com títulos nas colunas, uma grade para
  escolher o ícone e os botões "Ações comuns" e "Programa…". Também é novo:
  - comportamento de abertura: apertar, segurar ou os dois (segurar executa a seção ao
    soltar);
  - abrir no ponteiro ou no centro da tela;
  - abrir por um botão lateral do mouse ou por dois cliques rápidos no botão direito;
  - botões "Experimentar" e "Redefinir".

  Perto da borda da tela, a roda entra na tela em vez de ficar cortada.
- **Curtir** agora segue o "gostei" das redes de vídeo: o joinha vazado se enche, sobe
  inclinado com mola e solta confete colorido.
- **Rastros novos:** Vento espiral, Aura dourada, Runas élficas.
- **Cliques novos:** Esfera espiral, Explosão de aura, Círculo de runas. São desenhos
  próprios, inspirados em animes e em fantasia medieval; as runas são inventadas.
- As caixas de marcar aparecem também nos temas Claro, Escuro e translúcidos (antes só a
  marcada se via).

## O que mudou na versão 2.7.1 (sai junto com a 2.8)

- **Esconder o rastro de prints e gravações** (Sistema, desligado por padrão): rastro,
  cliques e menu radial continuam na tela, mas não saem no ShareX, na Ferramenta de
  Captura, no OBS nem em reuniões. Precisa do Windows 10 2004 ou mais novo.

## O que mudou na versão 2.7

- **Menu radial:** Ctrl+Shift+R abre uma roda de atalhos com o centro na ponta do cursor.
  Tem 4, 5 ou 6 seções. Cada uma tem um ícone (quase 90 para escolher), uma cor própria
  ou a cor do rastro, e uma ação: teclas, como Win+Shift+S ou PrintScreen, um site ou um
  programa. A seção sob o cursor ganha um contorno neon. O meio abre os ajustes do menu.
  Tamanho, fundo e opacidade são ajustáveis.
- **Cliques novos:** Curtir (um joinha que cresce e estoura) e Corações de live.

## O que mudou na versão 2.6

- **Janela de ajustes nova:** botões na coluna da esquerda (Rastro, Efeitos, Atalhos,
  Sistema, Sobre), título grande em cada página, cartões translúcidos e fundo com
  manchas de luz nas cores do rastro. Os seis temas do aplicativo continuam.
- **Convive com o WinGlass:** o CurComet não é mais tomado por um app em tela cheia, então
  os widgets da barra de tarefas do WinGlass não somem.

## O que mudou na versão 2.5

- **Cada estilo de cursor virou um conjunto completo:** seta, texto (I), mira, seta para
  cima, caneta, as quatro setas de redimensionar borda, mover, proibido e ajuda, todos no
  mesmo desenho. A mão de link e o alfinete continuam os do Windows.
- **Carregando:** no lugar do círculo de espera fica a seta, e o efeito do cursor (ar,
  fogo, fumaça ou esteira) mostra que o Windows está ocupado. Há uma opção para mostrar
  o efeito sempre.
- **Efeitos:** ar, fogo e a nova **fumaça** saem na inclinação da seta. A **esteira** (o ar
  pelo contorno da 2.3) voltou e vira com o movimento.
- **Estilos novos:** Mac com borda preta (com e sem perninha), Linux escuro e Linux claro.
  O Arco-íris saiu.

## O que mudou na versão 2.4

- **Cursores novos:** Dardo e Dardo de borda clara (duas faces, como papel dobrado),
  Estilo Mac (com e sem perninha, borda branca) e Arco-íris.
- **Jato de foguete com qualquer cursor:** opção para usar também com a seta do Windows,
  e escolha entre Automático, Ar ou Fogo.
- O **ar** ficou menor, meio translúcido, na cor do rastro, e sai de trás da seta, para
  baixo e à direita.
- **Tempo para dormir** ajustável (de 5 s a 10 min).

## O que mudou na versão 2.3

- **Janela de ajustes reorganizada** em grupos (Cor do rastro, Traço, Movimento…), com as
  abas Rastro, Efeitos, Atalhos e gestos, e Sistema.
- **Aparência do aplicativo:** Do Windows, Claro, Escuro, Claro/Escuro translúcido e
  Escuro com botões em degradê (nas cores do rastro).
- **Opacidade** do rastro (deixa tudo mais transparente).
- **Degradês novos:** Floresta, Ouro, Algodão-doce, Gelo, Arco-íris e Preto ao branco,
  e **Personalizado…**, com duas cores à sua escolha.
- **Rastros novos:** Penas e Folhas.
- **Cliques novos:** bola de futebol e bola de basquete batendo na tela, e um cogumelo
  pulando.
- **Enfeites do cursor:** com um estilo de cursor do CurComet, sai ar de foguete pelo
  contorno (ou fogo, nos cursores sem perninha), mesmo parado. Depois de 30 s parado
  aparece um Zzz, e o ar/fogo para. Os dois podem ser desligados na aba Efeitos.
- **Atualização pelo app:** em Sistema → Atualizações. Também procura sozinho ao abrir.
  Baixa a versão nova, fecha e abre de novo.
- O `.exe` do Release agora se chama `CurComet-<versão>-Windows.exe`.

## O que mudou na versão 2.2

- **Gestos com Ctrl:** segure o Ctrl, desenhe com o mouse e solte.
  - Círculo no sentido horário (uma volta a uma volta e meia): **F5**
  - Círculo no sentido anti-horário: **Voltar** (Alt+←)
  - **Z**: **Desfazer** (Ctrl+Z)
- Na aba **Gestos** cada um pode virar outra combinação de teclas, um site ou um
  programa, ou ficar vazio. Os gestos funcionam mesmo com o rastro desligado, mas não
  em tela cheia. Com um botão do mouse apertado (Ctrl+clique, Ctrl+arrastar) não há gesto.

## O que mudou na versão 2.1.1

- **Degradê** no rastro, com seis paletas prontas (Aurora, Pôr do sol, Oceano, Lavanda,
  Brasa, Menta), na aba Rastro junto das cores e da cor de destaque do Windows.
- Efeito de clique **Dinheiro**; **Festa** menor.
- **Neon** agora é só o traço: a opção "Faíscas" saiu (o tema Faíscas faz o mesmo).
- A lista de estilos de cursor mostra a prévia de cada um antes de escolher.

## O que mudou na versão 2.1

- **Rastros temáticos:** neon, faíscas, fogo, bolhas, notas musicais, fumaça, spray e poeira.
- **Efeitos do clique esquerdo:** faíscas, anel, estrela, poeira, fumaça, spray, risco de
  faca, marca de tiro, relâmpago e festa.
- **Estilos de cursor:** flat, contorno, duotone, relevo e neon, com e sem a perninha. O
  CurComet troca a seta do Windows enquanto roda e devolve a sua ao sair.
- **Perfis fixos** Trabalho e Apresentação.
- Tudo isso na aba **Efeitos**. Corrigido: o rastro sumia ao clicar numa janela maximizada
  num monitor sem barra de tarefas.

## O que mudou da versão 1

- **Rastro contínuo.** Antes cada trecho da cauda era desenhado sozinho e as luzes se
  somavam onde os pontos se amontoavam — nas curvas e nas mudanças de sentido. Daí as
  bolas claras. Agora a cauda é um contorno fechado único, preenchido de uma vez: onde
  o rastro se cruza, o pixel é pintado uma só vez.
- **Suavização.** Controle de 0 a 100 % que arredonda as quinas pelo algoritmo de
  Chaikin. Em 0 fica como estava; no máximo, uma quina de 90° vira uma curva de 166°.
- **Atalho global** de ligar/desligar, com a combinação editável na aba Atalhos.
- **Iniciar junto com o Windows**, na aba Sistema.
- **Sobre**, no rodapé da janela e no menu da bandeja.
- **Quadros por segundo** ajustável: 30 /s gasta cerca de um terço do processador de
  60 /s, em troca de um rastro menos fluido.
- Bola da ponta, halo, reação à velocidade, pausar em tela cheia, cor de destaque do
  Windows e perfis salvos.

## Duas coisas que vão acontecer na primeira execução do .exe

**O Windows vai avisar que o programa é desconhecido.** O SmartScreen bloqueia qualquer
executável sem assinatura digital. *Mais informações → Executar assim mesmo.*

**O arquivo tem uns 70 MB e demora alguns segundos para abrir.** O `--onefile` embute o
Qt inteiro e descompacta numa pasta temporária a cada execução. Trocando para `--onedir`
no workflow o programa abre na hora, mas vira uma pasta com muitos arquivos.

## Licenças

O CurComet usa o Qt por meio do **PySide6**, distribuído pelo Qt Project sob **LGPL v3**
(e também sob licença comercial). Distribuir um `.exe` com o Qt embutido tem obrigações
sob a LGPL. Antes de vender o programa, vale ler os termos na fonte:
<https://www.qt.io/licensing> e <https://doc.qt.io/qtforpython/licenses.html>.

## Depois: macOS e Linux

O workflow já é uma matriz. Para acrescentar as outras plataformas, some os itens na
lista `include` do `build.yml`:

```yaml
          - os: macos-latest
            nome: CurComet-macos
            artefato: dist/CurComet.app
          - os: ubuntu-latest
            nome: CurComet-linux
            artefato: dist/CurComet
```

O código é portátil, com três trechos só de Windows: a janela atravessável pelo clique
(`_atravessar_no_windows`), os atalhos globais (`RegisterHotKey`) e a inicialização
automática (registro). Todos degradam sem quebrar o programa.
