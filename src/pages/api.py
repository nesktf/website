import json
from server import BuildContext, HtmlContent, CopyFile
from data import GalleryItem, PostData, ProjectData
from typing import Any
from collections.abc import Callable


class AtomPage:
    filename: str
    route: str
    content: str

    @classmethod
    def rss_feed(cls, filename: str, route: str, posts: list[PostData]) -> "AtomPage":
        content = ""
        # TODO
        return AtomPage(filename=filename, route=route, content=content)

    def __init__(self, filename: str, route: str, content: str):
        self.filename = filename
        self.route = route
        self.content = content

    def files(self) -> list[CopyFile]:
        return []

    def generate(self, ctx: BuildContext) -> HtmlContent:
        return HtmlContent(route=self.route, content=self.content)


class JsonPage:
    filename: str
    route: str
    parse_data: Callable[[Any], BuildContext]

    @classmethod
    def gallery_api(
        cls, filename: str, route: str, items: list[GalleryItem]
    ) -> "JsonPage":
        def parse_data(ctx: BuildContext) -> Any:
            return [
                {
                    "title": item.title,
                    "desc": item.desc,
                    "tags": item.tags,
                    "src": ctx.stash.store(item.image_path),
                    "thumb": ctx.stash.store_thumbnail(item.image_path),
                }
                for item in items
            ]

        return JsonPage(route=route, filename=filename, parse_data=parse_data)

    @classmethod
    def gallery_tags_api(
        cls, filename: str, route: str, items: list[GalleryItem]
    ) -> "JsonPage":
        def parse_data(ctx: BuildContext) -> Any:
            gallery_tag_counts: dict[str, int] = {}
            for item in items:
                for tag in item.tags or []:
                    gallery_tag_counts[tag] = gallery_tag_counts.get(tag, 0) + 1
            return [
                {"name": tag, "count": count, "url": f"/gallery/{tag}/"}
                for tag, count in sorted(
                    gallery_tag_counts.items(), key=lambda kv: (-kv[1], kv[0])
                )
            ]

        return JsonPage(route=route, filename=filename, parse_data=parse_data)

    @classmethod
    def blog_api(cls, filename: str, route: str, posts: list[PostData]) -> "JsonPage":
        def parse_data(ctx: BuildContext) -> Any:
            return [
                {
                    "name": post.title,
                    "subtitle": post.subtitle,
                    "tags": post.tags,
                    "url": f"/blog/{post.slug}",
                    "date": post.created * 1000,
                }
                for post in posts
            ]

        return JsonPage(route=route, filename=filename, parse_data=parse_data)

    @classmethod
    def blog_tags_api(
        cls, filename: str, route: str, posts: list[PostData]
    ) -> "JsonPage":
        def parse_data(ctx: BuildContext) -> Any:
            tag_counts: dict[str, int] = {}
            for post in posts:
                for tag in post.tags or []:
                    tag_counts[tag] = tag_counts.get(tag, 0) + 1
            return [
                {"name": tag, "count": count, "url": f"/blog/{tag}/"}
                for tag, count in sorted(
                    tag_counts.items(), key=lambda kv: (-kv[1], kv[0])
                )
            ]

        return JsonPage(route=route, filename=filename, parse_data=parse_data)

    @classmethod
    def projects_api(
        cls, filename: str, route: str, projects: list[ProjectData]
    ) -> "JsonPage":
        def parse_data(ctx: BuildContext) -> Any:
            return [
                {
                    "name": project.name,
                    "lang": project.lang,
                    "license": project.lic,
                    "repo": project.repo,
                    "url": f"/projects#{project.id}",
                }
                for project in projects
            ]

        return JsonPage(route=route, filename=filename, parse_data=parse_data)

    def __init__(
        self, route: str, filename: str, parse_data: Callable[[Any], BuildContext]
    ):
        self.route = route
        self.filename = filename
        self.parse_data = parse_data

    def files(self) -> list[CopyFile]:
        return []

    def generate(self, ctx: BuildContext) -> HtmlContent:
        return HtmlContent(route=self.route, content=json.dumps(self.parse_data(ctx)))
