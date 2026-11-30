import json
import logging
from pathlib import Path
import re
from shutil import copyfile
from zipfile import ZIP_DEFLATED, ZipFile

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject

logging.disable(logging.CRITICAL)
PROJECT=Path.cwd()
BASE=PROJECT/"КД_Рыботех"
manifest=json.loads((BASE/"Исходники"/"Листы.json").read_text(encoding="utf-8"))
assert len(manifest)==26
PDF="Конструкторская_документация_ID_.pdf"
MODEL="Модель_ID_.step"
VIDEO="Видео.mp4"

GUIDE="""# Комплект проекта «Рыботех». Ревизия 03

[Открыть сборку на раме](КОМПАС/Модель/Захват%20на%20раме.a3d). Файлы деталей М3D лежат рядом со сборкой. При переносе копируйте папку «Модель» целиком.

В [чертежах](КОМПАС/Чертежи) есть сборочный лист, лист узлов, монтажный чертёж и листы деталей. [Спецификация](КОМПАС/ВРС.01.00.000%20Спецификация.spw) задаёт номера позиций этой редакции. [Пояснительная записка](КОМПАС/ВРС.01.00.000%20Пояснительная%20записка.kdw) содержит исходные данные, устройство, расчёты и порядок проверок. Виды в чертежах редактируются как векторные объекты КОМПАС. При изменении геометрии сборки их нужно обновить.

## Крепёж

[Отдельные модели крепежа STEP](Крепёж) разложены по позициям новой спецификации.

| Поз. | Кол. | Назначение |
|---:|---:|---|
| 22 | 4 | М2×5 держат крышки ходовых гаек. |
| 23 | 2 | М3×5 держат фланец двигателя. |
| 24 | 4 | М3×8 крепят подхваты. Подвод ключа снаружи, по оси X. |
| 25 | 4 | М3×10 держат торцевые опоры на балке. |
| 26 | 4 | М3×16 соединяют губки с каретками. Подвод ключа снизу. |
| 27 | 4 | Потайные М4×10 соединяют балку и переходник. |
| 28 | 4 | М5×16 крепят переходник к штатной плите ТНПА. |
| 29 | 1 | Установочный М3×3 фиксирует ведущий шкив. |
| 32 | 1 | Гайка М6 задаёт поджатие пружины муфты. |

Установите гайки в каретки и заверните винты крышек. Закрепите губки на каретках винтами с заходом снизу, подхваты закрепите с наружных боковых граней. Балку соедините с переходником до установки направляющих. На винт от бурта последовательно ставятся детали 18, 36, 19, 34 и 32. Ведущий шкив закрепите до установки ремня. Подведите модуль снизу, вставьте М5×16 сверху через штатную плиту и вверните в переходник.

## Модели для работы и сдачи

Чистый просвет губок 60 мм. Расчёт комплектуется проверкой цилиндра в двух положениях и стыковки у стены. Минимальный геометрический вылет порта 40,6 мм, модель проверена на 45 мм.

В сдаваемом STEP размещены раскрытый захват, ответная плита 8 мм и восемь запретных зон. Блоки плавучести и их размещение показаны в отдельной монтажной модели. Отдельные файлы КОМПАС, рабочие STEP и листы проверки нужны для редактирования. В архив для Контеста входят один STEP AP214, один PDF и один MP4.

Размеры и расчёты опираются на цифровую модель. Перед изготовлением нужно назначить посадку и осевую фиксацию направляющих, уточнить сбеги резьбы ходового винта и проверить настройку муфты в воде.
"""


def cmap(chars):
    result=[
        "/CIDInit /ProcSet findresource begin","12 dict begin","begincmap",
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
        "/CMapName /Kompas-UTF8-UCS def","/CMapType 2 def","7 begincodespacerange",
        "<00> <7F>","<C280> <DFBF>","<E0A080> <E0BFBF>","<E18080> <EFBFBF>",
        "<F0908080> <F0BFBFBF>","<F1808080> <F3BFBFBF>","<F4808080> <F48FBFBF>",
        "endcodespacerange",
    ]
    for start in range(0,len(chars),95):
        block=chars[start:start+95]
        result.append(f"{len(block)} beginbfchar")
        for char in block:
            source=char.encode("utf-8").hex().upper()
            target=char.encode("utf-16-be").hex().upper()
            result.append(f"<{source}> <{target}>")
        result.append("endbfchar")
    result.extend(("endcmap","CMapName currentdict /CMap defineresource pop","end","end"))
    return ("\n".join(result)+"\n").encode("ascii")


readers=[PdfReader(BASE/doc["pdf"]) for doc in manifest]
w=PdfWriter()
for reader in readers:
    for page in reader.pages:
        w.add_page(page)
chars=set(chr(i) for i in range(32,127))
for page in w.pages:
    stream=page.get_contents().get_data()
    for raw in re.findall(rb"<([A-Fa-f0-9]+)>\s*Tj",stream):
        try:
            chars.update(bytes.fromhex(raw.decode("ascii")).decode("utf-8"))
        except (ValueError,UnicodeDecodeError):
            continue
m=DecodedStreamObject()
m.set_data(cmap(sorted(chars)))
unicode_map=w._add_object(m.flate_encode())
changed=set()
for page in w.pages:
    fonts=page["/Resources"].get("/Font")
    if not fonts:continue
    for obj in fonts.get_object().values():
        font=obj.get_object()
        enc=font.get("/Encoding")
        if not enc:
            continue
        enc=enc.get_object()
        if getattr(enc,"get",lambda _:None)("/CMapName")!="/Modern-UTF8-H":
            continue
        if id(font) not in changed:
            font[NameObject("/ToUnicode")]=unicode_map
            changed.add(id(font))

w.add_metadata({"/Author":"Рыботех","/Title":"Захват адаптивный. Конструкторская документация",
                "/Creator":"КОМПАС-3D v25"})
file=BASE/PDF
with file.open("wb") as f:
    w.write(f)
pdf=PdfReader(file)
assert len(pdf.pages)==sum(len(s.pages) for s in readers)
assert pdf.metadata.author=="Рыботех"
(BASE/"Сборка и состав комплекта.md").write_text(GUIDE,encoding="utf-8")
model=BASE/"Модели STEP"/MODEL
video=PROJECT/"out"/"Demonstration.mp4"
expected={PDF:file,MODEL:model,VIDEO:video}
archive=BASE/"Рыботех_без_ID.zip"
with ZipFile(archive,"w",compression=ZIP_DEFLATED,compresslevel=6) as z:
    for key,path in expected.items():
        z.write(path,key)
with ZipFile(archive) as z:
    assert z.namelist()==list(expected) and z.testzip() is None
    assert all(z.read(key)==path.read_bytes() for key,path in expected.items())
print("Листов PDF",len(pdf.pages),"файлов КОМПАС в перечне",len(manifest),
      "карт шрифтов обновлено",len(changed),flush=True)
for row,reader in zip(manifest,readers):
    print(len(reader.pages),row["native"],flush=True)

