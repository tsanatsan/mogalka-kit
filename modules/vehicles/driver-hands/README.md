---
title: Руки водителя
status: ready
origin: hands-rig
summary: Руки на руле с перехватом и переключение передач рукой, вид из глаз
---

# Руки водителя

Две руки с локтями и пальцами держат руль, перехватывают его и переключают передачи. Godot 4.7, GDScript, без плагинов.

## Где код сейчас

`base/`: `driver_hands.gd` (вход), `wheel_hands.gd` (перехват), `arm_rig.gd` (плечо, локоть, кисть), `hand_l.glb`, `hand_r.glb`, `hands.json` (позы пальцев). `example/`: проверка и съёмка.

## Как подключить

1. Скопировать `base/` в игру: `addons/mogalka_kit/driver-hands/`. Рядом `KIT.txt` с версией.
2. Узел `seat` поставить в центр руля, оси машины: Y вверх, -Z вперёд. Руки посчитаны для руля радиусом 185 мм с наклоном 25°. Другой наклон: `seat.rotation.x = deg_to_rad(25 - наклон)`.
3. Код:

```gdscript
const Hands := preload("res://addons/mogalka_kit/driver-hands/driver_hands.gd")
var hands = Hands.new()
# один раз, модели уже в дереве под seat
hands.setup(left, right, load("res://addons/mogalka_kit/driver-hands/hands.json").data, [-13., 193.])
# каждый кадр
hands.shift(gear)                          # какая передача сейчас включена
var shown: float = hands.update(want, dt)  # угол, на который ставить руль в кадре (плюс = по часовой)
lever.position = hands.PIVOT; lever.basis = hands.stick
```

## Настройки

| Что | Зачем |
|---|---|
| `spokes` в `setup` | углы спиц от «9» вверх, градусы: рука их обходит |
| `SEAT` | плечи выше-ниже и ближе-дальше. Задать до `setup` |
| `MAX`, `ACC` | как быстро руль крутится в кадре. На езду не влияют |
| `PIVOT`, `LEN`, `STEP`, `GATE` | рычаг: место, высота, ход, схема передач. Задать до `setup` |
| `OUT`, `MOVE`, `BACK` | время руки: к рычагу, включение, обратно |
| `look` | 0..1, пока рука на рычаге: камера может чуть опустить взгляд |
| `H.FAST` | быстрее этой скорости руки не скрещиваются, а берутся заново на своей стороне. Менять после `setup` |

## Цена

0,2 мс на кадр на процессоре (Mac M1, 26.12.2026, без окна). Видеокарту не мерили. Модели по 2,9 МБ.

## Как проверить

`bash example/run.sh ПАПКА test.gd` печатает углы запястий, скорость кистей и столкновения. `shot.gd ВЫХОД eyes|side 0 5 6` снимает кадры.

## Опыт

Лежит в [ОПЫТ.md](ОПЫТ.md). Каждая игра дописывает свой раздел.

## Материалы

| Файл | Источник | Лицензия |
|---|---|---|
| hand_l.glb, hand_r.glb | сделаны нами, навык hands-rig | своё |
| форма ладони внутри них | generic-hand, @webxr-input-profiles/assets, Copyright (c) 2019 Amazon | MIT, текст в base/LICENSE-palm_shape.txt |
