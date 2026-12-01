#!/usr/bin/env python3
"""D.B.5.3b read-only local component and complete-V3 measurements."""
from __future__ import annotations
import hashlib, json, statistics, sys
from datetime import date, timedelta
from pathlib import Path
from collections.abc import Mapping
from time import perf_counter_ns

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from fastapi.encoders import jsonable_encoder
from scripts.benchmark_recovery_search import CONFIGS, SCENARIOS, scenario_j
from rowing_plan.training_days import _apply_recovery_aware_placement
from rowing_plan.diagnostic_v3 import generate_v3_diagnostic_report, public_v3_diagnostic_payload
from services.api.tests.disposable_browser_fixture import synthetic_profile

R4_CASES=(("A",None,37),("F",None,37),("G",None,37),("J",7,37),("J",14,37),("J",28,37),("K",None,37),("F",None,145),("J",28,145),("K",None,145))

def size(value): return len(json.dumps(jsonable_encoder(value),sort_keys=True,separators=(",", ":")).encode())
def digest(value): return hashlib.sha256(json.dumps(jsonable_encoder(value),sort_keys=True,separators=(",", ":")).encode()).hexdigest()
def limits(c):
 e,f,s,a=CONFIGS[c]; return {"max_evaluations":e,"max_first_operation_alternatives":f,"max_second_operation_alternatives":s,"max_raw_generation_attempts":a}
def fixture(s,h):
 original,kwargs,_=(scenario_j(h) if s=="J" else SCENARIOS[s]()); kwargs=dict(kwargs); kwargs.pop("candidate_paths",None); return original,kwargs
def breakdown(obj):
 normalized=jsonable_encoder(obj); full=size(normalized); rows=[]
 for key,value in normalized.items():
  value_size=size(value); key_size=len(json.dumps(key,separators=(",", ":")).encode())
  rows.append({"field":key,"value_bytes":value_size,"key_bytes":key_size,"field_syntax_bytes":key_size+1,"record_count":len(value) if isinstance(value,(list,dict)) else None})
 syntax=2+max(0,len(rows)-1)+sum(row["field_syntax_bytes"] for row in rows)
 assert sum(row["value_bytes"] for row in rows)+syntax==full
 return {"complete_bytes":full,"top_level":sorted(rows,key=lambda x:x["value_bytes"],reverse=True),"container_and_key_bytes":syntax}
def r4_case(s,h,c):
 original,kwargs=fixture(s,h); result=_apply_recovery_aware_placement(original,**kwargs,search_limits=limits(c)); p=result.preference_context["recovery_placement"]
 nested={k:{"bytes":size(p[k]),"count":len(p[k]) if isinstance(p[k],(list,dict)) else None} for k in ("daily_placement_context_by_candidate","candidate_contextual_findings","candidate_projection_summaries","candidate_eligibility","candidate_comparisons","complete_rest_accounting","complete_rest_capacity_proof","recovery_reconciliation_evidence","recovery_reconciliation_handoff") if k in p}
 repetition={}
 for key in ("daily_placement_context_by_candidate","candidate_contextual_findings"):
  if isinstance(p.get(key),Mapping):
   hashes=[digest(v) for v in p[key].values()]; repetition[key]={"candidate_records":len(hashes),"unique_exact_content":len(set(hashes)),"repeated_exact_records":len(hashes)-len(set(hashes))}
 return {"scenario":s,"horizon_days":h,"configuration":c,"breakdown":breakdown(p),"nested":nested,"repetition":repetition,"search":p["search"],"conservation":p["recovery_placement_result"]["conservation"],"selected":p["selected_candidate_id"]}
def profile(days,mixed=False):
 p=synthetic_profile(); start=date(2026,11,16); p["season"]={"start_date":start.isoformat(),"end_date":(start+timedelta(days=days-1)).isoformat()}; p["weekly_availability"]=[{"weekday":d,"available":True,"max_training_minutes":90,"rowing_modes":["erg"]} for d in ("monday","tuesday","wednesday","thursday","friday","saturday","sunday")]
 p["athlete"].update({"current_weekly_training_minutes":300,"current_approx_weekly_rowing_minutes":210,"current_rowing_sessions_per_week":4}); p["training_context"]={"current_strength_sessions_per_week":2,"typical_strength_duration_minutes":45}
 if mixed:
  p["tests"]={"testing_blocks":[{"performance_tests":[{"test_type":"2k","date":"2026-11-10","result_seconds":480}]}]}; p["dated_training_constraints"]=[{"date":"2026-11-18","fixed_rest":True,"authority":"athlete"}]
 return p
def summary(vals): return {"count":len(vals),"min_ns":min(vals),"median_ns":statistics.median(vals),"max_ns":max(vals),"sample_stdev_ns":statistics.stdev(vals) if len(vals)>1 else 0}
def v3_case(name,days,mixed):
 p=profile(days,mixed); plan=date(2026,11,16)
 def one():
  timings={}; counts={}; started=perf_counter_ns(); report=generate_v3_diagnostic_report(p,planning_date=plan,diagnostic_timings_ms=timings,diagnostic_counts=counts); total=perf_counter_ns()-started
  started=perf_counter_ns(); public=public_v3_diagnostic_payload(report); public_norm=jsonable_encoder(public); norm=perf_counter_ns()-started
  started=perf_counter_ns(); body=json.dumps(public_norm,sort_keys=True,separators=(",", ":")).encode(); serial=perf_counter_ns()-started
  assert report["conservation"]["pass"] and report["recovery_placement"]["search"]["r5_r6_called"] is False
  return {"total_ns":total,"normalization_ns":norm,"serialization_utf8_ns":serial,"complete_public_bytes":size(public),"public_response_bytes":len(body),"recovery_placement_bytes":size(report["recovery_placement"]),"calendar_days":len(report["calendar"]),"components":sum(len(x["components"]) for x in report["calendar"]),"evaluations":report["recovery_placement"]["search"]["evaluations"],"acceptance":report["prescription_acceptance"]["acceptance_status"],"r4_timing_ms":timings.get("r4_training_days"),"report_top_level":breakdown(public)}
 unwarmed=one(); [one() for _ in range(2)]; obs=[one() for _ in range(5)]; base={k:obs[0][k] for k in ("calendar_days","components","evaluations","acceptance")}; assert all({k:x[k] for k in base}==base for x in obs)
 return {"case":name,"days_requested":days,"mixed_authority_history":mixed,"unwarmed":unwarmed,"warmups":2,"repetitions":5,"observations":obs,"timings":{k:summary([x[k] for x in obs]) for k in ("total_ns","normalization_ns","serialization_utf8_ns")},"stable":base}
def main():
 out=ROOT/"docs/RECOVERY_AWARE_DB_SEARCH_COMPONENT_AND_V3_PERFORMANCE.json"
 document=json.loads(out.read_text()) if out.exists() else {"version":"D.B.5.3b","r4_component_cases":[],"v3_cases":[],"scope":"local direct diagnostic construction; public payload is endpoint content before JSONResponse envelope/transport","memory":"unmeasured"}
 r4=[r4_case(*x) for x in R4_CASES]; document["r4_component_cases"]=r4
 completed={item["case"] for item in document["v3_cases"]}
 v3=[]
 for case in (("short_supported",3,False),("seven_day",7,False),("fourteen_day",14,False),("twentyeight_day",28,False),("mixed_authority_history",7,True)):
  if case[0] not in completed: document["v3_cases"].append(v3_case(*case))
  out.write_text(json.dumps(jsonable_encoder(document),indent=2,sort_keys=True)+"\n")
if __name__=="__main__": main()
