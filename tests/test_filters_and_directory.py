"""Unit tests for filtering, deduplication, directory selection, and Actor input resolution."""

from __future__ import annotations

import unittest

from src.directory import BUILT_IN_DIRECTORY, SUPPORTED_PLATFORMS, get_directory_boards
from src.filters import JobFilterConfig, deduplicate_and_cap, matches_filter, strip_internal_fields
from src.main import build_filter_config, resolve_target_boards
from src.scraper import interleave_board_results


def _sample_job(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "company": "Stripe",
        "atsPlatform": "greenhouse",
        "jobId": "101",
        "title": "Senior Python Backend Engineer",
        "department": "Payments Engineering",
        "location": "San Francisco, CA",
        "isRemote": False,
        "employmentType": "Full-time",
        "postedAt": "2026-11-01T12:00:00Z",
        "applyUrl": "https://stripe.com/jobs/101",
        "descriptionSnippet": "Build distributed Python APIs and financial systems.",
        "_fullText": "Build distributed Python APIs and financial systems with PostgreSQL.",
    }
    base.update(overrides)
    return base


class TestFiltersAndDedup(unittest.TestCase):
    def test_keyword_any_match_case_insensitive(self) -> None:
        cfg = JobFilterConfig(keywords=("golang", "POSTGRESQL"))
        self.assertTrue(matches_filter(_sample_job(), cfg))

    def test_keyword_all_match_requires_every_term(self) -> None:
        cfg = JobFilterConfig(keywords=("python", "postgresql"), match_all_keywords=True)
        self.assertTrue(matches_filter(_sample_job(), cfg))

        cfg_miss = JobFilterConfig(keywords=("python", "rust"), match_all_keywords=True)
        self.assertFalse(matches_filter(_sample_job(), cfg_miss))

    def test_location_filter_substring(self) -> None:
        cfg = JobFilterConfig(location_filter="san francisco")
        self.assertTrue(matches_filter(_sample_job(), cfg))
        self.assertFalse(matches_filter(_sample_job(location="London, UK"), cfg))

    def test_location_filter_remote_uses_is_remote_flag(self) -> None:
        cfg = JobFilterConfig(location_filter="remote")
        self.assertTrue(matches_filter(_sample_job(location="Europe", isRemote=True), cfg))
        self.assertFalse(matches_filter(_sample_job(location="Europe", isRemote=False), cfg))

    def test_remote_only_filter(self) -> None:
        cfg = JobFilterConfig(remote_only=True)
        self.assertFalse(matches_filter(_sample_job(isRemote=False), cfg))
        self.assertTrue(matches_filter(_sample_job(isRemote=True), cfg))

    def test_platform_filter(self) -> None:
        cfg = JobFilterConfig(ats_platforms=frozenset({"ashby", "lever"}))
        self.assertFalse(matches_filter(_sample_job(atsPlatform="greenhouse"), cfg))
        self.assertTrue(matches_filter(_sample_job(atsPlatform="ashby"), cfg))

    def test_deduplicate_by_job_id_and_apply_url(self) -> None:
        jobs = [
            _sample_job(jobId="1", applyUrl="https://stripe.com/jobs/1"),
            _sample_job(jobId="1", applyUrl="https://stripe.com/jobs/1-alt"),
            _sample_job(jobId="2", applyUrl="https://stripe.com/jobs/1"),
            _sample_job(jobId="3", applyUrl="https://stripe.com/jobs/3"),
        ]
        result = deduplicate_and_cap(jobs, JobFilterConfig(max_jobs=10))
        self.assertEqual([j["jobId"] for j in result], ["1", "3"])

    def test_max_jobs_truncation(self) -> None:
        jobs = [_sample_job(jobId=str(i), applyUrl=f"https://stripe.com/jobs/{i}") for i in range(15)]
        result = deduplicate_and_cap(jobs, JobFilterConfig(max_jobs=5))
        self.assertEqual(len(result), 5)

    def test_max_jobs_per_company_cap(self) -> None:
        jobs = [
            _sample_job(company="Stripe", jobId="1", applyUrl="https://s/1"),
            _sample_job(company="Stripe", jobId="2", applyUrl="https://s/2"),
            _sample_job(company="Stripe", jobId="3", applyUrl="https://s/3"),
            _sample_job(company="Linear", atsPlatform="ashby", jobId="4", applyUrl="https://l/4"),
            _sample_job(company="Linear", atsPlatform="ashby", jobId="5", applyUrl="https://l/5"),
        ]
        result = deduplicate_and_cap(jobs, JobFilterConfig(max_jobs=10, max_jobs_per_company=2))
        self.assertEqual(len(result), 4)
        self.assertEqual(sum(1 for j in result if j["company"] == "Stripe"), 2)
        self.assertEqual(sum(1 for j in result if j["company"] == "Linear"), 2)

    def test_strip_internal_fields(self) -> None:
        cleaned = strip_internal_fields(_sample_job(_detailRef="https://api.example/1"))
        self.assertNotIn("_fullText", cleaned)
        self.assertNotIn("_detailRef", cleaned)
        self.assertIn("descriptionSnippet", cleaned)

    def test_interleave_board_results_balances_companies(self) -> None:
        a = [{"id": "a1"}, {"id": "a2"}, {"id": "a3"}]
        b = [{"id": "b1"}, {"id": "b2"}]
        c = [{"id": "c1"}]
        merged = interleave_board_results([a, b, c])
        self.assertEqual([x["id"] for x in merged], ["a1", "b1", "c1", "a2", "b2", "a3"])


class TestDirectoryAndInputResolution(unittest.TestCase):
    def test_built_in_directory_has_100_plus_unique_boards(self) -> None:
        self.assertGreaterEqual(len(BUILT_IN_DIRECTORY), 100)
        keys = {(b.platform, b.slug.lower()) for b in BUILT_IN_DIRECTORY}
        self.assertEqual(len(keys), len(BUILT_IN_DIRECTORY))
        platforms_present = {b.platform for b in BUILT_IN_DIRECTORY}
        self.assertEqual(platforms_present, set(SUPPORTED_PLATFORMS))

    def test_get_directory_boards_filters_platform_and_category(self) -> None:
        ai_ashby = get_directory_boards(platforms={"ashby"}, categories={"ai"})
        self.assertGreater(len(ai_ashby), 5)
        self.assertTrue(all(b.platform == "ashby" and b.category == "ai" for b in ai_ashby))

    def test_resolve_target_boards_custom_mode(self) -> None:
        boards = resolve_target_boards(
            {
                "companies": [
                    "greenhouse:stripe",
                    "https://jobs.ashbyhq.com/linear",
                    "greenhouse:stripe",  # duplicate
                    "invalid-entry",
                ],
                "useBuiltInDirectory": False,
            }
        )
        self.assertEqual([(b.platform, b.slug) for b in boards], [("greenhouse", "stripe"), ("ashby", "linear")])

    def test_resolve_target_boards_auto_fallback_to_directory(self) -> None:
        boards = resolve_target_boards(
            {
                "companies": [],
                "useBuiltInDirectory": False,
                "directoryCategories": ["ai"],
                "atsPlatforms": ["ashby"],
            }
        )
        self.assertGreater(len(boards), 5)
        self.assertTrue(all(b.platform == "ashby" for b in boards))

    def test_build_filter_config_clamps_bounds(self) -> None:
        cfg = build_filter_config({"maxJobs": 999999, "maxJobsPerCompany": -5, "keywords": [" python ", ""]})
        self.assertEqual(cfg.max_jobs, 10000)
        self.assertEqual(cfg.max_jobs_per_company, 0)
        self.assertEqual(cfg.keywords, ("python",))


if __name__ == "__main__":
    unittest.main()
