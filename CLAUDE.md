# CurComet — contexto do projeto

Este arquivo é a memória do projeto. Foi escrito por um Claude que trabalhou no
CurComet em outra conta e não tem como passar a conversa adiante. Leia inteiro antes
de mexer em qualquer coisa. Está em português porque o autor do projeto é brasileiro e
o código inteiro é nomeado e comentado em português.

## Quem é o autor e como ele quer trabalhar

O autor é **Jairo Jr**. É desenvolvedor Java (web, Spring/JPA). Não é desenvolvedor de desktop nem de
Python, e **isso é uma restrição de projeto, não um detalhe**: qualquer solução que
ele não consiga depurar sozinho é uma solução que o deixa dependente. Pese isso ao
propor arquitetura.

Duas instruções permanentes dele, que valem mais que qualquer outra preferência:

1. **Revise criticamente a resposta antes de enviar.** Só devem sair informações reais
   e embasadas em dados e fatos.
2. **Em caso de dúvida ou falta de embasamento sólido, diga que não sabe.** Nunca
   invente nem suponha.

Ele cobra isso. A conversa anterior teve correções públicas quando uma inferência foi
apresentada como fato verificado. Separe sempre "eu testei" de "eu acho".

Convenções de código deste projeto:

- Nomes de variáveis, funções e comentários em **português**.
- Comentário só para o *porquê* que o código não mostra, em uma linha.
- **Sem dependências novas.** Tudo até aqui foi feito com `ctypes` e a biblioteca
  padrão. `winreg`, `ctypes` e o Qt que já está lá resolvem o que falta.
- A menor mudança que resolve o problema inteiro. Nada de abstração, opção ou
  configuração que ninguém pediu.

## O que é o produto

Um rastro luminoso que acompanha o cursor do mouse no Windows. Utilitário sempre
ligado, com janela de ajustes e ícone na bandeja. Jairo pretende **vender**, num
modelo gratuito com funções básicas e licença vitalícia que libera o resto.

Foi inspirado num programa comercial chamado NeonTrail, que ele chegou a enviar. O
código do CurComet é **original** — nada foi copiado, descompilado ou traçado do
NeonTrail nem dos cursores dele. Mantenha assim.

## Onde está e como publicar

- Repositório: <https://github.com/JairoRLJ/CurComet> (público). Cópia de trabalho em
  `G:\Claude\youneedtoseethisaicreation\CurComet`. Commits com
  `JairoRLJ <JairoRLJ@users.noreply.github.com>`, configurado só neste repositório.
- Versão nova: mude `VERSAO` em `curcomet.py`, faça o commit, crie a tag `vX.Y.Z` com o
  mesmo número e envie a tag. O workflow compila e anexa `CurComet.exe` a um Release.
  Commit sem tag não gera `.exe`.
- Releases publicados: `v1.0.0` (Cometa.exe, versão 1), `v2.0.0` (com o defeito da
  pausa, ver abaixo), `v2.0.1` (com o defeito do WhatsApp), `v2.1.0`, `v2.1.1`, `v2.2.0` (gestos), `v2.3.0` (primeiro com `.exe` chamado `CurComet-<versão>-Windows.exe`), `v2.4.0` (2026-12-04), `v2.5.0` (2026-12-04), `v2.7.0` (2026-12-06; inclui a 2.6.0 e a correção 2.5.1 do WinGlass, que não tiveram release próprio), `v2.8.0` (2026-12-06; inclui a 2.7.1), `v2.8.1` (2026-12-07), `v2.9.0` (2026-12-14; primeiro build com as ações fixadas por SHA, passou), `v2.9.1` (atual, 2026-12-28).
- Não existe `gh` instalado nesta máquina; o estado dos builds se lê pela API pública
  (`api.github.com/repos/JairoRLJ/CurComet/actions/runs`).

## Versão 2.2.0 — gestos com Ctrl (publicada em 2026-12-04)

Pedido do Jairo em 2026-12-03, feito direto no app (não está no protótipo: não é desenho).
- `PADRAO`: `gestosLigados` e `gestos` = {horario: F5, antihorario: Alt+Left, z: Ctrl+Z}.
  `gestos` é dict mesclado em `carregar()`, fica fora dos perfis e sobrevive ao
  "Restaurar padrão", como os atalhos.
- `Rastro._gesto()`, chamado no `tique` antes do teste de ligado: lê o Ctrl por
  `GetAsyncKeyState` (sem hook), junta as posições do cursor e, ao soltar o Ctrl, chama
  `reconhecer_gesto()` e `executar_acao()`. Cancela com botão do mouse apertado ou Ctrl
  segurado por mais de 2,5 s. Com o rastro desligado o timer é de 200 ms, então os
  primeiros ~200 ms do desenho podem se perder (acho que não atrapalha; não medido).
- `reconhecer_gesto`: círculo = soma do ângulo em volta do centro do desenho entre 320° e
  900°, desenho com mais de 60 px e não achatado demais; Z = Ramer–Douglas–Peucker em 4
  pontos (direita, diagonal para baixo-esquerda, direita).
- `executar_acao`: teclas via `keybd_event`; o que não for tecla vai para `os.startfile`
  (site ou programa).
- **Testado** só com caminhos simulados (24 casos: círculos, espiral, elipse, Z tremido,
  linha, círculo pequeno, arco de 200°, N; fluxo no `tique` com Ctrl e cursor falsos).
  **Não testado:** o envio de teclas de verdade e o uso real com o mouse. Acho que não
  funciona em janelas de administrador (o Windows bloqueia teclas vindas de programa
  sem privilégio — UIPI).

## Estado da versão 2.1.1

Pedidos do Jairo em 2026-12-03, feitos no app e no protótipo:
- **Neon é só o traço.** A caixa "Faíscas" (classe `Faisca`, partículas extras em
  qualquer tema) foi **removida**; o tema Faíscas faz o mesmo. `carregar()` descarta a
  chave `faiscas` dos `.curcomet.json` antigos, porque só aceita chaves do `PADRAO`.
- **Degradê:** `PALETAS` (seis paletas de cores análogas, 3 cores cada) e a chave
  `paleta`. A cauda usa as cores da ponta para a cabeça, com a opacidade subindo
  junto; bola, partículas e cursor usam a última cor (`Rastro.cor()`). Escolher uma
  cor única ou marcar a cor do Windows sai do degradê, e vice-versa.
- "Usar a cor de destaque do Windows" foi para a aba Rastro, abaixo das cores.
- **Festa** menor (30 confetes, alcance ~55 px) e efeito novo **Dinheiro** (7 notinhas
  verdes de ~10 px, desenho original).
- A lista de estilos de cursor tem a prévia de cada estilo como ícone, na cor atual; o
  item "Do Windows" mostra a seta instalada (`seta_do_windows()`, lê
  `HKCU\Control Panel\Cursors`, só para exibir — nada é copiado).
Testado com uma cópia do código: neon sem partículas, festa e dinheiro desenham,
degradê aparece, exclusão degradê/cor do Windows, prévias não vazias. O protótipo foi
testado no painel do navegador.

## Estado da versão 2.1.0

A 2.1.0 trouxe do protótipo para o app tudo **menos a apresentação** (decisão do Jairo
em 2026-12-03: apresentação vira **outro projeto**; não a coloque no CurComet). Entraram:
`TEMAS` + `Particula` (rastros temáticos), `EFEITOS` + `Explosao` (clique esquerdo),
`ESTILOS_CURSOR` + `imagem_cursor()`/`aplicar_cursor()`/`restaurar_cursor()`,
`PERFIS_FIXOS` (Trabalho e Apresentação, só com as chaves de rastro) e a aba Efeitos.
"Destacar o clique" ficou de fora por estar na seção Apresentação do protótipo.

Como foi feito e o que foi testado (cópia do código num venv, PySide6 6.12):
- **Clique:** sem gancho de mouse. `botao_esquerdo_apertado()` lê
  `GetAsyncKeyState(VK_LBUTTON)` a cada tique e dispara na borda solto→apertado; não
  há risco de travar o mouse da máquina. Com o cursor parado o tique é de 50 ms, então
  um clique de menos de 50 ms pode passar. Com botões trocados (canhoto) lê o botão
  físico esquerdo. Testado com o botão **simulado**: um clique segurado dá uma
  explosão; apertado-solto-apertado dá duas. **Clique real não testado.**
- **Temas e efeitos:** os 8 temas e os 10 efeitos desenham pixels na janela, sem
  exceção. **Ninguém olhou o resultado na tela nem mediu CPU** — fogo e spray soltam
  100–160 partículas e devem custar mais que o neon.
- **Cursor:** gera um `.cur` com PNG dentro em `%TEMP%\curcomet_cursor.cur`, do tamanho
  de `SM_CXCURSOR`, e chama `SetSystemCursor(..., OCR_NORMAL)`. Só a seta normal; o
  cursor de ocupado não muda. Ao sair (`aboutToQuit`) e **ao iniciar** chama
  `SPI_SETCURSORS`, que recarrega o esquema do usuário — se o CurComet cair com o
  cursor trocado, a próxima execução desfaz. Testado: o Windows aceitou a troca e a
  restauração; o desenho dos 9 estilos foi conferido numa imagem. A aparência em tela
  com 150–200 % de escala não foi conferida.

Um arquivo, `curcomet.py`, com PySide6. Compila por GitHub Actions
(`.github/workflows/build.yml`) e sai um `.exe` por PyInstaller `--onefile`.

**Funciona e foi executado pelo Jairo no Windows:** o rastro, a janela de ajustes, o
ícone na bandeja, a configuração salva em `~/.curcomet.json`, o `.exe` do GitHub.
O `.exe` da 2.0.1 foi baixado e o rastro apareceu (confirmado pelo usuário em
2026-12-03).

**Escrito mas ainda não conferido um a um** (a sessão que escreveu a 2.0 não tinha
Windows, nem tela, nem Qt — só `py_compile`; da 2.0 só o rastro foi confirmado):

| Trecho | Risco |
|---|---|
| `Atalhos.nativeEventFilter` | Lê a mensagem nativa do Windows por ctypes. Se a leitura falhar o atalho não funciona (está dentro de `try`, não derruba o programa). É o ponto mais frágil. |
| `fita()` | Pode abrir um buraco se o rastro fizer um grampo fechadíssimo com a suavização em 0, porque a regra de preenchimento por rotação pode cancelar. |
| `iniciar_com_windows()` | Grava em `HKCU\...\Run`. Nunca foi verificado. |
| Degradê da cauda | Vira opacidade constante quando a cabeça volta para perto da ponta (um círculo). É proposital: num laço fechado o degradê não teria direção. |
| Ícone na barra de tarefas | `SetCurrentProcessExplicitAppUserModelID` nunca foi testado. |

**Primeira tarefa recomendada: rodar `pythonw curcomet.py` e conferir item por item
dessa tabela.** Não acrescente nada antes disso.

## Fatos técnicos já apurados (não refaça esse caminho)

### O rastro

- **A janela do rastro precisa ser atravessável pelo clique.** No Windows não basta
  `Qt.WindowTransparentForInput`: sem `WS_EX_TRANSPARENT | WS_EX_LAYERED |
  WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE` via `SetWindowLongPtrW`, o overlay engole os
  cliques. Está em `_atravessar_no_windows()`.
- **Nunca desenhe a cauda segmento por segmento com soma de luz.** Era assim na versão
  1 e criava bolas claras nas curvas: onde os pontos se amontoam (o cursor desacelera
  para inverter o sentido), as camadas de halo se somam. O brilho acabava medindo a
  lentidão do mouse. A correção foi a função `fita()`: um contorno fechado único,
  preenchido de uma vez com `Qt.WindingFill`, de modo que cada pixel é pintado uma só
  vez. A soma de luz continua, mas só **entre** as quatro camadas (halo largo, halo
  médio, traço, núcleo), que se sobrepõem igualmente ao longo de todo o rastro.
- **Suavização** é Chaikin (`chaikin()`), 0 a 3 passadas conforme o controle. Medido
  fora do Qt: uma quina de 90° vira 135° com uma passada, 153° com duas, 166° com três.
- **Repintura por região.** `_repintar()` repinta só o retângulo onde há cauda e
  faíscas, **somado ao do quadro anterior** — sem essa soma sobra rastro fantasma na
  tela. Com o cursor parado e a cauda encolhida o timer cai para 50 ms e não repinta.

### Pausa em tela cheia — defeito da 2.0.0, corrigido na 2.0.1 (testado)

`SHQueryUserNotificationState` devolve `QUNS_BUSY` (2) enquanto o próprio CurComet
roda: a camada do rastro é *topmost* e cobre todos os monitores, e o Windows a conta
como app em tela cheia. Na 2.0.0 o rastro se pausava sozinho e nunca aparecia.
Conferido com `EnumWindows`: a única janela topmost do tamanho do monitor era a do
CurComet. Agora `tela_cheia_ativa()` só aceita os estados 3 (D3D) e 4 (apresentação)
e, fora isso, verifica se a **janela em foco** cobre o monitor dela
(`janela_em_foco_cobre_monitor()`, que ignora a área de trabalho, classes `Progman` e
`WorkerW`). Teste feito com uma cópia: a camada sozinha não pausa; uma janela em
`showFullScreen()` pausa. **Nunca use QUNS_BUSY para isso.**

**Conflito com o WinGlass, corrigido na 2.5.1 (testado em 2026-12-06):** pelo mesmo
QUNS_BUSY, o WinGlass (barra de widgets à esquerda da barra de tarefas) escondia os
widgets enquanto o CurComet rodava. Medido com `EnumWindows`: 3 janelas visíveis do
`GlassShell.exe` sem a camada, 0 com ela. A camada agora fica 1 px menor em cada borda
(`_cobrir_telas`): o estado volta a 5 (normal) e os widgets ficam. Limite: um monitor do
meio que não toque nenhuma borda do conjunto ainda ficaria coberto inteiro.

**Segundo defeito, da 2.0.1, corrigido na 2.0.2 (testado):** clicar no WhatsApp sumia
com o rastro até clicar em outra janela. O WhatsApp estava **maximizado** no monitor
vertical, que não tem barra de tarefas (área de trabalho = monitor inteiro). Janela
maximizada no Windows passa 8 px de cada borda (`GetWindowRect` deu -1088..8 num
monitor -1080..0), então "cobre o monitor" dava verdadeiro. Agora
`janela_cobre_monitor(h)` devolve falso para janela maximizada (`IsZoomed`). Teste com
o WhatsApp real: a 2.0.1 pausaria, a 2.0.2 não; uma janela em `showFullScreen()` ainda
pausa. Este PC tem dois monitores: 3840×2160 (principal) e 1080×1920 vertical à
esquerda, sem barra de tarefas.

### Desempenho — medido no Windows do Jairo, 16 núcleos

**Estes números são da versão 1**, que desenhava a cauda segmento por segmento. A 2.0
troca o desenho pela `fita()` e **ninguém mediu a 2.0 ainda**. A parte fixa do Qt e a
lógica devem ser parecidas; a parte do desenho, não se sabe.

Medição feita com uma cópia do app (PySide6 6.12 / Python 3.14 num venv, não o `.exe`)
e um cursor simulado andando em círculo — `Rastro._cursor` substituído, o mouse real
não se mexe —, a 60 quadros/s, CPU lida com `time.process_time()`:

| Parte | CPU (% de um núcleo) |
|---|---|
| Desenhar o rastro (~17 segmentos × 4 traços com brilho) | 16–19 % |
| Qt + Windows atualizando a janela transparente (~2 ms fixos por quadro) | ~10 % |
| Lógica em Python (seguir o cursor, faíscas) | 1,6 % |
| **Total** | **~30 % de um núcleo**, ou ~2,3 % de um PC de 16 núcleos |

Memória: 67 MB do processo, 148 MB contando as bibliotecas do Qt que o Windows
compartilha. GPU: ~0 %.

O que foi testado e **não** adiantou: diminuir a janela de 4920×2160 para 1200×1000
(mesmo custo); repintar área menor (mesmo custo); trocar o modo de suavização de cores
(menos de 5 %); `drawLine` em vez de `QPainterPath` (~5 %).

O que **de fato** reduz: menos quadros por segundo (30 /s cai para ~11 % de um núcleo,
quase um terço — já existe controle na aba Sistema); brilho mais fraco ou desligado
(cerca de metade do custo de desenho); e **desenhar pela placa de vídeo**.

**Conclusão que muda o rumo: o gargalo não é o Python.** A lógica custa 1,6 %. O custo
é rasterização em CPU de uma janela transparente que cobre todos os monitores.
Reescrever em outra linguagem só ajuda se também mudar para desenho por GPU — e o Qt
sabe fazer isso. Isso **enfraquece bastante o argumento a favor do Rust**, que estava
em discussão. Converse com o Jairo antes de qualquer reescrita; não comece uma por
conta própria.

### Distribuição

- `.exe` sai por GitHub Actions. Artefato `CurComet-windows-x64`, ou um Release numa
  tag `v*`.
- **SmartScreen** avisa que o programa é desconhecido, porque não há assinatura
  digital. Remover o aviso exige comprar um certificado de assinatura de código.
- **`--onefile` dá ~70 MB** e alguns segundos de abertura, porque descompacta o Qt
  numa pasta temporária a cada execução. `--onedir` abre na hora, mas vira uma pasta.
- **Runtime do Visual C++:** a documentação do PyInstaller é explícita em que ele
  **não** embute o runtime do MSVC automaticamente. Se a máquina de destino não tiver
  o *Visual C++ Redistributable 2015-2022*, o `.exe` pode não abrir (erro de
  `msvcp140.dll` ou `vcruntime140.dll`). Está em quase todo Windows atualizado, mas
  **isto nunca foi verificado numa máquina limpa**. É um item aberto para a versão
  paga.
- **Qt 6.8 exige Windows 10 versão 1809 ou mais recente**, ou Windows 11
  (documentação oficial do Qt). Windows 7, 8 e 10 antigo estão fora.
- Executáveis de PyInstaller `--onefile` são caso conhecido de falso positivo em
  antivírus. Não aconteceu ainda, mas é um risco real na distribuição.

### Licenciamento — item aberto, resolver antes de vender

O PySide6 é distribuído pelo Qt Project sob **LGPL v3** e, alternativamente, sob
licença comercial. Embutir o Qt dentro de um `.exe` para distribuir tem obrigações sob
essa licença. **Não dê conselho jurídico ao Jairo** — nem você nem o Claude anterior
são advogados. Aponte para a fonte: <https://www.qt.io/licensing> e
<https://doc.qt.io/qtforpython/licenses.html>. Os links já estão no README e na janela
Sobre.

Decisão de monetização já tomada, ainda não implementada: **merchant of record**
(Lemon Squeezy, Paddle ou Gumroad, que já trazem API de chave de licença) com
**validação por servidor**. Nada disso foi codificado.

## O protótipo — `prototipo/prototipo.html`

Uma página HTML autocontida, sem dependências, que é **a especificação viva do efeito
e a bancada de ajuste**. Abra no navegador. Tudo que o CurComet faz ou vai fazer foi
desenhado e aprovado ali primeiro.

**Use o protótipo como ferramenta de trabalho com o Jairo:** é mais rápido mexer num
valor nele e ele ver o resultado na hora do que compilar o app. Quando ele aprovar um
efeito no protótipo, aí sim porte para o Qt.

Equivalências entre o protótipo e o Qt, já estabelecidas:

- Canvas `globalCompositeOperation = "lighter"` ≡ Qt `CompositionMode_Plus`.
- Canvas `"source-over"` ≡ Qt `CompositionMode_SourceOver`.
- `destination-out` (usado no holofote para abrir o buraco) não tem equivalente direto
  na pintura do overlay; no Qt sai com `CompositionMode_DestinationOut` ou com máscara.

**Desde 2026-12-03 o protótipo desenha o rastro igual ao app 2.0.1**, a pedido do
usuário: `chaikin()`, `fita()`, `cauda()` (= `Rastro._cauda`) e `bolaPonta()`
(= `Rastro._bola`) portados com os mesmos números; controle de Suavização; faixas de
Bola da ponta (0–40) e Força da reação (0–150) iguais às do app; velocidade com a mesma
média exponencial (0,25) e o mesmo teto (1500 px/s); o Halo não cresce mais com a
velocidade, como no app. A versão antiga, segmento por segmento, está no histórico do
git. **Ao mudar o desenho num dos dois, mude no outro**, senão o protótipo deixa de ser
a especificação.

Desde a mesma data o protótipo também tem tudo o que a 2.0.x tem: Rastro ligado,
Faíscas (com a física de `Faisca`), Quadros por segundo (mesmo intervalo de
`Rastro._intervalo()`; o navegador arredonda para os quadros da tela — 45/s vira 30/s,
como o app no Windows, que mediu 32/s), atalho de ligar/desligar com captura igual à do
`BotaoAtalho` (aqui só vale com a página em foco), Iniciar com o Windows (só o
controle), Sobre e Restaurar padrão mantendo o atalho. **"Copiar valores"** gera o
`PADRAO` com as chaves do app na ordem do app, inclusive `fps`, `corSistema`,
`atalhos` e `perfis`, e depois as que ainda só existem no protótipo, sob um comentário.

**Cursor próprio:** o estilo "Meu cursor do Windows" usa um `.cur` que o usuário
escolhe; fica no `localStorage` (ou só na memória, se o navegador bloquear) e vira o
cursor do quadro. O cursor que o usuário usa hoje é o esquema **MMXXv2, da raylark.com**
(`C:\WINDOWS\Cursors\MMXX\`), cujo README diz uso pessoal e proíbe redistribuir.
**Não copie esse desenho para o repositório nem para o app.** No app, o equivalente
seria ler o `.cur` instalado em tempo de execução (`HKCU\Control Panel\Cursors`,
valor `Arrow`).

Corrigido junto: o Zoom do protótipo guardava `zoomNivel` em escalas diferentes no
`PADRAO` (200) e no controle (2,0), e o botão Zoom dividia de novo por 100.

Para abrir aqui: o painel de navegador do app abre
`file:///G:/Claude/youneedtoseethisaicreation/CurComet/prototipo/prototipo.html`.
Testado assim: rastro neon, tema fogo e halo no máximo desenham, sem erro no console.
No painel a página abre como `data:` e o `localStorage` fica bloqueado: perfis salvos
e cursor próprio só duram até recarregar. Abrindo o arquivo no Chrome/Edge, persistem.

O que o protótipo tem e o app **não** tem:

- **Rastros temáticos:** neon, faíscas, fogo, bolhas, notas musicais, fumaça, spray,
  poeira.
- **Efeitos de clique esquerdo:** nenhum, faíscas, anel, estrela, poeira, fumaça,
  spray, risco de faca, marca de tiro, relâmpago, festa (confetes).
- **Estilos de cursor:** flat, contorno, duotone, relevo, neon — e as versões sem a
  "perninha" (sufixo `-s`), com degradê e sombra.
- **Modo apresentação inteiro:** holofote (com escurecer ou desfocar em volta, raio
  ajustável), zoom, caneta, marca-texto, seta, retângulo, elipse, linha, borrar, texto,
  numeração de passos, borracha, desfazer, limpar, gravar trecho em WebM.

Atalhos já definidos no protótipo (mantenha os mesmos no app): P perfil, H holofote,
C caneta, S seta, R retângulo, T texto, N passo, E elipse, M marca-texto, B borracha,
Z zoom, L limpar, G gravar, F fundo, I intervalo, Ctrl+Z desfazer, Esc sair.

## O que falta construir, e a armadilha de cada parte

Em ordem do que o Jairo pediu primeiro:

Efeitos de clique, rastros temáticos e estilos de cursor já estão no app (2.1.0). Se um
dia o polling do clique não bastar, a alternativa é o gancho `WH_MOUSE_LL`, com o
perigo de travar o mouse da máquina se a função de retorno demorar.

1. **Licenciamento.** Merchant of record + validação por servidor.

### Versão 2.9.1 (publicada em 2026-12-28) — cursor voltando ao do Windows, 2026-12-25

- Jairo viu o cursor voltar ao padrão e crescer ao mexer rápido. Causa: o **WinGlass**
  1.0.31, recurso "Achar o cursor" (`CursorFinderEnabled`, janela `GlassShellCursorFinder`).
  Ao sacudir, troca os cursores do Windows por um invisível e desenha um grande; depois
  volta ao esquema do usuário, apagando o `SetSystemCursor` do CurComet.
- Correção: `vigiar_cursor()` em `main`, a cada 500 ms, compara `assinatura_seta()` (o
  desenho; a alça não muda) com a guardada depois de aplicar e reaplica. Seta invisível
  não conta como troca, para não desenhar por cima da ampliação. Só a seta é vigiada: se
  outro programa trocar apenas os outros cursores, não é notado.
- Testado com o WinGlass real e o `main()` de verdade: 3 sacudidas, os 13 cursores lidos
  voltaram e não houve briga durante a ampliação; `SPI_SETCURSORS` de fora, volta em até
  1,2 s; ao sair fica o do Windows; estilo "Do Windows" não é mexido. Leitura: ~0,2 ms.
  Não testado: no `.exe` e com escala de tela acima de 100 %.

### Versão 2.9.0 (publicada em 2026-12-14) — pedido de 2026-12-14

- Veio da comparação com o VibeCursor (macOS), que tem sons de clique e um botão de testar.
- `somClique` (nenhum/suave/mecanico/estalo, padrão nenhum) e `somVolume`. `som_clique()`
  sintetiza o `.wav` (desenho próprio, ruído com semente fixa) em `%TEMP%`, um por tipo e
  volume, porque `PlaySound` com `SND_ASYNC` não toca da memória. `tocar_clique()` usa
  `winsound`, da biblioteca padrão. Mexer no volume gera um arquivo por valor (pequenos).
- `Rastro.testar_clique(x, y)`: o mesmo caminho do clique de verdade (efeito + som); o
  botão Testar da página Efeitos usa o centro do botão. Com o rastro desligado o efeito
  não aparece (o `tique` limpa), só o som.
- Testado (`teste_som.py`, 15 casos): duração e pico dos três sons, volume proporcional,
  som igual a cada vez, padrão sem som, tipo inválido, clique toca uma vez e sem
  explosão com "Sem efeito", Testar, prévia ao trocar, `PlaySound` de verdade sem erro.
  **Ninguém ouviu os sons ainda** nem mediu o atraso entre o clique e o som.
- Auditoria de segurança (2026-12-14, checklist de 14 controles que o Jairo mandou em PDF):
  só leitura; nada comprovado. 11 controles não se aplicam (sem servidor, contas, banco,
  pagamento nem IA) e voltam com a licença paga. Feito: ações do `build.yml` fixadas por
  SHA (comentário com a versão ao lado; para atualizar, `git ls-remote` da tag) e
  `Atualizador.baixar` recusa arquivo que não começa com `MZ` (`teste_baixar.py`).
  Aberto: o `.exe` baixado não tem assinatura; conta do GitHub tomada = atualização
  maliciosa. Só o certificado de assinatura resolve.
- `teste_270` "abre com o centro no cursor" falha quando alguém mexe o mouse durante o
  teste (ou com ele na borda): conferido em 2026-12-25, a roda abre a 1 px do cursor.

### Versão 2.8.1 — erro ao reabrir depois de atualizar (2026-12-07)

- Jairo atualizou pelo app e viu "Failed to load Python DLL ...\_MEIxxxx\python312.dll".
  Causa: o `.bat` de `trocar_e_reiniciar` herdava as variáveis `_PYI*` do `--onefile` em
  execução; o `.exe` novo se achava filho dele e procurava a pasta `_MEI` que sumiu ao
  fechar. Correção: `env` sem `_PYI*`/`_MEIPASS*` e com
  `PYINSTALLER_RESET_ENVIRONMENT=1`.
- Testado com `.exe` `--onefile` de verdade (PyInstaller 6.22.3 no venv; o workflow usa
  6.11.1): sem a correção a segunda abertura falha; com ela, a função real
  `trocar_e_reiniciar` troca o arquivo, a versão antiga fecha e a nova abre.
- A troca é feita pelo `.exe` **antigo**: quem atualiza a partir da 2.8.0 ou anterior
  ainda vê o erro uma vez. O arquivo já foi trocado; é só abrir de novo.

### Versão 2.8.0 — pedido de 2026-12-06

- **Snippets:** `Snippets` instala um `WH_KEYBOARD_LL` numa thread própria (laço
  `GetMessageW`) **só** com `snippetsLigados` e algum gatilho. O gancho só anota: ignora
  teclas injetadas (`LLKHF_INJECTED`), traduz com `ToUnicodeEx` flag 4 (não estraga o
  acento morto), zera com Ctrl ou Alt sozinhos (AltGr = os dois, conta como texto) e ao
  trocar de janela, e engole o delimitador. A troca é feita na thread do Qt pelo sinal
  `achou`: `digitar()` manda backspaces e o texto por `SendInput` com
  `KEYEVENTF_UNICODE`. `expandir_variaveis()` usa `QDateTime.toString` e `QTimeZone`.
  `MenuSnippets` é o menu com busca (atalho `snippets`, Ctrl+Shift+Space; `partir_atalho`
  agora entende Space). Snippets ficam fora dos perfis e passam pelo "Restaurar padrão".
- Atalhos registrados com `MOD_NOREPEAT` (0x4000): segurar a combinação não repete.
- **Radial:** `radialModo` (auto/pressionar/segurar). `_vigiar` lê a tecla do atalho
  (`gatilho`); no automático, soltar depois de 0,35 s executa. `radialPosicao`.
  `radialMouse` (x1/x2/duplo), lido por polling a 30 ms em `_olhar_mouse`, sem gancho de
  mouse. No duplo clique direito, um Esc enviado depois de soltar fecha o menu de
  contexto do programa. É ideia **não testada** com programas reais: se não houver menu,
  o Esc vai para o programa. A roda é empurrada para dentro da tela perto da borda.
  Página: `_opcao()` (título + descrição + controle), `_combo()`, grade de ícones
  (`_grade_icones`, `QWidgetAction`), `_redefinir_radial`. Perfis por roda e toque com
  quatro dedos ficaram de fora: o toque com quatro dedos é do Mac; no Windows, o gesto do
  touchpad pode mandar o atalho (nota na página).
- Curtir refeito (contorno → enche, mola, `_curtir()` com confete). Temas `espiral`,
  `aura`, `runas` (`RUNAS`, desenhos inventados) e cliques `esfera`, `aura`, `runas`.
- `estilo_app` ganhou `QCheckBox::indicator`: sem ele, caixa desmarcada sumia nos temas.
- **Testado** (`teste_280.py`, 44 casos): variáveis com fuso e formato, configuração
  antiga, motor de snippets com teclas simuladas (gatilho, imediato, caixa, backspace,
  troca de janela, Ctrl, AltGr), gancho real liga e desliga, segurar/auto/pressionar,
  centro da tela, borda, botão lateral, duplo clique rápido e lento, página, editor,
  menu. `digitar()` de verdade num campo do próprio app: certo em 2 de 3 execuções; na
  outra sumiram caracteres. Acho que foi o Jairo usando o PC ao mesmo tempo, mas não
  provei. Testes antigos passam (270, 250, cursores, 230, gestos, captura).
- **Não testado:** expandir digitando de verdade em outro programa (o gancho real
  ignora teclas injetadas, então não dá para simular), o menu de snippets tomando o
  foco por atalho, os botões laterais e o duplo clique com mouse real. Gancho de teclado
  pode chamar a atenção de antivírus.

### Versão 2.7.1 (vai junto na 2.8.0) — ShareX, 2026-12-06

- Verificado com o ShareX 22.5.0 do Jairo: os atalhos não coincidem (o ShareX usa
  PrintScreen com Ctrl e Shift). Na captura de região, o ShareX ignora janelas com
  `WS_EX_TOOLWINDOW` + `WS_EX_NOACTIVATE` (lido no código da tag v22.5.0,
  `WindowsRectangleList.cs`), e a camada do CurComet tem as duas marcações.
- Mas o rastro saía nas capturas: na captura GDI com CAPTUREBLT, que o ShareX usa por
  padrão, a janela em camadas aparece. Nova opção `ocultarCaptura` (padrão desligada,
  escolha do Jairo, fora dos perfis): `ocultar_de_capturas()` chama
  `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)` no rastro (em `aplicar`) e na roda
  (em `alternar`).
- Testado (`teste_captura.py`): com a opção desligada o rastro aparece na captura;
  ligada, some; a roda também fica fora; desligando, volta. Só com captura GDI. **Não
  testado:** gravação do ShareX, OBS e Teams.

### Versão 2.7.0 (publicada em 2026-12-06) — pedido de 2026-12-06

- Cliques `curtir` (joinha desenhado à mão em `joinha()`, não é o ícone do YouTube) e
  `coracoes` (`_coracoes()`, `coracao()`), que sobem balançando com atraso entre eles.
- Menu radial: `MenuRadial` (janela no topo, sem foco: `WS_EX_NOACTIVATE`, para as teclas
  enviadas irem ao programa em uso). Esc e clique fora são lidos por `GetAsyncKeyState` num
  timer de 30 ms, porque a janela não recebe teclado. `pintar_radial()` desenha a roda e
  a prévia. `contorno_neon()` faz as quatro camadas do neon. Os ícones são glifos da fonte
  Segoe Fluent Icons/MDL2 (`ICONES`, ~90, conferidos numa imagem). `ACOES_PRONTAS`
  traz as ações prontas.
- Atalho `atalhos["radial"]` (Ctrl+Shift+R) aparece só na página Radial. Chaves
  `radial*` ficam fora dos perfis; "Restaurar padrão" mantém `radialItens`.
- Teclas novas em `TECLAS`: PrintScreen, PlayPause, NextTrack, PrevTrack, Mute, VolumeUp,
  VolumeDown.
- Testado (`teste_270.py`, 19 casos): leitura de configuração antiga e inválida, ângulo →
  seção para 4/5/6, clique executa a ação certa, meio abre os ajustes, atalho fecha,
  desligado não abre. Imagens da roda e da página conferidas.
- **Não testado:** abrir pelo atalho real, as teclas chegando de verdade ao programa em
  uso (o envio de teclas em geral nunca foi testado), `calc`/`ms-settings:` por
  `os.startfile`, e a roda perto da borda da tela, que fica cortada.
- `teste_pausa.py` falhou em 2026-12-06 também na versão anterior: o Windows não deixa
  a janela de teste tomar o foco enquanto o Jairo usa outro programa. É ambiente, não
  código; ontem passou.

### Versão 2.6.0 (não publicada, vai junto na 2.7.0) — pedido de 2026-12-06

- Janela de ajustes no visual do painel do WinGlass (o Jairo mandou capturas): `QFrame#nav`
  com `QToolButton`s (ícones da fonte Segoe Fluent Icons/MDL2, desenhados em
  `aplicar_tema` na cor do texto) + `QStackedWidget` de páginas (`_pagina`: título de
  32 px e subtítulo). `QTabWidget` saiu.
- Vidro: a folha de estilo deixa os widgets transparentes; `Ajustes.paintEvent` pinta o
  fundo e 4 manchas radiais nas cores do rastro (+ laranja). Cartões (`QGroupBox`) e
  coluna em rgba. Não há desfoque de verdade (acrylic/mica do Windows): os temas
  "translúcidos" continuam com `setWindowOpacity(0.9)`. Tema "Do Windows" fica nativo.
- Duas notas da página Atalhos estavam sem quebra de linha (já era assim); corrigido.
- Testado: capturas dos 6 temas e das 4 páginas, janela Sobre, e os testes antigos.
  Não conferido: a lista aberta de um combo e o seletor de cor em cada tema.

### Versão 2.5.0 (publicada em 2026-12-04) — pedido de 2026-12-04

- `PAPEIS`: cada estilo grava 14 cursores do Windows (OCR_*), com ponto quente próprio.
  Mão de link (32649), alfinete e pessoa ficam os do Windows: o Jairo excluiu "link, pin"
  do redesenho. Espera (32514) e trabalhando (32650) são a própria seta.
- `carregando()`: compara `GetCursorInfo().hCursor` com `LoadCursorW(None, 32514/32650)`.
  Testado: a alça não muda depois de `SetSystemCursor`. O efeito só aparece carregando,
  a não ser com `fluxoSempre`. Não testado com um programa de verdade ocupado.
- Símbolos (`simbolo()`, `_selo()`) desenhados no traço das imagens de referência que o
  Jairo mandou (cursores do macOS): forma cheia + borda. `_pintar_forma` aplica o estilo.
- Direção: ar, fogo e fumaça sempre em `EIXO` (0.445, 0.897), dardo em `EIXO_DARDO`. O
  `SAIDA` da 2.4 estava errado ("vento da esquerda para a direita", disse o Jairo).
  `esteira` é o ar da 2.3.0 (contorno inteiro, contra o movimento quando anda).
- Estilos `mac-preto`, `mac-preto-s`, `linux`, `linux-claro`; `arco-iris` removido (quem
  tinha volta para "sistema").
- Testado (`teste_250.py`, 20 casos; `teste_cursores.py`, `teste_230.py` com
  `fluxoSempre`; `teste_gestos.py`): todos ok. Prancha de 17 estilos × 14 papéis
  conferida em fundo branco e azul. Não espelhado no protótipo.

### Versão 2.4.0 (publicada em 2026-12-04) — pedido de 2026-12-04

- Estilos `dardo`, `dardo-claro` (inspirados num cursor vermelho de duas faces que o
  Jairo mandou), `mac`, `mac-s`, `arco-iris`. Bico sempre em (5,3), que é o ponto quente
  gravado no `.cur`.
- `FORMAS` + `forma_cursor()`: arestas de trás (ar) e base (fogo) por formato; "windows"
  é uma medida aproximada da seta padrão (esquema de cursor maior fica fora do lugar).
- `fluxoTipo` (auto/ar/fogo), `fluxoQualquer`, `zzzTempo`. Ar sai na direção `SAIDA`
  (0.91, 0.41), como o Jairo marcou em vermelho numa imagem; em movimento, contra o
  movimento.
- Testado com imagens geradas (`teste_cursores.py`): estilos, tipo de jato por estilo,
  seta do Windows com e sem a opção, dormir em 5 s. Não espelhado no protótipo.
- Já existia: no estilo "contorno-s" a sombra aparece como enchimento cinza.

### Lista do Jairo de 2026-12-04 — feita na 2.3.0 (2026-12-04), detalhes abaixo

Estado da 2.3.0 (publicada em 2026-12-04):
- Testado com cópia do código e Qt de verdade (`teste_230.py` no scratchpad, 16 casos +
  folha de imagens conferida a olho): ar/fogo/Zzz por estilo de cursor, Zzz desliga o
  fluxo, opacidade, degradês preto-branco e personalizado, os 6 temas montam,
  comparação de versões, respostas da procura (nova, igual, sem rede) e a consulta
  real à API do GitHub. Os 24 testes de gestos continuam passando.
- **Não testado:** o download e a troca do `.exe` (`trocar_e_reiniciar`, um `.bat` que
  tenta `move` por ~30 s e reabre) — só dá para testar quando houver um release mais
  novo que o instalado. Pasta sem permissão de escrita cai em "abrir a página".
- A atualização só acha releases cujo `.exe` tenha "windows" no nome (ou qualquer
  `.exe`); o `build.yml` agora renomeia para `CurComet-<versão>-Windows.exe`.
- O cogumelo é uma amanita sem rosto, desenho próprio (não o do Mario), por causa da
  marca da Nintendo num app vendido.
- Degradê com cor escura (lightness < 70) pinta o corpo por cima (SourceOver), porque
  somar luz preta não aparece.
- Ar/fogo/Zzz deixam o timer a 30 quadros com o cursor parado (antes ficava a 20 por
  segundo sem repintar). Custo de CPU não medido.
- **Não espelhado no protótipo** (opacidade, degradês novos, penas, folhas, bolas,
  cogumelo, enfeites, temas do app).

Lista original:

1. **Transparência:** controle de opacidade do rastro.
2. **Atualização pelo app:** verificar a versão nova (API de releases do GitHub,
   `releases/latest`) e atualizar por dentro. Armadilha: um `.exe` não se substitui
   enquanto está aberto; é preciso baixar ao lado, fechar e trocar (script ou segundo
   processo). Sem assinatura de código, o `.exe` baixado volta a passar pelo SmartScreen.
3. **Cursor em repouso por mais de 30 s:** animação parecida com o emoji 💤 saindo do
   cursor.
4. **Fluxo saindo do cursor** (pode ligar e desligar), só com os cursores do app:
   - Cursores com "perninha": traços retos, pequenos e translúcidos no contorno, como
     ar passando por um foguete. Continuam mesmo com o cursor parado.
   - Cursores sem perninha: fogo de foguete decolando, na posição da perninha e no
     sentido do movimento. Também constante, mesmo parado.
   - Os dois param quando a animação 💤 (item 3) começa.
   - 4.1. Mais degradês, incluindo um do preto ao branco, e um "Personalizado…" em que
     o usuário escolhe duas cores.
5. **Rastros novos:** penas pequenas flutuando; folhas.
6. **Cliques novos:** bola de futebol batendo na parede; bola de basquete batendo na
   parede; "cogumelo vermelho do Mario pulando". Atenção: o cogumelo do Mario é
   desenho da Nintendo; num app vendido, fazer um cogumelo original (forma e
   pintas diferentes), não a cópia. Combinar com o Jairo antes.
7. **Tema do aplicativo:** além de claro e escuro, opções parcialmente translúcidas e
   botões coloridos em degradê.
8. **Reorganizar a janela de ajustes** em grupos, como o protótipo (traço, cor,
   movimento…).
9. **Nome do `.exe` com sistema e versão** no Release (hoje é só `CurComet.exe`), ex.
   `CurComet-2.2.0-Windows.exe`. Muda no `.github/workflows/build.yml`. Armadilha: se o
   item 2 for feito, a busca do arquivo no `releases/latest` tem que usar o nome novo.

O **modo apresentação** (holofote, zoom, anotações, intervalo, gravação) saiu deste
projeto: vai ser outro. O protótipo continua com essa parte, como referência.

## Itens abertos de produto

- Testar o `.exe` numa máquina limpa, sem o Visual C++ Redistributable.
- Decidir `--onefile` (70 MB, abre devagar) ou `--onedir` (abre na hora, vira pasta).
- Certificado de assinatura de código, para sumir com o SmartScreen.
- macOS e Linux. O workflow já é matriz; falta acrescentar os itens em `include`. Três
  trechos são só de Windows e degradam sem quebrar: `_atravessar_no_windows()`,
  `Atalhos` e `iniciar_com_windows()`.
