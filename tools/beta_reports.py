"""Aggregate voluntary structured Finnvest test reports locally; no network or account data."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

VERSION = "4.1.0"
CATALOG = json.loads((Path(__file__).parent / "beta_catalog.json").read_text(encoding="utf-8"))
SCENARIOS = {s["id"]:s["title"] for s in CATALOG["scenarios"]}
REPORT_BYTES = 32768
MAX_REPORTS = 100
class InvalidReport(ValueError):pass

def strict_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise InvalidReport("Duplicate field")
        result[key]=value
    return result

def validate_report(value):
    if not isinstance(value,dict) or set(value)!={"schema","release","device","results"}:
        raise InvalidReport("Unexpected report fields")
    if type(value["schema"]) is not int or value["schema"]!=1 or value["release"]!=VERSION:
        raise InvalidReport("Unsupported report version")
    if value["device"] not in CATALOG["devices"]:
        raise InvalidReport("Unrecognized device category")
    rows=value["results"]
    if not isinstance(rows,list) or len(rows)>len(SCENARIOS):
        raise InvalidReport("Invalid result count")
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","outcome","issue","impact","frequency"}:
            raise InvalidReport("Unexpected result fields")
        if not isinstance(row["id"],str) or row["id"] not in SCENARIOS or row["id"] in seen:
            raise InvalidReport("Unknown or duplicate scenario")
        seen.add(row["id"])
        if row["outcome"] not in CATALOG["outcomes"]:
            raise InvalidReport("Invalid result")
        if row["outcome"] in ("pass","not-applicable"):
            if any(row[k] is not None for k in ("issue","impact","frequency")):
                raise InvalidReport("Unexpected issue details")
        elif any(row[key] not in CATALOG[collection] for key,collection in (("issue","issues"),("impact","impacts"),("frequency","frequency"))):
            raise InvalidReport("Invalid issue category")
    return value

def load_report(path):
    try:
        with path.open("rb") as file:raw=file.read(REPORT_BYTES+1)
        if len(raw)>REPORT_BYTES:raise InvalidReport("Report exceeds size limit")
        value=json.loads(raw.decode("utf-8"),object_pairs_hook=strict_object)
        return validate_report(value)
    except (OSError,UnicodeError,json.JSONDecodeError,RecursionError,TypeError) as exc:
        raise InvalidReport("Unreadable or malformed report") from None

def aggregate(reports):
    if len(reports)>MAX_REPORTS:raise InvalidReport("Too many reports")
    scenario_counts={id:Counter({o:0 for o in CATALOG["outcomes"]}) for id in SCENARIOS}
    issue_counts=Counter();devices=Counter();outcomes=Counter()
    for report in reports:
        validate_report(report)
        devices[report["device"]]+=1
        for row in report["results"]:
            scenario_counts[row["id"]][row["outcome"]]+=1
            outcomes[row["outcome"]]+=1
            if row["outcome"] in ("fail","blocked"):
                issue_counts[(row["id"],row["issue"],row["impact"],row["outcome"])]+=1
    priority={"blocks-task":0,"degrades-experience":1,"cosmetic":2}
    issues=[{"scenario":id,"title":SCENARIOS[id],"issue":issue,"impact":impact,"outcome":outcome,"observations":n}
            for (id,issue,impact,outcome),n in issue_counts.items()]
    issues.sort(key=lambda x:(x["issue"]!="privacy-concern",priority[x["impact"]],-x["observations"],x["scenario"],x["issue"],x["outcome"]))
    return {"release":VERSION,"reports":len(reports),"observations":sum(outcomes.values()),"outcomes":dict(outcomes),"device_categories":dict(devices),
            "scenarios":[{"id":id,"title":title,"counts":dict(scenario_counts[id]),"unrecorded":len(reports)-sum(scenario_counts[id].values())} for id,title in SCENARIOS.items()],
            "issues":issues,"production_certified":False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports",type=Path,nargs="+",help="Voluntarily shared structured local JSON files")
    parser.add_argument("--json",action="store_true",help="Output aggregate JSON to stdout")
    args=parser.parse_args()
    if len(args.reports)>MAX_REPORTS:
        print("Too many reports; limit is 100.",file=sys.stderr);return 2
    reports=[]
    for i,path in enumerate(args.reports,1):
        try:reports.append(load_report(path))
        except InvalidReport:
            print(f"Report #{i} rejected: invalid, unsupported, oversized or unexpected data. No report contents printed.",file=sys.stderr);return 2
    result=aggregate(reports)
    if args.json:print(json.dumps(result,indent=2))
    else:
        print(f"Finnvest {VERSION}: {result['reports']} reports, {result['observations']} manual observations")
        print("Outcomes:",", ".join(f"{o}: {result['outcomes'].get(o,0)}" for o in CATALOG["outcomes"]))
        print("\nPrivacy concerns first, then issues by task impact (observations, not unique users):")
        for row in result["issues"]:
            print(f"- {row['impact']}: {row['title']} / {row['issue']} ({row['outcome']}, {row['observations']})")
        if not result["issues"]:print("No problems or blocked tasks recorded in these submitted reports.")
        print("\nMissing observations:")
        for row in result["scenarios"]:
            if row["unrecorded"]:print(f"- {row['title']}: {row['unrecorded']} report(s) missing a result")
        print("\nManual observations only; not evidence of production certification.")
    return 0

if __name__=="__main__":raise SystemExit(main())
