# sims4-mousectl

Controle no Linux a iluminação RGB, a sensibilidade (CPI) e a taxa de polling do
**mouse SteelSeries «The Sims 4 Gaming Mouse»** (USB `1038:1386`): ferramenta de linha de
comando `sims4-mousectl`, painel gráfico `sims4-mouse-panel` inspirado na tela «The Sims 4 Config»
do SteelSeries Engine 3.2.6 e ícone residente na bandeja `sims4-mouse-tray`.
Sem Wine, sem software do fabricante e sem dependências Python de terceiros.

**Idiomas:** [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · [Español](README.es.md) · **Português** · [Русский](README.ru.md) · [العربية](README.ar.md)

![Sims 4 Mouse Panel](docs/images/panel-main.png)

## Recursos

* **Painel gráfico `sims4-mouse-panel`** (ou `sims4-mousectl gui`): interface web local em `127.0.0.1`,
  baseada na [página de configuração do mouse do SteelSeries Engine 3.2.6](https://techblog.steelseries.com/2014/07/28/new-in-3.2.6.html):
  * coluna **CONFIGURATIONS** (perfis: criar, trocar, excluir; salvos em
    `~/.config/sims4-mousectl/panel.json`);
  * **ACTIONS** e desenho SVG original do mouse (**B1–B5** / **LED**, visões `TOP / LEFT`);
  * clicar no LED abre o diálogo **Lighting**: seletor de cor (saturação/valor + matiz), campos R/G/B
    e hexadecimal, 9 cores recentes, brilho (baixo/médio/alto, escala por software), efeitos
    **Steady** (fixo), **Color Shift** (5 predefinições: Aurora, Ember, Ocean, Spectrum e Custom) e
    **Off**;
  * mostrador **CPI** (400 / 800 / 1200 / 1600; anel, setas ou teclas de direção) e **POLLING RATE**
    (gráfico de onda quadrada + controle deslizante de 3 posições: 125 / 250 / 500 Hz);
  * barra inferior: **CONFIGS**, **LIVE PREVIEW ON/OFF** (alterações em espera), **RECONNECT**,
    **REVERT**, **SAVE** (grava a cor atual na memória flash do mouse; REVERT restaura o último estado
    salvo).
* **Ícone de bandeja `sims4-mouse-tray`** (GTK3 + Ayatana AppIndicator): abrir o painel, linha de status
  (`Conectado · firmware 1.50` / `Dispositivo offline`), **Quick Lighting** (vermelho / verde Sims /
  azul fixos, predefinições Color Shift, LED desligado), **Start on Login** (cria
  `~/.config/autostart/sims4-mouse-tray.desktop`), **Quit** (encerra o servidor e a animação).
  Uma segunda execução reutiliza a instância existente.
* **CLI `sims4-mousectl`**: `color`, `off`, `preset` (`aurora`/`ember`/`ocean`/`spectrum`), `shift`,
  `breathe`, `rainbow`, `save`, `info`, `list`, `gui`; inclui regra udev e `install.sh`.
* **Multi-idioma**: a interface e a bandeja falam English, 简体中文, 繁體中文 e 日本語 (detecção
  automática do navegador/sistema, menu de idioma na barra de título, `?lang=pt` ou `--lang pt` para
  forçar). Os README estão disponíveis em 9 idiomas (links acima).

> O firmware do mouse só entende «cor fixa», então todas as animações são transmitidas pelo computador
> a 10 quadros por segundo (como o SteelSeries Engine no Windows) e param quando o painel/CLI é fechado
> (o LED mantém a última cor). Remapeamento de botões e macros pertencem ao driver do Windows e **não
> estão implementados** aqui (no Linux, use `input-remapper` ou outra ferramenta da camada de entrada).

## Instalação

Requisitos: Linux com `hidraw` (qualquer distribuição atual) e Python ≥ 3.10 (somente biblioteca padrão).

**Opção 1: pacote `.deb`** (baixe em [GitHub Releases](https://github.com/purplepalmdash/sim4-mousectl/releases)):

```sh
sudo apt install ./sims4-mousectl_1.4.0_all.deb
```

Instala `/usr/bin/sims4-mousectl`, `sims4-mouse-panel`, `sims4-mouse-tray`, o pacote Python
(`/usr/lib/sims4-mousectl`), a regra udev, duas entradas de menu (Sims 4 Mouse Panel / Sims 4 Mouse Tray),
o ícone e a documentação (`Recommends: python3-gi, gir1.2-ayatanaappindicator3-0.1` para a bandeja).
Desinstalar: `sudo apt remove sims4-mousectl`.

**Opção 2: a partir do código-fonte**

```sh
git clone https://github.com/purplepalmdash/sim4-mousectl.git
cd sims4-mousectl
sudo ./install.sh            # regra udev + 3 iniciadores + 2 entradas de menu e ícone
sims4-mousectl info
```

Também funciona direto do repositório: `./bin/sims4-mousectl --help`, `./bin/sims4-mouse-panel`,
`./bin/sims4-mouse-tray`. Se o mouse já estava conectado, reconecte-o uma vez. Desinstalar:
`sudo ./install.sh --uninstall`.

## Como iniciar

Após instalar, aparecem duas entradas no menu de aplicativos (procure «Sims 4»; clique com o botão
direito para fixar no dock ou na barra de tarefas):

* **Sims 4 Mouse Panel**: abre o painel no navegador e mantém um ícone residente na bandeja;
* **Sims 4 Mouse Tray**: inicia apenas o ícone na bandeja.

```sh
sims4-mouse-panel                   # painel no navegador (--tray para ícone residente)
sims4-mouse-tray                    # somente ícone na bandeja (idioma do sistema)
sims4-mouse-panel --lang pt         # forçar o idioma da interface
sims4-mousectl --help               # ajuda da CLI
```

## Exemplos de linha de comando

```sh
sims4-mousectl color '#19ff00'           # verde Sims fixo
sims4-mousectl color red --save          # salva também na memória flash
sims4-mousectl preset spectrum           # pulso arco-íris (Ctrl-C para parar)
sims4-mousectl shift red,orange,yellow --period 4 --repeat 3
sims4-mousectl breathe cyan --period 2.5 --duration 10
sims4-mousectl rainbow --period 8
sims4-mousectl off
sims4-mousectl info
```

É necessário permissão de escrita no nó hidraw do mouse. Se aparecer `permission denied`, reconecte o
mouse, execute `install.sh` (ou instale o .deb), ou rode pontualmente com `sudo`.

## Documentação

* README: [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · [Español](README.es.md) · **Português** · [Русский](README.ru.md) · [العربية](README.ar.md)
* Notas de implementação: [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md)
* Referência técnica (protocolo, threads, segurança HTTP, empacotamento): [docs/TECHNICAL.md](docs/TECHNICAL.md)
* Testes (106 testes unitários, 42 verificações de UI, 11 de hardware com usbmon): [docs/TESTING.md](docs/TESTING.md)
* Engenharia reversa do protocolo: [docs/protocol.md](docs/protocol.md)
* Lançamento e empacotamento: [docs/RELEASE.md](docs/RELEASE.md) · Histórico: [CHANGELOG.md](CHANGELOG.md) · Progresso: [PROGRESS.md](PROGRESS.md) · Contribuição: [CONTRIBUTING.md](CONTRIBUTING.md)

Verificado em hardware real (firmware 1.50): cores fixas, demonstração visual de 27 s confirmada pelo
proprietário, persistência de `--save` após reconectar, fluxo Color Shift a 100 ms, quadro `09 00` de
gravação. Taxa de 125 Hz medida em 124,4 Hz (CPI e 250/500 Hz derivados do descritor; medições
independentes pendentes). Interface em English / 简体中文 / 繁體中文 / 日本語; README em 9 idiomas.

## Limitações

* Remapeamento de botões e macros não implementados (lista ACTIONS e zonas B1–B5 apenas para
  paridade visual).
* Animações transmitidas pelo computador a 10 fps e interrompidas ao fechar; brilho é escala RGB por
  software.
* A bandeja exige um StatusNotifierWatcher (extensão AppIndicator do GNOME, KDE, etc.); sem as
  bibliotecas GTK, o painel do navegador é usado automaticamente.
* Dispositivo-alvo único: `1038:1386`.

## Licença e aviso

Projeto comunitário não oficial, sem vínculo nem endosso da SteelSeries ou da EA. «SteelSeries» e
«The Sims 4» são marcas de seus respectivos proprietários. Não são incluídos binários, firmware ou
recursos do fabricante; o desenho do mouse e o ícone são SVG originais. Licença [MIT](LICENSE).

> AI生成