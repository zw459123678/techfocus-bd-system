import json
import hashlib


def first_nonempty(*values):
    for value in values:
        if value:
            return value
    return ''


def normalize_date(value):
    if not value:
        return None
    text = str(value).strip()
    return text[:10] if len(text) >= 10 else text


def clean_html_text(raw_text):
    if not raw_text:
        return ''
    text = str(raw_text)
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    text = text.replace('<br>', '\n').replace('<br/>', '\n').replace('<br />', '\n')
    text = text.replace('</p>', '\n\n')
    while '<' in text and '>' in text:
        start = text.find('<')
        end = text.find('>', start)
        if end == -1:
            break
        text = text[:start] + text[end + 1:]
    text = '\n'.join(line.strip() for line in text.splitlines())
    while '\n\n\n' in text:
        text = text.replace('\n\n\n', '\n\n')
    return text.strip()


def _extract_contacts_list(record):
    contacts = record.get('pointOfContact') or record.get('pointOfContacts') or []
    if isinstance(contacts, dict):
        contacts = [contacts]
    return contacts if isinstance(contacts, list) else []


def extract_contact(record):
    contacts = _extract_contacts_list(record)
    if contacts:
        contact = contacts[0] or {}
        name = first_nonempty(contact.get('fullName'), contact.get('name'))
        email = first_nonempty(contact.get('email'), contact.get('emailAddress'))
        return name, email
    return '', ''


def extract_contact_details(record):
    contacts = _extract_contacts_list(record)
    normalized = []
    for contact in contacts[:2]:
        if not isinstance(contact, dict):
            continue
        normalized.append({
            'name': first_nonempty(contact.get('fullName'), contact.get('name')),
            'email': first_nonempty(contact.get('email'), contact.get('emailAddress')),
            'phone': first_nonempty(contact.get('phone'), contact.get('telephoneNumber'), contact.get('mobilePhone')),
            'title': first_nonempty(contact.get('title')),
            'type': first_nonempty(contact.get('type')),
        })
    while len(normalized) < 2:
        normalized.append({'name': '', 'email': '', 'phone': '', 'title': '', 'type': ''})
    return normalized


def extract_contact_address(record):
    pop = record.get('placeOfPerformance') or {}
    if not isinstance(pop, dict):
        return first_nonempty(record.get('placeOfPerformanceText'))
    city = first_nonempty((pop.get('city') or {}).get('name'))
    state = first_nonempty((pop.get('state') or {}).get('name'), (pop.get('state') or {}).get('code'))
    zip_code = first_nonempty(pop.get('zip'))
    country = first_nonempty((pop.get('country') or {}).get('name'), (pop.get('country') or {}).get('code'))
    parts = [p for p in [city, state, zip_code, country] if p]
    return ', '.join(parts) or first_nonempty(record.get('placeOfPerformanceText'))


def compute_content_hash(payload):
    normalized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


def build_processing_fingerprint_payload(
    *,
    title,
    notice_id,
    description,
    updated_date,
    deadline,
    set_aside,
    notice_type,
    naics_code,
    agency,
    office,
    query_bundle=None,
    query_set_aside_variant=None,
):
    return {
        'title': title,
        'notice_id': notice_id,
        'description': description,
        'updated_date': updated_date,
        'deadline': deadline,
        'set_aside': set_aside,
        'notice_type': notice_type,
        'naics_code': naics_code,
        'agency': agency,
        'office': office,
        'query_bundle': query_bundle or [],
        'query_set_aside_variant': query_set_aside_variant or [],
    }


def normalize_win_probability_value(win_probability):
    mapping = {
        'high': 0.75,
        'medium': 0.5,
        'low': 0.25,
    }
    if win_probability is None:
        return None
    text = str(win_probability).strip().lower()
    if text in mapping:
        return mapping[text]
    try:
        value = float(text)
        if value > 1:
            value = value / 100.0
        return max(0.0, min(1.0, value))
    except Exception:
        return None
