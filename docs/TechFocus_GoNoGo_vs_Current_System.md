# TechFocus Go/No-Go Reference vs Current System

Source reference:
- [TechFocus_GoNoGo_Reference_structured.json](/Users/zengle/.openclaw/workspace/techfocus-bd-system/docs/TechFocus_GoNoGo_Reference_structured.json)
- [TechFocus_GoNoGo_rule_objects.json](/Users/zengle/.openclaw/workspace/techfocus-bd-system/docs/TechFocus_GoNoGo_rule_objects.json)

Status legend:
- `implemented`: clearly present in current logic
- `partial`: partially represented, but weaker or broader than the reference
- `missing`: not explicitly implemented
- `conflicting`: current system behavior contradicts the reference

## Go / No-Go Rule Alignment

### Implemented
- Preferred set-asides such as `8(a)`, `WOSB`, `EDWOSB`, and `small business` are already boosted.
  - Current source: [knowledge_base/rules_config.json](/Users/zengle/.openclaw/workspace/techfocus-bd-system/knowledge_base/rules_config.json)
- Civilian / DoD / AI / data / cloud style core-fit signals are already represented through include keywords and scoring.
  - Current source: [app/rules/rule_engine.py](/Users/zengle/.openclaw/workspace/techfocus-bd-system/app/rules/rule_engine.py)
- TS/SCI, heavy onsite, OCONUS, product/platform dependency, and non-IT field mismatches are already screened in hard-rule logic.
  - Current source: [app/rules/hard_rule_engine.py](/Users/zengle/.openclaw/workspace/techfocus-bd-system/app/rules/hard_rule_engine.py)
- Quick-matrix-like weighted scoring already exists in the current rule and scoring pipeline.
  - Current sources:
    - [app/rules/rule_engine.py](/Users/zengle/.openclaw/workspace/techfocus-bd-system/app/rules/rule_engine.py)
    - [app/opportunity/opportunity_scoring.py](/Users/zengle/.openclaw/workspace/techfocus-bd-system/app/opportunity/opportunity_scoring.py)

### Partial
- SAP-related risk is represented, but the reference is specifically about `SAP BI / BOBJ / Web Intelligence / SAP BW`, while current logic mostly treats `sap` as a broad product/platform flag.
  - Current source: [app/rules/hard_rule_engine.py](/Users/zengle/.openclaw/workspace/techfocus-bd-system/app/rules/hard_rule_engine.py)
- Sole-source / incumbent risk is represented indirectly through competition scoring and broad strategic logic, but not as a crisp hard rule tied to “no set-aside path”.
  - Current sources:
    - [app/opportunity/opportunity_scoring.py](/Users/zengle/.openclaw/workspace/techfocus-bd-system/app/opportunity/opportunity_scoring.py)
    - [knowledge_base/rules_config.json](/Users/zengle/.openclaw/workspace/techfocus-bd-system/knowledge_base/rules_config.json)
- Very large prime pursuit is partially handled through scoring and proposal evidence selection, but the `$50M+` conditional gate is not explicit.
- Healthcare / HIPAA appears partially supported through staff fit and keyword handling, but not as a formal “conditional review” rule.
- “Paragon adds DoD/cyber credentials” is operationally true in knowledge/proposal logic, but not currently represented as a clean positive rule object in go/no-go scoring.

### Missing
- State / local government hard stop is not explicitly implemented.
- Informatica hard stop is not explicitly implemented.
- COBOL / mainframe hard stop is not explicitly implemented.
- Radio / telecom / SATCOM / RF engineering hard stop is not explicitly implemented.
- Remote / Colorado staffing feasibility is not explicitly scored as a go signal.
- Secret-classified work as a distinct conditional rule is not explicitly separated from the broader clearance logic.
- Large-prime-over-$50M conditional review is not explicitly encoded.

## Proposal Policy Alignment

### Implemented
- Placeholder detection exists in proposal validation and stage checks.
  - Current sources:
    - [app/proposals/proposal_quality.py](/Users/zengle/.openclaw/workspace/techfocus-bd-system/app/proposals/proposal_quality.py)
    - [app/proposals/stage_validation.py](/Users/zengle/.openclaw/workspace/techfocus-bd-system/app/proposals/stage_validation.py)
- Key personnel are already selected automatically based on opportunity fit.
  - Current sources:
    - [app/knowledge/knowledge_router.py](/Users/zengle/.openclaw/workspace/techfocus-bd-system/app/knowledge/knowledge_router.py)
    - [app/proposals/docx_payload_builder.py](/Users/zengle/.openclaw/workspace/techfocus-bd-system/app/proposals/docx_payload_builder.py)

### Partial
- Submission readiness is partially enforced through template contract and quality checks, but there is not yet a full policy layer that says “do not send / do not finalize unless submission-ready”.
- Natural-language quality is partially enforced by cleanup and AI prompting, but not with a strict policy validator beyond markdown residue checks.

### Missing
- “Default output format is PDF unless required otherwise” is not implemented. The system currently generates `.docx` as the primary final artifact.
- “RFI responses should prefer role-based descriptions instead of named personnel unless explicitly requested” is not explicitly enforced.

### Conflicting
- The reference says Paragon must be described only as a subcontractor / teaming partner until closing.
- Current knowledge base still contains contradictory language stating Paragon “has been acquired”.
  - Conflicting source: [knowledge_base/combined_company_profile.json](/Users/zengle/.openclaw/workspace/techfocus-bd-system/knowledge_base/combined_company_profile.json)

## Highest-Priority Gaps To Fix

1. Add explicit hard-stop rules for:
- state / local government
- Informatica
- COBOL / mainframe
- RF / telecom / SATCOM

2. Add an explicit incumbent / sole-source + no-set-aside-path disqualifier.

3. Fix the Paragon wording conflict in the knowledge base before it leaks into proposal generation.

4. Decide whether the proposal output policy should remain `.docx` first or be changed to “PDF by default” to match the reference.

5. Add a proposal policy guardrail for:
- role-based personnel wording in RFI / sources sought
- submission-ready gate before outbound send
