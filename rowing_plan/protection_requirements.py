"""Diagnostic-only contextual workout protection for F.5c.C/C.1."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from types import MappingProxyType
from typing import Any, Mapping

from .training_policy import DEFAULT_TRAINING_POLICY, TrainingPolicy

PROTECTION_REQUIREMENTS_VERSION = "r9f5c-c1-protection-requirements-v2"
PROTECTION_POLICY_IDS = ("F24", "F27", "F28", "F29", "F32", "F34", "F36", "F37", "F38", "F51", "OP-07", "OP-08", "OP-09", "OP-14", "OP-18", "OP-19", "OP-34", "OP-35")
_ROLES = frozenset(("primary_developmental", "supporting_developmental", "maintenance", "technical", "recovery", "optional_supplemental"))
_OP18 = {"controlled_developmental": (0, 1), "single_maximal_sprint": (1, 2), "single_maximal_head_race": (1, 3), "multiple_maximal_sprints": (1, 3), "multiple_maximal_head_races": (2, 4), "demanding_multi_day": (2, 5)}

@dataclass(frozen=True)
class ProtectionRequirements:
    version: str; policy_version: str; evaluation_stage: str; applicable_policy_ids: tuple[str, ...]
    existing_guard_inventory: tuple[Mapping[str, Any], ...]; combined_training_context: Mapping[str, Any]
    developmental_considerations: tuple[Mapping[str, Any], ...]; interaction_findings: tuple[Mapping[str, Any], ...]
    race_shadow_guidance: tuple[Mapping[str, Any], ...]; competition_context: tuple[Mapping[str, Any], ...]
    assessment_context: Mapping[str, Any]; assessment_considerations: tuple[Mapping[str, Any], ...]
    limitations: tuple[str, ...]; diagnostic_only: bool = True; private_readiness_used: bool = False; prescription_unchanged: bool = True
    def __post_init__(self) -> None:
        if self.evaluation_stage not in {"pre_placement_evidence", "post_materialization_candidate"}: raise ValueError("protection_requirements_stage_invalid")
        object.__setattr__(self, "applicable_policy_ids", tuple(sorted(set(self.applicable_policy_ids))))
        for field in ("existing_guard_inventory", "developmental_considerations", "interaction_findings", "race_shadow_guidance", "competition_context", "assessment_considerations"):
            object.__setattr__(self, field, tuple(MappingProxyType(dict(item)) for item in getattr(self, field)))
        for field in ("combined_training_context", "assessment_context"): object.__setattr__(self, field, MappingProxyType(dict(getattr(self, field))))
        object.__setattr__(self, "limitations", tuple(sorted(set(self.limitations))))
    def to_dict(self) -> dict[str, Any]:
        items = lambda values: [dict(item) for item in values]
        return {"version": self.version, "policy_version": self.policy_version, "evaluation_stage": self.evaluation_stage, "applicable_policy_ids": list(self.applicable_policy_ids), "existing_guard_inventory": items(self.existing_guard_inventory), "combined_training_context": dict(self.combined_training_context), "developmental_considerations": items(self.developmental_considerations), "interaction_findings": items(self.interaction_findings), "race_shadow_guidance": items(self.race_shadow_guidance), "competition_context": items(self.competition_context), "assessment_context": dict(self.assessment_context), "assessment_considerations": items(self.assessment_considerations), "limitations": list(self.limitations), "diagnostic_only": self.diagnostic_only, "private_readiness_used": self.private_readiness_used, "prescription_unchanged": self.prescription_unchanged}

def _date(value: Any) -> date | None:
    try: return date.fromisoformat(str(value))
    except (TypeError, ValueError): return None
def _relative(value: int, envelope: tuple[int, int]) -> str: return "below" if value < envelope[0] else "above" if value > envelope[1] else "within"
def _inventory(policy: TrainingPolicy) -> tuple[Mapping[str, Any], ...]:
    r = {x.key: x for x in policy.rules}
    return ({"kind":"hard","source_symbol":"evaluate_sequence_constraint","rule_key":"quality_minimum_spacing_days","value":r["quality_minimum_spacing_days"].value,"boundary":"same_or_next_day_quality"},{"kind":"hard","source_symbol":"evaluate_sequence_constraint","rule_key":"strength_minimum_spacing_days","value":r["strength_minimum_spacing_days"].value,"boundary":"same_or_next_day_strength"},{"kind":"hard","source_symbol":"evaluate_sequence_constraint","rule_key":"race_recovery_days_by_priority","value":r["race_recovery_days_by_priority"].value,"boundary":"priority_based_post_race"},{"kind":"soft","source_symbol":"evaluate_sequence_constraint","rule_key":"race_soft_recovery_days_by_priority","value":r["race_soft_recovery_days_by_priority"].value,"boundary":"priority_based_post_race"},{"kind":"hard","source_symbol":"evaluate_sequence_constraint","rule_key":"multiple_race_load_additional_recovery_day","value":r["multiple_race_load_additional_recovery_day"].value,"boundary":"multiple_races_within_7_days"})

def _development(exposures, roles, recommendation, intent):
    result=[]
    for x in exposures:
        role=roles.get(str(x.get("exposure_id")), x.get("developmental_role")); role=str(role) if role in _ROLES else "unknown"
        result.append({"exposure_id":x.get("exposure_id"),"role":role,"purpose":x.get("purpose"),"protection_basis":"developmental_purpose_not_intensity_alone","primary_emphasis":recommendation.get("primary_emphasis"),"recovery_intent":intent.get("overall_intent"),"consideration":"protect_key_developmental_stimulus" if role=="primary_developmental" else "contextual_role_not_ranked" if role!="unknown" else "role_unknown_not_invented","status":x.get("status"),"evidence_provenance":x.get("provenance",[])})
    return tuple(result or ({"exposure_id":None,"role":"unknown","purpose":None,"protection_basis":"developmental_purpose_not_intensity_alone","primary_emphasis":recommendation.get("primary_emphasis"),"recovery_intent":intent.get("overall_intent"),"consideration":"role_unknown_not_invented","status":"no_exposure_role_source","evidence_provenance":[]},))

def _interactions(exposures, roles):
    eligible=lambda x: x.get("active_demand_eligible", True)
    rows=[x for x in exposures if x.get("physical_category")=="rowing_specific" and eligible(x)]; strengths=[x for x in exposures if (x.get("physical_category")=="strength" or x.get("strength_exposure")) and eligible(x)]; result=[]
    for row in rows:
      for strength in strengths:
        row_day, strength_day = _date(row.get("date")), _date(strength.get("date"))
        gap = abs((row_day - strength_day).days) if row_day and strength_day else None
        explicit = str(strength.get("exposure_id")) in set(row.get("interaction_exposure_ids", ())) or str(row.get("exposure_id")) in set(strength.get("interaction_exposure_ids", ()))
        guard_relevant = gap == 1 and (str(row.get("physiological_band") or "").upper() in {"AT", "TR", "AN", "PP"} or "explosive" in str(strength.get("purpose") or ""))
        if gap != 0 and not guard_relevant and not explicit:
            continue
        relationship = "same_day_combined_training" if gap == 0 else "adjacent_existing_guard_context" if guard_relevant else "explicit_contextual_relationship"
        purpose=str(strength.get("strength_purpose_subtype") or strength.get("purpose") or "unknown"); band=str(row.get("physiological_band") or "").upper(); muscular=((strength.get("dimensions") or {}).get("muscular") or {}).get("status")
        if "mobility" in purpose or "stability" in purpose: code,status="technical_with_mobility_or_stability","contextually_compatible_not_safety_proof"
        elif band=="PP" and ("explosive" in purpose or strength.get("explosive_strength")): code,status="peak_power_with_explosive_strength_neuromuscular_overlap","protect_key_stimulus_and_review_order"
        elif str(row.get("purpose")) in {"easy_aerobic","easy_endurance"} and "maintenance" in purpose and strength.get("strength_familiar") is True: code,status="easy_endurance_with_familiar_maintenance_strength","conditional_compatibility"
        elif str(row.get("purpose")) in {"long_aerobic","sustained_endurance"} and muscular not in {"not_substantial_by_default","not_applicable"}: code,status="sustained_endurance_with_substantial_or_unknown_strength","protect_key_stimulus_and_review_separation"
        elif "strength_endurance" in purpose or str(row.get("purpose"))=="aerobic_strength_endurance": code,status="overlapping_muscular_endurance_stimulus","contextual_review"
        else: code,status="strength_purpose_or_demand_unknown","unresolved_evidence"
        result.append({"rowing_exposure_id":row.get("exposure_id"),"strength_exposure_id":strength.get("exposure_id"),"relationship":relationship,"date_gap_days":gap,"consideration":code,"status":status,"developmental_role":roles.get(str(row.get("exposure_id")),row.get("developmental_role","unknown")),"authority_and_preference_separate":True,"timing_status":"unknown_date_only_unless_explicitly_recorded","existing_guard_owner":"evaluate_sequence_constraint","policy_ids":["OP-08","OP-09"]})
    return tuple(result)

def _races(exposures, policy):
    rules={x.key:x for x in policy.rules}; result=[]
    for x in (x for x in exposures if x.get("purpose")=="race"):
      demand=x.get("race_demand") if isinstance(x.get("race_demand"),Mapping) else {}; kind,effort,count,multi=demand.get("event_type"),demand.get("effort_intent"),demand.get("event_count"),demand.get("multi_day"); classification=None
      if demand.get("controlled_developmental") is True: classification="controlled_developmental"
      elif effort=="maximal" and multi is True: classification="demanding_multi_day"
      elif effort=="maximal" and kind=="sprint" and count==1: classification="single_maximal_sprint"
      elif effort=="maximal" and kind=="head" and count==1: classification="single_maximal_head_race"
      elif effort=="maximal" and kind=="sprint" and isinstance(count,int) and count>1: classification="multiple_maximal_sprints"
      elif effort=="maximal" and kind=="head" and isinstance(count,int) and count>1: classification="multiple_maximal_head_races"
      if classification is None: result.append({"exposure_id":x.get("exposure_id"),"status":"insufficient_evidence_to_classify_op18_envelope","reason":"supported_event_type_effort_intent_and_episode_demand_required","op18_guidance":"shadow_only_no_exact_duration_selected"}); continue
      priority=str(demand.get("priority",x.get("priority","B"))); hard=int(rules["race_recovery_days_by_priority"].value.get(priority,rules["race_recovery_days_by_priority"].value["B"])); soft=int(rules["race_soft_recovery_days_by_priority"].value.get(priority,rules["race_soft_recovery_days_by_priority"].value["B"])); extension=isinstance(count,int) and count>1
      if extension: hard+=int(rules["multiple_race_load_additional_recovery_day"].value)
      envelope=_OP18[classification]; hc,sc=_relative(hard,envelope),_relative(soft,envelope)
      result.append({"exposure_id":x.get("exposure_id"),"status":"classified_shadow_only","classification":classification,"candidate_protected_days":list(envelope),"policy_id":"OP-18","existing_guard_days":{"hard":hard,"soft":soft,"multiple_race_extension_accounted":extension},"comparison":hc if hc==sc else "mixed_overlap","hard_comparison":hc,"soft_comparison":sc,"does_not_change_enforcement":True})
    return tuple(result)

def _competition(exposures):
    races=sorted((x for x in exposures if x.get("purpose")=="race" and _date(x.get("date"))),key=lambda x:(_date(x["date"]),str(x.get("exposure_id")))); groups=[]
    for x in races:
      if not groups or (_date(x["date"])-_date(groups[-1][-1]["date"])).days>7: groups.append([x])
      else: groups[-1].append(x)
    result=[]
    for index,group in enumerate(groups): result.append({"context_id":f"connected_competition:{index+1}","kind":"connected_within_7_days" if len(group)>1 else "single_competition","event_ids":[x.get("exposure_id") for x in group],"episode_ids":sorted({x.get("episode_id") for x in group if x.get("episode_id")}),"event_load_not_duplicated":True,"no_stacked_recovery_or_taper":True,"policy_id":"OP-19"})
    for left,right in zip(races,races[1:]):
      gap=(_date(right["date"])-_date(left["date"])).days
      if 8<=gap<=14: result.append({"context_id":f"interaction:{left.get('exposure_id')}:{right.get('exposure_id')}","kind":"interaction_review_8_to_14_days","event_ids":[left.get("exposure_id"),right.get("exposure_id")],"gap_days":gap,"policy_id":"OP-19","status":"review_only_no_stacking"})
    return tuple(result)

def _assessments(exposures):
    result=[]
    for x in exposures:
      a=x.get("assessment")
      if not isinstance(a,Mapping): continue
      dimensions=x.get("dimensions") or {}; result.append({"exposure_id":x.get("exposure_id"),"assessment_id":a.get("measurement_id"),"effort_intent":a.get("effort_intent") or "unspecified","protocol":a.get("protocol"),"status":x.get("status"),"prospective":x.get("observation_kind")!="historical_observation","measured_work_duration_seconds":a.get("duration_seconds"),"full_session_physical_duration_minutes":x.get("physical_duration_minutes"),"full_session_duration_status":"unknown_not_invented" if x.get("physical_duration_minutes") is None else "known","demand_dimensions":{k:v for k,v in dimensions.items() if k in {"cardiovascular","metabolic","muscular","neuromuscular","mechanical"}},"compatible_quality_exposure_consideration":"advisory_only_may_replace_not_add","existing_guard_owner":"evaluate_sequence_constraint","policy_ids":["OP-14","OP-34","OP-35"]})
    return tuple(result)

def build_protection_requirements(*, recovery_demand: Mapping[str, Any], recovery_intent: Mapping[str, Any], dated_constraints: Mapping[str, Any], development_recommendation: Mapping[str, Any], evaluation_stage: str="pre_placement_evidence", developmental_roles: Mapping[str,str]|None=None, policy: TrainingPolicy=DEFAULT_TRAINING_POLICY) -> ProtectionRequirements:
    exposures=tuple(x for x in recovery_demand.get("exposure_characteristics",()) if isinstance(x,Mapping)); roles=developmental_roles or {}; combined=dict(dated_constraints.get("combined_session") or {}); combined.update({"demanding_double_authorization":dated_constraints.get("demanding_double_authorization","unknown"),"within_day_timing":"unknown_date_only_unless_explicitly_recorded","authorization_cannot_bypass_existing_guard":True,"contextual_suitability":"not_inferred_from_permission"}); assessments=_assessments(exposures)
    return ProtectionRequirements(PROTECTION_REQUIREMENTS_VERSION,policy.version,evaluation_stage,PROTECTION_POLICY_IDS,_inventory(policy),combined,_development(exposures,roles,development_recommendation,recovery_intent),_interactions(exposures,roles),_races(exposures,policy),_competition(exposures),{"occurrence_count":len(assessments),"no_duplicate_physical_load":True,"assessment_identity_references":[x.get("exposure_id") for x in assessments]},assessments,("existing_guards_remain_authoritative","op18_is_advisory_shadow_guidance","date_only_does_not_establish_separation","no_new_spacing_or_acceptance_gate","production_role_and_race_demand_fields_may_be_unavailable","post_materialization_is_prospective_not_completed"))
