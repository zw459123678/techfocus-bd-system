from __future__ import annotations

import ast
import re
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


def _ensure_period(text: str) -> str:
    value = str(text or "").strip()
    if not value:
        return ""
    if value.endswith((".", "!", "?")):
        return value
    return value + "."


def _compact_sentence(text: str, default: str = "") -> str:
    value = str(text or "").strip()
    if not value:
        return default
    value = re.sub(r"\s+", " ", value)
    return _ensure_period(value)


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
        f"TechFocus LLC submits this capability statement in support of {title} for "
        f"{agency or 'the customer'}, drawing on experience in {focus_phrase}, secure federal delivery, "
        "and mission-focused technology modernization."
    )
    paragraph_2 = (
        "As an SBA-certified 8(a) WOSB with an active GSA MAS contract, TechFocus offers "
        "prime-contractor agility supported by senior technical leadership across AI, data engineering, "
        "cybersecurity, and enterprise application modernization."
    )
    paragraph_3 = (
        "Our approach emphasizes application engineering, monitoring and reporting workflows, "
        "security and compliance support, and disciplined program controls to support both immediate "
        "responsiveness and long-term sustainment credibility."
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


def _technical_section_pairs(title: str, contract_type: str, themes: Dict[str, bool]) -> list[dict]:
    pairs = [
        {
            "heading": "1.1 Application Delivery and Modernization",
            "body": (
                f"For {title}, TechFocus offers secure application development, "
                "platform sustainment, operational visibility, and controlled enhancement of a mission "
                "software environment serving government stakeholders."
            ),
        },
        {
            "heading": "1.2 Security, Compliance, and Data Handling",
            "body": (
                f"The current opportunity snapshot points to a {contract_type} focused on "
                f"{'monitoring and analytics' if themes.get('monitoring') or themes.get('analytics') else 'enterprise system support'}. "
                "That makes data handling discipline, security controls, and controlled deployment "
                "workflows central to the likely delivery narrative."
            ),
        },
        {
            "heading": "1.3 Program Governance and Delivery Controls",
            "body": (
                "TechFocus combines agile delivery with disciplined federal reporting, "
                "risk management, quality checkpoints, and traceable compliance artifacts "
                "to support dependable execution from transition through steady-state operations."
            ),
        },
        {
            "heading": "1.4 Analytics, AI, and Automation",
            "body": (
                "Where the requirement permits, TechFocus can layer analytics, AI, and "
                "workflow automation onto enterprise monitoring and reporting processes "
                "to improve visibility, decision support, and sustainment efficiency."
            ),
        },
    ]
    if themes.get("monitoring"):
        pairs.append(
            {
                "heading": "1.5 Monitoring, Reporting, and Operational Visibility",
                "body": (
                    "The team can support mission dashboards, data quality checks, reporting workflows, "
                    "and operating-picture visibility needed for sustained federal program oversight."
                ),
            }
        )
    if themes.get("sustainment"):
        pairs.append(
            {
                "heading": "1.6 Sustainment and Operational Continuity",
                "body": (
                    "TechFocus can support release management, production issue handling, enhancement backlogs, "
                    "and operational continuity controls required for long-term sustainment."
                ),
            }
        )
    return pairs


def _market_capacity_criteria(themes: Dict[str, bool]) -> list[dict]:
    criteria = [
        (
            "Mission and Technical Alignment",
            "TechFocus can credibly support enterprise application support, modernization, and disciplined delivery for federal mission systems.",
        ),
        (
            "Delivery and Oversight Approach",
            "The opportunity signals a technology-centered requirement where solution design, delivery discipline, and secure execution are central to the response.",
        ),
        (
            "Program Controls and Compliance",
            "TechFocus uses structured project management, visible risk tracking, and compliance-aware delivery controls suitable for performance-based federal work.",
        ),
        (
            "Operational Infrastructure",
            "Our technical infrastructure and staffing model can support application delivery, cloud operations, cybersecurity, analytics, and operational reporting workflows.",
        ),
    ]
    if themes.get("analytics"):
        criteria.append(
            (
                "Analytics and Decision Support",
                "The team can support data engineering, analytic workflows, model-assisted insight, and reporting pipelines that improve mission decision support.",
            )
        )
    if themes.get("defense"):
        criteria.append(
            (
                "Mission Environment Support",
                "TechFocus can operate within defense-oriented environments that require controlled delivery, security-conscious engineering, and disciplined stakeholder coordination.",
            )
        )
    return [
        {"label": f"6.{idx + 1} {title}", "text": text}
        for idx, (title, text) in enumerate(criteria)
    ]


def _readiness_bullets(themes: Dict[str, bool]) -> list[str]:
    bullets = [
        "Cloud and hybrid modernization capability with security-first delivery controls",
        "Data and analytics engineering support for reporting and operational insight",
        "Compliance artifacts and RMF-aligned documentation workflows",
        "Program controls and stakeholder reporting suitable for sustainment-oriented federal work",
    ]
    if themes.get("monitoring"):
        bullets.append("Monitoring and operational visibility support for mission system performance")
    return bullets


def _key_personnel_section_pairs(company_profile: Dict[str, str], selected_context: Dict[str, Any]) -> list[dict]:
    pairs = [
        {
            "heading": "2.1 Program Leadership",
            "body": (
                f"Primary POC: {company_profile.get('POC')} | "
                f"{company_profile.get('Email')} | {company_profile.get('Phone')}"
            ),
        },
        {
            "heading": "2.2 Technical and Mission Coverage",
            "body": "Technical, data, security, and operations support roles can be scaled based on final scope, interfaces, and transition expectations.",
        },
        {
            "heading": "2.3 Scalable Support and Specialty Roles",
            "body": (
                "Additional engineering, data, RMF, and program-control roles can be aligned to "
                "final scope, interface requirements, sustainment expectations, and operating constraints."
            ),
        },
    ]
    selected_personnel = _list(selected_context.get("selected_personnel"))
    if len(selected_personnel) >= 4:
        pairs.append(
            {
                "heading": "2.4 Integrated Role Coverage",
                "body": "The proposed bench covers leadership, technical delivery, data and analytics support, cybersecurity, and program-control functions suitable for phased federal execution.",
            }
        )
    return pairs


def _teaming_block_items(themes: Dict[str, bool]) -> list[dict]:
    items = [
        {"type": "subheading", "text": "4.1 Prime Contractor Accountability"},
        {"type": "paragraph", "text": "TechFocus would remain accountable for solution integration, program management, technical delivery, and customer communication."},
        {"type": "subheading", "text": "4.2 Transition and Delivery Readiness"},
        {"type": "paragraph", "text": "The team can begin discovery, solution shaping, and transition planning immediately while scaling specialized support to the final requirement."},
        {"type": "bullet", "text": "Early kickoff and discovery planning"},
        {"type": "bullet", "text": "Technical environment and compliance readiness review"},
        {"type": "bullet", "text": "Staffing and teammate alignment as scope firms up"},
    ]
    if themes.get("analytics"):
        items.append({"type": "bullet", "text": "Analytics and reporting workflows can be aligned early to mission objectives and data availability"})
    if themes.get("defense"):
        items.append({"type": "bullet", "text": "Security-conscious coordination and stakeholder communication can be maintained in defense-oriented environments"})
    return items


def _positioning_summary(context: Dict[str, Any], limit: int) -> list:
    company_knowledge_base = context.get("company_knowledge_base") or {}
    positioning = company_knowledge_base.get("positioning") or {}
    return _text_list(positioning.get("summary"), limit)


def _positioning_differentiators(context: Dict[str, Any], limit: int) -> list:
    company_knowledge_base = context.get("company_knowledge_base") or {}
    positioning = company_knowledge_base.get("positioning") or {}
    return _text_list(positioning.get("differentiators"), limit) or _text_list(context.get("differentiators"), limit)


def _past_performance_highlight_pairs(context: Dict[str, Any]) -> list[dict]:
    structured_items = _list(context.get("selected_past_performance"))[:6]
    pairs = []
    for item in structured_items:
        if not isinstance(item, dict):
            continue
        title = str(item.get("highlight_title") or "").strip()
        if not title:
            project = str(item.get("project") or "").strip()
            agency = str(item.get("agency") or "").strip()
            title = f"{project} - {agency}" if agency else project
        detail = _compact_sentence(
            item.get("highlight_detail")
            or item.get("scope")
            or item.get("relevance"),
            default="Representative experience includes federal mission delivery environments where technical execution, reporting discipline, and sustainment credibility mattered to customer success.",
        )
        if title:
            pairs.append({"title": title, "detail": detail})
    if not pairs:
        highlights = _text_list(context.get("past_performance_highlights"), 6)
        for idx, highlight in enumerate(highlights):
            if idx == 0:
                pairs.append(
                    {
                        "title": highlight,
                        "detail": "Representative experience includes federal mission delivery environments where technical execution, reporting discipline, and sustainment credibility mattered to customer success.",
                    }
                )
            elif idx == 1:
                pairs.append(
                    {
                        "title": highlight,
                        "detail": "These examples demonstrate secure delivery, enterprise stakeholder support, and continuity of mission operations in relevant federal environments.",
                    }
                )
            else:
                pairs.append(
                    {
                        "title": highlight,
                        "detail": "These references can be further tailored to final technical scope, sustainment expectations, and customer outcomes as the acquisition progresses.",
                    }
                )
    if not pairs:
        pairs = [
            {
                "title": "Performance Highlight 1",
                "detail": "Representative experience includes federal mission delivery environments where technical execution, reporting discipline, and sustainment credibility mattered to customer success.",
            }
        ]
    return pairs


def _differentiator_title(detail: str) -> str:
    lowered = str(detail or "").lower()
    if "8(a)" in lowered or "wosb" in lowered or "edwosb" in lowered or "small-business" in lowered:
        return "Small-Business Eligibility"
    if "gsa mas" in lowered or "schedule" in lowered or "vehicle" in lowered or "ordering" in lowered:
        return "Federal Contract Vehicle Access"
    if "ai/ml" in lowered or "ai " in lowered or "analytics" in lowered or "machine learning" in lowered:
        return "AI and Analytics Capability"
    if "fisma" in lowered or "fedramp" in lowered or "nist" in lowered or "ato" in lowered or "rmf" in lowered:
        return "Compliance and ATO Support"
    if "phd" in lowered or "technical leadership" in lowered or "leadership" in lowered:
        return "Senior Technical Leadership"
    if "research" in lowered or "national-lab" in lowered or "evidence-based" in lowered:
        return "Research and Mission Alignment"
    if "cyber" in lowered or "security" in lowered:
        return "Cybersecurity Depth"

    words = [word for word in re.split(r"[^A-Za-z0-9()+/-]+", str(detail or "")) if word]
    if not words:
        return "Additional Advantage"
    return " ".join(words[:4]).strip()


def _core_qualification_bullets(
    opportunity: Dict[str, Any],
    company_profile: Dict[str, str],
    differentiators: list[str],
    capability_keywords: str,
    submitted_to: Dict[str, str],
) -> list[str]:
    agency = opportunity.get("agency") or "the customer"
    office = opportunity.get("office") or ""
    qualifications = [
        (
            differentiators[0]
            if len(differentiators) > 0
            else f"SBA-certified small-business status aligned to applicable set-aside pathways and procurement objectives."
        ),
        f"Relevant federal customer alignment with {agency}{(' | ' + office) if office else ''}.",
        "Demonstrated alignment to secure software delivery, analytics, and operational modernization objectives.",
        f"Corporate point of contact: {company_profile.get('POC')}.",
        (
            differentiators[1]
            if len(differentiators) > 1
            else f"Active contract access and corporate readiness supported through {company_profile.get('GSA MAS')}."
        ),
        (
            differentiators[2]
            if len(differentiators) > 2
            else f"Relevant technical capability areas include {capability_keywords}."
        ),
        (
            differentiators[3]
            if len(differentiators) > 3
            else f"Government point of contact currently identified as {submitted_to['name']}."
        ),
        (
            differentiators[4]
            if len(differentiators) > 4
            else f"Corporate readiness supported through {company_profile.get('Status')} and {company_profile.get('GSA MAS')}."
        ),
        (
            differentiators[5]
            if len(differentiators) > 5
            else "Delivery emphasis includes enterprise modernization, analytics, and secure implementation support."
        ),
    ]
    return [item for item in qualifications if item]


def _key_differentiator_items(go_type: str, scoring: Dict[str, Any], differentiators: list[str]) -> list[dict]:
    items = [
        {
            "title": "Strategic Fit",
            "detail": (
                "The opportunity aligns to TechFocus strengths in secure software delivery, analytics, "
                "and modernization support, with timing and scope suitable for early customer engagement and solution development."
            ),
        },
        {
            "title": "AI-Enabled Delivery Capability",
            "detail": (
                "TechFocus can frame the response around core software delivery and compliance capability "
                "while also speaking credibly to AI and analytics-based workflow improvement where appropriate."
            ),
        },
        {
            "title": "Contracting Flexibility",
            "detail": "TechFocus combines SBA 8(a) eligibility with an active GSA MAS vehicle, helping reduce procurement friction where those paths apply.",
        },
        {
            "title": "Mission-Relevant Experience",
            "detail": "Leadership experience spanning national-lab, DoD, and federal modernization environments supports evidence-driven technical delivery.",
        },
        {
            "title": "Cybersecurity and Compliance Foundation",
            "detail": "The combined TechFocus and Paragon capability base strengthens ATO, RMF, security documentation, and operational hardening positioning.",
        },
        {
            "title": "Execution Reliability",
            "detail": "Structured project management, visible risk tracking, and evidence-backed compliance workflows support dependable federal execution.",
        },
    ]
    if go_type:
        items.append(
            {
                "title": "Pursuit Readiness",
                "detail": (
                    f"Current pursuit posture is aligned to {go_type.lower().replace('_', ' ')}, with timing actionability "
                    f"{scoring.get('timing_actionability', 'N/A')} supporting practical response planning."
                ),
            }
        )
    for diff in differentiators:
        if diff and all(diff not in item["detail"] and diff not in item["title"] for item in items):
            title = _differentiator_title(diff)
            existing_titles = {item["title"] for item in items}
            if title in existing_titles:
                suffix = 2
                candidate = f"{title} {suffix}"
                while candidate in existing_titles:
                    suffix += 1
                    candidate = f"{title} {suffix}"
                title = candidate
            items.append({"title": title, "detail": diff})
    return items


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
        expertise = _ensure_period(str(person.get("expertise") or ""))
        reasons = [str(reason).strip() for reason in person.get("selection_reasons", [])[:2] if str(reason).strip()]
        if reasons:
            expertise = f"{expertise} Relevant match areas include {', '.join(reasons)}."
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
        relevance = str(item.get("relevance") or ", ".join(item.get("selection_reasons", [])[:3]) or "Relevant federal delivery experience")
        lowered = relevance.lower()
        scope = _compact_sentence(str(item.get("scope") or item.get("headline") or ""))
        if not scope:
            if "modernization" in lowered:
                scope = "IT modernization and enterprise system delivery."
            elif "operations" in lowered or "o&m" in lowered or "sustain" in lowered:
                scope = "Federal mission-system operations, sustainment, and structured delivery support."
            elif "research" in lowered or "knowledge" in lowered or "data" in lowered:
                scope = "Research, data-system, and knowledge-management support in a federal environment."
            elif "prime contractor" in lowered:
                scope = "Prime-contractor support for federal IT modernization and mission delivery."
            else:
                scope = "Federal technology delivery and mission support services."

        relevance_text = _compact_sentence(str(item.get("relevance") or ""))
        if not relevance_text:
            if "modernization" in lowered:
                relevance_text = "Relevant to enterprise modernization, mission applications, and scalable federal delivery."
            elif "research" in lowered or "knowledge" in lowered or "data" in lowered:
                relevance_text = "Relevant to analytics-driven environments, data systems, and research-informed mission support."
            elif "o&m" in lowered or "operations" in lowered or "sustain" in lowered:
                relevance_text = "Relevant to operational continuity, sustainment execution, and disciplined federal service delivery."
            elif "prime contractor" in lowered:
                relevance_text = "Relevant as evidence of prime-contractor positioning and federal IT modernization support."
            else:
                relevance_text = _ensure_period(relevance)
        rows.append([
            str(item.get("project") or ""),
            str(item.get("agency") or ""),
            scope,
            relevance_text,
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
    core_qualification_bullets = _core_qualification_bullets(
        opportunity,
        company_profile,
        differentiators,
        capability_keywords,
        submitted_to,
    )
    technical_section_pairs = _technical_section_pairs(title, contract_type, themes)
    market_capacity_criteria = _market_capacity_criteria(themes)
    readiness_bullets = _readiness_bullets(themes)
    past_performance_highlight_pairs = _past_performance_highlight_pairs(selected_company_context)
    key_differentiator_items = _key_differentiator_items(go_type, scoring, differentiators)
    key_personnel_section_pairs = _key_personnel_section_pairs(company_profile, selected_company_context)
    teaming_block_items = _teaming_block_items(themes)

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
                    {"type": "subheading", "text": "Core Qualifications"},
                    {
                        "type": "bullet",
                        "text": core_qualification_bullets[0],
                    },
                    {
                        "type": "bullet",
                        "text": core_qualification_bullets[1],
                    },
                    {
                        "type": "bullet",
                        "text": core_qualification_bullets[2],
                    },
                    {"type": "bullet", "text": core_qualification_bullets[3]},
                    {"type": "bullet", "text": core_qualification_bullets[4]},
                    {"type": "bullet", "text": core_qualification_bullets[5]},
                    {"type": "bullet", "text": core_qualification_bullets[6]},
                    {"type": "bullet", "text": core_qualification_bullets[7]},
                    {"type": "bullet", "text": core_qualification_bullets[8]},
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
                    block
                    for pair in technical_section_pairs
                    for block in (
                        {"type": "subheading", "text": pair["heading"]},
                        {"type": "paragraph", "text": pair["body"]},
                    )
                ],
            },
            {
                "key": "key_personnel",
                "title": "2. Proposed Key Personnel",
                "type": "table_section",
                "intro": (
                    "TechFocus leadership and technical staff bring federal delivery, AI/ML, "
                    "cybersecurity, cloud, and data-system experience relevant to this requirement."
                ),
                "table": {
                    "headers": ["Name", "Role", "Relevant Expertise"],
                    "rows": key_personnel_rows,
                },
                "blocks": [
                    block
                    for pair in key_personnel_section_pairs
                    for block in (
                        {"type": "subheading", "text": pair["heading"]},
                        {"type": "paragraph", "text": pair["body"]},
                    )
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
                    {"type": "subheading", "text": "3.1 Selected Performance Highlights"},
                    *[
                        block
                        for pair in past_performance_highlight_pairs
                        for block in (
                            {"type": "highlight", "text": pair["title"]},
                            {"type": "paragraph", "text": pair["detail"]},
                        )
                    ],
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
                    *[
                        {"type": item["type"], "text": item["text"]}
                        for item in teaming_block_items
                    ],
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
                    *[
                        {"type": "framed_item", "text": [item["title"], item["detail"]]}
                        for item in key_differentiator_items
                    ],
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
                            "TechFocus can support this opportunity with the technical depth, "
                            "staffing model, and delivery controls required for a credible federal response."
                        ),
                    },
                    *[
                        block
                        for criterion in market_capacity_criteria
                        for block in (
                            {"type": "subheading", "text": criterion["label"]},
                            {"type": "paragraph", "text": criterion["text"]},
                        )
                    ],
                    {"type": "subheading", "text": f"6.{len(market_capacity_criteria) + 1} Technical Infrastructure and Delivery Readiness"},
                    *[
                        {"type": "bullet", "text": bullet}
                        for bullet in readiness_bullets
                    ],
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
                            f"Primary government contact identified in the opportunity record: "
                            f"{submitted_to['name']} ({submitted_to['email'] or 'email not captured'}). "
                            "Upon request, TechFocus can provide additional technical detail, staffing alignment, "
                            "and relevant references to support further evaluation of capability fit."
                        ),
                    },
                    {
                        "type": "paragraph",
                        "text": (
                            "TechFocus appreciates consideration of this capability statement and "
                            "stands ready to discuss technical approach, staffing alignment, and delivery "
                            "readiness in greater detail."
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
