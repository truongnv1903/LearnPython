"""Validation and bounded availability checks for lesson source URLs."""

from __future__ import annotations

import ipaddress
import socket
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener


ALLOWED_SOURCE_DOMAINS = {
    "docs.python.org",
    "python.org",
    "www.python.org",
    "peps.python.org",
    "projects.raspberrypi.org",
    "codeclub.org",
}
MAX_REDIRECTS = 4


class SourceCheckError(ValueError):
    pass


def _validate_host(url: str, domain_approved: bool) -> str:
    parsed = urlparse(url)
    hostname = (parsed.hostname or "").rstrip(".").lower()
    if parsed.scheme != "https" or not hostname or parsed.username or parsed.password:
        raise SourceCheckError("Nguồn phải là URL HTTPS công khai, không chứa tài khoản.")
    if hostname not in ALLOWED_SOURCE_DOMAINS and not domain_approved:
        raise SourceCheckError("Domain chưa nằm trong allowlist hoặc chưa được duyệt.")
    try:
        addresses = {
            item[4][0] for item in socket.getaddrinfo(hostname, 443, type=socket.SOCK_STREAM)
        }
    except socket.gaierror as exc:
        raise SourceCheckError("Không phân giải được domain nguồn.") from exc
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not ip.is_global:
            raise SourceCheckError("Nguồn trỏ tới địa chỉ mạng không công khai.")
    return hostname


class _SafeRedirectHandler(HTTPRedirectHandler):
    def __init__(self, domain_approved: bool):
        self.domain_approved = domain_approved
        self.redirect_count = 0
        super().__init__()

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.redirect_count += 1
        if self.redirect_count > MAX_REDIRECTS:
            raise SourceCheckError("Nguồn chuyển hướng quá nhiều lần.")
        _validate_host(newurl, self.domain_approved)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_source_url(url: str, domain_approved: bool = False) -> dict:
    """Check one source without downloading its page body."""
    try:
        _validate_host(url, domain_approved)
        redirect_handler = _SafeRedirectHandler(domain_approved)
        opener = build_opener(redirect_handler)
        request = Request(
            url,
            method="HEAD",
            headers={
                "User-Agent": "PythonSchool-SourceChecker/2.0",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        with opener.open(request, timeout=8) as response:
            final_url = response.geturl()
            _validate_host(final_url, domain_approved)
            return {
                "url": url,
                "final_url": final_url,
                "http_status": response.status,
                "redirects": redirect_handler.redirect_count,
                "status": "ACTIVE"
                if 200 <= response.status < 400
                else "HTTP_ERROR",
                "error": None,
            }
    except HTTPError as exc:
        return {
            "url": url,
            "final_url": exc.geturl(),
            "http_status": exc.code,
            "redirects": 0,
            "status": "HTTP_ERROR",
            "error": f"HTTP {exc.code}",
        }
    except (URLError, TimeoutError, SourceCheckError, OSError) as exc:
        return {
            "url": url,
            "final_url": None,
            "http_status": None,
            "redirects": 0,
            "status": "UNREACHABLE",
            "error": str(exc),
        }
