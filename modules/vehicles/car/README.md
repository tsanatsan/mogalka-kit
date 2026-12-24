---
title: Машина
status: in-game
origin: club-racing
summary: Физика, подвеска, коробка передач и управление
---

# Машина

Физика, подвеска, коробка передач и управление.

## Где код сейчас

[drive.gd](https://github.com/tsanatsan/mogalka-club-racing/blob/main/game/drive.gd), [suspension.gd](https://github.com/tsanatsan/mogalka-club-racing/blob/main/game/suspension.gd), [gearbox.gd](https://github.com/tsanatsan/mogalka-club-racing/blob/main/game/gearbox.gd), [setup.gd](https://github.com/tsanatsan/mogalka-club-racing/blob/main/game/setup.gd)

## Что учесть при переносе

Физика знает рельеф и трассы игры. Нужно отделить машину от земли. Проверки: [handling.gd](https://github.com/tsanatsan/mogalka-club-racing/blob/main/tests/handling.gd), [drift.gd](https://github.com/tsanatsan/mogalka-club-racing/blob/main/tests/drift.gd), [suspension.gd](https://github.com/tsanatsan/mogalka-club-racing/blob/main/tests/suspension.gd)
