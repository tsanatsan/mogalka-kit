---
title: Руки с оружием
status: ready
origin: hands-rig
summary: Две руки на любом оружии, вид из глаз: хват считается под твою модель, с двух рук и с одной
---

# Руки с оружием

Модель оружия даёт игра. Здесь руки, расчёт хвата под неё и движение в Godot 4.7. Самого оружия в модуле нет.

## Где код сейчас

`base/`: `weapon_hands.gd` (вход), `gun_hands.gd` (дорожки действий), `arm_rig.gd` (плечо, локоть, кисть), `hand_l.glb`, `hand_r.glb`, `hands.json`. Расчёт хвата живёт в модуле [hands-rig](../../tools/hands-rig/README.md), папка `base/examples/guns`.

## Как подключить

1. Скопировать `base/` в игру: `addons/mogalka_kit/weapon-hands/`, рядом `KIT.txt` с версией.
2. На каждое оружие написать маленький `ствол.json`:

```json
{"name": "pistol", "glb": "/путь/pistol.glb", "forward": "-z", "up": "+y", "scale": 1.0, "kind": "pistol"}
```

`kind`: `pistol` (левая поверх правой) или `long` (левая под цевьём). `forward` и `up`: куда в файле смотрят ствол и верх.

3. Посчитать хват, две-три минуты на оружие. Нужны Python с numpy, scipy и Pillow. Blender не нужен.

```bash
export WORK=/рабочая/папка PY=python3
bash hands-rig/base/examples/guns/anyhold.sh ствол.json
$PY hands-rig/base/examples/guns/pack.py pistol pistol_grip.json
```

4. Открыть `$WORK/g/pistol/bok.png`: красная точка на передней стороне спуска, оранжевая линия посередине рукояти. Если нет, вписать `"trigger":[y,z]`, `"grip":[[y,z],[y,z]]`, для длинного `"fore":y` с этой картинки и повторить.
5. В игре:

```gdscript
var arms = preload("res://addons/mogalka_kit/weapon-hands/weapon_hands.gd").new()
arms.setup(camera, gun_scene.instantiate(), "res://weapons/pistol_grip.json")        # четвёртый параметр true: с одной руки
arms.update(delta)      # каждый кадр
arms.kick()             # выстрел
arms.play("reload")     # если перезарядка посчитана
```

## Перезарядка

Готова для пистолетов с магазином в рукояти. Затвор и магазин должны быть отдельными узлами без скелета. В `ствол.json` добавить `"nodes":{"slide":"имя узла","mag":"имя узла"}`, а `"button":[y,z]` научит большой палец жать кнопку магазина. Действия: `fire`, `last` (последний патрон), `reload`, `tactical`.

Автоматы, дробовики и револьверы: пока хват и отдача. Дорожки перезарядки пишутся в `act.py` по образцу, порядок движений лежит в `references/weapons.md` навыка.

## Настройки

| Что | Зачем |
|---|---|
| `bob` | покачивание от шага и поворота, задаёт игра |
| `trigger` | 0..1 палец на спуске, меньше нуля палец вытянут вдоль рамки |
| `tune` в `ствол.json` | поправить хват: `{"R":{"roll":10},"L":{"target":[-13,92,51]}}`, мм от оси рукояти |
| `act.cams.eyes`, `act.kick` в файле хвата | где глаза, какая отдача |

## Цена

Расчёт хвата: 2–3 минуты на оружие, один раз (Mac M1, 27.12.2026). Время кадра не мерили.

## Как проверить

`bash example/run.sh ПАПКА shot.gd ВЫХОД ствол.glb хват.json eyes` снимает кадр. Виды: `eyes`, `left`, `right`, `under`; слово `one` в конце даёт хват одной рукой. `arms.gd` печатает сгиб и скрутку локтей.

## Опыт

В [ОПЫТ.md](ОПЫТ.md). Каждая игра дописывает свой раздел.

## Материалы

| Файл | Источник | Лицензия |
|---|---|---|
| hand_l.glb, hand_r.glb | сделаны нами, модуль hands-rig | своё |
| форма ладони внутри них | generic-hand, @webxr-input-profiles/assets, Copyright (c) 2019 Amazon | MIT, текст в base/LICENSE-palm_shape.txt |
