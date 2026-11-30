from collections import Counter
from pathlib import Path
from release_step import RELEASE, ITEMS, ENTRY, PRODUCT, extended, ref

root=RELEASE
src=(root/"Модели STEP"/"Захват адаптивный.step").read_text(encoding="ascii")
header,body=src.split("DATA;",1)
rows={int(i):s for i,s in ENTRY.findall(body.rsplit("ENDSEC;",1)[0].strip())}
references={n:ref(r) for n,r in rows.items()}
item_types={extended(name):(pos,name,qty) for pos,_,name,_,qty in ITEMS
            if pos in (22,23,24,25,26,27,28,29,32)}
definitions={}
for i,r in rows.items():
    if r.startswith("PRODUCT_DEFINITION("):
        formation=references[i][0]
        if rows[formation].startswith("PRODUCT_DEFINITION_FORMATION("):
            definitions[i]=references[formation][0]
protocols=[i for i,r in rows.items() if r.startswith("APPLICATION_PROTOCOL_DEFINITION(")]
categories={i:next(n for n in references[i] if rows[n].startswith("PRODUCT("))
            for i,r in rows.items() if r.startswith("PRODUCT_RELATED_PRODUCT_CATEGORY(")}
counts=Counter()
for i,r in rows.items():
    if not r.startswith("SHAPE_DEFINITION_REPRESENTATION("):
        continue
    definition=references[references[i][0]][0]
    if definition not in definitions:
        continue
    product=definitions[definition]
    code=PRODUCT.match(rows[product])[1]
    if code not in item_types:
        continue
    pos,name,quantity=item_types[code]
    counts[pos]+=1
    deps=set()
    stack=[i,*protocols,*(j for j,n in categories.items() if n==product)]
    while stack:
        current=stack.pop()
        if current not in deps:
            deps.add(current)
            stack.extend(references[current])
    file_header=header.replace(extended("Захват адаптивный.step"),extended(name+".step"))
    data=file_header+"DATA;\n"+"".join(f"#{j} = {rows[j]};\n" for j in sorted(deps))+"ENDSEC;\nEND-ISO-10303-21;\n"
    assert data.count("MANIFOLD_SOLID_BREP(")==1 and data.count("PRODUCT(")==1
    folder=root/"Крепёж"/f"{pos:02d} {name}"
    folder.mkdir(parents=True,exist_ok=True)
    (folder/f"{name} {counts[pos]:02d}.step").write_text(data,encoding="ascii",newline="\n")
assert counts==Counter({p:q for p,_,q in item_types.values()}),counts
print(f"Отдельных STEP крепежа: {sum(counts.values())}")
