"""Unit tests for ATS URL recognition, HTML cleaning, and 5-platform JSON parsers."""

from __future__ import annotations

import unittest

from src.directory import CompanyBoard
from src.parsers import (
    clean_html_to_text,
    detect_remote,
    extract_smartrecruiters_detail_text,
    make_snippet,
    normalize_employment_type,
    parse_ashby_jobs,
    parse_company_target,
    parse_greenhouse_jobs,
    parse_lever_jobs,
    parse_smartrecruiters_jobs,
    parse_workable_jobs,
)
from src.scraper import build_board_api_url


class TestTargetParsing(unittest.TestCase):
    def test_parse_platform_slug_shorthand(self) -> None:
        board = parse_company_target("greenhouse:stripe")
        self.assertIsNotNone(board)
        assert board is not None
        self.assertEqual(board.platform, "greenhouse")
        self.assertEqual(board.slug, "stripe")
        self.assertEqual(board.company, "Stripe")

    def test_parse_greenhouse_urls(self) -> None:
        for url in (
            "https://boards.greenhouse.io/stripe",
            "https://job-boards.greenhouse.io/stripe/jobs/12345",
            "https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true",
            "boards.greenhouse.io/stripe",
        ):
            board = parse_company_target(url)
            self.assertIsNotNone(board, f"Failed for {url}")
            assert board is not None
            self.assertEqual(board.platform, "greenhouse")
            self.assertEqual(board.slug, "stripe")

    def test_parse_lever_urls(self) -> None:
        for url in (
            "https://jobs.lever.co/spotify",
            "https://jobs.lever.co/spotify/abc-123",
            "https://api.lever.co/v0/postings/spotify?mode=json",
        ):
            board = parse_company_target(url)
            self.assertIsNotNone(board)
            assert board is not None
            self.assertEqual(board.platform, "lever")
            self.assertEqual(board.slug, "spotify")

    def test_parse_ashby_urls(self) -> None:
        for url in (
            "https://jobs.ashbyhq.com/openai",
            "https://jobs.ashbyhq.com/openai/some-uuid",
            "https://api.ashbyhq.com/posting-api/job-board/openai",
        ):
            board = parse_company_target(url)
            self.assertIsNotNone(board)
            assert board is not None
            self.assertEqual(board.platform, "ashby")
            self.assertEqual(board.slug, "openai")

    def test_parse_smartrecruiters_urls_preserves_case(self) -> None:
        for url in (
            "https://careers.smartrecruiters.com/Wise",
            "https://jobs.smartrecruiters.com/Wise/744000165899658",
            "https://api.smartrecruiters.com/v1/companies/Wise/postings",
            "smartrecruiters:Wise",
        ):
            board = parse_company_target(url)
            self.assertIsNotNone(board)
            assert board is not None
            self.assertEqual(board.platform, "smartrecruiters")
            self.assertEqual(board.slug, "Wise")

    def test_parse_workable_urls(self) -> None:
        for url in (
            "https://apply.workable.com/blueground",
            "https://apply.workable.com/api/v1/widget/accounts/blueground",
            "workable:blueground",
        ):
            board = parse_company_target(url)
            self.assertIsNotNone(board)
            assert board is not None
            self.assertEqual(board.platform, "workable")
            self.assertEqual(board.slug, "blueground")

    def test_parse_invalid_targets_return_none(self) -> None:
        for bad in ("", "   ", "unknown:foo", "https://example.com/careers", "https://apply.workable.com/j/ABC"):
            self.assertIsNone(parse_company_target(bad))

    def test_build_board_api_urls(self) -> None:
        self.assertEqual(
            build_board_api_url(CompanyBoard("Stripe", "greenhouse", "stripe")),
            "https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true",
        )
        self.assertEqual(
            build_board_api_url(CompanyBoard("Spotify", "lever", "spotify")),
            "https://api.lever.co/v0/postings/spotify?mode=json",
        )
        self.assertEqual(
            build_board_api_url(CompanyBoard("Linear", "ashby", "linear")),
            "https://api.ashbyhq.com/posting-api/job-board/linear",
        )
        self.assertEqual(
            build_board_api_url(CompanyBoard("Wise", "smartrecruiters", "Wise")),
            "https://api.smartrecruiters.com/v1/companies/Wise/postings?limit=100&offset=0",
        )
        self.assertEqual(
            build_board_api_url(CompanyBoard("Blueground", "workable", "blueground")),
            "https://apply.workable.com/api/v1/widget/accounts/blueground?details=true",
        )


class TestHtmlAndHelpers(unittest.TestCase):
    def test_clean_html_unescapes_and_strips_tags(self) -> None:
        raw = "&lt;div&gt;&lt;h3&gt;About&lt;/h3&gt;&lt;p&gt;Build &amp; scale Python APIs.&lt;/p&gt;&lt;/div&gt;"
        self.assertEqual(clean_html_to_text(raw), "About Build & scale Python APIs.")

    def test_make_snippet_truncates_on_word_boundary(self) -> None:
        text = "Python engineer " * 30
        snippet = make_snippet(text, max_length=60)
        self.assertTrue(snippet.endswith("..."))
        self.assertLessEqual(len(snippet), 60)

    def test_normalize_employment_type(self) -> None:
        self.assertEqual(normalize_employment_type("FullTime"), "Full-time")
        self.assertEqual(normalize_employment_type("permanent"), "Full-time")
        self.assertEqual(normalize_employment_type("Intern"), "Internship")
        self.assertEqual(normalize_employment_type("contractor"), "Contract")

    def test_detect_remote(self) -> None:
        self.assertTrue(detect_remote(explicit_flag=True))
        self.assertTrue(detect_remote(workplace_type="Remote"))
        self.assertTrue(detect_remote(location="US - Remote"))
        self.assertFalse(detect_remote(explicit_flag=False, location="San Francisco, CA", title="Backend Engineer"))


class TestPlatformParsers(unittest.TestCase):
    def test_parse_greenhouse_jobs(self) -> None:
        board = CompanyBoard("Stripe", "greenhouse", "stripe")
        payload = {
            "jobs": [
                {
                    "id": 8138044,
                    "title": "Senior Backend Engineer (Remote)",
                    "company_name": "Stripe",
                    "location": {"name": "Remote - US"},
                    "departments": [{"name": "Engineering"}],
                    "first_published": "2026-09-18T13:27:51-04:00",
                    "absolute_url": "https://stripe.com/jobs/search?gh_jid=8138044",
                    "content": "&lt;p&gt;Build payment infrastructure in Python and Go.&lt;/p&gt;",
                }
            ]
        }
        jobs = parse_greenhouse_jobs(payload, board, include_full_description=True)
        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual(job["company"], "Stripe")
        self.assertEqual(job["atsPlatform"], "greenhouse")
        self.assertEqual(job["jobId"], "8138044")
        self.assertEqual(job["department"], "Engineering")
        self.assertTrue(job["isRemote"])
        self.assertIn("Python and Go", job["description"])
        self.assertIn("Python and Go", job["descriptionSnippet"])

    def test_parse_lever_jobs(self) -> None:
        board = CompanyBoard("Spotify", "lever", "spotify")
        payload = [
            {
                "id": "a7434f24-4a92-4771-9a5e-82d3f73da02f",
                "text": "Research Scientist, ML",
                "categories": {
                    "department": "Research",
                    "location": "London",
                    "commitment": "Full-Time",
                },
                "workplaceType": "remote",
                "createdAt": 1700000000000,
                "applyUrl": "https://jobs.lever.co/spotify/a7434f24/apply",
                "descriptionPlain": "Work on audio ML models and recommendation systems.",
            }
        ]
        jobs = parse_lever_jobs(payload, board)
        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual(job["atsPlatform"], "lever")
        self.assertEqual(job["title"], "Research Scientist, ML")
        self.assertEqual(job["department"], "Research")
        self.assertEqual(job["employmentType"], "Full-time")
        self.assertTrue(job["isRemote"])
        self.assertTrue(job["postedAt"].endswith("Z"))
        self.assertIn("audio ML models", job["descriptionSnippet"])

    def test_parse_ashby_jobs_skips_unlisted(self) -> None:
        board = CompanyBoard("Linear", "ashby", "linear")
        payload = {
            "jobs": [
                {
                    "id": "uuid-1",
                    "title": "Staff Fullstack Engineer",
                    "department": "Product",
                    "location": "Europe",
                    "employmentType": "FullTime",
                    "isRemote": True,
                    "isListed": True,
                    "publishedAt": "2026-01-10T10:00:00Z",
                    "applyUrl": "https://jobs.ashbyhq.com/linear/uuid-1/application",
                    "descriptionHtml": "<p>TypeScript and React systems.</p>",
                },
                {
                    "id": "uuid-2",
                    "title": "Hidden Role",
                    "isListed": False,
                },
            ]
        }
        jobs = parse_ashby_jobs(payload, board)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["jobId"], "uuid-1")
        self.assertEqual(jobs[0]["employmentType"], "Full-time")
        self.assertTrue(jobs[0]["isRemote"])
        self.assertEqual(jobs[0]["descriptionSnippet"], "TypeScript and React systems.")

    def test_parse_smartrecruiters_jobs_and_detail(self) -> None:
        board = CompanyBoard("Wise", "smartrecruiters", "Wise")
        payload = {
            "content": [
                {
                    "id": "744000165899658",
                    "name": "Senior Python Engineer",
                    "company": {"identifier": "Wise", "name": "Wise"},
                    "department": {"label": "Engineering"},
                    "function": {"label": "Information Technology"},
                    "location": {"fullLocation": "London, , United Kingdom", "remote": False},
                    "typeOfEmployment": {"label": "Full-time"},
                    "experienceLevel": {"label": "Mid-Senior Level"},
                    "industry": {"label": "Financial Services"},
                    "releasedDate": "2026-12-08T02:35:50.333Z",
                    "ref": "https://api.smartrecruiters.com/v1/companies/Wise/postings/744000165899658",
                }
            ]
        }
        jobs = parse_smartrecruiters_jobs(payload, board)
        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual(job["atsPlatform"], "smartrecruiters")
        self.assertEqual(job["location"], "London, United Kingdom")
        self.assertEqual(job["applyUrl"], "https://jobs.smartrecruiters.com/Wise/744000165899658")
        self.assertFalse(job["isRemote"])

        detail_text = extract_smartrecruiters_detail_text(
            {
                "jobAd": {
                    "sections": {
                        "jobDescription": {"text": "<p>Build global payment rails.</p>"},
                        "qualifications": {"text": "<ul><li>Python 3</li></ul>"},
                    }
                }
            }
        )
        self.assertEqual(detail_text, "Build global payment rails. Python 3")

    def test_parse_workable_jobs(self) -> None:
        board = CompanyBoard("Blueground", "workable", "blueground")
        payload = {
            "name": "Blueground",
            "jobs": [
                {
                    "title": "Data Platform Engineer",
                    "shortcode": "DF694D45CA",
                    "employment_type": "Full-time",
                    "telecommuting": True,
                    "department": "Data",
                    "application_url": "https://apply.workable.com/j/DF694D45CA/apply",
                    "published_on": "2026-09-23",
                    "city": "New York",
                    "state": "New York",
                    "country": "United States",
                    "description": "<p>Build modern ETL pipelines.</p>",
                }
            ],
        }
        jobs = parse_workable_jobs(payload, board, include_full_description=True)
        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual(job["atsPlatform"], "workable")
        self.assertEqual(job["jobId"], "DF694D45CA")
        self.assertEqual(job["location"], "New York, New York, United States")
        self.assertTrue(job["isRemote"])
        self.assertEqual(job["description"], "Build modern ETL pipelines.")


if __name__ == "__main__":
    unittest.main()
