from server import BuildContext, HtmlContent, CopyFile
from typing import Any


class StaticPage:
    filename: str
    route: str
    title: str
    page: str
    args: dict[str, Any]
    page_name: str

    def __init__(
        self,
        route: str,
        title: str,
        page: str,
        args: dict[str, Any] | None = None,
        filename: str = "index.html",
        page_name: str | None = None,
    ):
        self.route = route
        self.title = title
        self.page = page
        self.args = args or {}
        self.filename = filename
        self.page_name = page_name or page

    def files(self) -> list[CopyFile]:
        return []

    def generate(self, ctx: BuildContext) -> HtmlContent:
        page_content = ctx.templates.render_template(self.page, **self.args)
        return HtmlContent(
            route=self.route,
            content=ctx.templates.render_layout(
                main_content=page_content,
                title=self.title,
                page_name=self.page_name,
            ),
        )
