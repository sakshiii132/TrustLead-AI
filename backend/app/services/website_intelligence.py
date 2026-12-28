
from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import http.client
import socket
import ssl
import time
from urllib.robotparser import RobotFileParser
from bs4 import BeautifulSoup

from app.services.website_verification import validate_public_url
from app.services.pinned_http import (
    PinnedHTTPConnection,
    PinnedHTTPSConnection,
)


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

MAX_RESPONSE_BYTES = 2 * 1024 * 1024  # 2 MB per page
MAX_SCAN_BYTES = 8 * 1024 * 1024  # 8 MB per scan
MAX_REDIRECTS = 3
MAX_ROBOTS_BYTES = 512 * 1024
MAX_CRAWL_DELAY_SECONDS = 2.0
ROBOTS_USER_AGENT = "TRUSTLEAD-AI"

USER_AGENT = (
    "TRUSTLEAD-AI-WebsiteIntelligence/1.0 "
    "(public company information scanner)"
)

REDIRECT_CODES = {301, 302, 303, 307, 308}


# ---------------------------------------------------------
# Secure website fetching
# ---------------------------------------------------------

def fetch_public_website(
    url: str,
    *,
    allowed_origin: str | None = None,
    max_response_bytes: int | None = None,
    allowed_statuses: set[int] | None = None,
    allow_text_plain: bool = False,
) -> dict:
    """
    Fetch a public HTML page using connection-level IP pinning.

    Every redirect is independently validated and connected
    through its approved IP addresses.
    """

    current_url = url
    response_limit = max_response_bytes or MAX_RESPONSE_BYTES

    if response_limit < 1 or response_limit > MAX_RESPONSE_BYTES:
        raise ValueError("Invalid website response size limit.")

    for redirect_count in range(MAX_REDIRECTS + 1):
        approved = validate_public_url(current_url)
        parsed = urlparse(current_url)

        hostname = approved["hostname"]
        port = approved["port"]
        approved_ips = approved["resolved_addresses"]

        connection_class = (
            PinnedHTTPSConnection
            if parsed.scheme.lower() == "https"
            else PinnedHTTPConnection
        )

        connection = connection_class(
            hostname,
            port,
            approved_ips,
            timeout=5,
        )

        try:
            # Connect to the validated IP before sending the request.
            connection.connect()

            # Use a longer timeout for response reading.
            connection.sock.settimeout(10)

            # Preserve the original authority, including IPv6 brackets
            # and an explicitly supplied port.
            target = parsed.path or "/"

            if parsed.query:
                target += "?" + parsed.query

            connection.putrequest(
                "GET",
                target,
                skip_host=True,
                skip_accept_encoding=True,
            )

            connection.putheader("Host", parsed.netloc)
            connection.putheader("User-Agent", USER_AGENT)
            connection.putheader(
                "Accept",
                "text/html,application/xhtml+xml",
            )
            connection.putheader("Connection", "close")
            connection.endheaders()

            response = connection.getresponse()

            if response.status in REDIRECT_CODES:
                location = response.getheader("Location")

                if not location:
                    raise ValueError(
                        "Website returned a redirect without a destination."
                    )

                if redirect_count >= MAX_REDIRECTS:
                    raise ValueError(
                        "Website exceeded the maximum redirect limit."
                    )

                next_url = urljoin(current_url, location)

                # A subpage crawl must never redirect outside its origin.
                # Enforce this before DNS validation or any new connection.
                if (
                    allowed_origin is not None
                    and not _same_origin(next_url, allowed_origin)
                ):
                    raise ValueError(
                        "Subpage redirect leaves the original website."
                    )

                # Validate the next destination before connecting.
                validate_public_url(next_url)

                current_url = next_url
                continue

            if response.status >= 400:
                if (
                    response.status in (allowed_statuses or set())
                    or response.status in {403, 429}
                ):
                    return {
                        "requested_url": url,
                        "final_url": current_url,
                        "status_code": response.status,
                        "content_type": response.getheader("Content-Type") or "",
                        "html": "",
                        "response_bytes": 0,
                        "fetched_at": datetime.now(timezone.utc).isoformat(),
                    }

                raise ValueError(
                    f"Website returned HTTP status {response.status}."
                )

            content_type = (
                response.getheader("Content-Type") or ""
            ).lower()

            if (
                "text/html" not in content_type
                and "application/xhtml+xml" not in content_type
                and not (allow_text_plain and "text/plain" in content_type)
            ):
                raise ValueError(
                    "The website did not return an HTML page."
                )

            content_length = response.getheader("Content-Length")

            if content_length:
                try:
                    declared_length = int(content_length)
                except ValueError:
                    raise ValueError(
                        "Website returned an invalid content length."
                    ) from None

                if declared_length < 0:
                    raise ValueError(
                        "Website returned an invalid content length."
                    )

                if declared_length > response_limit:
                    raise ValueError(
                        f"Website response exceeds the "
                        f"{response_limit // (1024 * 1024)} MB limit."
                    )

            # Read at most 1 byte beyond the configured limit.
            html_content = response.read(response_limit + 1)

            if len(html_content) > response_limit:
                raise ValueError(
                    f"Website response exceeds the "
                    f"{response_limit // (1024 * 1024)} MB limit."
                )

            return {
                "requested_url": url,
                "final_url": current_url,
                "status_code": response.status,
                "content_type": content_type,
                "html": html_content.decode(
                    "utf-8",
                    errors="replace",
                ),
                "response_bytes": len(html_content),
                "fetched_at": datetime.now(
                    timezone.utc
                ).isoformat(),
            }

        except ValueError:
            raise

        except (socket.timeout, TimeoutError):
            raise ValueError(
                "The website request timed out."
            ) from None

        except ssl.SSLError:
            raise ValueError(
                "The website TLS certificate or secure connection "
                "could not be verified."
            ) from None

        except (OSError, http.client.HTTPException):
            raise ValueError(
                "The website could not be reached securely."
            ) from None

        finally:
            connection.close()

    raise ValueError("Website redirect processing failed.")


import json


def _clean_company_name(value: str | None) -> str | None:
    """Clean a possible company name and reject generic page labels."""

    if not isinstance(value, str):
        return None

    name = re.sub(r"\s+", " ", value).strip()

    generic_suffixes = (
        "home", "homepage", "official website", "welcome",
        "contact us", "contact", "about us", "about",
        "our services", "services", "our products", "products",
        "blog", "news", "careers", "login", "log in",
        "sign in", "sign up", "register",
    )

    suffix_pattern = (
        r"\s*[\|â€“â€”-]\s*(?:"
        + "|".join(re.escape(item) for item in generic_suffixes)
        + r")\s*$"
    )

    name = re.sub(suffix_pattern, "", name, flags=re.I).strip(" -|â€“â€”")

    generic_names = {
        "home", "homepage", "official website",
        "welcome", "welcome to our website", "untitled",
        "contact", "contact us", "about", "about us",
        "our services", "services", "our products", "products",
        "blog", "news", "careers", "login", "log in",
        "sign in", "sign up", "register",
        "privacy policy", "terms and conditions",
        "page not found", "404 not found",
    }

    if (
        not name
        or name.casefold() in generic_names
        or len(name) > 120
    ):
        return None

    return name

def _clean_meta_description(value: str | None) -> str | None:
    """Normalize meta descriptions and reject generic page boilerplate."""

    if not isinstance(value, str):
        return None

    description = re.sub(r"\s+", " ", value).strip()

    generic_descriptions = {
        "welcome",
        "welcome to our website",
        "welcome to our homepage",
        "home",
        "homepage",
        "home page",
        "official website",
        "website",
        "under construction",
        "coming soon",
        "page not found",
        "404 not found",
        "just another wordpress site",
    }

    normalized = description.casefold().strip(" .!-")

    if (
        not description
        or normalized in generic_descriptions
        or len(description) < 10
        or len(description) > 500
        or "enable javascript" in normalized
        or "accept all cookies" in normalized
    ):
        return None

    return description

def _schema_company_names(value):
    """Collect names from Schema.org organization objects."""

    results = []

    if isinstance(value, list):
        for item in value:
            results.extend(_schema_company_names(item))

    elif isinstance(value, dict):
        schema_type = value.get("@type", [])
        if isinstance(schema_type, str):
            schema_type = [schema_type]

        organization_types = {
            "Organization", "Corporation", "LocalBusiness",
        }

        if any(
            item.rsplit("/", 1)[-1] in organization_types
            for item in schema_type
            if isinstance(item, str)
        ):
            name = _clean_company_name(value.get("name"))
            if name:
                results.append(name)

        for key, item in value.items():
            if key != "name":
                results.extend(_schema_company_names(item))

    return results


def _extract_company_metrics(value) -> dict:
    """Extract explicitly structured employee and revenue metrics."""

    result = {
        "employee_count_candidate": None,
        "employee_count_source": None,
        "employee_count_confidence": 0.0,
        "revenue_candidate": None,
        "revenue_source": None,
        "revenue_confidence": 0.0,
    }

    organization_types = {
        "Organization", "Corporation", "LocalBusiness",
    }

    def valid_number(raw):
        if isinstance(raw, bool):
            return None
        try:
            number = float(raw)
        except (TypeError, ValueError):
            return None
        if number < 0 or not number.is_integer():
            return None
        return int(number)

    def visit(item):
        if isinstance(item, list):
            for child in item:
                visit(child)
            return

        if not isinstance(item, dict):
            return

        schema_type = item.get("@type", [])
        if isinstance(schema_type, str):
            schema_type = [schema_type]

        is_organization = any(
            isinstance(kind, str)
            and kind.rsplit("/", 1)[-1] in organization_types
            for kind in schema_type
        )

        if is_organization:
            employees = item.get("numberOfEmployees")

            if isinstance(employees, dict):
                employees = employees.get("value")

            employee_count = valid_number(employees)

            if (
                employee_count is not None
                and result["employee_count_candidate"] is None
            ):
                result.update({
                    "employee_count_candidate": employee_count,
                    "employee_count_source": "schema_org",
                    "employee_count_confidence": 0.98,
                })

            revenue = item.get("annualRevenue")

            if isinstance(revenue, dict):
                amount = valid_number(revenue.get("value"))
                currency = revenue.get("currency")
            else:
                amount = valid_number(revenue)
                currency = None

            if (
                amount is not None
                and result["revenue_candidate"] is None
            ):
                result.update({
                    "revenue_candidate": {
                        "amount": amount,
                        "currency": (
                            currency.strip().upper()
                            if isinstance(currency, str) and currency.strip()
                            else None
                        ),
                    },
                    "revenue_source": "schema_org",
                    "revenue_confidence": 0.98,
                })

        for child in item.values():
            if isinstance(child, (dict, list)):
                visit(child)

    visit(value)
    return result

def _extract_company_identity(soup) -> dict:
    """Extract a company identity with source and confidence."""

    for script in soup.find_all(
        "script",
        attrs={"type": re.compile(r"application/ld\+json", re.I)},
    ):
        try:
            raw_json = script.string or script.get_text()
            parsed = json.loads(raw_json)
            names = _schema_company_names(parsed)
            metrics = _extract_company_metrics(parsed)

            if names:
                return {
                    "company_name_candidate": names[0],
                    "company_name_source": "schema_org",
                    "company_name_confidence": 0.98,
                    **metrics,
                }

            if (
                metrics["employee_count_candidate"] is not None
                or metrics["revenue_candidate"] is not None
            ):
                return {
                    "company_name_candidate": None,
                    "company_name_source": None,
                    "company_name_confidence": 0.0,
                    **metrics,
                }
        except (json.JSONDecodeError, TypeError, ValueError):
            continue

    og_tag = soup.find(
        "meta",
        attrs={"property": re.compile(r"^og:site_name$", re.I)},
    )
    name = _clean_company_name(
        og_tag.get("content") if og_tag else None
    )
    if name:
        return {
            "company_name_candidate": name,
            "company_name_source": "open_graph",
            "company_name_confidence": 0.95,
        }

    meta_tag = soup.find(
        "meta",
        attrs={
            "name": re.compile(
                r"^(application-name|author|organization)$", re.I
            )
        },
    )
    name = _clean_company_name(
        meta_tag.get("content") if meta_tag else None
    )
    if name:
        return {
            "company_name_candidate": name,
            "company_name_source": "metadata",
            "company_name_confidence": 0.85,
        }

    for logo in soup.find_all("img", alt=True):
        identity = " ".join(
            str(logo.get(key, ""))
            for key in ("id", "class")
        ).lower()

        if "logo" in identity:
            name = _clean_company_name(logo.get("alt"))
            if name:
                return {
                    "company_name_candidate": name,
                    "company_name_source": "logo_alt",
                    "company_name_confidence": 0.75,
                }

    title = soup.title.get_text(" ", strip=True) if soup.title else None
    name = _clean_company_name(title)

    if name:
        return {
            "company_name_candidate": name,
            "company_name_source": "page_title",
            "company_name_confidence": 0.60,
        }

    return {
        "company_name_candidate": None,
        "company_name_source": None,
        "company_name_confidence": 0.0,
        "employee_count_candidate": None,
        "employee_count_source": None,
        "employee_count_confidence": 0.0,
        "revenue_candidate": None,
        "revenue_source": None,
        "revenue_confidence": 0.0,
    }

# HTML extraction
# ---------------------------------------------------------

def extract_website_intelligence(
    html: str,
    source_url: str,
) -> dict:
    """
    Extract publicly visible company information.

    Extracted information is not independently verified.
    """

    soup = BeautifulSoup(html, "html.parser")
    company_identity = _extract_company_identity(soup)

    company_identity.setdefault("employee_count_candidate", None)
    company_identity.setdefault("employee_count_source", None)
    company_identity.setdefault("employee_count_confidence", 0.0)
    company_identity.setdefault("revenue_candidate", None)
    company_identity.setdefault("revenue_source", None)
    company_identity.setdefault("revenue_confidence", 0.0)

    # Remove non-visible and executable page elements.
    for element in soup([
        "script",
        "style",
        "noscript",
        "svg",
        "iframe",
    ]):
        element.decompose()

    title = (
        soup.title.get_text(" ", strip=True)
        if soup.title
        else None
    )

    description_tag = soup.find(
        "meta",
        attrs={"name": re.compile("^description$", re.I)},
    )

    description = _clean_meta_description(
        description_tag.get("content") if description_tag else None
    )

    # Open Graph company/site title.
    og_title_tag = soup.find(
        "meta",
        attrs={"property": "og:site_name"},
    )

    og_title = (
        og_title_tag.get("content", "").strip()
        if og_title_tag
        else None
    )

    # Extract visible text.
    page_text = soup.get_text(" ", strip=True)

    page_text = re.sub(
        r"\s+",
        " ",
        page_text,
    ).strip()

    # Extract email candidates and reject malformed or placeholder addresses.
    email_pattern = (
        r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+"
        r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![A-Za-z0-9.-])"
    )

    placeholder_domains = {
        "example.com",
        "example.org",
        "example.net",
        "test.com",
    }

    def is_valid_email(email):
        local_part, domain = email.lower().rsplit("@", 1)
        labels = domain.split(".")

        if (
            not local_part
            or local_part.startswith(".")
            or local_part.endswith(".")
            or ".." in local_part
            or domain in placeholder_domains
            or len(labels) < 2
            or any(
                not label
                or label.startswith("-")
                or label.endswith("-")
                for label in labels
            )
        ):
            return False

        return len(labels[-1]) >= 2

    emails = sorted({
        email.lower()
        for email in re.findall(email_pattern, page_text)
        if is_valid_email(email)
    })

    # Extract telephone-like strings, requiring context for ambiguous numbers.
    phone_pattern = re.compile(
        r"(?<!\w)(?:\+?\d[\d\s().-]{5,}\d)(?!\w)"
    )

    phone_candidates = []

    for match in phone_pattern.finditer(page_text):
        prefix = page_text[max(0, match.start() - 60):match.start()]
        has_phone_label = bool(re.search(
            r"(?:phone|telephone|tel|call|contact|mobile|whatsapp)"
            r"(?:\s+(?:number|no\.?|us))?\s*[:#-]?\s*$",
            prefix,
            re.IGNORECASE,
        ))

        is_international = match.group().lstrip().startswith("+")

        if has_phone_label or is_international:
            phone_candidates.append(match.group())

    # Explicit telephone links are strong phone evidence.
    for link in soup.find_all("a", href=True):
        href = link.get("href", "").strip()

        if href.lower().startswith("tel:"):
            telephone_value = href[4:].split("?", 1)[0]
            match = phone_pattern.search(telephone_value)

            if match:
                phone_candidates.append(match.group())

    def is_implausible_phone(digits):
        if len(set(digits)) == 1:
            return True

        ascending = all(
            (int(digits[i + 1]) - int(digits[i])) % 10 == 1
            for i in range(len(digits) - 1)
        )
        descending = all(
            (int(digits[i]) - int(digits[i + 1])) % 10 == 1
            for i in range(len(digits) - 1)
        )

        return ascending or descending

    phones = sorted({
        re.sub(r"\s+", " ", phone).strip()
        for phone in phone_candidates
        if (
            7 <= len(re.sub(r"\D", "", phone)) <= 15
            and not is_implausible_phone(re.sub(r"\D", "", phone))
        )
    })
    # Extract social profile links.
    social_domains = {
        "linkedin.com": "linkedin",
        "facebook.com": "facebook",
        "instagram.com": "instagram",
        "x.com": "x",
        "twitter.com": "twitter",
        "youtube.com": "youtube",
    }

    social_profiles = []

    for link in soup.find_all("a", href=True):
        absolute_url = urljoin(
            source_url,
            link["href"].strip(),
        )

        parsed = urlparse(absolute_url)
        hostname = (parsed.hostname or "").lower()

        for domain, platform in social_domains.items():
            if (
                hostname == domain
                or hostname.endswith("." + domain)
            ):
                social_profiles.append({
                    "platform": platform,
                    "url": absolute_url,
                })
                break

    # Remove duplicate social links.
    unique_social_profiles = []
    seen_social_urls = set()

    for profile in social_profiles:
        if profile["url"] not in seen_social_urls:
            seen_social_urls.add(profile["url"])
            unique_social_profiles.append(profile)

    # Collect meaningful headings and reject generic navigation labels.
    headings = []

    generic_headings = {
        "home", "homepage", "about", "about us",
        "contact", "contact us", "login", "log in",
        "sign in", "sign up", "register",
        "menu", "navigation", "search",
        "privacy policy", "terms and conditions",
        "cookie policy", "cookie settings",
        "accept cookies", "manage cookies",
        "subscribe", "read more", "learn more",
        "next", "previous", "back", "close",
        "404", "404 not found", "page not found",
    }

    seen_headings = set()

    for heading in soup.find_all(["h1", "h2", "h3"]):
        heading_text = re.sub(
            r"\s+",
            " ",
            heading.get_text(" ", strip=True),
        ).strip()

        normalized_heading = heading_text.casefold()

        if (
            not heading_text
            or normalized_heading in generic_headings
            or len(heading_text) < 3
            or len(heading_text) > 180
            or normalized_heading in seen_headings
        ):
            continue

        seen_headings.add(normalized_heading)
        headings.append(heading_text)
    return {
        **company_identity,
        "page_title": title,
        "meta_description": description,
        "headings": headings[:30],
        "emails": emails[:50],
        "phone_numbers": phones[:30],
        "social_profiles": unique_social_profiles[:30],
        "page_text_excerpt": page_text[:5000],
        "source_url": source_url,
        "extracted_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "verification_status": "unverified",
    }


# ---------------------------------------------------------
# Main website intelligence workflow
# ---------------------------------------------------------

# ---------------------------------------------------------
# Controlled multi-page website discovery
# ---------------------------------------------------------

MAX_CRAWL_PAGES = 8

PAGE_PRIORITY = {
    "about": 1,
    "company": 1,
    "contact": 1,
    "products": 2,
    "services": 2,
    "solutions": 2,
    "leadership": 3,
    "team": 3,
    "industries": 3,
    "customers": 4,
    "careers": 5,
}

IGNORED_PATH_PARTS = {
    "login", "signin", "signup", "register",
    "logout", "cart", "checkout", "privacy",
    "terms", "cookie", "search", "account",
}


def _effective_port(parsed):
    return parsed.port or (
        443 if parsed.scheme.lower() == "https" else 80
    )


def _same_origin(candidate_url: str, origin_url: str) -> bool:
    candidate = urlparse(candidate_url)
    origin = urlparse(origin_url)

    return (
        candidate.scheme.lower() == origin.scheme.lower()
        and (candidate.hostname or "").lower()
        == (origin.hostname or "").lower()
        and _effective_port(candidate) == _effective_port(origin)
    )


def discover_internal_pages(
    html: str,
    base_url: str,
    limit: int = MAX_CRAWL_PAGES - 1,
) -> list[str]:
    """Discover relevant, same-origin HTML page links."""

    soup = BeautifulSoup(html, "html.parser")
    company_identity = _extract_company_identity(soup)

    company_identity.setdefault("employee_count_candidate", None)
    company_identity.setdefault("employee_count_source", None)
    company_identity.setdefault("employee_count_confidence", 0.0)
    company_identity.setdefault("revenue_candidate", None)
    company_identity.setdefault("revenue_source", None)
    company_identity.setdefault("revenue_confidence", 0.0)
    candidates = {}
    origin = urlparse(base_url)

    for link in soup.find_all("a", href=True):
        href = link["href"].strip()

        if not href or href.startswith(
            ("#", "mailto:", "tel:", "javascript:", "data:")
        ):
            continue

        absolute_url = urljoin(base_url, href)
        parsed = urlparse(absolute_url)

        if parsed.scheme.lower() not in {"http", "https"}:
            continue

        if not _same_origin(absolute_url, base_url):
            continue

        if parsed.username or parsed.password:
            continue

        if parsed.query:
            continue

        path = parsed.path or "/"

        if path == "/" or path.lower().endswith((
            ".pdf", ".jpg", ".jpeg", ".png", ".gif",
            ".svg", ".webp", ".zip", ".doc", ".docx",
            ".xls", ".xlsx", ".mp4", ".mp3", ".css", ".js",
        )):
            continue

        parts = [
            part.lower()
            for part in path.split("/")
            if part
        ]

        if any(part in IGNORED_PATH_PARTS for part in parts):
            continue

        priority = min(
            (
                PAGE_PRIORITY[part]
                for part in parts
                if part in PAGE_PRIORITY
            ),
            default=10,
        )

        normalized = (
            f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"
            f"{path.rstrip('/') or '/'}"
        )

        if normalized not in candidates:
            candidates[normalized] = priority

    return [
        url for url, _ in sorted(
            candidates.items(),
            key=lambda item: (item[1], item[0]),
        )
    ][:limit]


def _unique_values(values):
    result = []
    seen = set()

    for value in values:
        key = value.lower() if isinstance(value, str) else str(value)

        if key not in seen:
            seen.add(key)
            result.append(value)

    return result



def load_robots_policy(root_url: str) -> tuple[RobotFileParser | None, float, str | None]:
    """Load same-origin robots.txt through the secure pinned fetcher."""

    robots_url = urljoin(root_url, "/robots.txt")

    try:
        response = fetch_public_website(
            robots_url,
            allowed_origin=root_url,
            max_response_bytes=MAX_ROBOTS_BYTES,
            allowed_statuses={404, 410},
            allow_text_plain=True,
        )

        if response["status_code"] in {404, 410}:
            parser = RobotFileParser()
            parser.parse([])
            return parser, 0.0, None

        parser = RobotFileParser()
        parser.set_url(robots_url)
        parser.parse(response["html"].splitlines())

        delay = parser.crawl_delay(ROBOTS_USER_AGENT) or 0
        return parser, float(delay), None

    except (ValueError, OSError, TimeoutError) as exc:
        return None, 0.0, str(exc)



def _aggregate_page_claim(
    successful_intelligence: list[dict],
    value_key: str,
    source_key: str,
    confidence_key: str,
    preferred_sources: set[str] | None = None,
    fallback_page: dict | None = None,
) -> dict:
    """Aggregate a claim across pages while preserving its evidence."""

    evidence = []

    for page in successful_intelligence:
        value = page.get(value_key)
        source = page.get(source_key)

        if value is None:
            continue

        if preferred_sources is not None and source not in preferred_sources:
            continue

        evidence.append({
            "value": value,
            "source": source,
            "confidence": page.get(confidence_key, 0.0),
            "source_url": page.get("source_url"),
            "page_title": page.get("page_title"),
        })

    if not evidence:
        fallback_value = (fallback_page or {}).get(value_key)
        fallback_source = (fallback_page or {}).get(source_key)

        return {
            "value": fallback_value,
            "source": fallback_source,
            "confidence": (fallback_page or {}).get(confidence_key, 0.0),
            "verification_status": (
                "unverified" if fallback_value is not None else "insufficient"
            ),
            "supporting_page_count": 0,
            "supporting_pages": [],
            "candidates": [],
        }

    groups = []

    for item in evidence:
        matching_group = next(
            (group for group in groups if group["value"] == item["value"]),
            None,
        )

        if matching_group is None:
            matching_group = {"value": item["value"], "evidence": []}
            groups.append(matching_group)

        matching_group["evidence"].append(item)

    conflict = len(groups) > 1
    supporting_pages = list(dict.fromkeys(
        item["source_url"] for item in evidence if item["source_url"]
    ))

    return {
        "value": None if conflict else groups[0]["value"],
        "source": None if conflict else evidence[0]["source"],
        "confidence": max(item["confidence"] for item in evidence),
        "verification_status": (
            "conflict" if conflict
            else "consistent" if len(supporting_pages) >= 2
            else "unverified"
        ),
        "supporting_page_count": len(supporting_pages),
        "supporting_pages": supporting_pages,
        "candidates": groups if conflict else [],
        "evidence": evidence,
    }

def _build_email_sources(
    successful_intelligence: list[dict],
) -> list[dict]:
    """Associate publicly extracted emails with their source pages."""

    email_sources = {}

    for page in successful_intelligence:
        source_url = page.get("source_url")
        page_title = page.get("page_title")

        for email in page.get("emails", []):
            normalized_email = email.strip().lower()

            if not normalized_email:
                continue

            if normalized_email not in email_sources:
                email_sources[normalized_email] = {
                    "email": normalized_email,
                    "source_urls": [],
                    "page_titles": [],
                    "supporting_page_count": 0,
                    "verification_status": "unverified",
                }

            entry = email_sources[normalized_email]

            if source_url and source_url not in entry["source_urls"]:
                entry["source_urls"].append(source_url)

            if page_title and page_title not in entry["page_titles"]:
                entry["page_titles"].append(page_title)

    for entry in email_sources.values():
        entry["supporting_page_count"] = len(entry["source_urls"])

    return list(email_sources.values())


def scan_public_website(url: str) -> dict:
    """
    Scan a public website and a controlled number of relevant
    same-origin pages.

    All extracted information remains unverified.
    """

    homepage = fetch_public_website(url)

    restriction = detect_access_restriction(
        status_code=homepage["status_code"],
        html=homepage.get("html", ""),
    )

    if restriction:
        return {
            "status": "restricted",
            **restriction,
            "requested_url": homepage["requested_url"],
            "final_url": homepage["final_url"],
            "http_status": homepage["status_code"],
            "fetched_at": homepage["fetched_at"],
            "intelligence": None,
            "pages": [{
                "status": "restricted",
                "requested_url": homepage["requested_url"],
                "final_url": homepage["final_url"],
                "http_status": homepage["status_code"],
                "fetched_at": homepage["fetched_at"],
                **restriction,
            }],
            "crawl_summary": {
                "maximum_pages": MAX_CRAWL_PAGES,
                "pages_scanned": 0,
                "pages_failed": 0,
                "pages_skipped": 0,
                "failed_pages": [],
            },
            "verification_note": (
                "No company information was extracted because "
                "the website restricts automated access."
            ),
        }

    total_response_bytes = homepage.get(
        "response_bytes",
        len(homepage["html"].encode("utf-8")),
    )

    root_url = homepage["final_url"]
    root_intelligence = extract_website_intelligence(
        html=homepage["html"],
        source_url=root_url,
    )

    pages = [{
        "status": "success",
        "requested_url": homepage["requested_url"],
        "final_url": root_url,
        "http_status": homepage["status_code"],
        "fetched_at": homepage["fetched_at"],
        "intelligence": root_intelligence,
    }]

    discovered_urls = discover_internal_pages(
        homepage["html"],
        root_url,
        limit=MAX_CRAWL_PAGES - 1,
    )

    successful_intelligence = [root_intelligence]
    failed_pages = []

    robots_parser, crawl_delay, robots_error = load_robots_policy(root_url)

    if robots_parser is None:
        failed_pages.extend({
            "requested_url": page_url,
            "status": "skipped",
            "reason": "Internal crawling was stopped because robots.txt could not be safely retrieved.",
        } for page_url in discovered_urls)
        discovered_urls = []

    elif crawl_delay > MAX_CRAWL_DELAY_SECONDS:
        failed_pages.extend({
            "requested_url": page_url,
            "status": "skipped",
            "reason": "The website's crawl delay exceeds the scanner's maximum synchronous delay.",
        } for page_url in discovered_urls)
        discovered_urls = []

    allowed_urls = []

    for page_url in discovered_urls:
        if robots_parser.can_fetch(ROBOTS_USER_AGENT, page_url):
            allowed_urls.append(page_url)
        else:
            failed_pages.append({
                "requested_url": page_url,
                "status": "skipped",
                "reason": "Disallowed by the website's robots.txt policy.",
            })

    discovered_urls = allowed_urls

    # Process a bounded queue and discover additional same-origin
    # pages from each successfully scanned page.
    scheduled_urls = set(discovered_urls)

    while discovered_urls and len(pages) < MAX_CRAWL_PAGES:
        page_url = discovered_urls.pop(0)

        if crawl_delay > 0:
            time.sleep(crawl_delay)

        remaining_bytes = MAX_SCAN_BYTES - total_response_bytes

        if remaining_bytes <= 0:
            failed_pages.append({
                "requested_url": page_url,
                "status": "skipped",
                "reason": "The total scan response-size limit was reached.",
            })
            continue

        try:
            fetched = fetch_public_website(
                page_url,
                allowed_origin=root_url,
                max_response_bytes=min(MAX_RESPONSE_BYTES, remaining_bytes),
            )

            page_restriction = detect_access_restriction(
                status_code=fetched["status_code"],
                html=fetched.get("html", ""),
            )

            if page_restriction:
                failed_pages.append({
                    "requested_url": page_url,
                    "final_url": fetched["final_url"],
                    "status": "restricted",
                    "http_status": fetched["status_code"],
                    **page_restriction,
                })
                continue

            total_response_bytes += fetched.get(
                "response_bytes",
                len(fetched["html"].encode("utf-8")),
            )

            # Never follow a redirect outside the original website.
            if not _same_origin(fetched["final_url"], root_url):
                failed_pages.append({
                    "requested_url": page_url,
                    "status": "skipped",
                    "reason": "Redirected outside the original website.",
                })
                continue

            intelligence = extract_website_intelligence(
                html=fetched["html"],
                source_url=fetched["final_url"],
            )

            successful_intelligence.append(intelligence)

            pages.append({
                "status": "success",
                "requested_url": page_url,
                "final_url": fetched["final_url"],
                "http_status": fetched["status_code"],
                "fetched_at": fetched["fetched_at"],
                "intelligence": intelligence,
            })

            # Discover links on this page, not just the homepage.
            remaining_page_slots = MAX_CRAWL_PAGES - len(pages)

            if remaining_page_slots > 0:
                new_candidates = discover_internal_pages(
                    fetched["html"],
                    fetched["final_url"],
                    limit=MAX_CRAWL_PAGES,
                )

                for candidate_url in new_candidates:
                    if candidate_url in scheduled_urls:
                        continue

                    scheduled_urls.add(candidate_url)

                    if robots_parser.can_fetch(
                        ROBOTS_USER_AGENT,
                        candidate_url,
                    ):
                        discovered_urls.append(candidate_url)
                    else:
                        failed_pages.append({
                            "requested_url": candidate_url,
                            "status": "skipped",
                            "reason": "Disallowed by the website's robots.txt policy.",
                        })

        except ValueError as exc:
            failed_pages.append({
                "requested_url": page_url,
                "status": "failed",
                "reason": str(exc),
            })

    # Record any queued pages that could not be visited because the
    # maximum page count was reached.
    for page_url in discovered_urls:
        failed_pages.append({
            "requested_url": page_url,
            "status": "skipped",
            "reason": "The maximum page count for this scan was reached.",
        })

    all_emails = _unique_values([
        item
        for page in successful_intelligence
        for item in page["emails"]
    ])

    email_sources = _build_email_sources(successful_intelligence)

    all_phones = _unique_values([
        item
        for page in successful_intelligence
        for item in page["phone_numbers"]
    ])

    all_headings = _unique_values([
        item
        for page in successful_intelligence
        for item in page["headings"]
    ])

    all_social = []
    seen_social = set()

    for page in successful_intelligence:
        for profile in page["social_profiles"]:
            key = profile["url"].lower()

            if key not in seen_social:
                seen_social.add(key)
                all_social.append(profile)

    combined_text = " ".join(
        page["page_text_excerpt"]
        for page in successful_intelligence
    )

    combined_text = re.sub(r"\s+", " ", combined_text).strip()

    evidence_summary = {
        "company_name": _aggregate_page_claim(
            successful_intelligence,
            "company_name_candidate",
            "company_name_source",
            "company_name_confidence",
            preferred_sources={"schema_org", "open_graph", "metadata", "logo_alt"},
            fallback_page=root_intelligence,
        ),
        "employee_count": _aggregate_page_claim(
            successful_intelligence,
            "employee_count_candidate",
            "employee_count_source",
            "employee_count_confidence",
            fallback_page=root_intelligence,
        ),
        "revenue": _aggregate_page_claim(
            successful_intelligence,
            "revenue_candidate",
            "revenue_source",
            "revenue_confidence",
            fallback_page=root_intelligence,
        ),
        "contacts": {
            "unique_email_count": len(all_emails),
            "unique_phone_count": len(all_phones),
            "email_sources": email_sources[:50],
        },
        "source_pages": [
            {
                "source_url": page["source_url"],
                "page_title": page["page_title"],
                "verification_status": "unverified",
            }
            for page in successful_intelligence
        ],
    }
    # Preserve the original top-level intelligence contract.
    intelligence = {
        **root_intelligence,
        "evidence_summary": evidence_summary,
        "emails": all_emails[:50],
        "email_sources": email_sources[:50],
        "phone_numbers": all_phones[:30],
        "headings": all_headings[:100],
        "social_profiles": all_social[:50],
        "page_text_excerpt": combined_text[:5000],
        "pages_scanned": len(pages),
        "page_sources": [
            {
                "source_url": page["source_url"],
                "page_title": page["page_title"],
                "verification_status": "unverified",
            }
            for page in successful_intelligence
        ],
    }

    return {
        "status": "success",
        "requested_url": homepage["requested_url"],
        "final_url": root_url,
        "http_status": homepage["status_code"],
        "fetched_at": homepage["fetched_at"],
        "intelligence": intelligence,
        "pages": pages,
        "crawl_summary": {
            "maximum_pages": MAX_CRAWL_PAGES,
            "pages_scanned": len(pages),
            "pages_failed": len([
                item for item in failed_pages
                if item["status"] == "failed"
            ]),
            "pages_skipped": len([
                item for item in failed_pages
                if item["status"] == "skipped"
            ]),
            "pages_restricted": len([
                item for item in failed_pages
                if item["status"] == "restricted"
            ]),
            "failed_pages": failed_pages,
        },
        "verification_note": (
            "Extracted information is based on publicly accessible "
            "website content. It has not been independently verified."
        ),
    }

# ---------------------------------------------------------
# Website access restriction detection
# ---------------------------------------------------------

def detect_access_restriction(
    status_code: int,
    html: str = "",
) -> dict | None:
    """Identify access restrictions without attempting to bypass them."""

    if status_code == 403:
        return {
            "access_status": "access_forbidden",
            "restriction_detected": True,
            "restriction_reason": "The website returned HTTP 403 Forbidden.",
        }

    if status_code == 429:
        return {
            "access_status": "rate_limited",
            "restriction_detected": True,
            "restriction_reason": "The website returned HTTP 429 Too Many Requests.",
        }

    content = (html or "").lower()

    captcha_signals = (
        "captcha",
        "g-recaptcha",
        "hcaptcha",
        "cf-chl-",
        "challenge-platform",
        "verify you are human",
        "verify that you are human",
        "are you a human",
    )

    if any(signal in content for signal in captcha_signals):
        return {
            "access_status": "captcha_detected",
            "restriction_detected": True,
            "restriction_reason": "The website appears to require CAPTCHA verification.",
        }

    access_denied_signals = (
        "access denied",
        "you don't have permission to access",
        "you do not have permission to access",
        "request blocked",
        "request has been blocked",
        "access to this page has been denied",
    )

    if any(signal in content for signal in access_denied_signals):
        return {
            "access_status": "access_denied",
            "restriction_detected": True,
            "restriction_reason": "The website content indicates that access is denied.",
        }

    return None
