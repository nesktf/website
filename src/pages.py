import json
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

from compiler import MarkdownParser
from data import PostData, ProjectData, VersionData, VersionEntry, is_image_file
from server import BuildContext, CopyFile, HtmlContent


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
        args: Optional[dict[str, Any]] = None,
        filename: str = "index.html",
        page_name: Optional[str] = None,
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
                date=datetime.fromtimestamp(v.timestamp).strftime("%Y-%m-%d"),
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


class BlogListPage:
    filename: str
    route: str
    title: str
    posts: list[PostData]

    def __init__(self, route: str, title: str, posts: list[PostData]):
        self.filename = "index.html"
        self.route = route
        self.title = title
        self.posts = posts

    def files(self) -> list[CopyFile]:
        return []

    def generate(self, ctx: BuildContext) -> HtmlContent:
        links = [
            {
                "name": post.title,
                "url": f"/blog/{post.slug}",
                "date": datetime.fromtimestamp(post.created).strftime("%Y/%m/%d"),
            }
            for post in self.posts
        ]
        content = ctx.templates.render_template("page_blog", blog_links=links)
        return HtmlContent(
            route=self.route,
            content=ctx.templates.render_layout(content, self.title, "blog"),
        )


class BlogPostPage:
    filename: str
    blog_root: str
    post: PostData
    route: str

    def __init__(self, blog_root: str, post: PostData):
        self.filename = "index.html"
        self.blog_root = blog_root
        self.post = post
        self.route = f"{blog_root}/{post.slug}"

    def files(self) -> list[CopyFile]:
        return [CopyFile(path=p) for p in self.post.files if p.lower().endswith(".pdf")]

    def generate(self, ctx: BuildContext) -> HtmlContent:
        source_dir = self.post.dir_path
        route = self.route

        def resolve(name: str) -> str:
            if is_image_file(name):
                return ctx.stash.store(os.path.join(source_dir, name))
            return f"{route}/{name}"

        parser = MarkdownParser(resolve=resolve)
        entry_card = ctx.templates.render_template(
            "templ_blog_entry",
            title=self.post.title,
            subtitle=self.post.subtitle,
            date_created=datetime.fromtimestamp(self.post.created).strftime("%Y-%m-%d"),
            date_modified=datetime.fromtimestamp(self.post.modified).strftime(
                "%Y-%m-%d"
            ),
            tags=self.post.tags or [],
            content=parser.parse(self.post.contents),
        )
        return HtmlContent(
            route=route,
            content=ctx.templates.render_layout(
                entry_card, self.post.title, f"blog-entry-{self.post.slug}"
            ),
        )


class ProjectsPage:
    filename: str
    route: str
    title: str
    projects: list[ProjectData]

    def __init__(self, route: str, title: str, projects: list[ProjectData]):
        self.filename = "index.html"
        self.route = route
        self.title = title
        self.projects = projects

    def files(self) -> list[CopyFile]:
        return []

    def generate(self, ctx: BuildContext) -> HtmlContent:
        parser = MarkdownParser()
        cards = [
            ctx.templates.render_template(
                "templ_project",
                proj_id=project.id,
                proj_name=project.name,
                desc=parser.parse(project.desc),
                repo=project.repo,
                lic=project.lic,
                langs=project.lang,
                image_src=(
                    ctx.stash.store(project.image_path) if project.image_path else None
                ),
                image_desc=project.image_desc,
            )
            for project in self.projects
        ]
        return HtmlContent(
            route=self.route,
            content=ctx.templates.render_layout("".join(cards), self.title, "projects"),
        )


class JsonPage:
    filename: str
    route: str
    filename: str
    data: Any

    def __init__(self, route: str, filename: str, data: Any):
        self.route = route
        self.filename = filename
        self.data = data

    def files(self) -> list[CopyFile]:
        return []

    def generate(self, ctx: BuildContext) -> HtmlContent:
        return HtmlContent(route=self.route, content=json.dumps(self.data))
