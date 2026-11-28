import os
import re
import xml.etree.ElementTree as etree
from urllib.parse import urlparse
from markdown import Markdown
from markdown.preprocessors import Preprocessor
from markdown.treeprocessors import Treeprocessor
from markdown.extensions import Extension
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexer import Lexer
from pygments.lexers import get_lexer_by_name, guess_lexer
from typing import Callable, Optional


class PygmentsHighlight(Preprocessor):
    BLOCK_MATCH = re.compile(
        r"^```[ \t]*([a-zA-Z0-9_\-\+#\.]+)?[ \t]*\n(.*?)^```[ \t]*$",
        re.MULTILINE | re.DOTALL,
    )
    formatter = HtmlFormatter(
        style="nord",
        linenos=False,
        noclasses=True,
        nobackground=True,
        cssclass="code-block",
        cssstyles="",
        prestyles="",
    )

    def find_lexer(lang: Optional[str], code: str) -> Lexer:
        try:
            if lang:
                return get_lexer_by_name(lang, stripall=True)
            else:
                return guess_lexer(code)
        except ValueError:
            return get_lexer_by_name("text")

    def run(self, lines: list[str]) -> list[str]:

        def replace(match) -> str:
            lang = match.group(1)
            code = match.group(2)
            lexer = PygmentsHighlight.find_lexer(lang, code)
            highlighted_html = highlight(code, lexer, self.formatter)
            return self.md.htmlStash.store(highlighted_html)

        return self.BLOCK_MATCH.sub(replace, "\n".join(lines)).split("\n")


class DirReplace(Preprocessor):
    # path relative to %%DIR%% -> final URL
    DIR_MATCH = re.compile(r"%%DIR%%/([^\s)\"'<>]+)")

    def __init__(self, md: Markdown, resolve: Callable[[str], str]):
        super().__init__(md)
        self.resolve = resolve

    def run(self, lines: list[str]) -> list[str]:
        return [
            self.DIR_MATCH.sub(lambda m: self.resolve(m.group(1)), line)
            for line in lines
        ]


VIDEO_MIME = {
    ".mp4": "video/mp4",
    ".webm": "video/webm",
}


class MediaCaptionProcessor(Treeprocessor):
    def __init__(self, md: Markdown, media_items: Optional[list[dict[str, str]]] = None):
        super().__init__(md)
        self.media_items = media_items

    def _build_container(self, img: etree.Element) -> etree.Element:
        src = img.get("src", "")
        title = img.get("title", "")
        alt = img.get("alt", "")
        ext = os.path.splitext(urlparse(src).path)[1].lower()
        is_video = ext in VIDEO_MIME

        media_idx: Optional[int] = None
        if self.media_items is not None and src:
            media_idx = len(self.media_items)
            self.media_items.append(
                {
                    "src": src,
                    "type": "video" if is_video else "image",
                    "mime": VIDEO_MIME[ext] if is_video else "",
                    "title": title,
                    "alt": alt,
                }
            )

        container = etree.Element("div", {"class": "img-cont"})
        if is_video:
            video = etree.SubElement(
                container, "video", {"controls": "controls", "loop": "loop"}
            )
            etree.SubElement(video, "source", {"src": src, "type": VIDEO_MIME[ext]})
        else:
            img.tail = None
            if media_idx is not None:
                img.set("data-gallery-index", str(media_idx))
            container.append(img)

        if title:
            caption = etree.SubElement(container, "p", {"class": "img-caption"})
            italic = etree.SubElement(caption, "i")
            italic.text = title

        return container

    def _process(self, parent: etree.Element) -> None:
        i = 0
        while i < len(parent):
            elem = parent[i]
            if (
                elem.tag == "p"
                and len(elem) > 0
                and not (elem.text or "").strip()
                and all(
                    child.tag == "img" and not (child.tail or "").strip()
                    for child in elem
                )
            ):
                tail = elem.tail
                containers = [self._build_container(child) for child in elem]
                containers[-1].tail = tail
                parent.remove(elem)
                for offset, container in enumerate(containers):
                    parent.insert(i + offset, container)
                i += len(containers)
            else:
                self._process(elem)
                i += 1

    def run(self, root: etree.Element) -> None:
        self._process(root)


class MarkdownParser:
    def __init__(self, resolve: Optional[Callable[[str], str]] = None):
        self.resolve = resolve if resolve else (lambda _name: "")
        self.media: list[dict[str, str]] = []

    def parse(self, contents: str) -> str:
        resolve = self.resolve
        media: list[dict[str, str]] = []
        self.media = media

        class FunnyExtension(Extension):
            def extendMarkdown(self, md: Markdown):
                md.preprocessors.register(DirReplace(md, resolve), "dir_replace", 30)
                md.preprocessors.register(
                    PygmentsHighlight(md), "pygments_highlight", 25
                )
                md.treeprocessors.register(
                    MediaCaptionProcessor(md, media), "media_caption", 15
                )

        m = Markdown(extensions=[FunnyExtension()])
        return m.convert(contents)
