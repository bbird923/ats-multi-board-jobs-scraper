"""Filtering, deduplication, and output sanitization for normalized ATS jobs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class JobFilterConfig:
    """Criteria used to filter and cap normalized ATS job records."""

    keywords: tuple[str, ...] = field(default_factory=tuple)
    match_all_keywords: bool = False
    location_filter: str = ""
    remote_only: bool = False
    ats_platforms: frozenset[str] = field(default_factory=frozenset)
    max_jobs: int = 50
    max_jobs_per_company: int = 0


def matches_filter(job: dict[str, Any], cfg: JobFilterConfig) -> bool:
    """Return True if a normalized job record satisfies all configured filters."""
    if cfg.ats_platforms:
        platform = str(job.get("atsPlatform") or "").lower()
        if platform not in cfg.ats_platforms:
            return False

    if cfg.remote_only and not job.get("isRemote"):
        return False

    if cfg.location_filter:
        needle = cfg.location_filter.strip().lower()
        if needle:
            loc = str(job.get("location") or "").lower()
            if needle == "remote":
                if not (job.get("isRemote") or "remote" in loc):
                    return False
            elif needle not in loc:
                return False

    if cfg.keywords:
        searchable = " ".join(
            str(job.get(k) or "")
            for k in ("title", "department", "descriptionSnippet", "description", "_fullText")
        ).lower()
        normalized_kws = [kw.strip().lower() for kw in cfg.keywords if kw and kw.strip()]
        if normalized_kws:
            if cfg.match_all_keywords:
                if not all(kw in searchable for kw in normalized_kws):
                    return False
            else:
                if not any(kw in searchable for kw in normalized_kws):
                    return False

    return True


def strip_internal_fields(job: dict[str, Any]) -> dict[str, Any]:
    """Remove private underscore-prefixed helper keys before pushing to dataset."""
    return {k: v for k, v in job.items() if not k.startswith("_")}


def deduplicate_and_cap(
    jobs: list[dict[str, Any]],
    cfg: JobFilterConfig,
) -> list[dict[str, Any]]:
    """Filter, deduplicate by (atsPlatform, company, jobId) and applyUrl, and enforce caps."""
    seen_keys: set[tuple[str, str, str]] = set()
    seen_urls: set[str] = set()
    per_company_counts: dict[str, int] = {}
    selected: list[dict[str, Any]] = []

    for job in jobs:
        if len(selected) >= cfg.max_jobs:
            break
        if not matches_filter(job, cfg):
            continue

        company_key = str(job.get("company") or "").strip().lower()
        platform_key = str(job.get("atsPlatform") or "").strip().lower()
        job_id = str(job.get("jobId") or "").strip()
        dedup_key = (platform_key, company_key, job_id)
        apply_url = str(job.get("applyUrl") or "").strip()

        if dedup_key in seen_keys:
            continue
        if apply_url and apply_url in seen_urls:
            continue

        if cfg.max_jobs_per_company > 0:
            if per_company_counts.get(company_key, 0) >= cfg.max_jobs_per_company:
                continue

        seen_keys.add(dedup_key)
        if apply_url:
            seen_urls.add(apply_url)
        per_company_counts[company_key] = per_company_counts.get(company_key, 0) + 1
        selected.append(job)

    return selected
