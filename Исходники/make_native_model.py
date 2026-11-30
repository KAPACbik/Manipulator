from collections import Counter
from pathlib import Path,PureWindowsPath
from shutil import copy2
from zipfile import ZipFile
import json,re,sys

root=Path.cwd()/"КД_Рыботех"
sys.path.insert(0,r"C:\Program Files\ASCON\KOMPAS-3D v25\Bin")
sys.path.insert(0,str(root/"Исходники"))
import ksapi as k
from release_step import CODE, DETAILS
model=root/"КОМПАС"/"Модель"
model.mkdir(parents=True,exist_ok=True)
entry=model/"Захват на раме.step"
source=root/"Модели STEP"/"Модель_ID_.step"
native=model/"Захват на раме.a3d"
if not native.is_file():
    copy2(source,entry)
app=k.GetKompas() or k.OpenKompas()
docs=app.GetDocuments()
for existing_path in (entry,native):
    opened=docs.GetItemByFilePath(str(existing_path))
    if opened:
        opened.Close(0)
if not native.is_file():
    doc=docs.Open(str(entry),False,False)
    if not doc:
        raise RuntimeError("Не удалось открыть новую модель STEP в КОМПАС")
    top=k.IKompasDocument3D(doc).GetTopPart()
    parts=top.GetParts()
    count=Counter(k.IPart(parts.GetItem(i)).GetName() for i in range(parts.GetCount()))
    expected=Counter(json.loads((root/"Модели STEP"/"Состав моделей.json").read_text(encoding="utf-8"))["сдаваемая сборка"])
    assert count==expected
    assert doc.SaveAs(str(native))
    doc.Close(0)
doc=docs.Open(str(native),False,False)
top=k.IKompasDocument3D(doc).GetTopPart()
parts=top.GetParts()
mark={label:CODE+f"{pos:03}" for pos,_,label in DETAILS if pos<33}
for i in range(parts.GetCount()):
    p=k.IPart(parts.GetItem(i))
    name=p.GetName()
    if name in mark and p.GetMarking()!=mark[name]:
        p.SetMarking(mark[name])
        p.Update()
    link=Path(p.GetFileName())
    assert link.is_file() and link.parent.resolve()==model.resolve()
top.SetMarking(CODE+"000")
top.Update()
assert doc.Save()
doc.Close(0)
doc=docs.Open(str(native),False,True)
top=k.IKompasDocument3D(doc).GetTopPart()
assert top.GetMarking()==CODE+"000"
parts=top.GetParts()
assert parts.GetCount()==67
for i in range(parts.GetCount()):
    p=k.IPart(parts.GetItem(i))
    if p.GetName() in mark:
        assert p.GetMarking()==mark[p.GetName()],p.GetName()
doc.Close(0)
with ZipFile(native) as z:
    links=set(re.findall(r"<path>([^<]+)</path>",z.read("Sources").decode("utf-16")))
assert len(links)>=58 and all(PureWindowsPath(p).name==p and (model/p).is_file() for p in links)
entry.unlink(missing_ok=True)
print(f"Сборка КОМПАС: 67 компонентов, {len(links)} локальных файлов, 19 обозначений деталей",flush=True)
