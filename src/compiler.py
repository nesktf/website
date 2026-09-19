import re
from markdown import markdown
from markdown.preprocessors import Preprocessor
from markdown.extensions import Extension
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexer import Lexer
from pygments.lexers import get_lexer_by_name, guess_lexer
from typing import Optional
from dataclasses import dataclass


class PygmentsHighlight(Preprocessor):
    BLOCK_MATCH = re.compile(
        r"^```([a-zA-Z0-9_\-\+]+)?\n(.*?)^```", re.MULTILINE | re.DOTALL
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
            print(highlighted_html)
            return self.md.htmlStash.store(highlighted_html)

        return self.BLOCK_MATCH.sub(replace, "\n".join(lines)).split("\n")


class DirReplace(Preprocessor):
    dir_path: str

    def __init__(self, md: Markdown, dir_path: str):
        super().__init__(md)
        self.dir_path = dir_path

    def run(self, lines: list[str]) -> list[str]:
        out = []
        for line in lines:
            out.append(line.replace("%%DIR%%", self.dir_path))
        return out


@dataclass
class MarkdownArgs:
    dir_path: str


class MarkdownParser:
    def parse(contents: str, opts: MarkdownArgs) -> str:
        class FunnyExtension(Extension):
            def extendMarkdown(self, md: Markdown):
                md.preprocessors.register(
                    DirReplace(md, opts.dir_path), "dir_replace", 30
                )
                md.preprocessors.register(
                    PygmentsHighlight(md), "pygments_highlight", 25
                )

        return markdown(content, extensions=[FunnyExtension()])
