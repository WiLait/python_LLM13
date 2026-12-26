"""Обрабатывает только собранные вручную наблюдения."""
import csv,sys,argparse
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FIELDS="query_id intent system run status brand_mentioned brand_cited claims_true claims_false claims_unknown".split()
EXTRA="date mode model_version language region signed_in personalization answer_file source_urls reason second_check notes".split()


def save(file,fields,rows):
    file.parent.mkdir(parents=True,exist_ok=True)
    with file.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def read(file):
    with file.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        missing=set(FIELDS)-set(reader.fieldnames or [])
        if missing:raise ValueError("Отсутствуют столбцы "+str(sorted(missing)))
        seen=set()
        for i,r in enumerate(reader,2):
            if None in r or any(r[k] is None for k in FIELDS):raise ValueError(f"Строка {i}: проверьте число полей")
            r={k:v.strip() for k,v in r.items()}
            key=(r["query_id"],r["system"],r["run"])
            if not all(key) or not r["intent"] or not r["run"].isdigit() or int(r["run"])<1:
                raise ValueError(f"Строка {i}: проверьте идентификатор, систему и номер прогона")
            if key in seen:raise ValueError(f"Дубликат {key}")
            seen.add(key)
            if not r["status"]:continue
            if r["status"] not in ("ok","error","unavailable"):raise ValueError(f"Строка {i}: status")
            if r["status"]=="ok":
                for k in FIELDS[5:]:
                    if not r[k].isdecimal() or (k.startswith("brand") and r[k] not in ("0","1")):
                        raise ValueError(f"Строка {i}: {k}")
                    r[k]=int(r[k])
            yield r


def pct(n,d):
    return round(100*n/d,2) if d else "н/д"


def summarize(rows):
    groups=defaultdict(list)
    for r in rows:
        kind="Брендовые" if r["query_id"].upper().startswith(("N","B")) else "Небрендовые"
        for label in {"ИТОГО",kind,r["intent"]}:
            groups[r["system"],label].append(r)
    for (system,label),g in sorted(groups.items()):
        ok=[r for r in g if r["status"]=="ok"]
        m,c,t,f,u=[sum(r[key] for r in ok) for key in FIELDS[5:]]
        yield dict(system=system,intent=label,attempts=len(g),ok=len(ok),failed=len(g)-len(ok),
                   mentions=m,citations=c,claims=t+f+u,true=t,false=f,unknown=u,
                   mention_pct=pct(m,len(ok)),owned_pct=pct(c,len(ok)),
                   verified_pct=pct(t,t+f+u),false_pct=pct(f,t+f+u),completion_pct=pct(len(ok),len(g)))


def plot(rows,out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    specs=[("mention_pct","Упоминания",lambda r:(r["mentions"],r["ok"])),
           ("owned_pct","Ссылки на официальный сайт",lambda r:(r["citations"],r["ok"])),
           ("verified_pct","Подтверждённые факты",lambda r:(r["true"],r["claims"]))]
    for metric,title,den in specs:
        group=[r for r in rows if r["intent"] in ("Брендовые","Небрендовые") and r[metric]!="н/д"]
        if not group:continue
        labels=[];vals=[]
        for r in group:
            num,d=den(r)
            labels.append(f'{r["system"]} / {r["intent"]} ({num}/{d})')
            vals.append(r[metric])
        fig,ax=plt.subplots(figsize=(10,4))
        bars=ax.barh(labels,vals,color="#236b83")
        ax.set(xlim=(0,112),xlabel="%",title=title+" (в скобках: числитель / знаменатель)")
        for b,v in zip(bars,vals):
            ax.text(min(v+1.5,104),b.get_y()+b.get_height()/2,f"{v:.2f}%",va="center",fontsize=9)
        fig.tight_layout()
        fig.savefig(out/(metric+".png"),dpi=140)
        plt.close(fig)


def prepare(params):
    company,city,service,first,second=params
    if first==second or any(not s.strip() or s[0] in "=+-@" for s in params):
        raise ValueError("Нужны разные системы и непустые названия")
    folder=ROOT/"work"
    folder.mkdir(exist_ok=False)
    (folder/"evidence").mkdir()
    with (ROOT/"data/queries.csv").open(encoding="utf-8-sig") as f:
        qs=list(csv.DictReader(f))
    for q in qs:
        q["question"]=q["question"].replace("[Компания]",company).replace("[Город]",city).replace("[Услуга]",service)
    save(folder/"queries.csv",qs[0].keys(),qs)
    rows=[]
    for tag,system in zip("AB",(first,second)):
        for q in qs:
            for run in ([1,2] if q["query_id"].endswith("01") else [1]):
                code=q["query_id"]
                rows.append(dict(query_id=code,intent=q["intent"],system=system,run=run,
                                 answer_file=f"evidence/{code}_{tag}_{run}.txt"))
    save(folder/"responses.csv",FIELDS+EXTRA,rows)
    for name in ("facts.csv","claims.csv"):
        (folder/name).write_bytes((ROOT/"data"/name).read_bytes())
    print(folder)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("file",nargs="?",type=Path)
    parser.add_argument("--prepare",nargs=5,metavar=("COMPANY","CITY","SERVICE","A","B"))
    args=parser.parse_args()
    if args.prepare:return prepare(args.prepare)
    file=args.file or (ROOT/"data/responses.csv" if (ROOT/"data/responses.csv").exists() else ROOT/"work/responses.csv")
    if not file.exists():
        print("Сначала создайте протокол по инструкции README.md")
        return
    try:
        cases=list(read(file))
    except ValueError as exc:
        parser.error(str(exc))
    rows=list(summarize(cases))
    if not rows:
        print("Заполненных наблюдений нет. Результаты не создавались.")
        return
    out=ROOT/"results"
    (out/"charts").mkdir(parents=True,exist_ok=True)
    save(out/"summary.csv",rows[0].keys(),rows)
    plot(rows,out/"charts")
    for r in rows:
        if r["intent"]=="ИТОГО":print(r)
    print("Основные успешные наблюдения:",sum(r["status"]=="ok" and r["run"]=="1" for r in cases),"/ 40")
    print("Повторов:",sum(r["run"]!="1" for r in cases),"/ 10")


if __name__=="__main__":
    main()
