from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

PROJECT = Path.cwd()
RELEASE = PROJECT / "КД_Рыботех"
CODE = "ВРС.01.00."
ASSEMBLY = "Захват адаптивный"

DETAILS = [
 (1,"Frame bridge 6061","Балка"),
 (2,"Removable ROV bracket 6061","Переходник к раме"),
 (3,"RH bearing and motor support 6061","Кронштейн двигателя правый"),
 (4,"LH bearing end 6061","Опора левая"),
 (5,"Jaw 6082 machined_R","Губка правая"),
 (6,"Jaw 6082 machined_L","Губка левая"),
 (7,"Carriage POM_R","Каретка правая"),
 (8,"Carriage POM_L","Каретка левая"),
 (9,"Plate toe 316L machined_R","Подхват правый"),
 (10,"Plate toe 316L machined_L","Подхват левый"),
 (11,"Nut keeper 316L","Крышка кармана гайки"),
 (12,"Tr8x2 RH-LH screw - thread envelope","Винт ходовой"),
 (13,"Tr8x2 bronze nut - thread envelope_R","Гайка ходовая правая"),
 (14,"Tr8x2 bronze nut - thread envelope_L","Гайка ходовая левая"),
 (15,"Guide rod 6","Стержень направляющий"),
 (16,"POM stroke stop","Ограничитель раскрытия"),
 (17,"POM stroke stop X-4.7","Ограничитель сближения"),
 (18,"Wet friction washer","Шайба фрикционная"),
 (19,"Thrust and preload washer","Шайба прижимная"),
 (33,"Compensation foam -1","Блок плавучести левый"),
 (34,"Compensation foam 1","Блок плавучести правый"),
]
STANDARD_AND_OTHER = [
 (22,"ISO 4762 M2x5","Винт М2×5 ISO 4762",25,4),
 (23,"ISO 4762 M3x5","Винт М3×5 ISO 4762",25,2),
 (24,"ISO 4762 M3x8","Винт М3×8 ISO 4762",25,4),
 (25,"ISO 4762 M3x10","Винт М3×10 ISO 4762",25,4),
 (26,"ISO 4762 M3x16","Винт М3×16 ISO 4762",25,4),
 (27,"ISO 10642 M4x10","Винт М4×10 ISO 10642",25,4),
 (28,"ISO 4762 M5x16","Винт М5×16 ISO 4762",25,4),
 (29,"ISO 4027 M3x3","Винт установочный М3×3 ISO 4027",25,1),
 (32,"Torque setting nut M6","Гайка М6",30,1),
 (33,"MUR Motor - source CAD","Двигатель MUR Motor",30,1),
 (34,"Compression spring","Пружина сжатия",30,1),
 (35,"Timing belt 2GT","Ремень зубчатый 2GT 100-6",30,1),
 (36,"Timing pulley 20T 2GT output","Шкив ведомый 2GT 20 зубьев",30,1),
 (37,"Timing pulley 20T 2GT input","Шкив ведущий 2GT 20 зубьев",30,1),
]
REFERENCE = [
 ("ROV stock mounting plate","Плита рамы ответная 8 мм"),
 ("ROV keep-out 01","Зона ограничения движителя"),
 ("ROV keep-out 04","Зона ограничения опоры"),
 ("ROV keep-out 08","Зона ограничения обзора камеры"),
]
DETAIL_QTY = Counter({11:2,15:2,16:4,17:2})
DETAIL_NOTE = {
    17:"Кольцо в середине стержня",
    16:"Кольца у торцевых опор",
    34:"Подбор по характеристике в ПЗ",
    23:"Крепление двигателя",
    24:"Подхваты, доступ снаружи",
    26:"Губки, доступ снизу",
    32:"Регулировка муфты",
}
ITEMS = sorted([(p,x,y,20,DETAIL_QTY.get(p,1)) for p,x,y in DETAILS if p<33] + STANDARD_AND_OTHER)
RENAME = sorted([(x,y) for _,x,y in DETAILS]+[(x,y) for _,x,y,_,_ in STANDARD_AND_OTHER]+REFERENCE,
                key=lambda row:-len(row[0]))
ENTRY = re.compile(r"^#(\d+)\s*=\s*(.+?);\s*(?=^#|\Z)",re.M|re.S)
TOKEN = re.compile(r"'(?:''|[^'])*'|#(\d+)")
PRODUCT = re.compile(r"^PRODUCT\('((?:''|[^'])*)'\s*,\s*'((?:''|[^'])*)'")


def ref(value):
    return [int(m[1]) for m in TOKEN.finditer(value) if m[1]]


def extended(value):
    return "\\X2\\"+value.encode("utf-16-be").hex().upper()+"\\X0\\"


def rus(name):
    if name=="NTO Universal gripper":
        return ASSEMBLY
    for before,after in RENAME:
        if name.startswith(before):
            return after
    raise ValueError("Unmapped product: "+name)


def change_labels(path, target_name, omit_float):
    source=path.read_text(encoding="ascii")
    header,data=source.split("DATA;",1)
    assert "AUTOMOTIVE_DESIGN" in header
    rows={int(n):v for n,v in ENTRY.findall(data.rsplit("ENDSEC;",1)[0].strip())}
    children = {n:ref(v) for n,v in rows.items()}
    reverse = defaultdict(list)
    for n,values in children.items():
        for k in values: reverse[k].append(n)
    names={n:PRODUCT.match(v)[1] for n,v in rows.items() if v.startswith("PRODUCT(")}
    localized={n:rus(name) for n,name in names.items()}
    pd={n:children[children[n][0]][0] for n,v in rows.items()
        if v.startswith("PRODUCT_DEFINITION(") and rows[children[n][0]].startswith("PRODUCT_DEFINITION_FORMATION(")}
    occurrences = {n:children[n][-1] for n,v in rows.items() if v.startswith("NEXT_ASSEMBLY_USAGE_OCCURRENCE(")}
    sdr={n:children[children[n][0]][0] for n,v in rows.items() if v.startswith("SHAPE_DEFINITION_REPRESENTATION(")}
    denied_products={n for n,name in names.items() if omit_float and name.startswith("Compensation foam")}
    denied_pd={n for n,p in pd.items() if p in denied_products}
    denied_occ={n for n,d in occurrences.items() if d in denied_pd}
    denied_reps={children[n][1] for n,d in sdr.items() if d in denied_pd}
    denied_solids={r for n in denied_reps for r in children[n] if rows[r].startswith("MANIFOLD_SOLID_BREP(")}
    denied_styles=set()
    dead_transforms=[]
    for n,v in rows.items():
        if v.startswith("CONTEXT_DEPENDENT_SHAPE_REPRESENTATION("):
            link,pds=children[n]
            if children[pds][0] in denied_occ:
                dead_transforms += [k for k in children[link] if rows[k].startswith("ITEM_DEFINED_TRANSFORMATION(")]
        if v.startswith("STYLED_ITEM(") and children[n][-1] in denied_solids:
            denied_styles.add(n)
    all_transforms=set(k for k,v in rows.items() if v.startswith("ITEM_DEFINED_TRANSFORMATION("))
    kept_frames={k for n in all_transforms-set(dead_transforms) for k in children[n]}
    denied_frames={k for n in dead_transforms for k in children[n] if k not in kept_frames}
    if denied_frames:
        for n,v in list(rows.items()):
            if not v.startswith("SHAPE_REPRESENTATION("):
                continue
            rows[n]=re.sub(r",\s*#(\d+)(?=\s*[,)])",
                            lambda m: "" if int(m[1]) in denied_frames else m[0],v)
            children[n]=ref(rows[n])
    roots=[
      n for n,v in rows.items()
      if (v.startswith("APPLICATION_PROTOCOL_DEFINITION(")
          or v.startswith("PRODUCT_RELATED_PRODUCT_CATEGORY(") and not (set(children[n]) & denied_products)
          or n in sdr and sdr[n] not in denied_pd
          or v.startswith("CONTEXT_DEPENDENT_SHAPE_REPRESENTATION(") and children[children[n][-1]][0] not in denied_occ
          or v.startswith("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION(") and not (set(children[n]) & denied_styles))
    ]
    keep=set()
    while roots:
        n=roots.pop()
        if n in keep:
            continue
        keep.add(n)
        roots.extend(children[n])
    assert not (keep & denied_products or keep & denied_occ or keep & denied_solids)
    for n,v in names.items():
        label=extended(localized[n])
        rows[n]=PRODUCT.sub(lambda _:f"PRODUCT('{label}','{label}'",rows[n],count=1)
    out_header=re.sub(r"FILE_NAME\('(?:''|[^'])*'",lambda _:f"FILE_NAME('{extended(target_name)}'",header,count=1)
    payload=out_header+"DATA;\n"+"".join(f"#{n} = {rows[n]};\n" for n in sorted(keep))+"ENDSEC;\nEND-ISO-10303-21;\n"
    parsed={int(n):v for n,v in ENTRY.findall(payload.split("DATA;",1)[1].rsplit("ENDSEC;",1)[0].strip())}
    assert len(parsed)==len(keep) and all(f in parsed for row in parsed.values() for f in ref(row))
    instances=Counter(localized[pd[d]] for n,d in occurrences.items() if n in keep)
    assert sum(instances.values())==len(occurrences)-len(denied_occ)
    return payload, instances


def main():
    mounted=PROJECT/"out"/"Gripper-with-frame-AP214.step"
    local=PROJECT/"out"/"Gripper-open-AP214.step"
    submission=PROJECT/"out"/"Gripper-submission-AP214.step"
    step, occurrences=change_labels(submission,"Модель_ID_.step",False)
    view_model, own=change_labels(local,"Захват адаптивный.step",False)
    work, with_float=change_labels(mounted,"Установка захвата с блоками плавучести.step",False)
    for p,n in REFERENCE:
        assert n in occurrences and n not in own
    assert sum(occurrences[p] for _,p in REFERENCE if p.startswith("Зона"))==8
    assert occurrences["Плита рамы ответная 8 мм"]==1
    assert sum(occurrences.values())==67 and sum(own.values())==58 and sum(with_float.values())==69
    for pos,_,label,_,qty in ITEMS:
        assert own[label]==qty,(pos,label,own[label],qty)
    assert not any(x.startswith("Блок плавучести") for x in occurrences)
    print("STEP",sum(own.values()),sum(occurrences.values()),sum(with_float.values()),flush=True)
    if "--test" in sys.argv:
        return
    RELEASE.mkdir(exist_ok=True)
    models=RELEASE/"Модели STEP"
    models.mkdir(exist_ok=True)
    (models/"Модель_ID_.step").write_text(step,encoding="ascii",newline="\n")
    (models/"Захват адаптивный.step").write_text(view_model,encoding="ascii",newline="\n")
    (models/"Установка захвата с блоками плавучести.step").write_text(work,encoding="ascii",newline="\n")
    (models/"Состав моделей.json").write_text(json.dumps({
        "захват":dict(own),"сдаваемая сборка":dict(occurrences),"монтаж с поплавками":dict(with_float),
    },indent=2,ensure_ascii=False),encoding="utf-8")

if __name__=="__main__":
    main()

