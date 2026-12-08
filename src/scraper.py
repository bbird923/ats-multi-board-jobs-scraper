"""Async HTTP client and concurrent multi-ATS board scraper."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from .directory import CompanyBoard
from .filters import JobFilterConfig, deduplicate_and_cap, matches_filter
from .parsers import (
    extract_smartrecruiters_detail_text,
    make_snippet,
    parse_ashby_jobs,
    parse_greenhouse_jobs,
    parse_lever_jobs,
    parse_smartrecruiters_jobs,
    parse_workable_jobs,
)

logger = logging.getLogger(__name__)

_DEFAULT_HEADERS = {
    "User-Agent": "Apify-ATS-Multi-Board-Jobs-Scraper/1.0 (+https://apify.com)",
    "Accept": "application/json",
}


def build_board_api_url(board: CompanyBoard, include_content: bool = True) -> str:
    """Build the official public JSON API endpoint URL for a given ATS board."""
    if board.platform == "greenhouse":
        flag = "true" if include_content else "false"
        return f"https://boards-api.greenhouse.io/v1/boards/{board.slug}/jobs?content={flag}"
    if board.platform == "lever":
        return f"https://api.lever.co/v0/postings/{board.slug}?mode=json"
    if board.platform == "ashby":
        return f"https://api.ashbyhq.com/posting-api/job-board/{board.slug}"
    if board.platform == "smartrecruiters":
        return f"https://api.smartrecruiters.com/v1/companies/{board.slug}/postings?limit=100&offset=0"
    if board.platform == "workable":
        suffix = "?details=true" if include_content else ""
        return f"https://apply.workable.com/api/v1/widget/accounts/{board.slug}{suffix}"
    raise ValueError(f"Unsupported ATS platform: {board.platform}")


async def _get_json_with_retry(
    client: httpx.AsyncClient,
    url: str,
    max_retries: int = 2,
    timeout: float = 15.0,
) -> Any | None:
    """Perform an HTTP GET returning parsed JSON with lightweight backoff on 429/5xx."""
    for attempt in range(max_retries + 1):
        try:
            resp = await client.get(url, timeout=timeout)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < max_retries:
                await asyncio.sleep(0.6 * (2**attempt))
                continue
            logger.warning("ATS request failed (%s) for %s", resp.status_code, url)
            return None
        except (httpx.HTTPError, ValueError) as exc:
            if attempt < max_retries:
                await asyncio.sleep(0.5 * (2**attempt))
                continue
            logger.warning("ATS request error for %s: %s", url, exc)
            return None
    return None


async def fetch_board_jobs(
    client: httpx.AsyncClient,
    board: CompanyBoard,
    include_full_description: bool = False,
    sem: asyncio.Semaphore | None = None,
) -> list[dict[str, Any]]:
    """Fetch and normalize open jobs from a single ATS company board."""
    url = build_board_api_url(board, include_content=True)

    async def _do_fetch() -> Any | None:
        return await _get_json_with_retry(client, url)

    if sem is not None:
        async with sem:
            payload = await _do_fetch()
    else:
        payload = await _do_fetch()

    if payload is None:
        return []

    if board.platform == "greenhouse":
        return parse_greenhouse_jobs(payload, board, include_full_description=include_full_description)
    if board.platform == "lever":
        return parse_lever_jobs(payload, board, include_full_description=include_full_description)
    if board.platform == "ashby":
        return parse_ashby_jobs(payload, board, include_full_description=include_full_description)
    if board.platform == "smartrecruiters":
        return parse_smartrecruiters_jobs(payload, board, include_full_description=include_full_description)
    if board.platform == "workable":
        return parse_workable_jobs(payload, board, include_full_description=include_full_description)
    return []


def interleave_board_results(board_job_lists: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Interleave job lists across boards round-robin so multiple companies are represented evenly."""
    interleaved: list[dict[str, Any]] = []
    if not board_job_lists:
        return interleaved
    max_len = max((len(lst) for lst in board_job_lists), default=0)
    for idx in range(max_len):
        for lst in board_job_lists:
            if idx < len(lst):
                interleaved.append(lst[idx])
    return interleaved


async def _enrich_smartrecruiters_details(
    client: httpx.AsyncClient,
    jobs: list[dict[str, Any]],
    sem: asyncio.Semaphore,
) -> None:
    """Optionally fetch full descriptions for selected SmartRecruiters postings."""
    targets = [j for j in jobs if j.get("atsPlatform") == "smartrecruiters" and j.get("_detailRef")]
    if not targets:
        return

    async def _fetch_one(job: dict[str, Any]) -> None:
        async with sem:
            detail = await _get_json_with_retry(client, str(job["_detailRef"]), max_retries=1)
        if isinstance(detail, dict):
            full_text = extract_smartrecruiters_detail_text(detail)
            if full_text:
                job["description"] = full_text
                job["descriptionSnippet"] = make_snippet(full_text)

    await asyncio.gather(*(_fetch_one(j) for j in targets))


async def scrape_boards(
    boards: list[CompanyBoard],
    filter_cfg: JobFilterConfig,
    include_full_description: bool = False,
    max_concurrency: int = 10,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Concurrently scrape boards in batches, stopping early once maxJobs matching roles are collected."""
    if not boards:
        return [], {"boardsQueried": 0, "boardsSucceeded": 0, "rawJobsFetched": 0}

    concurrency = max(1, min(max_concurrency, 30))
    sem = asyncio.Semaphore(concurrency)
    collected_filtered: list[dict[str, Any]] = []
    stats = {"boardsQueried": 0, "boardsSucceeded": 0, "rawJobsFetched": 0}

    async with httpx.AsyncClient(
        http2=True,
        follow_redirects=True,
        headers=_DEFAULT_HEADERS,
    ) as client:
        batch_size = max(concurrency, 5)
        for start in range(0, len(boards), batch_size):
            batch = boards[start : start + batch_size]
            stats["boardsQueried"] += len(batch)
            batch_results = await asyncio.gather(
                *(
                    fetch_board_jobs(
                        client,
                        board,
                        include_full_description=include_full_description,
                        sem=sem,
                    )
                    for board in batch
                )
            )

            non_empty_filtered: list[list[dict[str, Any]]] = []
            for board_jobs in batch_results:
                if board_jobs:
                    stats["boardsSucceeded"] += 1
                    stats["rawJobsFetched"] += len(board_jobs)
                    matched = [j for j in board_jobs if matches_filter(j, filter_cfg)]
                    if matched:
                        non_empty_filtered.append(matched)

            if non_empty_filtered:
                collected_filtered.extend(interleave_board_results(non_empty_filtered))
                deduped = deduplicate_and_cap(collected_filtered, filter_cfg)
                if len(deduped) >= filter_cfg.max_jobs:
                    collected_filtered = deduped
                    break

        final_jobs = deduplicate_and_cap(collected_filtered, filter_cfg)

        if include_full_description and final_jobs:
            await _enrich_smartrecruiters_details(client, final_jobs, sem)

    return final_jobs, stats
