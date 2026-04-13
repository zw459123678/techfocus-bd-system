from __future__ import annotations

import ast
from copy import deepcopy
from typing import Any, Dict

from app.knowledge.knowledge_router import assemble_capability_assets, select_relevant_company_facts
from app.knowledge.past_performance_router import select_relevant_experience
from app.proposals.notice_id import canonical_notice_id


DEFAULT_COMPANY_PROFILE = {
    "Company": "TechFocus LLC",
    "CAGE": "8YU06",
    "DUNS": "116156259",
    "UEI": "VK6PGKQ6CFN9",
    "GSA MAS": "47QSWA22D0091",
    "Status": "SBA 8(a) Certified | WOSB",
    "Phone": "304-906-8124",
    "Email": "lwang@techfocususa.com",
    "Web": "techfocususa.com",
    "Address": "1601 29th St Suite 1292, Boulder, CO 80301",
    "POC": "Lijuan (Ellie) Wang, Ph.D. | President & CEO",
}


def _first(value: Any, default: str = "") -> str:
    if isinstance(value, list):
        return str(value[0]) if value else default
    return str(value or default)


def _list(value: Any) -> list:
    return list(value) if isinstance(value, list) else []


def _text_list(value: Any, limit: int) -> list:
    return [str(item).strip() for item in _list(value) if str(item).strip()][:limit]


def _normalize_requirement_value(value: Any, default: str = "") -> str:
    if isinstance(value, dict):
        return str(value.get("value") or value.get("code") or default).strip()
    text = str(value or default).strip()
    if not text:
        return default
    if text.startswith("{") and text.endswith("}"):
        try:
            parsed = ast.literal_eval(text)
        except (SyntaxError, ValueError):
            parsed = None
        if isinstance(parsed, dict):
            return str(parsed.get("value") or parsed.get("code") or default).strip()
    return text


def _opportunity_themes(opportunity: Dict[str, Any]) -> Dict[str, bool]:
    text = (
        f"{opportunity.get('title', '')} "
        f"{opportunity.get('agency', '')} "
        f"{opportunity.get('office', '')}"
    ).lower()
    return {
        "monitoring": "monitor" in text,
        "analytics": "analytic" in text or "analysis" in text,
        "development": "develop" in text,
        "sustainment": "sustain" in text or "maintenance" in text,
        "defense": "defense" in text or "dod" in text,
    }


def _notice_id(opportunity: Dict[str, Any]) -> str:
    return canonical_notice_id(opportunity)


def _notice_type(opportunity: Dict[str, Any]) -> str:
    classification = opportunity.get("classification") or {}
    basis = classification.get("classification_basis") or {}
    return str(basis.get("notice_type") or opportunity.get("notice_type") or "")


def _submitted_contact(opportunity: Dict[str, Any]) -> Dict[str, str]:
    contacts = opportunity.get("contacts") or {}
    return {
        "name": contacts.get("primary_name") or "Government Contact",
        "email": contacts.get("primary_email") or "",
        "organization": opportunity.get("agency") or "",
    }


def _company_profile_for(opportunity: Dict[str, Any]) -> Dict[str, str]:
    profile = deepcopy(DEFAULT_COMPANY_PROFILE)
    naics = _first(opportunity.get("naics"), "541511")
    if naics:
        profile["NAICS"] = naics
    return profile


def _selected_company_context(opportunity: Dict[str, Any], requirements: Dict[str, Any]) -> Dict[str, Any]:
    capability_assets = assemble_capability_assets()
    company_facts = select_relevant_company_facts(
        deepcopy(capability_assets.get("company_facts") or {}),
        opportunity,
        requirements or {},
    )
    company_knowledge_base = deepcopy(capability_assets.get("company_knowledge_base") or {})
    relevant_experience = select_relevant_experience(opportunity, requirements or {}, top_n=3)
    company_facts["company_knowledge_base"] = company_knowledge_base
    company_facts["selected_experience"] = relevant_experience
    return company_facts


def _narrative_summary(title: str, agency: str, themes: Dict[str, bool]) -> tuple[str, str, str]:
    focus_phrase = "enterprise software delivery"
    if themes.get("monitoring") and themes.get("analytics"):
        focus_phrase = "continuous monitoring, analytics, and mission software sustainment"
    elif themes.get("development") and themes.get("sustainment"):
        focus_phrase = "application development, sustainment, and operational continuity"

    paragraph_1 = (
        f"TechFocus LLC is positioned to support {agency or 'the customer'} on {title} "
        f"through {focus_phrase}, secure cloud and cyber practices, and disciplined federal delivery."
    )
    paragraph_2 = (
        "As an SBA-certified 8(a) WOSB with an active GSA MAS contract, TechFocus brings "
        "prime-contractor agility together with PhD-level technical leadership across AI, "
        "data engineering, cybersecurity, and enterprise application modernization."
    )
    paragraph_3 = (
        "Our capture posture emphasizes application engineering, monitoring and reporting workflows, "
        "security/compliance support, and program controls so the government can evaluate both "
        "near-term responsiveness and long-term sustainment credibility."
    )
    return paragraph_1, paragraph_2, paragraph_3


def _teaming_rows(themes: Dict[str, bool]) -> list[list[str]]:
    scale_gap = "Short-duration scale-up for development, integration, and sustainment tasks"
    if themes.get("monitoring") or themes.get("analytics"):
        scale_gap = "Short-duration scale-up for monitoring, analytics, and platform sustainment tasks"
    return [
        [
            "Platform engineering surge support",
            scale_gap,
            "Supplemental application engineering capacity",
        ],
        [
            "Cyber / RMF support",
            "Security documentation, vulnerability handling, and compliance artifacts",
            "Focused ISSO / compliance support",
        ],
        [
            "Functional subject-matter advisor",
            "Mission-specific workflow nuance or customer operating-context insight",
            "Advisory support as scope matures",
        ],
    ]


def _positioning_summary(context: Dict[str, Any], limit: int) -> list:
    company_knowledge_base = context.get("company_knowledge_base") or {}
    positioning = company_knowledge_base.get("positioning") or {}
    return _text_list(positioning.get("summary"), limit)


def _positioning_differentiators(context: Dict[str, Any], limit: int) -> list:
    company_knowledge_base = context.get("company_knowledge_base") or {}
    positioning = company_knowledge_base.get("positioning") or {}
    return _text_list(positioning.get("differentiators"), limit) or _text_list(context.get("differentiators"), limit)


def _technical_rows(context: Dict[str, Any], notice_id: str) -> list:
    selected_capabilities = _list(context.get("selected_technical_capabilities"))
    rows = []
    reference_map = {
        "cloud_hosting_migration": notice_id,
        "security_compliance": "FISMA / ATO readiness",
        "web_systems_cms": "Enterprise system operations",
        "ai_ml_analytics": "Mission analytics fit",
        "project_management": "Delivery discipline",
        "content_and_dissemination": "User communication support",
    }
    label_map = {
        "cloud_hosting_migration": "Cloud Hosting & Migration",
        "security_compliance": "Security & Compliance",
        "web_systems_cms": "Web Systems & CMS",
        "ai_ml_analytics": "AI / ML & Analytics",
        "project_management": "Project Management",
        "content_and_dissemination": "Content & Dissemination",
    }
    for item in selected_capabilities[:6]:
        if not isinstance(item, dict):
            continue
        category = str(item.get("category") or "")
        points = _text_list(item.get("items"), 4)
        if not points:
            continue
        rows.append([
            label_map.get(category, category.replace("_", " ").title()),
            ", ".join(points),
            reference_map.get(category, notice_id),
        ])
    if not rows:
        company_knowledge_base = context.get("company_knowledge_base") or {}
        technical = company_knowledge_base.get("technical_capabilities") or {}
        rows = [
            ["Cloud Hosting & Migration", ", ".join(_text_list(technical.get("cloud_hosting_migration"), 4)), notice_id],
            ["Security & Compliance", ", ".join(_text_list(technical.get("security_compliance"), 4)), "FISMA / ATO readiness"],
            ["Web Systems & CMS", ", ".join(_text_list(technical.get("web_systems_cms"), 4)), "Enterprise system operations"],
            ["AI / ML & Analytics", ", ".join(_text_list(technical.get("ai_ml_analytics"), 4)), "Mission analytics fit"],
            ["Project Management", ", ".join(_text_list(technical.get("project_management"), 4)), "Delivery discipline"],
            ["Content & Dissemination", ", ".join(_text_list(technical.get("content_and_dissemination"), 4)), "User communication support"],
        ]
    return [row for row in rows if row[1]]


def _key_personnel_rows(context: Dict[str, Any], notice_type: str = "") -> list:
    personnel = _list(context.get("selected_personnel"))[:6]
    if len(personnel) < 3:
        fallback_personnel = _list((context.get("company_knowledge_base") or {}).get("key_personnel"))[:5]
        merged = list(personnel)
        seen_names = {str(item.get("name") or "") for item in personnel if isinstance(item, dict)}
        for person in fallback_personnel:
            if not isinstance(person, dict):
                continue
            name = str(person.get("name") or "")
            if name and name not in seen_names:
                merged.append(person)
                seen_names.add(name)
            if len(merged) >= 5:
                break
        personnel = merged
    rows = []
    role_based = (notice_type or "").strip().lower() in {"sources_sought", "rfi"}
    for person in personnel:
        if not isinstance(person, dict):
            continue
        expertise = str(person.get("expertise") or "")
        if person.get("selection_reasons"):
            expertise = f"{expertise} | Match: {', '.join(person.get('selection_reasons', [])[:2])}".strip(" |")
        display_name = str(person.get("name") or "")
        display_role = str(person.get("role") or "")
        if role_based and display_role:
            display_name = display_role
        rows.append([
            display_name,
            display_role,
            expertise,
        ])
    return [row for row in rows if row[0]]


def _past_performance_rows(context: Dict[str, Any]) -> list:
    highlights = _list(context.get("selected_past_performance"))[:5]
    rows = []
    for item in highlights:
        if not isinstance(item, dict):
            continue
        rows.append([
            str(item.get("project") or ""),
            str(item.get("agency") or ""),
            str(item.get("scope") or item.get("headline") or "Federal systems support"),
            str(item.get("relevance") or ', '.join(item.get("selection_reasons", [])[:3])),
        ])
    return [row for row in rows if row[0]]


def build_docx_payload_seed_from_opportunity(opportunity: Dict[str, Any]) -> Dict[str, Any]:
    classification = opportunity.get("classification") or {}
    scoring = opportunity.get("scoring") or {}
    requirements = opportunity.get("parsed_requirements") or {}
    submitted_to = _submitted_contact(opportunity)
    notice_id = _notice_id(opportunity)
    company_profile = _company_profile_for(opportunity)
    selected_company_context = _selected_company_context(opportunity, requirements)
    themes = _opportunity_themes(opportunity)
    title = opportunity.get("title") or "Opportunity Response"
    agency = opportunity.get("agency") or ""
    office = opportunity.get("office") or ""
    due_date = opportunity.get("due_date") or ""
    posted_date = opportunity.get("posted_date") or ""
    inactive_date = opportunity.get("inactive_date") or ""
    sam_url = (opportunity.get("links") or {}).get("sam", "")
    go_type = classification.get("go_type") or ""
    win_probability = scoring.get("win_probability", "")
    total_score = scoring.get("total_score", "")
    capability_keywords = ", ".join(requirements.get("capability_keywords") or ["none captured"])
    contract_type = _normalize_requirement_value(requirements.get("contract_type"), "unknown")
    differentiators = _positioning_differentiators(selected_company_context, 6)
    technical_rows = _technical_rows(selected_company_context, notice_id)
    notice_type = _notice_type(opportunity)
    key_personnel_rows = _key_personnel_rows(selected_company_context, notice_type)
    past_performance_rows = _past_performance_rows(selected_company_context)
    executive_paragraphs = _narrative_summary(title, agency, themes)

    payload = {
        "document_type": "capability_statement",
        "template_version": "v4",
        "meta": {
            "title": "CAPABILITY STATEMENT",
            "subtitle": title,
            "banner": f"Sources Sought | {notice_id} | Response Due: {due_date or 'TBD'}",
            "prepared_by": "TechFocus LLC",
            "opportunity_name": title,
            "notice_id": notice_id,
            "agency": agency,
            "office": office,
            "notice_type": notice_type,
            "posted_date": posted_date,
            "deadline": due_date,
            "inactive_date": inactive_date,
            "set_aside": _first(opportunity.get("set_aside")),
            "naics_code": _first(opportunity.get("naics")),
            "url": sam_url,
            "company_profile": company_profile,
            "selected_company_context": selected_company_context,
            "submitted_to": {
                "name": submitted_to["name"],
                "email": submitted_to["email"],
            },
        },
        "sections": [
            {
                "key": "executive_summary",
                "title": "Executive Summary",
                "type": "rich_text",
                "blocks": [
                    {
                        "type": "paragraph",
                        "text": executive_paragraphs[0],
                    },
                    {
                        "type": "paragraph",
                        "text": executive_paragraphs[1],
                    },
                    {
                        "type": "paragraph",
                        "text": executive_paragraphs[2],
                    },
                    {"type": "subheading", "text": "Capture Context"},
                    {
                        "type": "bullet",
                        "text": differentiators[0] if len(differentiators) > 0 else (
                            f"Set-aside / NAICS: {_first(opportunity.get('set_aside'), 'N/A')} / {_first(opportunity.get('naics'), 'N/A')}"
                        ),
                    },
                    {
                        "type": "bullet",
                        "text": f"Agency / office: {agency or 'N/A'} | {office or 'N/A'}",
                    },
                    {
                        "type": "bullet",
                        "text": (
                            f"Classification: {go_type or 'N/A'} with win probability "
                            f"{win_probability if win_probability != '' else 'N/A'} "
                            f"and total score {total_score if total_score != '' else 'N/A'}"
                        ),
                    },
                    {"type": "bullet", "text": f"Prime contact: {company_profile.get('POC')}"},
                    {"type": "bullet", "text": differentiators[1] if len(differentiators) > 1 else f"Primary opportunity office: {office or 'N/A'}"},
                    {"type": "bullet", "text": differentiators[2] if len(differentiators) > 2 else f"Notice type: {_notice_type(opportunity) or 'N/A'}"},
                    {"type": "bullet", "text": differentiators[3] if len(differentiators) > 3 else f"Capability keywords: {capability_keywords}"},
                    {"type": "bullet", "text": differentiators[4] if len(differentiators) > 4 else f"Submitted contact: {submitted_to['name']}"},
                    {"type": "bullet", "text": differentiators[5] if len(differentiators) > 5 else f"Vehicle / certification profile: {company_profile.get('GSA MAS')} | {company_profile.get('Status')}"},
                ],
            },
            {
                "key": "technical_capability_matrix",
                "title": "1. Technical Capability",
                "type": "table_section",
                "intro": (
                    "TechFocus capability areas align to the opportunity's enterprise software, "
                    "monitoring, analytics, security, sustainment, and program-management signals. The matrix "
                    "below shows the primary fit areas and supporting references."
                ),
                "table": {
                    "headers": ["Requirement Area", "TechFocus Capability", "Reference"],
                    "rows": technical_rows,
                },
                "blocks": [
                    {"type": "subheading", "text": "1.1 Enterprise Application Delivery"},
                    {
                        "type": "paragraph",
                        "text": (
                            f"For {title}, TechFocus would position around secure application development, "
                            "platform sustainment, operational visibility, and controlled enhancement of a mission "
                            "software environment serving government stakeholders."
                        ),
                    },
                    {"type": "subheading", "text": "1.2 Security, Compliance, and Data Handling"},
                    {
                        "type": "paragraph",
                        "text": (
                            f"The current opportunity snapshot points to a {contract_type} focused on "
                            f"{'monitoring and analytics' if themes.get('monitoring') or themes.get('analytics') else 'enterprise system support'}. "
                            "That makes data handling discipline, security controls, and controlled deployment "
                            "workflows central to the likely delivery narrative."
                        ),
                    },
                    {"type": "subheading", "text": "1.3 Delivery Governance and Program Controls"},
                    {
                        "type": "paragraph",
                        "text": (
                            "TechFocus combines agile delivery with disciplined federal reporting, "
                            "risk management, quality checkpoints, and traceable compliance artifacts "
                            "to support capture-to-execution continuity."
                        ),
                    },
                    {"type": "subheading", "text": "1.4 Analytics, AI, and Automation"},
                    {
                        "type": "paragraph",
                        "text": (
                            "Where the requirement permits, TechFocus can layer analytics, AI, and "
                            "workflow automation onto enterprise monitoring and reporting processes "
                            "to improve visibility, decision support, and sustainment efficiency."
                        ),
                    },
                ],
            },
            {
                "key": "key_personnel",
                "title": "2. Proposed Key Personnel",
                "type": "table_section",
                "intro": (
                    "TechFocus leadership and technical staff bring federal delivery, AI/ML, "
                    "cybersecurity, cloud, and data-system experience relevant to an early "
                    "capture response."
                ),
                "table": {
                    "headers": ["Name", "Role", "Relevant Expertise"],
                    "rows": key_personnel_rows,
                },
                "blocks": [
                    {"type": "subheading", "text": "2.1 Leadership Designations"},
                    {
                        "type": "paragraph",
                        "text": (
                            f"Primary POC: {company_profile.get('POC')} | "
                            f"{company_profile.get('Email')} | {company_profile.get('Phone')}"
                        ),
                    },
                    {
                        "type": "paragraph",
                        "text": "Technical, data, security, and operations support roles can be scaled based on final scope, interfaces, and transition expectations.",
                    },
                    {
                        "type": "paragraph",
                        "text": (
                            "Additional engineering, data, RMF, and program-control roles would be aligned once "
                            "the government releases fuller scope, interface requirements, sustainment expectations, "
                            "and operating constraints."
                        ),
                    }
                ],
            },
            {
                "key": "past_performance",
                "title": "3. Past Performance and Relevant Experience",
                "type": "table_section",
                "intro": (
                    "TechFocus and its proposed team bring relevant federal delivery experience "
                    "across enterprise systems, analytics, cybersecurity, and mission support."
                ),
                "table": {
                    "headers": ["Project", "Agency", "Scope", "Relevance"],
                    "rows": past_performance_rows,
                },
                "blocks": [
                    {"type": "subheading", "text": "Performance Highlights"},
                    {"type": "highlight", "text": selected_company_context.get("past_performance_highlights", ["Validated federal references should be tailored before external submission."])[0]},
                    {"type": "paragraph", "text": "Representative experience includes federal mission delivery environments where technical execution, reporting discipline, and sustainment credibility mattered to customer success."},
                    {"type": "highlight", "text": selected_company_context.get("past_performance_highlights", ["Secure delivery and operational continuity should be emphasized."])[1] if len(selected_company_context.get("past_performance_highlights", [])) > 1 else "Secure delivery and operational continuity should be emphasized."},
                    {"type": "paragraph", "text": "These examples support a capture narrative centered on secure delivery, enterprise stakeholder support, and continuity of mission operations."},
                    {"type": "highlight", "text": selected_company_context.get("past_performance_highlights", ["Recent contract momentum demonstrates scalable federal delivery capacity."])[2] if len(selected_company_context.get("past_performance_highlights", [])) > 2 else "Recent contract momentum demonstrates scalable federal delivery capacity."},
                    {"type": "paragraph", "text": "As the opportunity matures, these references can be tightened around the final CMATS technical scope, sustainment model, and customer outcomes."},
                ],
            },
            {
                "key": "teaming_strategy",
                "title": "4. Teaming Strategy",
                "type": "table_section",
                "intro": (
                    "TechFocus can serve as prime contractor while using targeted teammates or "
                    "specialized support only where domain expertise or surge capacity strengthens "
                    "overall performance."
                ),
                "table": {
                    "headers": ["Partner / Resource", "Capability Gap Addressed", "Role on Team"],
                    "rows": _teaming_rows(themes),
                },
                "blocks": [
                    {"type": "subheading", "text": "4.1 Prime/Sub Accountability"},
                    {"type": "paragraph", "text": "TechFocus would remain accountable for solution integration, program management, technical delivery, and customer communication."},
                    {"type": "subheading", "text": "4.2 Early Transition Readiness"},
                    {"type": "paragraph", "text": "The team can begin capture, discovery, solution shaping, and transition planning immediately while scaling specialized support to the final requirement."},
                    {"type": "bullet", "text": "Early kickoff and discovery planning"},
                    {"type": "bullet", "text": "Technical environment and compliance readiness review"},
                    {"type": "bullet", "text": "Staffing and teammate alignment as scope firms up"},
                ],
            },
            {
                "key": "key_differentiators",
                "title": "5. Key Differentiators",
                "type": "rich_text",
                "blocks": [
                    {
                        "type": "paragraph",
                        "text": (
                            "The following attributes distinguish TechFocus from other potential offerors "
                            "and represent specific value propositions for this opportunity."
                        ),
                    },
                    {
                        "type": "framed_item",
                        "text": [
                            "Capture-Ready Positioning",
                            (
                                f"The pipeline already classifies this opportunity as "
                                f"{go_type or 'capture-worthy'} with timing actionability "
                                f"{scoring.get('timing_actionability', 'N/A')}, making it suitable "
                                "for early capability positioning and customer discovery."
                            ),
                        ],
                    },
                    {
                        "type": "framed_item",
                        "text": [
                            "Enterprise Software + AI Blend",
                            (
                                "TechFocus can frame the response around core software delivery "
                                "and compliance capability while also speaking credibly to AI and "
                                "analytics-based workflow improvement where appropriate."
                            ),
                        ],
                    },
                    {
                        "type": "framed_item",
                        "text": [
                            "8(a) + Vehicle Alignment",
                            "TechFocus combines SBA 8(a) eligibility with an active GSA MAS vehicle, helping reduce procurement friction where those paths apply.",
                        ],
                    },
                    {
                        "type": "framed_item",
                        "text": [
                            "Federal Research and Mission Pedigree",
                            "Leadership experience spanning national-lab, DoD, and federal modernization environments supports evidence-driven technical delivery.",
                        ],
                    },
                    {
                        "type": "framed_item",
                        "text": [
                            "Cybersecurity and Compliance Depth",
                            "The combined TechFocus and Paragon capability base strengthens ATO, RMF, security documentation, and operational hardening positioning.",
                        ],
                    },
                    {
                        "type": "framed_item",
                        "text": [
                            "Delivery Discipline",
                            "Structured project management, visible risk tracking, and evidence-backed compliance workflows support dependable federal execution.",
                        ],
                    },
                ],
            },
            {
                "key": "market_capacity_confirmation",
                "title": "6. Market Capacity Confirmation",
                "type": "rich_text",
                "blocks": [
                    {
                        "type": "paragraph",
                        "text": (
                            "This draft addresses market-capacity style questions based on the "
                            "live opportunity snapshot rather than a final solicitation package."
                        ),
                    },
                    {"type": "subheading", "text": "Criterion 1"},
                    {
                        "type": "paragraph",
                        "text": (
                            "TechFocus can credibly position around enterprise application "
                            "support, modernization, and disciplined delivery for federal mission systems."
                        ),
                    },
                    {"type": "subheading", "text": "Criterion 2"},
                    {
                        "type": "paragraph",
                        "text": (
                            f"Current extracted signals: contract_type={contract_type}, "
                            f"incumbent_risk={requirements.get('incumbent_risk') or 'unknown'}, "
                            f"timing_actionability={scoring.get('timing_actionability', 'N/A')}."
                        ),
                    },
                    {"type": "subheading", "text": "Criterion 3"},
                    {
                        "type": "paragraph",
                        "text": (
                            "TechFocus uses structured project management, visible risk tracking, "
                            "and compliance-aware delivery controls suitable for performance-based federal work."
                        ),
                    },
                    {"type": "subheading", "text": "Criterion 4"},
                    {
                        "type": "paragraph",
                        "text": (
                            "Our technical infrastructure and staffing model can support application "
                            "delivery, cloud operations, cybersecurity, analytics, and operational reporting workflows."
                        ),
                    },
                    {"type": "subheading", "text": "6.1 Technical Infrastructure Readiness"},
                    {"type": "bullet", "text": "Cloud and hybrid modernization capability with security-first delivery controls"},
                    {"type": "bullet", "text": "Data and analytics engineering support for reporting and operational insight"},
                    {"type": "bullet", "text": "Compliance artifacts and RMF-aligned documentation workflows"},
                    {"type": "bullet", "text": "Program controls and stakeholder reporting suitable for sustainment-oriented federal work"},
                ],
            },
            {
                "key": "points_of_contact_and_closing",
                "title": "7. Points of Contact and Closing",
                "type": "rich_text",
                "blocks": [
                    {
                        "type": "paragraph",
                        "text": (
                            f"Primary government contact captured from the opportunity record: "
                            f"{submitted_to['name']} ({submitted_to['email'] or 'email not captured'}). "
                            "TechFocus is prepared to provide additional technical detail, staffing alignment, "
                            "and relevant references in support of the government's market research."
                        ),
                    },
                    {
                        "type": "paragraph",
                        "text": (
                            "TechFocus appreciates the opportunity to support this requirement and "
                            "is prepared to discuss capability fit, staffing, teaming, and delivery "
                            "approach in greater detail."
                        ),
                    },
                ],
            },
        ],
        "contacts": {
            "primary_poc": {
                "name": "Lijuan (Ellie) Wang, Ph.D.",
                "title": "President & CEO",
                "email": "lwang@techfocususa.com",
                "phone": "304-906-8124",
            },
            "technical_poc": {
                "name": "James Yang, Ph.D.",
                "title": "Technical Lead",
                "email": "james.yang@techfocususa.com",
                "phone": "direct phone to confirm",
            },
            "submitted_to": submitted_to,
        },
        "appendices": [],
    }
    return payload


def build_docx_payload_from_opportunity(opportunity: Dict[str, Any]) -> Dict[str, Any]:
    from app.proposals.template_payload_builder import build_template_payload

    return build_template_payload(opportunity, package_type="capability_statement", docs=None)
