"""Curated directory of 100+ live-verified tech, AI, SaaS, fintech, and enterprise ATS boards."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompanyBoard:
    """Represents a single verified ATS job board target."""

    company: str
    platform: str
    slug: str
    category: str = "custom"


SUPPORTED_PLATFORMS: tuple[str, ...] = (
    "greenhouse",
    "lever",
    "ashby",
    "smartrecruiters",
    "workable",
)

# All 106 entries below were live-verified against official public ATS JSON APIs
# (HTTP 200 with active open roles). High-demand flagship companies appear first.
BUILT_IN_DIRECTORY: tuple[CompanyBoard, ...] = (
    # Flagship top 20 (tier-1 tech, AI, SaaS, fintech, devtools)
    CompanyBoard("Stripe", "greenhouse", "stripe", "fintech"),
    CompanyBoard("OpenAI", "ashby", "openai", "ai"),
    CompanyBoard("Anthropic", "greenhouse", "anthropic", "ai"),
    CompanyBoard("Linear", "ashby", "linear", "saas"),
    CompanyBoard("Cloudflare", "greenhouse", "cloudflare", "infrastructure"),
    CompanyBoard("Figma", "greenhouse", "figma", "saas"),
    CompanyBoard("Datadog", "greenhouse", "datadog", "devtools"),
    CompanyBoard("Notion", "ashby", "notion", "saas"),
    CompanyBoard("Ramp", "ashby", "ramp", "fintech"),
    CompanyBoard("Vercel", "greenhouse", "vercel", "devtools"),
    CompanyBoard("Supabase", "ashby", "supabase", "devtools"),
    CompanyBoard("PostHog", "ashby", "posthog", "devtools"),
    CompanyBoard("Databricks", "greenhouse", "databricks", "data"),
    CompanyBoard("Spotify", "lever", "spotify", "consumer"),
    CompanyBoard("Palantir", "lever", "palantir", "data"),
    CompanyBoard("Wise", "smartrecruiters", "Wise", "fintech"),
    CompanyBoard("Canva", "smartrecruiters", "Canva", "saas"),
    CompanyBoard("Perplexity", "ashby", "perplexity", "ai"),
    CompanyBoard("Coinbase", "greenhouse", "coinbase", "fintech"),
    CompanyBoard("Scale AI", "greenhouse", "scaleai", "ai"),
    # Greenhouse verified boards
    CompanyBoard("Airbnb", "greenhouse", "airbnb", "consumer"),
    CompanyBoard("Discord", "greenhouse", "discord", "consumer"),
    CompanyBoard("Dropbox", "greenhouse", "dropbox", "saas"),
    CompanyBoard("Reddit", "greenhouse", "reddit", "consumer"),
    CompanyBoard("Instacart", "greenhouse", "instacart", "consumer"),
    CompanyBoard("DoorDash", "greenhouse", "doordashusa", "consumer"),
    CompanyBoard("Chime", "greenhouse", "chime", "fintech"),
    CompanyBoard("Brex", "greenhouse", "brex", "fintech"),
    CompanyBoard("Airtable", "greenhouse", "airtable", "saas"),
    CompanyBoard("GitLab", "greenhouse", "gitlab", "devtools"),
    CompanyBoard("Twilio", "greenhouse", "twilio", "devtools"),
    CompanyBoard("Okta", "greenhouse", "okta", "security"),
    CompanyBoard("Rubrik", "greenhouse", "rubrik", "security"),
    CompanyBoard("Samsara", "greenhouse", "samsara", "infrastructure"),
    CompanyBoard("MongoDB", "greenhouse", "mongodb", "data"),
    CompanyBoard("Elastic", "greenhouse", "elastic", "data"),
    CompanyBoard("Pinterest", "greenhouse", "pinterest", "consumer"),
    CompanyBoard("Lyft", "greenhouse", "lyft", "consumer"),
    CompanyBoard("Robinhood", "greenhouse", "robinhood", "fintech"),
    CompanyBoard("Affirm", "greenhouse", "affirm", "fintech"),
    CompanyBoard("Toast", "greenhouse", "toast", "saas"),
    CompanyBoard("Duolingo", "greenhouse", "duolingo", "consumer"),
    CompanyBoard("Squarespace", "greenhouse", "squarespace", "saas"),
    CompanyBoard("Grafana Labs", "greenhouse", "grafanalabs", "devtools"),
    CompanyBoard("PagerDuty", "greenhouse", "pagerduty", "devtools"),
    CompanyBoard("LaunchDarkly", "greenhouse", "launchdarkly", "devtools"),
    CompanyBoard("Cockroach Labs", "greenhouse", "cockroachlabs", "data"),
    CompanyBoard("Fivetran", "greenhouse", "fivetran", "data"),
    CompanyBoard("Gusto", "greenhouse", "gusto", "fintech"),
    CompanyBoard("Carta", "greenhouse", "carta", "fintech"),
    CompanyBoard("Mercury", "greenhouse", "mercury", "fintech"),
    CompanyBoard("Anduril", "greenhouse", "andurilindustries", "infrastructure"),
    CompanyBoard("CoreWeave", "greenhouse", "coreweave", "ai"),
    CompanyBoard("Glean", "greenhouse", "gleanwork", "ai"),
    CompanyBoard("Intercom", "greenhouse", "intercom", "saas"),
    CompanyBoard("Asana", "greenhouse", "asana", "saas"),
    CompanyBoard("Lattice", "greenhouse", "lattice", "saas"),
    CompanyBoard("Calendly", "greenhouse", "calendly", "saas"),
    CompanyBoard("Braze", "greenhouse", "braze", "saas"),
    CompanyBoard("Mixpanel", "greenhouse", "mixpanel", "data"),
    CompanyBoard("Netlify", "greenhouse", "netlify", "devtools"),
    CompanyBoard("PlanetScale", "greenhouse", "planetscale", "data"),
    CompanyBoard("Tailscale", "greenhouse", "tailscale", "security"),
    CompanyBoard("Chainguard", "greenhouse", "chainguard", "security"),
    # Ashby verified boards
    CompanyBoard("Cohere", "ashby", "cohere", "ai"),
    CompanyBoard("ElevenLabs", "ashby", "elevenlabs", "ai"),
    CompanyBoard("Harvey", "ashby", "harvey", "ai"),
    CompanyBoard("Sierra", "ashby", "sierra", "ai"),
    CompanyBoard("Replit", "ashby", "replit", "devtools"),
    CompanyBoard("Vanta", "ashby", "vanta", "security"),
    CompanyBoard("Modal", "ashby", "modal", "ai"),
    CompanyBoard("LangChain", "ashby", "langchain", "ai"),
    CompanyBoard("Baseten", "ashby", "baseten", "ai"),
    CompanyBoard("Cognition", "ashby", "cognition", "ai"),
    CompanyBoard("Pika", "ashby", "pika", "ai"),
    CompanyBoard("Character.AI", "ashby", "character", "ai"),
    CompanyBoard("Writer", "ashby", "writer", "ai"),
    CompanyBoard("Plaid", "ashby", "plaid", "fintech"),
    CompanyBoard("Modern Treasury", "ashby", "moderntreasury", "fintech"),
    CompanyBoard("Ashby", "ashby", "ashby", "saas"),
    CompanyBoard("Hex", "ashby", "hex", "data"),
    CompanyBoard("MotherDuck", "ashby", "motherduck", "data"),
    CompanyBoard("Neon", "ashby", "neon", "data"),
    CompanyBoard("Resend", "ashby", "resend", "devtools"),
    CompanyBoard("Railway", "ashby", "railway", "devtools"),
    CompanyBoard("WorkOS", "ashby", "workos", "devtools"),
    CompanyBoard("Clerk", "ashby", "clerk", "devtools"),
    CompanyBoard("Merge", "ashby", "merge", "devtools"),
    CompanyBoard("Watershed", "ashby", "watershed", "saas"),
    CompanyBoard("Snowflake", "ashby", "snowflake", "data"),
    CompanyBoard("Deliveroo", "ashby", "deliveroo", "consumer"),
    # Lever verified boards
    CompanyBoard("Zoox", "lever", "zoox", "infrastructure"),
    CompanyBoard("Match Group", "lever", "matchgroup", "consumer"),
    CompanyBoard("Ro", "lever", "ro", "consumer"),
    CompanyBoard("Coupa", "lever", "coupa", "saas"),
    CompanyBoard("Wealthfront", "lever", "wealthfront", "fintech"),
    CompanyBoard("Outreach", "lever", "outreach", "saas"),
    # SmartRecruiters verified boards
    CompanyBoard("Ubisoft", "smartrecruiters", "Ubisoft2", "consumer"),
    CompanyBoard("Equinox", "smartrecruiters", "Equinox", "consumer"),
    CompanyBoard("Bosch", "smartrecruiters", "BoschGroup", "enterprise"),
    CompanyBoard("Avery Dennison", "smartrecruiters", "AveryDennison", "enterprise"),
    CompanyBoard("Devoteam", "smartrecruiters", "Devoteam", "enterprise"),
    CompanyBoard("Sodexo", "smartrecruiters", "Sodexo", "enterprise"),
    CompanyBoard("McDonald's", "smartrecruiters", "McDonaldsCorporation", "enterprise"),
    # Workable verified boards
    CompanyBoard("Blueground", "workable", "blueground", "consumer"),
    CompanyBoard("Persado", "workable", "persado", "ai"),
)


def get_directory_boards(
    platforms: set[str] | None = None,
    categories: set[str] | None = None,
) -> list[CompanyBoard]:
    """Return built-in boards filtered by optional platform and category sets."""
    results: list[CompanyBoard] = []
    for board in BUILT_IN_DIRECTORY:
        if platforms and board.platform not in platforms:
            continue
        if categories and board.category not in categories:
            continue
        results.append(board)
    return results
