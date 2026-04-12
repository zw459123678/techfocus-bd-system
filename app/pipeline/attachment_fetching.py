import os
import time
from typing import Dict, List, Tuple

import requests


def _requests_get_with_retry(url: str, headers: Dict, verify=True, timeout: int = 60, attempts: int = 3, delay_seconds: int = 2):
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return requests.get(url, headers=headers, verify=verify, timeout=timeout)
        except requests.exceptions.RequestException as exc:
            last_error = exc
            if attempt >= attempts:
                break
            print(f"Attachment fetch failed ({attempt}/{attempts}) for {url}: {exc}; retrying in {delay_seconds}s...")
            time.sleep(delay_seconds)
    raise last_error


def _requests_get_with_tls_fallback(url: str, headers: Dict, timeout: int = 60, attempts: int = 3, delay_seconds: int = 2):
    try:
        return _requests_get_with_retry(url, headers=headers, verify=True, timeout=timeout, attempts=attempts, delay_seconds=delay_seconds)
    except requests.exceptions.SSLError as first_exc:
        print(f"TLS-verified fetch failed for {url}: {first_exc}; falling back to verify=False")
        return _requests_get_with_retry(url, headers=headers, verify=False, timeout=timeout, attempts=attempts, delay_seconds=delay_seconds)


def fetch_attachment_text(opp_id: str, headers: Dict, downloads_dir: str, extract_pdf_text_func) -> Tuple[str, List[str], List[Dict]]:
    res_url = f"https://sam.gov/api/prod/opps/v3/opportunities/{opp_id}/resources"
    try:
        attach_res = _requests_get_with_tls_fallback(res_url, headers=headers, timeout=60)
    except requests.exceptions.RequestException:
        return '', [], []
    pdf_text = ''
    downloaded_files: List[str] = []
    attachments: List[Dict] = []
    if attach_res.status_code != 200:
        return pdf_text, downloaded_files, attachments

    data = attach_res.json()
    lists = data.get('_embedded', {}).get('opportunityAttachmentList', [])
    for lst in lists:
        for att in lst.get('attachments', []):
            res_id = att.get('resourceId')
            name = att.get('name')
            down_url = f"https://sam.gov/api/prod/opps/v3/opportunities/resources/files/{res_id}/download" if res_id else ''
            attachments.append({
                'name': name,
                'url': down_url,
                'mime_type': att.get('mimeType'),
                'resource_id': res_id,
            })
            if att.get('mimeType') != '.pdf':
                continue
            try:
                pdf_req = _requests_get_with_tls_fallback(
                    down_url,
                    headers={'User-Agent': headers['User-Agent'], 'Accept': '*/*'},
                    timeout=120,
                )
            except requests.exceptions.RequestException:
                continue
            if pdf_req.status_code == 200:
                path = os.path.join(downloads_dir, f"{opp_id}_{name}")
                with open(path, 'wb') as f:
                    f.write(pdf_req.content)
                pdf_text += extract_pdf_text_func(path) + '\n\n'
                downloaded_files.append(path)
    return pdf_text, downloaded_files, attachments


def move_downloaded_files(downloaded_files: List[str], target_dir: str):
    for f_path in downloaded_files:
        if os.path.exists(f_path):
            new_path = os.path.join(target_dir, os.path.basename(f_path))
            os.rename(f_path, new_path)
