# FreeCAD-Projects

Параметричні FPV-рами (Python + build123d, з експортом у FreeCAD) і кілька корпусів, зроблених у FreeCAD вручну.

Кожна рама — окремий Python-проєкт із перевірками, тестами і готовими файлами:
DXF/STEP для різки карбону (крім Lebid — вона вся друкована), STL/3MF для друку, `.FCStd` для FreeCAD.
Деталі — у README кожної папки.

## Рами

| | Рама | Клас | База | Пропи | Головна ідея |
|---|---|---|---|---|---|
| <img src="Koral-5inch/exports/renders/hero.png" width="220"> | [**Koral 5"**](Koral-5inch/) | 5", повністю друкована | 222 мм | 5.1" | Біонічний юнібоді з PA-CF: промені-таври з вікнами-краплями, арки переходять у ніжки з TPU-наконечниками; міцність розрахована, друк без підтримок |
| <img src="Strizh-7inch/exports/renders/hero.png" width="220"> | [**Strizh 7"**](Strizh-7inch/) | 7" в обшивці, «камерний дрон» | 290 мм | 7" | Низький гранований графітовий корпус, помаранчеві рукави, світлова смуга на носі, короткі ніжки; аналоговий VTX, один «льодяник», камера 19–22 мм |
| <img src="Skat-7inch/exports/renders/hero.png" width="220"> | [**Skat 7"**](Skat-7inch/) | 7" в обшивці, «скат» | 290 мм | 7" | Гранований білий корпус з гострим ребром, рукави-«крила», чотири ніжки, бірюзові акценти; аналоговий VTX, один «льодяник», камера 19–22 мм |
| <img src="Krapla-7inch/exports/renders/hero.png" width="220"> | [**Krapla 7"**](Krapla-7inch/) | 7" в обшивці, «крапля» | 290 мм | 7" | Перлина, збільшена до 7": гладка біла «галька», жодного гвинта на виду; аналоговий VTX, один «льодяник», камера 19–22 мм |
| <img src="Perlyna-5inch/exports/renders/hero.png" width="220"> | [**Perlyna 5"**](Perlyna-5inch/) | 5" у суцільній обшивці, під конкретне залізо | 235 мм | 5.1" | Наступниця Гальки під SpeedyBee 30.5, Rush Tank Max Solo, Foxeer Cat 3 і конденсатор; SMA і трубки RX у хвості, жодного гвинта на виду |
| <img src="Galka-5inch/exports/renders/hero.png" width="220"> | [**Galka 5"**](Galka-5inch/) | 5" у суцільній обшивці | 225 мм | 5.1" | Карбоновий каркас, повністю вдягнутий у друковану «гальку»: одна лінія роз'єму, дека врівень, усе друкується без підтримок |
| <img src="Lebid-3.5inch/exports/renders/hero.png" width="220"> | [**Lebid 3.5"**](Lebid-3.5inch/) | 3.5", повністю друкована | 161.8 мм, широкий X | 3.5" | Юнібоді з PA-CF: вигнуті промені-ферми рівної міцності, кокон-канопі друкується без підтримок, батарея знизу |
| <img src="Bolid-5inch/exports/renders/hero.png" width="220"> | [**Bolid 5"**](Bolid-5inch/) | 5" фрістайл у стилі суперкара | 214 мм | 5.1" | Звужені промені рівної міцності, білий кузов без видимих гвинтів, антикрило-щогла антен |
| <img src="Vektor-7.5inch/exports/renders/hero.png" width="220"> | [**Vektor 7.5"**](Vektor-7.5inch/) | 7.5" лонг-рейндж | 320 мм | 7.5" | Промені — коробчаті балки з двох карбонових обшивок і стінок; хвостова щогла під VTX і 2 RX-антени |
| <img src="Tigerbeetle-7inch/exports/renders/hero.png" width="220"> | [**Tiger Beetle 7"**](Tigerbeetle-7inch/) | 7", відтворена зі сканів | 304.2 мм | 7" | Контури з обводки на аркушах A4, накладання на скани, 5 варіантів бокових панелей |
| <img src="Tigerbee/exports/renders/hero.png" width="220"> | [**Tigerbee 5"**](Tigerbee/) | 5" фрістайл, стиль Tiger Beetle | 225 мм | 5.1" | Нова рама на мотивах Tiger Beetle |
| <img src="Tigerbeetle%20V2/exports/renders/hero.png" width="220"> | [**Tigerbeetle V2 6" HD**](Tigerbeetle%20V2/) | 6" під цифрове відео | 265 мм | 6" | Високий задній відсік під цифровий VTX, 20 мм HD-камера |
| <img src="Tigerbee%207inch/exports/renders/hero.png" width="220"> | [**Tigerbee 7" LR**](Tigerbee%207inch/) | 7" далекий політ | 315 мм | 7" | Товсті промені в сендвічі, справжній X, GPS подалі від VTX |
| <img src="Sfera-7inch/exports/renders/hero.png" width="220"> | [**Sfera 7"**](Sfera-7inch/) | 7" вантажна | 354 мм | 7" | Круглий корпус-барабан, вантаж під черевом, бампер по колу, кріплення Pi Zero / Radxa |
| <img src="Zvir-7inch/exports/renders/hero.png" width="220"> | [**Zvir 7"**](Zvir-7inch/) | 7" носій комп'ютерного зору | 328 мм | 7" | Відсік під SBC, сервотурель камери від горизонту до надиру |
| <img src="Strila-5inch/exports/renders/hero.png" width="220"> | [**Strila 5"**](Strila-5inch/) | 5", розрахована | 225 мм | 5.1" | Прямі лінії, розміри променів із розрахунку |
| <img src="Shershen-5inch/exports/renders/hero.png" width="220"> | [**Shershen 5"**](Shershen-5inch/) | 5", стильна версія Zhalo | 225 мм | 5.1" | Ті самі точки кріплення, що й Zhalo, новий вигляд |
| <img src="Zhalo-5inch/exports/renders/hero.png" width="220"> | [**Zhalo 5"**](Zhalo-5inch/) | 5" у «бджолиному» стилі | 225 мм | 5.1" | Перша рама репо: SpeedyBee F405, аналоговий VTX, TPU-аксесуари |

## Галерея

### Koral 5" — повністю друкована 5", біонічний стиль

[README](Koral-5inch/README.md) · [повна галерея](Koral-5inch/exports/GALLERY.md)

<img src="Koral-5inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Koral-5inch/exports/renders/frame.png" width="240"><br><sub>Рама без електроніки</sub></td>
<td align="center"><img src="Koral-5inch/exports/renders/frame_low.png" width="240"><br><sub>Арки й ніжки збоку</sub></td>
<td align="center"><img src="Koral-5inch/exports/renders/print_plate.png" width="240"><br><sub>На столі принтера</sub></td>
</tr></table>

### Strizh 7" — 7" у стилі камерного дрона

[README](Strizh-7inch/README.md) · [повна галерея](Strizh-7inch/exports/GALLERY.md)

<img src="Strizh-7inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Strizh-7inch/exports/renders/light_bar.png" width="240"><br><sub>Світлова смуга на носі</sub></td>
<td align="center"><img src="Strizh-7inch/exports/renders/xray.png" width="240"><br><sub>Каркас крізь обшивку</sub></td>
<td align="center"><img src="Strizh-7inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана</sub></td>
</tr></table>

### Skat 7" — 7" «скат» на ніжках

[README](Skat-7inch/README.md) · [повна галерея](Skat-7inch/exports/GALLERY.md)

<img src="Skat-7inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Skat-7inch/exports/renders/tail.png" width="240"><br><sub>Хвіст: SMA і «льодяник»</sub></td>
<td align="center"><img src="Skat-7inch/exports/renders/xray.png" width="240"><br><sub>Каркас крізь обшивку</sub></td>
<td align="center"><img src="Skat-7inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана</sub></td>
</tr></table>

### Krapla 7" — 7" «крапля»

[README](Krapla-7inch/README.md) · [повна галерея](Krapla-7inch/exports/GALLERY.md)

<img src="Krapla-7inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Krapla-7inch/exports/renders/tail.png" width="240"><br><sub>Хвіст: SMA і «льодяник»</sub></td>
<td align="center"><img src="Krapla-7inch/exports/renders/xray.png" width="240"><br><sub>Каркас крізь обшивку</sub></td>
<td align="center"><img src="Krapla-7inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана</sub></td>
</tr></table>

### Perlyna 5" — 5" у суцільній обшивці, під конкретне залізо

[README](Perlyna-5inch/README.md) · [повна галерея](Perlyna-5inch/exports/GALLERY.md)

<img src="Perlyna-5inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Perlyna-5inch/exports/renders/tail.png" width="240"><br><sub>Хвіст: SMA, антени RX, решітка</sub></td>
<td align="center"><img src="Perlyna-5inch/exports/renders/xray.png" width="240"><br><sub>Каркас крізь обшивку</sub></td>
<td align="center"><img src="Perlyna-5inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана</sub></td>
</tr></table>

### Galka 5" — 5" у суцільній обшивці

[README](Galka-5inch/README.md) · [повна галерея](Galka-5inch/exports/GALLERY.md)

<img src="Galka-5inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Galka-5inch/exports/renders/skin.png" width="240"><br><sub>Обшивка</sub></td>
<td align="center"><img src="Galka-5inch/exports/renders/xray.png" width="240"><br><sub>Каркас крізь обшивку</sub></td>
<td align="center"><img src="Galka-5inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана</sub></td>
</tr></table>

### Lebid 3.5" — повністю друкована 3.5"

[README](Lebid-3.5inch/README.md) · [повна галерея](Lebid-3.5inch/exports/GALLERY.md)

<img src="Lebid-3.5inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Lebid-3.5inch/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Lebid-3.5inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Lebid-3.5inch/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

### Bolid 5" — 5" фрістайл у стилі суперкара

[README](Bolid-5inch/README.md) · [повна галерея](Bolid-5inch/exports/GALLERY.md)

<img src="Bolid-5inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Bolid-5inch/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Bolid-5inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Bolid-5inch/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

### Vektor 7.5" — 7.5" лонг-рейндж

[README](Vektor-7.5inch/README.md) · [повна галерея](Vektor-7.5inch/exports/GALLERY.md)

<img src="Vektor-7.5inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Vektor-7.5inch/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Vektor-7.5inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Vektor-7.5inch/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

### Tiger Beetle 7" — 7", відтворена зі сканів

[README](Tigerbeetle-7inch/README.md) · [повна галерея](Tigerbeetle-7inch/exports/GALLERY.md)

<img src="Tigerbeetle-7inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Tigerbeetle-7inch/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Tigerbeetle-7inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Tigerbeetle-7inch/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

### Tigerbee 5" — 5" фрістайл, стиль Tiger Beetle

[README](Tigerbee/README.md) · [повна галерея](Tigerbee/exports/GALLERY.md)

<img src="Tigerbee/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Tigerbee/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Tigerbee/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Tigerbee/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

### Tigerbeetle V2 6" HD — 6" під цифрове відео

[README](Tigerbeetle%20V2/README.md) · [повна галерея](Tigerbeetle%20V2/exports/GALLERY.md)

<img src="Tigerbeetle%20V2/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Tigerbeetle%20V2/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Tigerbeetle%20V2/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Tigerbeetle%20V2/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

### Tigerbee 7" LR — 7" далекий політ

[README](Tigerbee%207inch/README.md) · [повна галерея](Tigerbee%207inch/exports/GALLERY.md)

<img src="Tigerbee%207inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Tigerbee%207inch/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Tigerbee%207inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Tigerbee%207inch/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

### Sfera 7" — 7" вантажна

[README](Sfera-7inch/README.md) · [повна галерея](Sfera-7inch/exports/GALLERY.md)

<img src="Sfera-7inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Sfera-7inch/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Sfera-7inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Sfera-7inch/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

### Zvir 7" — 7" носій комп'ютерного зору

[README](Zvir-7inch/README.md) · [повна галерея](Zvir-7inch/exports/GALLERY.md)

<img src="Zvir-7inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Zvir-7inch/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Zvir-7inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Zvir-7inch/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

### Strila 5" — 5", розрахована

[README](Strila-5inch/README.md) · [повна галерея](Strila-5inch/exports/GALLERY.md)

<img src="Strila-5inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Strila-5inch/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Strila-5inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Strila-5inch/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

### Shershen 5" — 5", стильна версія Zhalo

[README](Shershen-5inch/README.md) · [повна галерея](Shershen-5inch/exports/GALLERY.md)

<img src="Shershen-5inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Shershen-5inch/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Shershen-5inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Shershen-5inch/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

### Zhalo 5" — 5" у «бджолиному» стилі

[README](Zhalo-5inch/README.md) · [повна галерея](Zhalo-5inch/exports/GALLERY.md)

<img src="Zhalo-5inch/exports/renders/hero.png" width="720">

<table><tr>
<td align="center"><img src="Zhalo-5inch/exports/renders/complete_top.png" width="240"><br><sub>Зверху</sub></td>
<td align="center"><img src="Zhalo-5inch/exports/renders/frame_exploded.png" width="240"><br><sub>Розібрана рама</sub></td>
<td align="center"><img src="Zhalo-5inch/exports/renders/accessories.png" width="240"><br><sub>Друковані деталі</sub></td>
</tr></table>

## Інші проєкти (FreeCAD)

Корпуси й тримачі, змодельовані у FreeCAD вручну; рендерів для них немає.

| Папка | Що всередині |
|---|---|
| [ENTEL](ENTEL/) | `ENTEL.FCStd`, плити у STL/3MF |
| [ESP32-PrinterCamera](ESP32-PrinterCamera/) | корпус камери ESP32 для принтера, STL |
| [Raspberry-Pi-Zero-Webcam](Raspberry-Pi-Zero-Webcam/) | корпус вебкамери на Pi Zero, деталі у 3MF |
| [PDB-Cover](PDB-Cover/) | кришка плати розподілу живлення |
| [Ubiquity-Holders](Ubiquity-Holders/) | тримачі |
| [Scratch](Scratch/) | чернетки |

## Як перебудувати раму

Приклад для Bolid; назва команди кожної рами — у `[project.scripts]` її `pyproject.toml`.

```
cd Bolid-5inch
uv sync
uv run bolid check
uv run pytest
xvfb-run -a uv run bolid render
```
