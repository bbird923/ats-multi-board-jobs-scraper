"""Apify Actor entry point for ATS Multi-Board Jobs Scraper."""

from __future__ import annotations

import logging
from typing import Any

from apify import Actor

from .directory import CompanyBoard, SUPPORTED_PLATFORMS, get_directory_boards
from .filters import JobFilterConfig, strip_internal_fields
from .parsers import parse_company_target
from .scraper import scrape_boards

logger = logging.getLogger(__name__)


def resolve_target_boards(actor_input: dict[str, Any]) -> list[CompanyBoard]:
    """Build the deduplicated list of CompanyBoard targets from Actor input."""
    raw_platforms = actor_input.get("atsPlatforms") or list(SUPPORTED_PLATFORMS)
    allowed_platforms = {
        str(p).strip().lower()
        for p in raw_platforms
        if str(p).strip().lower() in SUPPORTED_PLATFORMS
    }
    if not allowed_platforms:
        allowed_platforms = set(SUPPORTED_PLATFORMS)

    raw_companies = actor_input.get("companies") or []
    use_directory = bool(actor_input.get("useBuiltInDirectory", False))

    boards: list[CompanyBoard] = []
    seen: set[tuple[str, str]] = set()

    for raw_item in raw_companies:
        parsed = parse_company_target(str(raw_item))
        if parsed is None:
            logger.warning("Skipping unrecognized company board target: %r", raw_item)
            continue
        if parsed.platform not in allowed_platforms:
            continue
        key = (parsed.platform, parsed.slug.lower())
        if key not in seen:
            seen.add(key)
            boards.append(parsed)

    # Automatically fall back to built-in curated directory when no valid custom companies were provided
    if use_directory or not boards:
        raw_categories = actor_input.get("directoryCategories") or []
        categories = {str(c).strip().lower() for c in raw_categories if str(c).strip()}
        for dir_board in get_directory_boards(
            platforms=allowed_platforms,
            categories=categories or None,
        ):
            key = (dir_board.platform, dir_board.slug.lower())
            if key not in seen:
                seen.add(key)
                boards.append(dir_board)

    return boards


def build_filter_config(actor_input: dict[str, Any]) -> JobFilterConfig:
    """Build a validated JobFilterConfig from raw Actor input."""
    raw_keywords = actor_input.get("keywords") or []
    keywords = tuple(str(k).strip() for k in raw_keywords if str(k).strip())

    raw_platforms = actor_input.get("atsPlatforms") or list(SUPPORTED_PLATFORMS)
    platforms = frozenset(
        str(p).strip().lower()
        for p in raw_platforms
        if str(p).strip().lower() in SUPPORTED_PLATFORMS
    )

    max_jobs = int(actor_input.get("maxJobs", 50) or 50)
    max_jobs = max(1, min(max_jobs, 10000))

    max_per_company = int(actor_input.get("maxJobsPerCompany", 0) or 0)
    max_per_company = max(0, min(max_per_company, 5000))

    return JobFilterConfig(
        keywords=keywords,
        match_all_keywords=bool(actor_input.get("matchAllKeywords", False)),
        location_filter=str(actor_input.get("locationFilter") or "").strip(),
        remote_only=bool(actor_input.get("remoteOnly", False)),
        ats_platforms=platforms,
        max_jobs=max_jobs,
        max_jobs_per_company=max_per_company,
    )


async def _charge_jobs(count: int) -> None:
    """Charge PPE event 'job-scraped' for pushed jobs, safely handling non-PPE local runs."""
    if count <= 0:
        return
    try:
        await Actor.charge(event_name="job-scraped", count=count)
    except Exception as exc:  # noqa: BLE001
        logger.debug("PPE charge skipped or unavailable in current runtime: %s", exc)


async def main() -> None:
    """Main Apify Actor execution routine."""
    async with Actor:
        actor_input = await Actor.get_input() or {}
        if not isinstance(actor_input, dict):
            actor_input = {}

        boards = resolve_target_boards(actor_input)
        filter_cfg = build_filter_config(actor_input)
        include_full_description = bool(actor_input.get("includeFullDescription", False))
        max_concurrency = int(actor_input.get("maxConcurrency", 10) or 10)
        max_concurrency = max(1, min(max_concurrency, 30))

        Actor.log.info(
            "Starting ATS Multi-Board Jobs Scraper: %d target boards, maxJobs=%d, keywords=%s, location=%r, remoteOnly=%s",
            len(boards),
            filter_cfg.max_jobs,
            list(filter_cfg.keywords),
            filter_cfg.location_filter,
            filter_cfg.remote_only,
        )

        jobs, stats = await scrape_boards(
            boards=boards,
            filter_cfg=filter_cfg,
            include_full_description=include_full_description,
            max_concurrency=max_concurrency,
        )

        clean_jobs = [strip_internal_fields(job) for job in jobs[: filter_cfg.max_jobs]]

        pushed = 0
        chunk_size = 25
        for idx in range(0, len(clean_jobs), chunk_size):
            batch = clean_jobs[idx : idx + chunk_size]
            await Actor.push_data(batch)
            await _charge_jobs(len(batch))
            pushed += len(batch)

        Actor.log.info(
            "Finished scraping: pushed=%d jobs (boardsQueried=%d, boardsSucceeded=%d, rawJobsFetched=%d)",
            pushed,
            stats["boardsQueried"],
            stats["boardsSucceeded"],
            stats["rawJobsFetched"],
        )
