# SimpleChat 2

Серверный чат для Minecraft Java Edition. Пишите как обычно, чтобы общаться с игроками рядом, или начните сообщение с `!`, чтобы написать всему серверу.

[Modrinth](https://modrinth.com/mod/O2DN3m2D) · [GitHub Releases](https://github.com/starkio/SimpleChat/releases) · [Совместимые версии](docs/COMPATIBILITY.md) · [Настройки по умолчанию](src/main/resources/simplechat.json)

## Установка

1. Выберите JAR под версию Minecraft и загрузчик сервера (Fabric, Quilt, Forge или NeoForge).
2. Остановите сервер, положите JAR в `mods/` и запустите сервер. При обновлении замените старый JAR.
3. Измените `config/simplechat.json` и выполните `/simplechat reload`. При ошибке сохранятся последние рабочие настройки.

На выделенном сервере игрокам устанавливать мод не нужно. Для одиночной игры положите JAR в `mods/` клиента.

## Каналы

| Пример | Канал | Кто увидит сообщение | Настройка |
| --- | --- | --- | --- |
| `Привет!` | Локальный | Игроки в радиусе 100 блоков в том же измерении | `enable_local_chat` |
| `!Кто идёт в Энд?` | Глобальный | Весь сервер | `enable_global_chat` |
| `#Кто видел крепость?` | Мировой | Все игроки в вашем измерении | `enable_world_chat` |

Локальный и глобальный чаты включены по умолчанию. Чтобы писать через `#`, задайте `"enable_world_chat": true`.

## Настройки

- `default_chat` — канал без префикса. Выберите `local` (по умолчанию), `global` или `world`.
- `chat_range` — радиус локального чата в блоках.
- `nickname_click_action` — команда, которую клик по нику подставляет в строку ввода. По умолчанию `"/msg %player% "`.
- `no_players_nearby_text` — подсказка в чате, если рядом никого нет.

Чтобы отключить клик или подсказку, укажите `""` в соответствующем поле.

## Команды и права

| Действие | Право LuckPerms | По умолчанию |
| --- | --- | --- |
| Перечитать настройки — `/simplechat` или `/simplechat reload` | `simplechat.reload` | Оператор уровня 1+ |
| Очистить экран чата у всех — `/simplechat clear` | `simplechat.clear` | Оператор уровня 2+ |
| Писать в чат | `simplechat.use` | Все |
| Писать в выбранный канал | `simplechat.chat.local`, `simplechat.chat.global`, `simplechat.chat.world` | Все |

Для отправки нужны общее право и право канала. Запрет в LuckPerms действует и для операторов. После очистки старые сообщения остаются в истории клиента.

## Оформление и интеграции

Пример `local_chat_format` — `&7[Л] &f%player%&7: &f%message%`. [Цвета и теги](docs/API.md#оформление) работают в шаблонах. Сообщения игроков остаются обычным текстом.

По желанию подключите [LuckPerms, FTB Teams, PB4 Placeholder API или Vanish](docs/INTEGRATIONS.md). В [событие для мостов в Discord](docs/API.md#передача-в-discord) попадают только глобальные сообщения.

[Сборка](docs/DEVELOPMENT.md) · [API](docs/API.md) · [Обработка чата](docs/CHAT.md) · [Лицензия MIT](LICENSE)

Для сборки использован [Stonecutter Mod Template](https://github.com/rotgruengelb/stonecutter-mod-template/tree/7fcba22af750ead7c2c520e5b101454ccf239a5f) ([лицензия](.upstream/LICENSE)).
