# Cometa

Rastro luminoso que acompanha o cursor do mouse. Um arquivo Python, sem licença, sem ativação.

## Como ter o .exe

Suba este diretório para um repositório no GitHub. Depois, em **Actions → build → Run workflow**.
Quando terminar, o `.exe` está em **Artifacts**, como `Cometa-windows-x64`.

Para gerar um download com link fixo, crie uma tag:

```
git tag v1.0.0 && git push --tags
```

O workflow anexa o binário a um Release.

## Como rodar sem compilar nada

Precisa de Python 3.10 ou mais novo instalado:

```
pip install PySide6
pythonw cometa.py
```

`pythonw` em vez de `python` evita a janela preta de console atrás do programa.

## Duas coisas que vão acontecer na primeira execução do .exe

**O Windows vai avisar que o programa é desconhecido.** O SmartScreen bloqueia qualquer
executável sem assinatura digital, e assinar custa um certificado anual. Clique em
*Mais informações → Executar assim mesmo*. Se quiser remover o aviso para outras pessoas,
aí sim é preciso comprar um certificado de assinatura de código.

**O arquivo vai ter uns 70 MB e demorar alguns segundos para abrir.** O `--onefile` embute
o Qt inteiro e descompacta numa pasta temporária a cada execução. Trocando para
`--onedir` no workflow, o programa abre instantaneamente, mas vira uma pasta com muitos
arquivos em vez de um só.

## Depois: macOS e Linux

O workflow já está escrito como matriz. Para acrescentar as outras plataformas, some os
itens na lista `include` do `build.yml`:

```yaml
          - os: macos-latest
            nome: Cometa-macos
            artefato: dist/Cometa.app
          - os: ubuntu-latest
            nome: Cometa-linux
            artefato: dist/Cometa
```

O código Python já é portátil, com uma ressalva: o trecho que torna a janela atravessável
pelo clique (`_atravessar_no_windows`) só roda no Windows. No macOS e no Linux o Qt costuma
resolver isso sozinho com `WindowTransparentForInput`, mas é o primeiro ponto a testar.

## O que ficou de fora

Iniciar junto com o Windows, atalho global de teclado e gestos. São acréscimos pequenos,
nenhum deles necessário para o rastro funcionar.
