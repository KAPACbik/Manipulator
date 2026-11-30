from collections import Counter
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import json
import re
import sys
import textwrap
import subprocess
from tempfile import TemporaryFile
from urllib.parse import unquote

from release_step import ASSEMBLY, CODE, DETAILS, DETAIL_NOTE, ITEMS, PROJECT, RELEASE

BIN=Path(r"C:\Program Files\ASCON\KOMPAS-3D v25\Bin")
sys.path.insert(0,str(BIN))
import ksapi as k

AUTHOR="Рыботех"
KOMPAS=RELEASE/"КОМПАС"
DRAWINGS=KOMPAS/"Чертежи"
PRINT=RELEASE/"Исходники"/"Листы PDF"
CODE_MAIN=CODE+"000"
STOCK="Модель"
DETAIL_NAMES={p:name for p,_,name in DETAILS}
FORMATS={3:"А3",4:"А4"}
DATA=json.loads((PROJECT/"out"/"drawing-data.json").read_text(encoding="utf-8"))
VER=json.loads((PROJECT/"out"/"verification.json").read_text(encoding="utf-8"))

# Coordinates of holes and principal profiles in the local axes of the design.
TECH={
 1:["Толщина 5. Два окна 27,5 × 27 с углами R2,5.",
    "Ø4,4 на X=±9, Y=-12 и 10. Зенковать под поз. 27.",
    "Ø5,5 при X=±15, Y=-20 и -10. Ø3,4 на X=±56,5, Y=±16."],
 2:["Толщина 5. Четыре М5 при X=±15, Y=-20 и -10.",
    "Четыре М4 при X=±9, Y=-12 и 10. Резьбы сквозные.",
    "Штатная группа М5 образует прямоугольник 30×10."],
 3:["Ось винта Ø6,70 при Y=0, Z=16. Отверстия направляющих Ø6 при Y=±10, Z=21.",
        "Снизу Ø10,6 под вал, выборка Ø15,1 со стороны шкива.",
    "Два М3 при Y=±16, Z=-14. Толщина основной стенки 3,2.",
    "Сверху усиленные приливы под М3 при X=56,5, Y=±16. Глубина 5."],
 4:["Ось винта Ø6,70 при Y=0, Z=16. Отверстия направляющих Ø6 при Y=±10, Z=21.",
    "Сверху усиленные приливы под М3 при X=-56,5, Y=±16. Глубина 5."],
 5:[    "Ось штекера параллельна Y при X=0, Z=24. Плоский упор при Y=62.",
    "Посадка Ø15 при Y=73…80. Переход Ø15,4 → Ø15 длиной 0,8. Выборка Ø8,8 под кабель.",
    "Калибрующее кольцо Ø21,10 при Y=117,25…118,75; вход Ø28,4 при Y=123.",
    "Заходной раструб и место захвата обработать в паре. Внутри свободная полость Ø27.",
    "Пазы 90°: горизонтальный Z=-16,5, вертикальный Y=98. Вершины X=20,5.",
    "Горизонтальная фаска 2,5 × 4. Передний контактный пояс Y=110…123, Z=-27…-14.",
    "Горизонтальная пята 6 мм с двумя Ø3,4 при X=10 и 18, Y=16.",
    "Два М3 под подхват при Y=104 и 117, Z=-27. Глубина 5. Вход со стороны X.",
    "На участке Y=23…67 верх ограничен Z=38 для зазора с рамой."],
 6:["Зеркальное исполнение поз. 5. Винты и резьбы М3 правые.",
    "Направляющую порта и место захвата штекера обработать в паре."],
 7:["Два отверстия Ø6,64, межосевое 20. Высота оси направляющих Z=21.",
    "Ось винта проходит через Ø8,66. Карман гайки 12,68 × 11,68.",
    "Два М3 снизу при X=10 и 18, Y=16. Глубина 10,5.",
    "Под крышку два М2 с межосевым 15."],
 8:["Зеркальное исполнение поз. 7. Два Ø6,64 через 20. Резьбы М3 и М2 правые."],
 9:["Входной клин 1,6 мм от нижней плоскости. Длина 25. Два Ø3,4 с шагом 13.",
    "Наружная полка под головки винтов. Вогнутая выемка по V-профилю губки.",
    "Радиус фактического носика проверить на образце."],
 10:["Зеркальное исполнение поз. 9. Два Ø3,4 с шагом 13."],
 11:["Высота выступа 2,5. Толщина полки 1,5. Два Ø2,2 с шагом 15."],
 12:["Ходовая часть Tr8×2. Правая и левая резьбы на противоположных участках.",
     "Ходовая часть Ø8. Концевые шейки Ø6, общая длина 143,6.",
     "Между концом Ø8 и опорой 0,4. Бурт Ø14×1, конец М6 со стороны муфты."],
 13:["Резьба Tr8×2 правая. Ось по центру сечения 11×11."],
 14:["Резьба Tr8×2 левая. Ось по центру сечения 11×11."],
 15:["Стержень Ø6, длина 121. Торцы притупить. Посадку и способ фиксации уточнить при изготовлении."],
 16:["Кольцо Ø8,6 с отверстием Ø6. Длина 3,5."],
 17:["Кольцо Ø8,6 с отверстием Ø6. Длина 9,4."],
 18:["Шайба Ø13,6 с отверстием Ø6,6. Толщина 0,5."],
 19:["Шайба Ø11,2 с отверстием Ø6,6. Толщина 1,3."],
 33:["Выборка Ø12,8, глубина 5 снизу под штатный крепёж рамы.",
     "Координаты и ориентация по монтажной модели и пояснительной записке."],
 34:["Выборка Ø12,8, глубина 5 снизу под штатный крепёж рамы.",
     "Координаты и ориентация по монтажной модели и пояснительной записке."],
}


def assert_true(result,action):
    if not result:
        raise RuntimeError(action)


def stamp(d,name,code,material="",scale="",mass=""):
    sheet=d.GetLayoutSheets().GetItem(0)
    st=sheet.GetStamp()
    values={1:name,2:code,3:material,5:mass,6:scale,9:AUTHOR,110:AUTHOR}
    for n,value in values.items():
        if value:
            t=st.GetText(n)
            assert_true(t,f"Поле штампа {n} в {name}")
            t.SetStr(value)
    assert_true(st.Update(),f"Основная надпись {name}")
    assert st.GetText(110).GetStr()==AUTHOR


def drawing(docs,pagesize,landscape,name,code,scale,mass="",material=""):
    d=docs.AddWithDefaultSettings(1,False)
    assert_true(d,"Создание чертежа "+name)
    sheet=d.GetLayoutSheets().GetItem(0)
    fmt=sheet.GetFormat()
    fmt.SetFormat(pagesize)
    fmt.SetVerticalOrientation(not landscape)
    assert_true(sheet.Update(),"Формат "+name)
    assert "2023" in sheet.GetLayoutLibraryFileName()
    stamp(d,name,code,material=material,scale=scale,mass=mass)
    views=k.IKompasDocument2D(d).GetViewsAndLayersManager().GetViews()
    c=k.IDrawingContainer(views.GetView(0))
    d.final_scale=scale
    return d,views,c


def label(c,x,y,value,height=3.5):
    item=c.GetDrawingTexts().Add()
    item.SetX(x);item.SetY(y)
    tx=k.IText(item)
    tx.SetStr(value)
    text_line=tx.GetTextLine(0)
    text_item=text_line.GetTextItem(0) if text_line else None
    if text_item:
        f=k.ITextFont(text_item)
        f.SetHeight(height)
        text_item.Update()
    assert_true(item.Update(),"Графическая надпись "+value)
    return item


def line(c,x1,y1,x2,y2,style=1):
    if hypot(x2-x1,y2-y1)<0.005:
        return
    collection=c.GetLineSegments() if hasattr(c,"GetLineSegments") else c
    item=collection.Add()
    assert_true(item,"Создание отрезка")
    item.SetStyle(style)
    item.SetX1(x1);item.SetY1(y1);item.SetX2(x2);item.SetY2(y2)
    assert_true(item.Update(),"Отрезок чертежа")


def circle(c,x,y,r,style=2):
    item=c.GetCircles().Add()
    item.SetXc(x);item.SetYc(y);item.SetRadius(r);item.SetStyle(style)
    assert_true(item.Update(),"Окружность")


def outline(c,points):
    for (x1,y1),(x2,y2) in zip(points,points[1:]):
        line(c,x1,y1,x2,y2)


def ortho_dim(view, first, second, location, orientation):
    dim=k.ISymbols2DContainer(view).GetLineDimensions().Add()
    dim.SetX1(first[0]);dim.SetY1(first[1]);dim.SetX2(second[0]);dim.SetY2(second[1])
    dim.SetX3(location[0]);dim.SetY3(location[1]);dim.SetOrientation(orientation)
    assert_true(dim.Update(),"Линейный размер")
    return dim


def curves(views, bbox, data, name, scale, dimx=False, dimy=False):
    x,y,w,h=bbox
    points=[p for seg in data for p in seg]
    minx,maxx=min(p[0] for p in points),max(p[0] for p in points)
    miny,maxy=min(p[1] for p in points),max(p[1] for p in points)
    ox=x+w/2-scale*(minx+maxx)/2
    oy=y+h/2-scale*(miny+maxy)/2
    v=views.Add(1)
    assert_true(v,"Новый вид")
    v.SetName(name)
    v.SetX(ox);v.SetY(oy);v.SetScale(scale)
    assert_true(v.Update(),"Масштаб и положение вида")
    c=k.IDrawingContainer(v)
    polylines=c.GetPolyLines2D()
    emitted=set()
    for segment in data:
        nodes=[]
        for point in segment:
            if not nodes or hypot(point[0]-nodes[-1][0],point[1]-nodes[-1][1])*scale>=0.02:
                nodes.append(point)
        if len(nodes)<2:
            continue
        identity=min(tuple(map(tuple,nodes)),tuple(map(tuple,reversed(nodes))))
        if identity in emitted:
            continue
        emitted.add(identity)
        polyline=polylines.Add()
        polyline.SetPoints([value for point in nodes for value in point])
        polyline.SetStyle(1)
        assert_true(polyline.Update(),f"Полилиния вида {name}, вершины {nodes}")
    if dimx and maxx-minx>.1:
        ortho_dim(v,(minx,maxy),(maxx,maxy),((minx+maxx)/2,maxy+7/scale),1)
    if dimy and maxy-miny>.1:
        ortho_dim(v,(maxx,miny),(maxx,maxy),(maxx+7/scale,(miny+maxy)/2),2)
    return lambda a,b:(ox+scale*a,oy+scale*b)


def note_lines(c,x,y,rows,width=144,height=3):
    for row in rows:
        for part in textwrap.wrap(row,width=width,break_long_words=False):
            label(c,x,y,part,height)
            y-=4.7
    return y


def callout(c,text,bx,by,to):
    x,y=to
    line(c,bx,by,x,y,2)
    line(c,bx,by,bx+10,by,2)
    label(c,bx+1.0,by+2.0,text,3.5)

def assembly(docs):
    d,v,c=drawing(docs,3,True,ASSEMBLY+"\nСборочный чертеж",CODE_MAIN+" СБ","1:2",
                  mass=f"{VER['hydro']['mass_kg']:.3f}".replace(".",","))
    m=DATA["assembly"]
    label(c,104,276,"Захват полностью раскрыт",5)
    label(c,25,267,"Чистый просвет 60 мм. Ход каждой губки 28 мм.",3.5)
    top=curves(v,(49,157,116,102),m["top"],"Вид сверху",.5,True)
    front=curves(v,(225,158,160,101),m["front"],"Вид спереди",.5,False,True)
    side=curves(v,(49,67,116,85),m["side"],"Вид слева",.5,True)
    iso=curves(v,(225,67,160,85),m["iso"],"Изометрия",.5)
    for view,word,x,y in ((top,"Вид сверху",28,162),(front,"Вид спереди",211,162),
                          (side,"Вид слева",28,69),(iso,"Изометрия",211,69)):
        label(c,x,y,word,3.5)
    for no,x,y,tx,ty in [(1,143,164,42,-13),(2,72,165,-8,0),(5,151,214,37,66),
                         (6,61,215,-37,66),(9,144,241,47,117),(10,67,241,-47,117),
                         (15,72,188,-22,10),(27,154,187,9,-12),(28,55,182,-15,-20)]:
        callout(c,str(no),x,y,top(tx,ty))
    for no,x,y,tx,ty in [(3,355,218,47,18),(4,259,218,-47,22),
                         (7,355,230,35,25),(8,259,230,-35,25),
                         (12,350,202,58,16),(33,260,197,-6,-14)]:
        callout(c,str(no),x,y,front(tx,ty))
    note_lines(c,25,62,["Позиции остальных элементов см. на листе узлов и в спецификации."],height=3.5)
    d.sheet_number=1
    d.sheet_total=2
    nodes(d,v)
    return d


def rect(c,x0,y0,x1,y1,style=1):
    for a,b in [((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))]:
        line(c,*a,*b,style)


def arrow(c,x,y,dx,dy,style=2):
    eg=atan2(dy,dx)
    ex,ey=x+dx,y+dy
    line(c,x,y,ex,ey,style)
    for a in (-0.45,.45):
        line(c,ex,ey,ex-4*cos(eg+a),ey-4*sin(eg+a),style)


def nodes(d,v):
    sheets=d.GetLayoutSheets()
    first=sheets.GetItem(0)
    second=sheets.Add()
    fmt=second.GetFormat()
    fmt.SetFormat(3)
    fmt.SetVerticalOrientation(False)
    second.SetLayoutLibraryFileName(first.GetLayoutLibraryFileName())
    second.SetLayoutStyleNumber(2)
    assert_true(second.Update(),"Формат второго листа")
    left=first.GetPlaceInsideFrames(0,0,0,0)[1]
    offset=second.GetPlaceInsideFrames(0,0,0,0)[1]-left
    node_notes=v.Add(1)
    node_notes.SetName("Узлы сборки. Схемы и надписи")
    node_notes.SetX(offset)
    assert_true(node_notes.Update(),"Координаты второго листа")
    c=k.IDrawingContainer(node_notes)
    label(c,104,275,"Расположение крепежа и состав узлов",5)
    label(c,25,262,"А. Торцы балки и крепление двигателя",4)
    label(c,216,262,"Б. Муфта ведомого шкива",4)
    label(c,25,159,"В. Каретка, гайка и губка",4)
    label(c,216,159,"Г. Направляющие и ограничители",4)
    # Functional assembly views derived from the already verified CAD projections.
    curves(v,(61+offset,177,124,75),DATA["assembly"]["front"],"Вид А",.5)
    curves(v,(57+offset,72,124,82),DATA["assembly"]["iso"],"Вид В",.5)
    bx,y=221,212
    widths=[23,25,27,31,22]
    names=["18","36","19","34","32"]
    for w,name in zip(widths,names):
        rect(c,bx,y-11,bx+w,y+11)
        label(c,bx+4,y-1,name,4)
        bx+=w+6
    arrow(c,221,191,143,0)
    label(c,221,185,"От бурта винта к наружному концу",3.5)
    label(c,221,176,"29 находится под ремнём на ведущем шкиве 37.",3)
    y=113
    line(c,228,y,381,y)
    for x,no in ((235,16),(263,7),(304,17),(349,8),(371,16)):
        callout(c,str(no),x,y+13,(x,y))
    note_lines(c,221,92,["15. Направляющие проходят сквозь обе каретки.",
                          "16. Короткие кольца установлены у торцевых опор.",
                          "17. Длинные кольца расположены посередине."],height=3)
    note_lines(c,24,175,["25. Винты торцевых опор. 23. Два винта фланца MUR Motor."],height=3)
    note_lines(c,24,54,["13, 14. Ходовые гайки. 11, 22. Крышки и винты снизу.",
                         "26. Винты губок снизу. 24. Винты подхватов снаружи."],height=3)


def installation(docs):
    d,v,c=drawing(docs,3,True,ASSEMBLY+"\nМонтажный чертеж",CODE_MAIN+" МЧ","1:2")
    label(c,104,277,"Крепление к нижней плите ТНПА",5)
    label(c,25,268,"Ответная плита толщиной 8 мм. Четыре винта М5×16 ISO 4762.",3.5)
    label(c,25,259,"Координаты штатных отверстий Ø5,5 на раме X = ±15, Z = 35 и 45 мм.",3.5)
    a=curves(v,(33,151,175,100),DATA["installation"]["top"],"Вид со стороны носа",.5)
    b=curves(v,(203,64,191,184),DATA["installation"]["front"],"Вид по нормали к плите",.5)
    label(c,26,150,"Вид со стороны носа",3.5)
    label(c,209,65,"Вид по нормали к плите",3.5)
    note_lines(c,26,120,["1. Установить переходник под плиту.",
                         "2. Ввернуть четыре винта через отверстия рамы сверху.",
                         "3. После установки проверить полный ход губок.",
                         "Отверстия в раме используются штатные.",
                         "Показан узел присоединения. Полная сборка на листе СБ."],width=79,height=3.5)
    return d


def detail(docs,r):
    pos=int(r["number"])
    name=DETAIL_NAMES[pos]
    scale=2 if max(r["size"])<=29 else 1
    if pos in (5,6):
        d,v,c=drawing(docs,3,True,name,CODE+f"{pos:03}","1:1",material=r["material"])
        label(c,104,277,f"Поз. {pos}",4)
        note_lines(c,130,118,TECH[pos],width=128,height=3)
        curves(v,(33,100,90,170),r["views"]["top"],"Вид сверху",1,False,True)
        curves(v,(145,184,87,79),r["views"]["front"],"Вид спереди",1,True,True)
        curves(v,(242,139,165,116),r["views"]["side"],"Вид слева",1,True,False)
        return d
    if pos in (33,34):
        scale=0.5
    ratio="1:2" if scale==0.5 else f"{scale}:1"
    d,v,c=drawing(docs,4,False,name,CODE+f"{pos:03}",ratio,material=r["material"])
    top=(28,172,162,84)
    front=(27,110,108,59)
    side=(140,110,61,59)
    curves(v,top,r["views"]["top"],"Вид сверху",scale,pos not in (5,6))
    curves(v,front,r["views"]["front"],"Вид спереди",scale,pos in (5,6,7,8,9,10),True)
    curves(v,side,r["views"]["side"],"Вид слева",scale,pos in (5,6))
    label(c,103,277,f"Поз. {pos}",4)
    note_lines(c,25,96,TECH[pos],width=100,height=2.5)
    if pos in (1,2,3,4,5):
        label(c,25,102,"X, Y, Z относятся к локальной системе модели.",2.5)
    return d

def spec_row(base,section,pos,fmt,code,name,qty,notes):
    row=base.Add(section,1)
    assert_true(row,"Строка спецификации "+name)
    cols=row.GetColumns()
    values={1:fmt,3:str(pos or ""),4:code,5:name,6:str(qty or ""),7:notes}
    for i in range(cols.GetCount()):
        col=cols.GetItem(i)
        if col and col.GetColumnType() in values:
            col.GetText().SetStr(values[col.GetColumnType()])
    if pos is None:
        row.SetIncrementPosition(False)
    assert_true(row.Update(),"Запись позиции "+name)


def specification(docs):
    ds=docs.AddWithDefaultSettings(3,False)
    d=k.ISpecificationDocument(ds)
    stamp(d,ASSEMBLY,CODE_MAIN)
    desc=d.GetSpecificationDescriptions().GetActive()
    assert desc.GetStyleId()==1
    tuning=desc.GetSpecificationTuning()
    tuning.SetCalculatePosition(True)
    assert_true(tuning.Update(),"Сохранение нумерации позиций")
    rows=desc.GetBaseObjects()
    spec_row(rows,5,None,"А3",CODE_MAIN+" СБ","Сборочный чертеж",None,"2 листа")
    spec_row(rows,5,None,"А3",CODE_MAIN+" МЧ","Монтажный чертеж",None,"")
    spec_row(rows,5,None,"А4",CODE_MAIN+" ПЗ","Пояснительная записка",None,"")
    for pos,before,name,section,qty in ITEMS:
        spec_row(rows,section,pos,("А3" if pos in (5,6) else "А4") if section==20 else "",
                 CODE+f"{pos:03}" if section==20 else "",name,qty,DETAIL_NOTE.get(pos,""))
    d.RebuildDocument()
    actual={}
    for i in range(rows.GetCount()):
        r=rows.GetItem(i)
        cols=r.GetColumns()
        rec={}
        for j in range(cols.GetCount()):
            c=cols.GetItem(j)
            if c:rec[c.GetColumnType()]=c.GetText().GetStr()
        if rec.get(3):
            actual[int(rec[3])]=(rec[5],rec[6])
    assert actual=={pos:(name,str(qty)) for pos,_,name,_,qty in ITEMS},actual
    return d


def prose():
    text=(PROJECT/"out"/"Обоснование конструкции.md").read_text(encoding="utf-8")
    sources=[]
    def source(match):
        if match[2] not in sources:
            sources.append(match[2])
        return f"{match[1]} [{sources.index(match[2])+1}]"
    text=re.sub(r"\[([^\]]+)\]\(([^)]+)\)",source,text)
    text+="\n\n### Источники\n\n"+"\n".join(f"[{i}] {unquote(link)}" for i,link in enumerate(sources,1))
    text=text.replace("### Почему я выбрал винт","### Выбор кинематической схемы")
    text=text.replace("**","")
    text=text.replace("В отчёте силу одной губки и сумму сил следует подписывать отдельно.",
                      "В расчёте F относится к одной губке. Суммарное усилие равно 2F.")
    text=text.replace("В модели сохранены восемь тел запретных зон.",
                      "В STEP для сдачи включены ответная плита толщиной 8 мм и восемь тел запретных зон.")
    text=text.replace("Сами блоки опираются на штатную плавучесть.",
                      "Блоки опираются на штатную плавучесть. Их положение показано в отдельной монтажной модели. "
                      "Сдаваемый STEP содержит захват, ответную плиту и запретные зоны.")
    text=text.replace("### Исходные данные","### Введение и исходные данные")
    return text


def explanation(docs):
    d=k.ITextDocument(docs.AddWithDefaultSettings(6,False))
    stamp(d,ASSEMBLY+"\nПояснительная записка",CODE_MAIN+" ПЗ")
    text=d.GetText()
    text.Clear()
    chap=0
    for raw in prose().splitlines():
        if raw.startswith("# ") or raw.startswith("## "):
            continue
        is_head=raw.startswith("### ")
        equation=re.match(r"^ {4}\((\d+)\)\s+(.*)$",raw)
        if is_head:
            chap+=1
            raw=f"{chap} {raw[4:]}"
        elif equation:
            raw=f"        {equation.group(2)}     ({equation.group(1)})"
        line=text.Add()
        line.SetStr(raw)
        item=line.GetTextItem(0) if raw else None
        if item:
            font=k.ITextFont(item)
            font.SetHeight(4.2 if is_head else 3.5)
            if is_head:
                font.SetBold(True)
            elif equation:
                font.SetFontName("Times New Roman")
                font.SetItalic(False)
                item.Update()
                line.SetStep(6.5)
                line.SetStepBeforeParagraph(1.1)
                line.SetStepAfterParagraph(1.1)
    line=text.Add()
    line.SetStr("Приложение А. Расчетные схемы винтового привода и гидростатического равновесия.")
    d.Update()
    return d


def calculations(docs):
    d,v,c=drawing(docs,4,False,"Схемы расчетные\nПриложение А",CODE_MAIN+" ПЗ","")
    label(c,27,272,"А.1 Силы в винтовом приводе",5)
    names=[("MUR Motor",30),("2GT 1:1",26),("Муфта",27),("Tr8×2",24)]
    x=27
    for i,(name,w) in enumerate(names):
        rect(c,x,254,x+w,266)
        label(c,x+3,258,name,3.5)
        if i<len(names)-1:
            arrow(c,x+w,260,10,0)
        x+=w+11
    arrow(c,59,235,22,0);arrow(c,155,235,-22,0)
    label(c,63,240,"F",3.5);label(c,145,240,"F",3.5)
    label(c,85,235,"Ход 2 мм/об на губку",3.5)
    note_lines(c,27,219,["2 · F · h = 2 · π · η · T.",
                          "F = π · η · T / h при h = 0,002 м.",
                          "T = 0,011 Н·м в расчётном случае. КПД винта 0,20…0,35."],height=3.5)
    label(c,27,183,"А.2 Гидростатическое равновесие",5)
    rect(c,37,132,156,152)
    rect(c,142,112,178,129)
    circle(c,85,141,1.5)
    label(c,82,147,"B",3.5)
    arrow(c,132,151,0,23);label(c,136,168,"Fкомп",3.5)
    arrow(c,148,130,0,-22);label(c,130,112,"Fтяж",3.5)
    arrow(c,167,128,0,20);label(c,166,151,"Fарх",3.5)
    label(c,43,137,"ТНПА",3.5)
    label(c,154,119,"Захват",3.0)
    arrow(c,85,101,90,0);label(c,176,100,"Z",3.5)
    arrow(c,85,101,0,19);label(c,85,121,"Y",3.5)
    h=VER["hydro"]
    n=lambda value,digits:f"{value:.{digits}f}".replace(".",",")
    label(c,98,95,"Плечо "+n(h["net_lever_m"]*1000,1)+" мм",3.5)
    note_lines(c,27,86,["Вес в воде "+n(h["net_force_n"],2)+" Н. Момент "
                         +n(h["net_moment_nm"],3)+" Н·м.",
                         "Чистый объём двух блоков "+n(h["foam_only_cm3"],1)+" см³."],height=3.5)
    return d


def save_export(d,converter,relative,order,manifest):
    name=KOMPAS/relative
    name.parent.mkdir(parents=True,exist_ok=True)
    scale=getattr(d,"final_scale","")
    if scale:
        st=d.GetLayoutSheets().GetItem(0).GetStamp()
        st.GetText(6).SetStr(scale)
        if hasattr(d,"sheet_number"):
            st.GetText(7).SetStr(str(d.sheet_number))
            st.GetText(8).SetStr(str(d.sheet_total))
        assert_true(st.Update(),"Графа масштаба")
    assert_true(d.SaveAs(str(name)),"Сохранение "+str(name))
    d.Close(0)
    pdf=PRINT/f"{order:03}.pdf"
    rc=converter.Convert(str(name),str(pdf),1,False)
    assert_true(rc,"Экспорт "+str(pdf))
    assert pdf.open("rb").read(5)==b"%PDF-"
    manifest.append({"pdf":str(pdf.relative_to(RELEASE)),
                     "native":str(name.relative_to(RELEASE))})
    print("КОМПАС",relative,flush=True)


def tasks():
    files=[(1,"Чертежи/ВРС.01.00.000 СБ.cdw",assembly),
           (3,"Чертежи/ВРС.01.00.000 МЧ.cdw",installation)]
    for r in DATA["details"]:
        pos=int(r["number"])
        files.append((10+pos,f"Чертежи/Детали/{CODE}{pos:03} {DETAIL_NAMES[pos]}.cdw",
                      lambda docs,r=r:detail(docs,r)))
    files.extend([(50,"ВРС.01.00.000 Спецификация.spw",specification),
                  (51,"ВРС.01.00.000 Пояснительная записка.kdw",explanation),
                  (52,"Чертежи/Приложение А. Схемы расчетные.cdw",calculations)])
    return files


def main():
    PRINT.mkdir(parents=True,exist_ok=True)
    content=tasks()
    if "--worker" in sys.argv:
        key=int(sys.argv[-1])
        order,relative,factory=next(row for row in content if row[0]==key)
        app=k.GetKompas() or k.OpenKompas()
        assert_true(app,"Подключение к КОМПАС")
        converter=app.GetConverterByPath(str(BIN/"Pdf2d.dll"))
        assert_true(converter,"Библиотека экспорта")
        docs=app.GetDocuments()
        initial=docs.GetCount()
        try:
            save_export(factory(docs),converter,Path(relative),order,[])
        except Exception:
            for i in range(docs.GetCount()-1,initial-1,-1):
                opened=docs.GetItem(i)
                if opened and not opened.GetPath():
                    opened.Close(0)
            raise
        return
    m=[]
    for order,relative,_ in content:
        pdf=PRINT/f"{order:03}.pdf"
        f=KOMPAS/relative
        for attempt in range(7):
            if pdf.is_file() and f.is_file() and pdf.open("rb").read(5)==b"%PDF-":
                break
            if attempt==6:
                raise RuntimeError("Не удалось выпустить "+relative)
            try:
                with TemporaryFile() as log:
                    proc=subprocess.run([sys.executable,__file__,"--worker",str(order)],timeout=70,
                                        stdout=log,stderr=log)
                    log.seek(0)
                    output=log.read().decode("utf-8","replace").strip()
                    if proc.returncode:
                        print(f"Повтор {relative}: {output[-650:]}",flush=True)
                    else:
                        print(output,flush=True)
            except subprocess.TimeoutExpired:
                print("Тайм-аут "+relative,flush=True)
        m.append({"pdf":str(pdf.relative_to(RELEASE)),
                  "native":str(f.relative_to(RELEASE))})
    (RELEASE/"Исходники"/"Листы.json").write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding="utf-8")


if __name__=="__main__":
    main()

