"""Target URL/identifier parsing and official ATS JSON payload normalizers."""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from .directory import CompanyBoard, SUPPORTED_PLATFORMS

_WHITESPACE_RE = re.compile(r"\s+")
_REMOTE_RE = re.compile(
    r"\b(remote|work from home|wfh|anywhere|distributed|telecommut\w*)\b",
    re.IGNORECASE,
)

_EMPLOYMENT_MAP = {
    "fulltime": "Full-time",
    "full_time": "Full-time",
    "full-time": "Full-time",
    "full time": "Full-time",
    "permanent": "Full-time",
    "parttime": "Part-time",
    "part_time": "Part-time",
    "part-time": "Part-time",
    "part time": "Part-time",
    "contract": "Contract",
    "contractor": "Contract",
    "temporary": "Contract",
    "intern": "Internship",
    "internship": "Internship",
    "freelance": "Freelance",
}


def clean_html_to_text(raw: str | None) -> str:
    """Decode HTML entities, strip tags, and collapse whitespace into clean text."""
    if not raw:
        return ""
    unescaped = html.unescape(raw)
    if "<" in unescaped and ">" in unescaped:
        soup = BeautifulSoup(unescaped, "lxml")
        text = soup.get_text(separator=" ", strip=True)
    else:
        text = unescaped
    return _WHITESPACE_RE.sub(" ", text).strip()


def make_snippet(text: str, max_length: int = 320) -> str:
    """Return a clean plain-text excerpt truncated on a word boundary."""
    cleaned = _WHITESPACE_RE.sub(" ", (text or "")).strip()
    if len(cleaned) <= max_length:
        return cleaned
    cutoff = cleaned[: max_length - 3].rsplit(" ", 1)[0]
    if not cutoff:
        cutoff = cleaned[: max_length - 3]
    return f"{cutoff}..."


def normalize_employment_type(value: str | None) -> str:
    """Normalize employment type strings across different ATS conventions."""
    if not value:
        return ""
    cleaned = _WHITESPACE_RE.sub(" ", str(value)).strip()
    mapped = _EMPLOYMENT_MAP.get(cleaned.lower())
    return mapped or cleaned


def detect_remote(
    explicit_flag: bool | None = None,
    workplace_type: str | None = None,
    location: str | None = None,
    title: str | None = None,
) -> bool:
    """Determine whether a job is remote using explicit ATS fields and text signals."""
    if explicit_flag is True:
        return True
    if workplace_type and workplace_type.strip().lower() == "remote":
        return True
    combined = f"{location or ''} {title or ''}"
    return bool(_REMOTE_RE.search(combined))


def _slug_to_display_name(slug: str) -> str:
    """Convert a board slug into a readable fallback company name."""
    cleaned = re.sub(r"[-_]+", " ", slug).strip()
    return cleaned.title() if cleaned.islower() else cleaned


def parse_company_target(raw: str) -> CompanyBoard | None:
    """Parse a user-provided ATS URL or 'platform:slug' identifier into a CompanyBoard.

    Supported formats:
    - greenhouse:stripe / ashby:linear / lever:spotify / smartrecruiters:Wise / workable:blueground
    - https://boards.greenhouse.io/stripe
    - https://job-boards.greenhouse.io/stripe
    - https://boards-api.greenhouse.io/v1/boards/stripe/jobs
    - https://jobs.lever.co/spotify
    - https://api.lever.co/v0/postings/spotify
    - https://jobs.ashbyhq.com/openai
    - https://api.ashbyhq.com/posting-api/job-board/openai
    - https://careers.smartrecruiters.com/Wise
    - https://jobs.smartrecruiters.com/Wise
    - https://api.smartrecruiters.com/v1/companies/Wise/postings
    - https://apply.workable.com/blueground
    - https://apply.workable.com/api/v1/widget/accounts/blueground
    """
    if not raw or not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None

    # Format 1: platform:slug
    if "://" not in text and ":" in text:
        platform_part, slug_part = text.split(":", 1)
        platform = platform_part.strip().lower()
        slug = slug_part.strip().strip("/")
        if platform in SUPPORTED_PLATFORMS and slug:
            return CompanyBoard(
                company=_slug_to_display_name(slug),
                platform=platform,
                slug=slug,
                category="custom",
            )
        return None

    # Format 2: Full URL (also accept scheme-less URLs like boards.greenhouse.io/stripe)
    url_candidate = text if "://" in text else f"https://{text}"
    parsed = urlparse(url_candidate)
    host = (parsed.netloc or "").lower()
    segments = [seg for seg in parsed.path.split("/") if seg]
    if not host or not segments:
        return None

    # Greenhouse
    if "greenhouse.io" in host:
        if host.startswith("boards-api.") and len(segments) >= 3 and segments[0] == "v1" and segments[1] == "boards":
            slug = segments[2]
        elif segments[0] == "embed" and len(segments) >= 2:
            slug = segments[1]
        else:
            slug = segments[0]
        return CompanyBoard(_slug_to_display_name(slug), "greenhouse", slug, "custom")

    # Lever
    if "lever.co" in host:
        if host.startswith("api.") and len(segments) >= 3 and segments[0] == "v0" and segments[1] == "postings":
            slug = segments[2]
        else:
            slug = segments[0]
        return CompanyBoard(_slug_to_display_name(slug), "lever", slug, "custom")

    # Ashby
    if "ashbyhq.com" in host:
        if host.startswith("api.") and len(segments) >= 3 and segments[0] == "posting-api" and segments[1] == "job-board":
            slug = segments[2]
        else:
            slug = segments[0]
        return CompanyBoard(_slug_to_display_name(slug), "ashby", slug, "custom")

    # SmartRecruiters
    if "smartrecruiters.com" in host:
        if host.startswith("api.") and len(segments) >= 3 and segments[0] == "v1" and segments[1] == "companies":
            slug = segments[2]
        else:
            slug = segments[0]
        return CompanyBoard(_slug_to_display_name(slug), "smartrecruiters", slug, "custom")

    # Workable
    if "workable.com" in host:
        if len(segments) >= 5 and segments[0] == "api" and segments[2] == "widget" and segments[3] == "accounts":
            slug = segments[4]
        elif segments[0] == "j":
            return None
        else:
            slug = segments[0]
        return CompanyBoard(_slug_to_display_name(slug), "workable", slug, "custom")

    return None


def _build_job_record(
    *,
    company: str,
    ats_platform: str,
    job_id: str,
    title: str,
    department: str,
    location: str,
    is_remote: bool,
    employment_type: str,
    posted_at: str,
    apply_url: str,
    full_description: str,
    include_full_description: bool,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "company": company,
        "atsPlatform": ats_platform,
        "jobId": str(job_id),
        "title": title,
        "department": department,
        "location": location,
        "isRemote": bool(is_remote),
        "employmentType": normalize_employment_type(employment_type),
        "postedAt": posted_at,
        "applyUrl": apply_url,
        "descriptionSnippet": make_snippet(full_description),
    }
    if include_full_description:
        record["description"] = full_description
    else:
        # Internal helper field for keyword search before stripping on output
        record["_fullText"] = full_description
    return record


def parse_greenhouse_jobs(
    payload: dict[str, Any],
    board: CompanyBoard,
    include_full_description: bool = False,
) -> list[dict[str, Any]]:
    """Normalize jobs from Greenhouse Boards API v1."""
    jobs_raw = payload.get("jobs") if isinstance(payload, dict) else []
    if not isinstance(jobs_raw, list):
        return []

    results: list[dict[str, Any]] = []
    for item in jobs_raw:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        job_id = str(item.get("id") or "").strip()
        if not title or not job_id:
            continue

        company = str(item.get("company_name") or board.company).strip() or board.company
        loc_obj = item.get("location")
        location = str(loc_obj.get("name") or "").strip() if isinstance(loc_obj, dict) else ""

        departments = item.get("departments")
        department = ""
        if isinstance(departments, list) and departments:
            dept_names = [
                str(d.get("name") or "").strip()
                for d in departments
                if isinstance(d, dict) and d.get("name")
            ]
            department = ", ".join(dept_names)

        posted_at = str(item.get("first_published") or item.get("updated_at") or "").strip()
        apply_url = str(item.get("absolute_url") or "").strip()
        full_desc = clean_html_to_text(item.get("content"))
        is_remote = detect_remote(location=location, title=title)

        results.append(
            _build_job_record(
                company=company,
                ats_platform="greenhouse",
                job_id=job_id,
                title=title,
                department=department,
                location=location,
                is_remote=is_remote,
                employment_type="",
                posted_at=posted_at,
                apply_url=apply_url,
                full_description=full_desc,
                include_full_description=include_full_description,
            )
        )
    return results


def parse_lever_jobs(
    payload: Any,
    board: CompanyBoard,
    include_full_description: bool = False,
) -> list[dict[str, Any]]:
    """Normalize jobs from Lever Postings API v0."""
    if not isinstance(payload, list):
        return []

    results: list[dict[str, Any]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        title = str(item.get("text") or "").strip()
        job_id = str(item.get("id") or "").strip()
        if not title or not job_id:
            continue

        categories = item.get("categories") if isinstance(item.get("categories"), dict) else {}
        department = str(categories.get("department") or categories.get("team") or "").strip()
        location = str(categories.get("location") or "").strip()
        if not location and isinstance(categories.get("allLocations"), list):
            location = ", ".join(str(x).strip() for x in categories["allLocations"] if x)

        employment_type = str(categories.get("commitment") or "").strip()
        workplace_type = str(item.get("workplaceType") or "").strip()
        is_remote = detect_remote(workplace_type=workplace_type, location=location, title=title)

        created_ms = item.get("createdAt")
        posted_at = ""
        if isinstance(created_ms, (int, float)) and created_ms > 0:
            dt = datetime.fromtimestamp(created_ms / 1000.0, tz=timezone.utc)
            posted_at = dt.isoformat().replace("+00:00", "Z")

        apply_url = str(item.get("applyUrl") or item.get("hostedUrl") or "").strip()

        parts: list[str] = []
        for key in ("descriptionPlain", "descriptionBodyPlain", "additionalPlain"):
            val = item.get(key)
            if isinstance(val, str) and val.strip():
                parts.append(val.strip())
        if not parts:
            for key in ("description", "descriptionBody", "additional"):
                val = item.get(key)
                if isinstance(val, str) and val.strip():
                    parts.append(clean_html_to_text(val))
        full_desc = _WHITESPACE_RE.sub(" ", " ".join(parts)).strip()

        results.append(
            _build_job_record(
                company=board.company,
                ats_platform="lever",
                job_id=job_id,
                title=title,
                department=department,
                location=location,
                is_remote=is_remote,
                employment_type=employment_type,
                posted_at=posted_at,
                apply_url=apply_url,
                full_description=full_desc,
                include_full_description=include_full_description,
            )
        )
    return results


def parse_ashby_jobs(
    payload: dict[str, Any],
    board: CompanyBoard,
    include_full_description: bool = False,
) -> list[dict[str, Any]]:
    """Normalize jobs from Ashby Posting API."""
    jobs_raw = payload.get("jobs") if isinstance(payload, dict) else []
    if not isinstance(jobs_raw, list):
        return []

    results: list[dict[str, Any]] = []
    for item in jobs_raw:
        if not isinstance(item, dict):
            continue
        if item.get("isListed") is False:
            continue
        title = str(item.get("title") or "").strip()
        job_id = str(item.get("id") or "").strip()
        if not title or not job_id:
            continue

        department = str(item.get("department") or item.get("team") or "").strip()
        location = str(item.get("location") or "").strip()
        workplace_type = str(item.get("workplaceType") or "").strip()
        explicit_remote = item.get("isRemote") if isinstance(item.get("isRemote"), bool) else None
        is_remote = detect_remote(
            explicit_flag=explicit_remote,
            workplace_type=workplace_type,
            location=location,
            title=title,
        )

        employment_type = str(item.get("employmentType") or "").strip()
        posted_at = str(item.get("publishedAt") or "").strip()
        apply_url = str(item.get("applyUrl") or item.get("jobUrl") or "").strip()

        desc_plain = item.get("descriptionPlain")
        if isinstance(desc_plain, str) and desc_plain.strip():
            full_desc = _WHITESPACE_RE.sub(" ", desc_plain).strip()
        else:
            full_desc = clean_html_to_text(item.get("descriptionHtml"))

        results.append(
            _build_job_record(
                company=board.company,
                ats_platform="ashby",
                job_id=job_id,
                title=title,
                department=department,
                location=location,
                is_remote=is_remote,
                employment_type=employment_type,
                posted_at=posted_at,
                apply_url=apply_url,
                full_description=full_desc,
                include_full_description=include_full_description,
            )
        )
    return results


def parse_smartrecruiters_jobs(
    payload: dict[str, Any],
    board: CompanyBoard,
    include_full_description: bool = False,
) -> list[dict[str, Any]]:
    """Normalize jobs from SmartRecruiters Postings API v1."""
    items = payload.get("content") if isinstance(payload, dict) else []
    if not isinstance(items, list):
        return []

    results: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        title = str(item.get("name") or "").strip()
        job_id = str(item.get("id") or "").strip()
        if not title or not job_id:
            continue

        company_obj = item.get("company") if isinstance(item.get("company"), dict) else {}
        company_name = str(company_obj.get("name") or board.company).strip() or board.company
        company_ident = str(company_obj.get("identifier") or board.slug).strip() or board.slug

        dept_obj = item.get("department") if isinstance(item.get("department"), dict) else {}
        func_obj = item.get("function") if isinstance(item.get("function"), dict) else {}
        department = str(dept_obj.get("label") or func_obj.get("label") or "").strip()

        loc_obj = item.get("location") if isinstance(item.get("location"), dict) else {}
        full_loc = str(loc_obj.get("fullLocation") or "").strip()
        if not full_loc:
            loc_parts = [
                str(loc_obj.get(k) or "").strip()
                for k in ("city", "region", "country")
                if loc_obj.get(k)
            ]
            full_loc = ", ".join(loc_parts)
        else:
            full_loc = re.sub(r",\s*,", ",", full_loc).strip(" ,")

        explicit_remote = loc_obj.get("remote") if isinstance(loc_obj.get("remote"), bool) else None
        is_remote = detect_remote(explicit_flag=explicit_remote, location=full_loc, title=title)

        emp_obj = item.get("typeOfEmployment") if isinstance(item.get("typeOfEmployment"), dict) else {}
        employment_type = str(emp_obj.get("label") or "").strip()
        posted_at = str(item.get("releasedDate") or "").strip()
        apply_url = f"https://jobs.smartrecruiters.com/{company_ident}/{job_id}"

        exp_obj = item.get("experienceLevel") if isinstance(item.get("experienceLevel"), dict) else {}
        ind_obj = item.get("industry") if isinstance(item.get("industry"), dict) else {}
        summary_bits = [
            b
            for b in (
                str(exp_obj.get("label") or "").strip(),
                str(func_obj.get("label") or "").strip(),
                str(ind_obj.get("label") or "").strip(),
                full_loc,
            )
            if b
        ]
        summary_text = " | ".join(summary_bits)

        record = _build_job_record(
            company=company_name,
            ats_platform="smartrecruiters",
            job_id=job_id,
            title=title,
            department=department,
            location=full_loc,
            is_remote=is_remote,
            employment_type=employment_type,
            posted_at=posted_at,
            apply_url=apply_url,
            full_description=summary_text,
            include_full_description=include_full_description,
        )
        if item.get("ref"):
            record["_detailRef"] = str(item["ref"])
        results.append(record)
    return results


def extract_smartrecruiters_detail_text(detail_payload: dict[str, Any]) -> str:
    """Extract clean plain text from a SmartRecruiters job detail response."""
    if not isinstance(detail_payload, dict):
        return ""
    job_ad = detail_payload.get("jobAd")
    if not isinstance(job_ad, dict):
        return ""
    sections = job_ad.get("sections")
    if not isinstance(sections, dict):
        return ""
    parts: list[str] = []
    for section_key in ("companyDescription", "jobDescription", "qualifications", "additionalInformation"):
        sec = sections.get(section_key)
        if isinstance(sec, dict) and sec.get("text"):
            cleaned = clean_html_to_text(str(sec["text"]))
            if cleaned:
                parts.append(cleaned)
    return _WHITESPACE_RE.sub(" ", " ".join(parts)).strip()


def parse_workable_jobs(
    payload: dict[str, Any],
    board: CompanyBoard,
    include_full_description: bool = False,
) -> list[dict[str, Any]]:
    """Normalize jobs from Workable Widget API v1."""
    jobs_raw = payload.get("jobs") if isinstance(payload, dict) else []
    if not isinstance(jobs_raw, list):
        return []

    company_name = str(payload.get("name") or board.company).strip() or board.company
    results: list[dict[str, Any]] = []
    for item in jobs_raw:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        job_id = str(item.get("shortcode") or item.get("code") or "").strip()
        if not title or not job_id:
            continue

        department = str(item.get("department") or item.get("function") or "").strip()
        loc_parts = [
            str(item.get(k) or "").strip()
            for k in ("city", "state", "country")
            if item.get(k)
        ]
        location = ", ".join(loc_parts)
        if not location and isinstance(item.get("locations"), list):
            first_loc = item["locations"][0] if item["locations"] else None
            if isinstance(first_loc, dict):
                location = ", ".join(
                    str(first_loc.get(k) or "").strip()
                    for k in ("city", "region", "country")
                    if first_loc.get(k)
                )

        explicit_remote = (
            item.get("telecommuting") if isinstance(item.get("telecommuting"), bool) else None
        )
        is_remote = detect_remote(explicit_flag=explicit_remote, location=location, title=title)
        employment_type = str(item.get("employment_type") or "").strip()
        posted_at = str(item.get("published_on") or item.get("created_at") or "").strip()
        apply_url = str(item.get("application_url") or item.get("url") or "").strip()
        full_desc = clean_html_to_text(item.get("description"))

        results.append(
            _build_job_record(
                company=company_name,
                ats_platform="workable",
                job_id=job_id,
                title=title,
                department=department,
                location=location,
                is_remote=is_remote,
                employment_type=employment_type,
                posted_at=posted_at,
                apply_url=apply_url,
                full_description=full_desc,
                include_full_description=include_full_description,
            )
        )
    return results
