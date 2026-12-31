"""Decide, from one AI answer and its sources, whether a business was cited or named.

Pure functions. No network. The engines only fetch answers; everything that
turns an answer into a verdict lives here so it can be tested without an API key.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

# Places where anyone can post. Being cited there is not the same as a rival site being cited,
# so they are listed apart from competitors.
PLATFORMS = {
    "google.com", "youtube.com", "facebook.com", "instagram.com", "linkedin.com", "x.com", "twitter.com",
    "reddit.com", "quora.com", "wikipedia.org", "medium.com", "pinterest.com", "tiktok.com", "yelp.com",
    "tripadvisor.com", "trustpilot.com", "justdial.com", "sulekha.com", "practo.com", "indiamart.com",
    "amazon.com", "amazon.in", "apple.com", "bing.com",
}

URL_IN_TEXT = re.compile(r"https?://[^\s)\]>\"']+", re.I)


def host(url: str) -> str:
    """'https://www.Shop.Example.co.uk:443/x' -> 'shop.example.co.uk'"""
    h = (urlsplit(url if "//" in url else "//" + url).hostname or "").lower().rstrip(".")
    return h[4:] if h.startswith("www.") else h


def within(h: str, domain: str) -> bool:
    """True for the domain itself and any subdomain: blog.example.com is within example.com."""
    return h == domain or h.endswith("." + domain)


def _site(h: str, own: list[str]) -> str:
    """The name to report a host under: a known platform, one of the brand's domains, or the host itself."""
    for d in [*own, *PLATFORMS]:
        if within(h, d):
            return d
    return h


@dataclass
class Brand:
    names: list[str]                  # how people write the business name: "Acme Dental", "Acme"
    domains: list[str]                # its websites: "acmedental.co.uk"

    def __post_init__(self) -> None:
        self.domains = [host(d) for d in self.domains]
        self._name = re.compile("|".join(r"(?<!\w)" + re.escape(n.strip()) + r"(?!\w)" for n in self.names), re.I)

    def named_in(self, text: str) -> bool:
        return bool(self._name.search(text))


@dataclass
class Verdict:
    cited: bool                       # one of the brand's domains is among the sources
    named: bool                       # the brand's name appears in the answer text
    rank: int | None                  # position of the brand's first source, 1 = first
    competitors: list[str] = field(default_factory=list)   # other sites cited, in order
    platforms: list[str] = field(default_factory=list)     # reddit, youtube and the like


def judge(answer: str, sources: list[str], brand: Brand) -> Verdict:
    """sources: the URLs the engine says it used, in its own order. URLs written inside the answer count too."""
    seen: list[str] = []
    for url in [*sources, *URL_IN_TEXT.findall(answer)]:
        s = _site(host(url), brand.domains)
        if s and s not in seen:
            seen.append(s)
    own = [i for i, s in enumerate(seen) if s in brand.domains]
    return Verdict(
        cited=bool(own),
        named=brand.named_in(answer),
        rank=own[0] + 1 if own else None,
        competitors=[s for s in seen if s not in brand.domains and s not in PLATFORMS],
        platforms=[s for s in seen if s in PLATFORMS],
    )
