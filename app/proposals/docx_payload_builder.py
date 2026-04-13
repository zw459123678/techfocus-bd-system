from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict

from app.knowledge.knowledge_router import assemble_capability_assets, select_relevant_company_facts
from app.knowledge.past_performance_router import select_relevant_experience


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


def _notice_id(opportunity: Dict[str, Any]) -> str:
    return (
        opportunity.get("solicitation_number")
        or opportunity.get("source_record_id")
        or opportunity.get("opportunity_id")
        or "unknown_notice"
    )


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
    relevant_experience = select_relevant_experience(opportunity, requirements or {}, top_n=3)
    company_facts["selected_experience"] = relevant_experience
    return company_facts


def build_docx_payload_seed_from_opportunity(opportunity: Dict[str, Any]) -> Dict[str, Any]:
    classification = opportunity.get("classification") or {}
    scoring = opportunity.get("scoring") or {}
    requirements = opportunity.get("parsed_requirements") or {}
    submitted_to = _submitted_contact(opportunity)
    notice_id = _notice_id(opportunity)
    company_profile = _company_profile_for(opportunity)
    selected_company_context = _selected_company_context(opportunity, requirements)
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

    payload = {
        "document_type": "capability_statement",
        "template_version": "v1",
        "meta": {
            "title": "CAPABILITY STATEMENT",
            "subtitle": title,
            "banner": f"Sources Sought | {notice_id} | Response Due: {due_date or 'TBD'}",
            "prepared_by": "TechFocus LLC",
            "opportunity_name": title,
            "notice_id": notice_id,
            "agency": agency,
            "office": office,
            "notice_type": _notice_type(opportunity),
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
                        "text": (
                            f"TechFocus is prepared to support {agency or 'the customer'} for "
                            f"{title} ({notice_id}). This draft capability statement is generated "
                            "from a live opportunity snapshot and is intended as an early capture "
                            "artifact seed rather than a final AI-tailored priced proposal."
                        ),
                    },
                    {"type": "subheading", "text": "Capture Context"},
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
                    {
                        "type": "bullet",
                        "text": (
                            f"Set-aside / NAICS: "
                            f"{_first(opportunity.get('set_aside'), 'N/A')} / "
                            f"{_first(opportunity.get('naics'), 'N/A')}"
                        ),
                    },
                ],
            },
            {
                "key": "technical_capability_matrix",
                "title": "1. Technical Capability",
                "type": "table_section",
                "intro": (
                    "The available opportunity snapshot is concise, so this draft maps the known "
                    "requirement signals to the most relevant enterprise software, compliance, "
                    "analytics, and modernization capabilities TechFocus would position in a "
                    "capture response."
                ),
                "table": {
                    "headers": ["Requirement Area", "TechFocus Capability", "Reference"],
                    "rows": [
                        [
                            "Enterprise tracking system support",
                            "Custom software delivery, application modernization, and operational support for mission systems",
                            notice_id,
                        ],
                        [
                            "ATO / compliance readiness",
                            "Security documentation support, compliance-oriented engineering, and controlled delivery workflows",
                            "parsed_requirements.capability_keywords",
                        ],
                        [
                            "AI / analytics enhancement",
                            "AI/ML, analytics, and workflow automation capabilities that can improve enterprise tracking and reporting",
                            "parsed_requirements.capability_keywords",
                        ],
                    ],
                },
                "blocks": [
                    {"type": "subheading", "text": "1.1 Enterprise Application Delivery"},
                    {
                        "type": "paragraph",
                        "text": (
                            "TechFocus would position around secure enterprise software delivery, "
                            "system enhancement, operational continuity, and modernization "
                            "planning for a mission platform serving program stakeholders across "
                            "the customer organization."
                        ),
                    },
                    {"type": "subheading", "text": "1.2 Security, Compliance, and Data Handling"},
                    {
                        "type": "paragraph",
                        "text": (
                            f"The extracted requirement signals include capability keywords: "
                            f"{capability_keywords}. That makes compliance posture, data handling "
                            "discipline, and controlled deployment workflows part of the likely "
                            "capture narrative even though the published summary is brief."
                        ),
                    },
                ],
            },
            {
                "key": "key_personnel",
                "title": "2. Proposed Key Personnel",
                "type": "table_section",
                "intro": (
                    "This draft keeps staffing intentionally light and role-based, which is "
                    "appropriate for an early capability statement or capture response."
                ),
                "table": {
                    "headers": ["Name", "Role", "Relevant Expertise"],
                    "rows": [
                        [
                            "Lijuan (Ellie) Wang, Ph.D.",
                            "Capture / Program Lead",
                            "Federal delivery leadership, customer coordination, and proposal strategy",
                        ],
                        [
                            "James Yang, Ph.D.",
                            "Technical Lead",
                            "Enterprise architecture, software systems, AI/ML, and secure modernization",
                        ],
                    ],
                },
                "blocks": [
                    {
                        "type": "paragraph",
                        "text": (
                            "Additional delivery, data, and quality roles would be tailored once "
                            "the government releases fuller technical scope, interfaces, operating "
                            "constraints, and expected support model."
                        ),
                    }
                ],
            },
            {
                "key": "past_performance",
                "title": "3. Past Performance and Relevant Experience",
                "type": "table_section",
                "intro": (
                    "Because the opportunity snapshot does not include curated named references, "
                    "this draft uses representative relevance themes that should be replaced with "
                    "validated references before external use."
                ),
                "table": {
                    "headers": ["Project", "Agency", "Scope", "Relevance"],
                    "rows": [
                        [
                            "Representative federal health / mission system support",
                            "To be tailored",
                            "Enterprise application support and modernization",
                            "Closest analog for this tracking-system workflow",
                        ],
                        [
                            "Representative analytics / AI-enabled modernization effort",
                            "To be tailored",
                            "Data workflow improvement and reporting automation",
                            "Supports the AI and system-improvement angle in this opportunity",
                        ],
                    ],
                },
                "blocks": [
                    {"type": "subheading", "text": "Performance Highlights"},
                    {
                        "type": "bullet",
                        "text": "Use validated federal application modernization references before external submission.",
                    },
                    {
                        "type": "bullet",
                        "text": "Emphasize secure delivery, enterprise stakeholder support, and operational continuity.",
                    },
                ],
            },
            {
                "key": "key_differentiators",
                "title": "4. Key Differentiators",
                "type": "rich_text",
                "blocks": [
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
                ],
            },
            {
                "key": "market_capacity_confirmation",
                "title": "5. Market Capacity Confirmation",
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
                            f"Current extracted signals: contract_type={requirements.get('contract_type') or 'unknown'}, "
                            f"incumbent_risk={requirements.get('incumbent_risk') or 'unknown'}, "
                            f"timing_actionability={scoring.get('timing_actionability', 'N/A')}."
                        ),
                    },
                ],
            },
            {
                "key": "points_of_contact_and_closing",
                "title": "6. Points of Contact and Closing",
                "type": "rich_text",
                "blocks": [
                    {
                        "type": "paragraph",
                        "text": (
                            f"Primary government contact captured from the opportunity record: "
                            f"{submitted_to['name']} ({submitted_to['email'] or 'email not captured'}). "
                            "This draft should be refined with validated customer questions, "
                            "named references, and a sharper technical narrative before external use."
                        ),
                    }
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
    return build_docx_payload_seed_from_opportunity(opportunity)
