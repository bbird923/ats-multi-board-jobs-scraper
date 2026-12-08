# ATS Multi-Board Jobs Scraper

Extract live, structured job postings directly from official public JSON APIs across Greenhouse, Lever, Ashby, SmartRecruiters, and Workable without headless browsers or proxies. Built for recruiting agencies, job aggregators, B2B sales teams tracking hiring signals, and developers who need fast, reliable ATS job feeds at 512 MB RAM.

## Key Capabilities

- **5 Official Public ATS JSON APIs**: Queries official public board endpoints for Greenhouse, Lever, Ashby, SmartRecruiters, and Workable with zero HTML scraping fragility.
- **Dual Input Mode**: Pass your own company board URLs or `platform:slug` identifiers, or leave `companies` empty to search the built-in directory of 100+ live-verified tech, AI, SaaS, fintech, and devtools companies.
- **Clean Normalized Schema**: Every role is returned with consistent fields (`company`, `atsPlatform`, `jobId`, `title`, `department`, `location`, `isRemote`, `employmentType`, `postedAt`, `applyUrl`, `descriptionSnippet`, plus optional full `description`).
- **Precision Filtering & Budget Control**: Filter by keywords (any or all), location substring, remote-only roles, ATS platform, and industry category, with strict `maxJobs` and `maxJobsPerCompany` caps.
- **Fair Pay-Per-Event Pricing**: Charges 1 `job-scraped` event per matching job pushed to the dataset.

## Supported Input Formats

You can pass either full ATS board URLs or `platform:slug` shortcuts in `companies`:

- Greenhouse: `greenhouse:stripe` or `https://boards.greenhouse.io/stripe`
- Ashby: `ashby:linear` or `https://jobs.ashbyhq.com/openai`
- Lever: `lever:spotify` or `https://jobs.lever.co/palantir`
- SmartRecruiters: `smartrecruiters:Wise` or `https://careers.smartrecruiters.com/Canva`
- Workable: `workable:blueground` or `https://apply.workable.com/blueground`

## Input Example

### Mode A: Scrape Specific Company Boards

```json
{
  "companies": [
    "greenhouse:stripe",
    "ashby:linear",
    "lever:spotify"
  ],
  "keywords": ["engineer"],
  "locationFilter": "remote",
  "maxJobs": 20
}
```

### Mode B: Search the Built-In 100+ Company Directory (No URLs Required)

```json
{
  "useBuiltInDirectory": true,
  "directoryCategories": ["ai", "devtools"],
  "atsPlatforms": ["greenhouse", "ashby", "lever"],
  "keywords": ["python", "machine learning"],
  "remoteOnly": true,
  "maxJobs": 50,
  "maxJobsPerCompany": 5
}
```

## Output Example

```json
{
  "company": "Linear",
  "atsPlatform": "ashby",
  "jobId": "d3bc1ced-3ce4-4086-a050-555055dbb1ff",
  "title": "Senior / Staff Fullstack Engineer",
  "department": "Product",
  "location": "Europe",
  "isRemote": true,
  "employmentType": "Full-time",
  "postedAt": "2021-04-27T20:13:45.158+00:00",
  "applyUrl": "https://jobs.ashbyhq.com/linear/d3bc1ced-3ce4-4086-a050-555055dbb1ff/application",
  "descriptionSnippet": "At Linear, we're building the product development system for teams and agents. AI is fundamentally changing how software gets built, and we're shaping the tools this new era requires..."
}
```

## Pricing

This Actor uses Apify Pay-Per-Event (PPE) billing with a single event:

- `job-scraped`: Charged once per matching job record written to the dataset. The total count never exceeds `maxJobs`.
