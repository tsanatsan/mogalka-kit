# Каталог

Собирается командой `python3 kit.py`. Руками не править, менять карточки.

Состояния: ✅ готов, можно брать · 📦 пока внутри игры · 🔨 в работе · 🔗 живёт в другом репозитории · 🗄 больше не развиваем

## Мир и природа

| Модуль | Что даёт | Откуда | Состояние | Версии | Кто использует |
|---|---|---|---|---|---|
| [Туман войны](modules/world/fog-of-war/README.md) | Каждый игрок видит и получает только своё | [Fogline](projects/fogline.md) | 📦 пока внутри игры | нет | нет |
| [Лес](modules/world/forest/README.md) | Густой лес, который хорошо смотрится из кабины и недорог для видеокарты | [Club Racing](projects/club-racing.md) | 🔨 в работе | нет | нет |
| [Песок](modules/world/sand/README.md) | Песчаная земля и живые следы протектора | [Club Racing](projects/club-racing.md) | 📦 пока внутри игры | нет | нет |
| [Небо, день и ночь](modules/world/sky/README.md) | Солнце, луна, звёзды, смена времени суток и цвета | [Club Racing](projects/club-racing.md) | 📦 пока внутри игры | нет | нет |
| [Рельеф и дороги](modules/world/terrain/README.md) | Карта высот, которую одинаково читают физика и картинка | [Club Racing](projects/club-racing.md) | 🔨 в работе | нет | нет |
| [Вода](modules/world/water/README.md) | Море у берега: прибой, пена, прозрачность, след от машины | [Club Racing](projects/club-racing.md) | 📦 пока внутри игры | нет | нет |

## Транспорт

| Модуль | Что даёт | Откуда | Состояние | Версии | Кто использует |
|---|---|---|---|---|---|
| [Машина](modules/vehicles/car/README.md) | Физика, подвеска, коробка передач и управление | [Club Racing](projects/club-racing.md) | 📦 пока внутри игры | нет | нет |
| [Руки водителя](modules/vehicles/driver-hands/README.md) | Руки на руле с перехватом и переключение передач рукой, вид из глаз | [Мастерская рук](projects/hands-rig.md) | ✅ готов, можно брать | base 0.1.1 | нет |
| [Капли на стекле](modules/vehicles/wet-glass/README.md) | Капли и дворники на лобовом стекле | [Club Racing](projects/club-racing.md) | 📦 пока внутри игры | нет | нет |

## Бой

| Модуль | Что даёт | Откуда | Состояние | Версии | Кто использует |
|---|---|---|---|---|---|
| [Руки с оружием](modules/combat/weapon-hands/README.md) | Две руки на любом оружии, вид из глаз: хват считается под твою модель, с двух рук и с одной | [Мастерская рук](projects/hands-rig.md) | ✅ готов, можно брать | base 0.1.0 | нет |

## Боты

| Модуль | Что даёт | Откуда | Состояние | Версии | Кто использует |
|---|---|---|---|---|---|
| [Боты для гонок](modules/ai/racing-bots/README.md) | Соперники, которые ездят по той же физике | [Club Racing](projects/club-racing.md) | 📦 пока внутри игры | нет | нет |

## Камеры

| Модуль | Что даёт | Откуда | Состояние | Версии | Кто использует |
|---|---|---|---|---|---|
| [Гоночные камеры](modules/camera/race-camera/README.md) | Виды сбоку, сзади и из кабины | [Club Racing](projects/club-racing.md) | 📦 пока внутри игры | нет | нет |

## Управление

| Модуль | Что даёт | Откуда | Состояние | Версии | Кто использует |
|---|---|---|---|---|---|
| [Управление касаниями](modules/input/touch-controls/README.md) | Мультитач и настраиваемая раскладка | [Fogline](projects/fogline.md) | 📦 пока внутри игры | нет | нет |

## Сеть

| Модуль | Что даёт | Откуда | Состояние | Версии | Кто использует |
|---|---|---|---|---|---|
| [Комната гонки](modules/net/race-room/README.md) | Общие часы, старт, состав и результаты | [Club Racing](projects/club-racing.md) | 📦 пока внутри игры | нет | нет |
| [Предсказание выстрелов](modules/net/shot-prediction/README.md) | Выстрел виден сразу, сервер проверяет попадание | [Fogline](projects/fogline.md) | 📦 пока внутри игры | нет | нет |
| [Сжатие снимков](modules/net/snapshot-codec/README.md) | Меньше трафика при частом обновлении мира | [Fogline](projects/fogline.md) | 📦 пока внутри игры | нет | нет |

## Друзья и лобби

| Модуль | Что даёт | Откуда | Состояние | Версии | Кто использует |
|---|---|---|---|---|---|
| [Друзья, группа, чат, комнаты](modules/social/hub/README.md) | Общая капсула Hub во всех играх | [Mogalka Hub](projects/hub.md) | 🔗 живёт в другом репозитории | нет | нет |

## Звук

| Модуль | Что даёт | Откуда | Состояние | Версии | Кто использует |
|---|---|---|---|---|---|
| [Звуки ударов](modules/audio/impact-sounds/README.md) | Удары и трение отдельными голосами | [Club Racing](projects/club-racing.md) | 📦 пока внутри игры | нет | нет |
| [Очередь звуков](modules/audio/sound-priority/README.md) | Важные звуки слышны даже в гуще событий | [Fogline](projects/fogline.md) | 📦 пока внутри игры | нет | нет |

## Инструменты

| Модуль | Что даёт | Откуда | Состояние | Версии | Кто использует |
|---|---|---|---|---|---|
| [Статистика с согласия](modules/tools/analytics/README.md) | Отправка событий всех игр в PostHog через лаунчер, один псевдоним, очередь с пределами, FPS и пинг | [Mogalka Hub](projects/hub.md) | ✅ готов, можно брать | base 1.0.0 | [Mogalka Hub](projects/hub.md): base 1.0.0 |
| [Мастерская рук](modules/tools/hands-rig/README.md) | Навык для Claude и расчёт, скелет, хват любого предмета, сборка рук, правила и ошибки | [Мастерская рук](projects/hands-rig.md) | ✅ готов, можно брать | base 0.1.0 | нет |

## Проекты

| Проект | Жанр | Движок | Состояние | Берёт из набора | Что родилось здесь |
|---|---|---|---|---|---|
| [Club Racing](projects/club-racing.md) | гонки | Godot 4.7.2 | выпущен | ничего | [Боты для гонок](modules/ai/racing-bots/README.md), [Звуки ударов](modules/audio/impact-sounds/README.md), [Гоночные камеры](modules/camera/race-camera/README.md), [Комната гонки](modules/net/race-room/README.md), [Машина](modules/vehicles/car/README.md), [Капли на стекле](modules/vehicles/wet-glass/README.md), [Лес](modules/world/forest/README.md), [Песок](modules/world/sand/README.md), [Небо, день и ночь](modules/world/sky/README.md), [Рельеф и дороги](modules/world/terrain/README.md), [Вода](modules/world/water/README.md) |
| [Fogline](projects/fogline.md) | шутер с туманом войны | Godot | выпущен | ничего | [Очередь звуков](modules/audio/sound-priority/README.md), [Управление касаниями](modules/input/touch-controls/README.md), [Предсказание выстрелов](modules/net/shot-prediction/README.md), [Сжатие снимков](modules/net/snapshot-codec/README.md), [Туман войны](modules/world/fog-of-war/README.md) |
| [Мастерская рук](projects/hands-rig.md) | инструмент | Godot 4.7.2 | в работе | ничего | [Руки с оружием](modules/combat/weapon-hands/README.md), [Мастерская рук](modules/tools/hands-rig/README.md), [Руки водителя](modules/vehicles/driver-hands/README.md) |
| [Mogalka Hub](projects/hub.md) | лаунчер | Electron | выпущен | analytics/base@1.0.0 | [Друзья, группа, чат, комнаты](modules/social/hub/README.md), [Статистика с согласия](modules/tools/analytics/README.md) |
