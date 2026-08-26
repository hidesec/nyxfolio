from __future__ import annotations

import json
import urllib.request
import urllib.parse
from dataclasses import dataclass
from typing import Optional


@dataclass
class LookupResult:
    word: str
    title: str
    summary: str
    url: str
    source: str


class LookupService:
    def __init__(self, timeout: int = 5) -> None:
        self._timeout = timeout

    def lookup_wikipedia(self, word: str) -> Optional[LookupResult]:
        encoded = urllib.parse.quote(word)
        api_url = (
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
        )
        try:
            req = urllib.request.Request(
                api_url,
                headers={"User-Agent": "NyxIolio/0.1"},
            )
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return LookupResult(
                    word=word,
                    title=data.get("title", word),
                    summary=data.get("extract", "No summary available."),
                    url=data.get("content_urls", {}).get("desktop", {}).get(
                        "page", f"https://en.wikipedia.org/wiki/{encoded}"
                    ),
                    source="Wikipedia",
                )
        except Exception:
            return None

    def lookup_wiktionary(self, word: str) -> Optional[LookupResult]:
        encoded = urllib.parse.quote(word)
        api_url = (
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
        )
        try:
            req = urllib.request.Request(
                api_url,
                headers={"User-Agent": "NyxIolio/0.1"},
            )
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return LookupResult(
                    word=word,
                    title=data.get("title", word),
                    summary=data.get("extract", "No definition found."),
                    url=f"https://en.wiktionary.org/wiki/{encoded}",
                    source="Wiktionary",
                )
        except Exception:
            return None

    def lookup_dictionary(self, word: str) -> Optional[LookupResult]:
        api_url = (
            f"https://api.dictionaryapi.dev/api/v2/entries/en/{urllib.parse.quote(word)}"
        )
        try:
            req = urllib.request.Request(api_url)
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if not data or not isinstance(data, list):
                    return None
                entry = data[0]
                word_text = entry.get("word", word)
                meanings = entry.get("meanings", [])
                parts = []
                for m in meanings[:3]:
                    pos = m.get("partOfSpeech", "")
                    defs = m.get("definitions", [])
                    if defs:
                        definition = defs[0].get("definition", "")
                        parts.append(f"<b>{pos}</b>: {definition}")
                summary = "<br><br>".join(parts) if parts else "No definition found."
                return LookupResult(
                    word=word_text,
                    title=word_text,
                    summary=summary,
                    url=f"https://en.wiktionary.org/wiki/{urllib.parse.quote(word_text)}",
                    source="Dictionary",
                )
        except Exception:
            return None


class LookupPopup:
    JS_TEMPLATE = """
    (function() {{
        var style = document.createElement('style');
        style.textContent = `
            .lookup-popup {{
                position: fixed;
                z-index: 10001;
                background: #1e1e2e;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 10px;
                padding: 16px;
                max-width: 420px;
                max-height: 350px;
                overflow-y: auto;
                box-shadow: 0 8px 24px rgba(0,0,0,0.5);
                font-family: -apple-system, sans-serif;
                font-size: 14px;
                line-height: 1.6;
            }}
            .lookup-popup .lookup-title {{
                font-size: 16px;
                font-weight: 600;
                color: #89b4fa;
                margin-bottom: 8px;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }}
            .lookup-popup .lookup-source {{
                font-size: 11px;
                color: #6c7086;
                background: #313244;
                padding: 2px 8px;
                border-radius: 10px;
            }}
            .lookup-popup .lookup-summary {{
                margin-bottom: 10px;
            }}
            .lookup-popup .lookup-link {{
                color: #89dceb;
                text-decoration: none;
                font-size: 12px;
            }}
            .lookup-popup .lookup-link:hover {{
                text-decoration: underline;
            }}
            .lookup-popup .lookup-close {{
                position: absolute;
                top: 8px;
                right: 12px;
                cursor: pointer;
                color: #6c7086;
                font-size: 18px;
            }}
            .lookup-popup .lookup-close:hover {{
                color: #f38ba8;
            }}
        `;
        document.head.appendChild(style);

        function showLookupPopup(x, y, title, summary, url, source) {{
            removeLookupPopup();
            var popup = document.createElement('div');
            popup.className = 'lookup-popup';
            popup.id = 'lookup-popup';
            popup.innerHTML = '<span class="lookup-close">&times;</span>' +
                '<div class="lookup-title">' + title +
                '<span class="lookup-source">' + source + '</span></div>' +
                '<div class="lookup-summary">' + summary + '</div>' +
                '<a class="lookup-link" href="' + url + '" target="_blank">Open in ' + source + ' &rarr;</a>';

            document.body.appendChild(popup);

            var top = y + 20;
            var left = x;
            if (left + 420 > window.innerWidth) left = window.innerWidth - 430;
            if (top + 350 > window.innerHeight) top = y - 370;
            if (top < 10) top = 10;
            if (left < 10) left = 10;

            popup.style.top = top + 'px';
            popup.style.left = left + 'px';

            popup.querySelector('.lookup-close').addEventListener('click', function(e) {{
                e.stopPropagation();
                removeLookupPopup();
            }});

            popup.addEventListener('click', function(e) {{
                e.stopPropagation();
            }});
        }}

        function removeLookupPopup() {{
            var existing = document.getElementById('lookup-popup');
            if (existing) existing.remove();
        }}

        window.__nyx_lookup_result = null;
        window.__nyx_show_lookup = showLookupPopup;
        window.__nyx_remove_lookup = removeLookupPopup;
    }})();
    """

    @staticmethod
    def inject_scripts(html: str) -> str:
        if "</body>" in html:
            return html.replace("</body>", LookupPopup.JS_TEMPLATE + "</body>")
        return html + LookupPopup.JS_TEMPLATE

    @staticmethod
    def show_result_js(x: int, y: int, result: LookupResult) -> str:
        safe_summary = result.summary.replace("'", "\\'").replace("\n", " ")
        safe_title = result.title.replace("'", "\\'")
        safe_url = result.url.replace("'", "\\'")
        safe_source = result.source.replace("'", "\\'")
        return (
            f"window.__nyx_show_lookup({x}, {y}, '{safe_title}', "
            f"'{safe_summary}', '{safe_url}', '{safe_source}');"
        )
