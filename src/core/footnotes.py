from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class Footnote:
    id: str
    href: str
    content: str
    ref_text: str = ""


class FootnoteExtractor:
    def __init__(self) -> None:
        self._footnotes: dict[str, Footnote] = {}

    @property
    def footnotes(self) -> dict[str, Footnote]:
        return dict(self._footnotes)

    def extract(self, html: str) -> dict[str, Footnote]:
        self._footnotes.clear()
        self._extract_epub_footnotes(html)
        self._extract_inline_footnotes(html)
        return dict(self._footnotes)

    def get_footnote(self, href: str) -> Optional[Footnote]:
        clean_href = href.lstrip("#")
        if clean_href in self._footnotes:
            return self._footnotes[clean_href]
        for fn in self._footnotes.values():
            if fn.href == clean_href:
                return fn
        return None

    def _extract_epub_footnotes(self, html: str) -> None:
        id_pattern = re.compile(r'id="([^"]+)"')
        body_pattern = re.compile(
            r'<aside[^>]*epub:type="footnote"[^>]*>(.*?)</aside>',
            re.DOTALL,
        )
        for match in body_pattern.finditer(html):
            content = match.group(1)
            id_match = id_pattern.search(match.group(0))
            fn_id = id_match.group(1) if id_match else f"fn-{len(self._footnotes)}"
            self._footnotes[fn_id] = Footnote(
                id=fn_id, href=fn_id, content=content
            )

        note_pattern = re.compile(
            r'<div[^>]*epub:type="footnotes"[^>]*>(.*?)</div>',
            re.DOTALL,
        )
        for match in note_pattern.finditer(html):
            inner = match.group(1)
            li_pattern = re.compile(r'<li[^>]*>(.*?)</li>', re.DOTALL)
            for li_match in li_pattern.finditer(inner):
                content = li_match.group(1)
                id_match = id_pattern.search(li_match.group(0))
                fn_id = id_match.group(1) if id_match else f"fn-{len(self._footnotes)}"
                self._footnotes[fn_id] = Footnote(
                    id=fn_id, href=fn_id, content=content
                )

    def _extract_inline_footnotes(self, html: str) -> None:
        sup_pattern = re.compile(
            r'<sup[^>]*>\s*<a[^>]*href="#([^"]+)"[^>]*>([^<]+)</a>\s*</sup>'
        )
        for match in sup_pattern.finditer(html):
            fn_id = match.group(1)
            ref_text = match.group(2)
            if fn_id not in self._footnotes:
                self._footnotes[fn_id] = Footnote(
                    id=fn_id, href=fn_id, content="", ref_text=ref_text
                )
            else:
                self._footnotes[fn_id].ref_text = ref_text

    def inject_popup_scripts(self, html: str) -> str:
        script = """
        <script>
        (function() {
            var style = document.createElement('style');
            style.textContent = `
                .footnote-popup {
                    position: fixed;
                    z-index: 10000;
                    background: #2d2d2d;
                    color: #e0e0e0;
                    border: 1px solid #555;
                    border-radius: 8px;
                    padding: 12px 16px;
                    max-width: 400px;
                    max-height: 300px;
                    overflow-y: auto;
                    box-shadow: 0 4px 12px rgba(0,0,0,0.4);
                    font-size: 14px;
                    line-height: 1.5;
                    cursor: pointer;
                    transition: opacity 0.15s;
                }
                .fn-ref {
                    color: #4fc3f7;
                    cursor: pointer;
                    text-decoration: none;
                }
                .fn-ref:hover {
                    text-decoration: underline;
                }
            `;
            document.head.appendChild(style);

            var popup = null;

            function showPopup(el, content) {
                hidePopup();
                popup = document.createElement('div');
                popup.className = 'footnote-popup';
                popup.innerHTML = content;
                document.body.appendChild(popup);

                var rect = el.getBoundingClientRect();
                var top = rect.bottom + 8;
                var left = rect.left;

                if (left + 400 > window.innerWidth) {
                    left = window.innerWidth - 410;
                }
                if (top + 300 > window.innerHeight) {
                    top = rect.top - 308;
                }

                popup.style.top = top + 'px';
                popup.style.left = Math.max(10, left) + 'px';

                popup.addEventListener('click', function(e) {
                    e.stopPropagation();
                    hidePopup();
                });
            }

            function hidePopup() {
                if (popup) {
                    popup.remove();
                    popup = null;
                }
            }

            document.addEventListener('click', function(e) {
                var target = e.target;
                if (target.classList && target.classList.contains('fn-ref')) {
                    e.preventDefault();
                    e.stopPropagation();
                    var href = target.getAttribute('href');
                    if (href && href.startsWith('#')) {
                        var id = href.substring(1);
                        var targetEl = document.getElementById(id);
                        if (targetEl) {
                            showPopup(target, targetEl.innerHTML);
                        }
                    }
                    return;
                }
                if (target.tagName === 'A' && target.getAttribute('href', '').startsWith('#')) {
                    e.preventDefault();
                    e.stopPropagation();
                    var href = target.getAttribute('href');
                    var id = href.substring(1);
                    var targetEl = document.getElementById(id);
                    if (targetEl) {
                        showPopup(target, targetEl.innerHTML);
                    }
                    return;
                }
                hidePopup();
            });

            document.querySelectorAll('[id]').forEach(function(el) {
                el.style.cursor = 'pointer';
            });
        })();
        </script>
        """
        if "</body>" in html:
            return html.replace("</body>", script + "</body>")
        return html + script
