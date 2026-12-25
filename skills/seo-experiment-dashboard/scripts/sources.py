"""One-shot adapters. Callers supply an authorized query and/or approved HTML source."""

from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin
from datetime import timedelta
import re
from dashboard import require


def increment(query, pages, first, last, filters=()):
    """Read final daily Search Analytics rows. Never synthesize missing rows."""
    while first <= last:
        day = first.isoformat()
        seen = set()
        for offset in (0, 25000):
            body = dict(
                startDate=day,
                endDate=day,
                dimensions=["date", "page"],
                aggregationType="byPage",
                type="web",
                dataState="final",
                rowLimit=25000,
                startRow=offset,
            )
            if filters:
                body["dimensionFilterGroups"] = [{"filters": list(filters)}]
            answer = query(body)
            require(
                isinstance(answer, dict) and "error" not in answer and not answer.get("truncated"),
                "Consulta incompleta",
            )
            rows = answer.get("rows", [])
            require(isinstance(rows, list) and len(rows) <= 25000, "Respuesta no válida")
            for r in rows:
                when, page = r["keys"]
                require(when == day and isinstance(page, str) and page not in seen, "Día o página repetida")
                seen.add(page)
                if page not in pages:
                    continue
                c, i = r["clicks"], r.get("impressions")
                require(
                    all(
                        type(v) in (float, int) and 0 <= v < 10**12 and v == int(v)
                        for v in [c] + ([] if i is None else [i])
                    )
                    and (i is None or c <= i),
                    "Métrica inválida",
                )
                yield [day, page, int(c), int(i) if i is not None else ""]
            if len(rows) < 25000:
                break
        else:
            require(False, "Posible truncado diario")
        require(seen, "Falta un día completo de la fuente")
        first += timedelta(days=1)


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = {}
        self.active = None
        self.skip = 0
        self.robots = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "style", "template"):
            self.skip += 1
        if self.skip:
            return
        if tag in ("title", "h1"):
            self.active = tag
            self.values.setdefault(tag, []).append("")
        if tag == "link" and "canonical" in (attrs.get("rel") or "").lower().split():
            self.values.setdefault("canonical", []).append(attrs.get("href") or "")
        if tag == "meta":
            name = (attrs.get("name") or "").lower()
            content = attrs.get("content") or ""
            if name == "description":
                self.values.setdefault(name, []).append(content)
            if name in ("robots", "googlebot"):
                self.robots.append(content)

    def handle_data(self, data):
        if self.active and not self.skip:
            self.values[self.active][-1] += data

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template"):
            self.skip = max(0, self.skip - 1)
        if tag == self.active:
            self.active = None


def extract(url, status, html, robots=""):
    if status != 200:
        return {}
    t = Tags()
    t.feed(html)
    t.close()
    out = {k: " ".join(v[0].split()) for k, v in t.values.items() if len(v) == 1}
    if out.get("canonical"):
        out["canonical"] = urljoin(url, out["canonical"])
    out["indexable"] = "no" if re.search(r"\b(noindex|none)\b", " ".join(t.robots + [robots]), re.I) else "yes"
    return out


def capture(pages, fields, fetch, cut):
    """fetch(url) -> (HTTP status, decoded HTML, X-Robots-Tag). No Googlebot timestamp."""
    for row in pages:
        code, html, robots = fetch(row["page"])
        require(type(code) == int and 100 <= code <= 599 and len(html) <= 4_000_000, "Captura no válida")
        actual = extract(row["page"], code, html, robots)
        row["http_status"] = str(code)
        row["checked_on"] = cut
        for key in fields:
            row[key + "_current"] = actual.get(key, "")
    return pages


def google(property_id):
    """Fixed Google origin, no redirects. Authorization never enters a project file."""
    import os
    import json
    import http.client
    from urllib.parse import quote

    token = os.environ.get("GSC_ACCESS_TOKEN")
    require(token and property_id.startswith(("https://", "sc-domain:")), "Falta propiedad autorizada o acceso a GSC")

    def query(body):
        conn = http.client.HTTPSConnection("www.googleapis.com", timeout=40)
        try:
            path = "/webmasters/v3/sites/" + quote(property_id, safe="") + "/searchAnalytics/query"
            conn.request(
                "POST",
                path,
                json.dumps(body).encode(),
                {"Authorization": "Bearer " + token, "Content-Type": "application/json"},
            )
            response = conn.getresponse()
            require(response.status == 200, "GSC no respondió correctamente")
            return json.loads(response.read(64_000_000))
        finally:
            conn.close()

    return query


def public_html(host):
    """Direct HTTPS only, exact allowed host, no redirects, no cookies or scripts."""
    import http.client
    import ipaddress
    import socket
    import ssl
    import time

    require(re.fullmatch(r"[a-z0-9.-]+", host) and "." in host, "Indica un host público")
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    require(addresses and all(ipaddress.ip_address(a[4][0]).is_global for a in addresses), "Dirección no pública")
    address = addresses[0][4][0]
    tls = ssl.create_default_context()
    tls.minimum_version = ssl.TLSVersion.TLSv1_2

    def fetch(url):
        parts = urlsplit(url)
        require(
            parts.scheme == "https"
            and parts.netloc == host
            and not parts.query
            and not parts.fragment
            and not parts.path.startswith("//")
            and not any(c.isspace() for c in url),
            "Página fuera del ámbito aprobado",
        )
        time.sleep(1)
        conn = http.client.HTTPSConnection(host, timeout=12)
        try:
            with socket.create_connection((address, 443), timeout=12) as sock:
                conn.sock = tls.wrap_socket(sock, server_hostname=host)
                conn.request(
                    "GET",
                    parts.path or "/",
                    headers={"User-Agent": "SEOExperimentDashboard/1.0", "Accept": "text/html"},
                )
                r = conn.getresponse()
                require(r.status not in (429, 503), "Servidor ocupado. Reintenta más tarde.")
                if r.status != 200:
                    return r.status, "", ""
                require(r.headers.get_content_type() == "text/html", "El recurso no es HTML")
                data = r.read(4_000_001)
                require(len(data) <= 4_000_000, "HTML demasiado grande")
                return (
                    r.status,
                    data.decode(r.headers.get_content_charset() or "utf-8"),
                    ",".join(r.headers.get_all("X-Robots-Tag", [])),
                )
        finally:
            conn.close()

    return fetch


def last_final(query, start, end, filters=()):
    """Get latest available finalized date for this property, not for individual pages."""
    from dashboard import stamp

    body = dict(
        startDate=start,
        endDate=end,
        dimensions=["date"],
        type="web",
        dataState="final",
        aggregationType="byPage",
        rowLimit=1000,
    )
    if filters:
        body["dimensionFilterGroups"] = [dict(filters=filters)]
    data = query(body)
    require("error" not in data and data.get("rows") and not data.get("truncated"), "No hay un corte definitivo")
    days = [stamp(r["keys"][0]).isoformat() for r in data["rows"]]
    require(min(days) >= start and max(days) <= end, "Corte fuera de rango")
    return max(days)
