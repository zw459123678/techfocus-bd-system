import time
from urllib.parse import quote_plus

import requests


def _requests_get_with_retry(url, headers, timeout=60, attempts=3, delay_seconds=2):
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return requests.get(url, headers=headers, timeout=timeout)
        except requests.exceptions.RequestException as exc:
            last_error = exc
            if attempt >= attempts:
                break
            print(f'SAM fetch failed ({attempt}/{attempts}) for {url}: {exc}; retrying in {delay_seconds}s...')
            time.sleep(delay_seconds)
    raise last_error


def fetch_opportunity_details(headers, opp_id, timeout=60):
    if not opp_id:
        return None
    url = f'https://sam.gov/api/prod/opps/v2/opportunities/{opp_id}'
    try:
        res = _requests_get_with_retry(url, headers=headers, timeout=timeout)
    except requests.exceptions.RequestException:
        return None
    if res.status_code != 200:
        return None
    payload = res.json() or {}
    return payload.get('data2') or payload.get('data') or payload


def fetch_query_matrix_results(headers, target_naics, query_bundles, set_aside_variants, results_per_query):
    naics_query = ','.join(target_naics)
    raw_results = []
    unique_results = {}
    query_stats = []

    for bundle in query_bundles:
        bundle_name = ' | '.join(bundle)
        for variant_label, set_aside_value in set_aside_variants:
            keyword_query = ' OR '.join(f'"{kw}"' if ' ' in kw else kw for kw in bundle)
            url = (
                f'https://sam.gov/api/prod/sgs/v1/search/?index=opp&page=0&sort=-modifiedDate'
                f'&size={results_per_query}&mode=search&is_active=true&naics={quote_plus(naics_query)}'
                f'&q={quote_plus(keyword_query)}'
            )
            if set_aside_value:
                url += f'&set_aside={quote_plus(set_aside_value)}'

            print(f'Querying bundle [{bundle_name}] variant [{variant_label}] ...')
            try:
                res = _requests_get_with_retry(url, headers=headers, timeout=60)
            except requests.exceptions.RequestException as e:
                print(f'Query failed for bundle [{bundle_name}] variant [{variant_label}]: {e}')
                query_stats.append((bundle_name, variant_label, 0, 0))
                continue

            if res.status_code != 200:
                print(f'SAM API returned {res.status_code} for bundle [{bundle_name}] variant [{variant_label}]')
                query_stats.append((bundle_name, variant_label, 0, 0))
                continue

            batch = res.json().get('_embedded', {}).get('results', [])
            raw_results.extend(batch)
            new_unique = 0
            for record in batch:
                opp_id = record.get('_id') or record.get('solicitationNumber')
                if not opp_id:
                    continue
                existing = unique_results.get(opp_id)
                if not existing:
                    record['_query_bundle'] = [bundle_name]
                    record['_query_set_aside_variant'] = [variant_label]
                    unique_results[opp_id] = record
                    new_unique += 1
                else:
                    existing.setdefault('_query_bundle', [])
                    existing.setdefault('_query_set_aside_variant', [])
                    if bundle_name not in existing['_query_bundle']:
                        existing['_query_bundle'].append(bundle_name)
                    if variant_label not in existing['_query_set_aside_variant']:
                        existing['_query_set_aside_variant'].append(variant_label)
            query_stats.append((bundle_name, variant_label, len(batch), new_unique))

    return raw_results, list(unique_results.values()), query_stats
