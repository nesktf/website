from server import BuildContext, HtmlContent, CopyFile
from compiler import MarkdownParser
from data import VersionData, VersionEntry
from dataclasses import dataclass
from util import format_date


class MetaPage:
    filename: str
    route: str
    title: str
    data: VersionData

    def __init__(self, route: str, title: str, data: VersionData):
        self.route = route
        self.title = title
        self.data = data
        self.filename = "index.html"

    def files(self) -> list[CopyFile]:
        return []

    def generate(self, ctx: BuildContext) -> HtmlContent:
        @dataclass
        class MetaVersion:
            date: str
            number: str
            title: str
            changes: list[str]

        parser = MarkdownParser()

        def map_version(v: VersionEntry) -> MetaVersion:
            return MetaVersion(
                date=format_date(v.timestamp),
                number=v.version,
                title=v.title,
                changes=[parser.parse(c) for c in v.changes],
            )

        todo = [parser.parse(t) for t in self.data.todo] if self.data.todo else None
        card_content = ctx.templates.render_template(
            "templ_meta",
            todo=todo,
            versions=[map_version(v) for v in self.data.entries],
        )
        return HtmlContent(
            route=self.route,
            content=ctx.templates.render_layout(card_content, self.title, "meta"),
        )
