# sims4-mousectl

Управление в Linux RGB-подсветкой, чувствительностью (CPI) и частотой опроса
**мыши SteelSeries «The Sims 4 Gaming Mouse»** (USB `1038:1386`): утилита командной строки
`sims4-mousectl`, графическая панель `sims4-mouse-panel` в духе экрана «The Sims 4 Config» из
SteelSeries Engine 3.2.6 и постоянный значок в системном трее `sims4-mouse-tray`.
Без Wine, без фирменного ПО и без сторонних библиотек Python.

**Языки:** [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · **Русский** · [العربية](README.ar.md)

![Sims 4 Mouse Panel](docs/images/panel-main.png)

## Возможности

* **Графическая панель `sims4-mouse-panel`** (или `sims4-mousectl gui`) — локальный веб-интерфейс на
  `127.0.0.1`, повторяющий [страницу настройки мыши из SteelSeries Engine 3.2.6](https://techblog.steelseries.com/2014/07/28/new-in-3.2.6.html):
  * слева **CONFIGURATIONS** (профили: создать, переключить, удалить; хранятся в
    `~/.config/sims4-mousectl/panel.json`);
  * **ACTIONS** и оригинальный SVG-рисунок мыши (**B1–B5** / **LED**, виды `TOP / LEFT`);
  * по клику на LED открывается окно **Lighting**: палитра (насыщенность/яркость + оттенок), поля
    R/G/B и HEX, 9 последних цветов, яркость (низкая/средняя/высокая, программное масштабирование),
    эффекты **Steady** (постоянный), **Color Shift** (5 пресетов: Aurora, Ember, Ocean, Spectrum и
    Custom) и **Off**;
  * справа циферблат **CPI** (400 / 800 / 1200 / 1600 — кольцо, стрелки или клавиши-стрелки) и
    **POLLING RATE** (график меандра + ползунок на 3 положения: 125 / 250 / 500 Гц);
  * нижняя панель: **CONFIGS**, **LIVE PREVIEW ON/OFF** (изменения откладываются до SAVE),
    **RECONNECT**, **REVERT**, **SAVE** (запись текущего цвета во флеш-память мыши; REVERT
    возвращает последнее сохранённое состояние).
* **Значок в трее `sims4-mouse-tray`** (GTK3 + Ayatana AppIndicator): открыть панель, строка
  состояния (`Подключено · прошивка 1.50` / `Устройство недоступно`), **Quick Lighting** (красный /
  Sims-зелёный / синий постоянный свет, пресеты Color Shift, выключение подсветки), **Start on Login**
  (создаёт `~/.config/autostart/sims4-mouse-tray.desktop`), **Quit** (останавливает сервер и
  анимацию). Повторный запуск использует уже работающий экземпляр.
* **CLI `sims4-mousectl`**: `color`, `off`, `preset` (`aurora`/`ember`/`ocean`/`spectrum`), `shift`,
  `breathe`, `rainbow`, `save`, `info`, `list`, `gui`; в комплекте правило udev и `install.sh`.
* **Многоязычность**: интерфейс и трей поддерживают English, 简体中文, 繁體中文 и 日本語
  (автоопределение по браузеру/системе, переключатель языка в заголовке окна, `?lang=ru` или
  `--lang ru` для принудительного выбора). README переведён на 9 языков (ссылки выше).

> Прошивка мыши умеет только «постоянный цвет», поэтому все анимации передаются с компьютера с
> частотой 10 кадров/с (так же, как SteelSeries Engine в Windows) и останавливаются при закрытии
> панели/CLI (светодиод остаётся на последнем цвете). Переназначение кнопок и макросы — функция
> драйвера Windows и здесь **не реализованы** (в Linux используйте `input-remapper` и аналоги).

## Установка

Требования: Linux с `hidraw` (любой современный дистрибутив) и Python ≥ 3.10 (только стандартная библиотека).

**Вариант 1: пакет `.deb`** (скачайте со страницы [GitHub Releases](https://github.com/purplepalmdash/sim4-mousectl/releases)):

```sh
sudo apt install ./sims4-mousectl_1.4.0_all.deb
```

Пакет устанавливает `/usr/bin/sims4-mousectl`, `sims4-mouse-panel`, `sims4-mouse-tray`, модуль Python
(`/usr/lib/sims4-mousectl`), правило udev, два пункта меню (Sims 4 Mouse Panel / Sims 4 Mouse Tray),
значок и документацию (`Recommends: python3-gi, gir1.2-ayatanaappindicator3-0.1` для трея).
Удаление: `sudo apt remove sims4-mousectl`.

**Вариант 2: из исходников**

```sh
git clone https://github.com/purplepalmdash/sim4-mousectl.git
cd sims4-mousectl
sudo ./install.sh            # правило udev + 3 лаунчера + 2 пункта меню и значок
sims4-mousectl info
```

Можно запускать и прямо из репозитория: `./bin/sims4-mousectl --help`, `./bin/sims4-mouse-panel`,
`./bin/sims4-mouse-tray`. Если мышь уже подключена, переподключите её один раз. Удаление:
`sudo ./install.sh --uninstall`.

## Как запустить

После установки в меню приложений появляются два пункта (поиск по «Sims 4»; правый клик —
закрепить на панели задач):

* **Sims 4 Mouse Panel**: открывает панель в браузере и оставляет значок в трее;
* **Sims 4 Mouse Tray**: запускает только значок в трее.

```sh
sims4-mouse-panel                   # панель в браузере (--tray — значок в трее)
sims4-mouse-tray                    # только значок в трее (язык системы)
sims4-mouse-panel --lang ru         # принудительно выбрать язык интерфейса
sims4-mousectl --help               # справка CLI
```

## Примеры команд

```sh
sims4-mousectl color '#19ff00'           # постоянный Sims-зелёный
sims4-mousectl color red --save          # записать также во флеш-память
sims4-mousectl preset spectrum           # радужная пульсация (Ctrl-C — остановить)
sims4-mousectl shift red,orange,yellow --period 4 --repeat 3
sims4-mousectl breathe cyan --period 2.5 --duration 10
sims4-mousectl rainbow --period 8
sims4-mousectl off
sims4-mousectl info
```

Нужен доступ на запись к узлу hidraw мыши. Если возникает `permission denied`, переподключите мышь,
выполните `install.sh` (или установите .deb) либо разово запустите через `sudo`.

## Документация

* README: [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · **Русский** · [العربية](README.ar.md)
* Заметки о реализации: [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md)
* Технический справочник (протокол, потоки, безопасность HTTP, упаковка): [docs/TECHNICAL.md](docs/TECHNICAL.md)
* Тестирование (106 модульных теста, 42 проверки UI, 11 аппаратных проверок usbmon): [docs/TESTING.md](docs/TESTING.md)
* Обратная разработка протокола: [docs/protocol.md](docs/protocol.md)
* Выпуск и упаковка: [docs/RELEASE.md](docs/RELEASE.md) · История изменений: [CHANGELOG.md](CHANGELOG.md) · Прогресс: [PROGRESS.md](PROGRESS.md) · Участие: [CONTRIBUTING.md](CONTRIBUTING.md)

Проверено на реальном устройстве (прошивка 1.50): постоянные цвета, 27-секундная демонстрация
эффектов подтверждена владельцем, сохранение `--save` после переподключения, поток Color Shift с
шагом 100 мс, кадр `09 00` записи во флеш. Частота 125 Гц измерена как 124,4 Гц (CPI и 250/500 Гц
выведены из дескриптора; независимые измерения — в планах). Интерфейс: English / 简体中文 / 繁體中文 /
日本語; README на 9 языках.

## Ограничения

* Переназначение кнопок и макросы не реализованы (ACTIONS и B1–B5 — только визуальное соответствие).
* Анимации передаются с компьютера с частотой 10 кадр/с и останавливаются при закрытии; яркость —
  программное масштабирование RGB.
* Трею нужен StatusNotifierWatcher (расширение AppIndicator в GNOME, KDE и т. п.); при отсутствии
  библиотек GTK автоматически используется браузерная панель.
* Поддерживается только модель `1038:1386`.

## Лицензия и отказ от ответственности

Неофициальный общественный проект, не связанный со SteelSeries или EA и не одобренный ими.
«SteelSeries» и «The Sims 4» — товарные знаки их владельцев. Бинарные файлы, прошивки и элементы
интерфейса производителя не включены; рисунок мыши и значок — оригинальные SVG. Лицензия [MIT](LICENSE).

> AI生成