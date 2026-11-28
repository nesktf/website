import json
import math
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

from compiler import MarkdownParser
from data import (
    GalleryItem,
    PostData,
    ProjectData,
    VersionData,
    VersionEntry,
    is_image_file,
)
from server import BuildContext, CopyFile, HtmlContent

BLOG_PAGE_SIZE = 10
GALLERY_PAGE_SIZE = 25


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
    all_tags: list[str]
    active_tag: Optional[str]
    current_page: int
    total_pages: int
    page_size: int
    base_route: str

    def __init__(
        self,
        route: str,
        title: str,
        posts: list[PostData],
        all_tags: list[str],
        active_tag: Optional[str] = None,
        current_page: int = 1,
        total_pages: int = 1,
        page_size: int = BLOG_PAGE_SIZE,
        base_route: str = "/blog",
    ):
        self.filename = "index.html"
        self.route = route
        self.title = title
        self.posts = posts
        self.all_tags = all_tags
        self.active_tag = active_tag
        self.current_page = current_page
        self.total_pages = total_pages
        self.page_size = page_size
        self.base_route = base_route.rstrip("/")

    def files(self) -> list[CopyFile]:
        return []

    def _page_url(self, page: int) -> str:
        if page == 1:
            return f"{self.base_route}/"
        return f"{self.base_route}/{page}/"

    def generate(self, ctx: BuildContext) -> HtmlContent:
        links = [
            {
                "name": post.title or "Untitled",
                "subtitle": (post.subtitle or "").strip()
                or "I'm lazy and didn't put a subtitle here :p",
                "url": f"/blog/{post.slug}",
                "date": datetime.fromtimestamp(post.created).strftime("%Y/%m/%d"),
            }
            for post in self.posts
        ]
        tag_items = [
            {
                "name": tag,
                "url": f"/blog/{tag}/",
                "active": tag == self.active_tag,
            }
            for tag in self.all_tags
        ]
        page_links = [
            {
                "number": p,
                "url": self._page_url(p),
                "active": p == self.current_page,
            }
            for p in range(1, self.total_pages + 1)
        ]
        prev_url = (
            self._page_url(self.current_page - 1) if self.current_page > 1 else None
        )
        next_url = (
            self._page_url(self.current_page + 1)
            if self.current_page < self.total_pages
            else None
        )
        content = ctx.templates.render_template(
            "page_blog",
            blog_links=links,
            all_tags=tag_items,
            active_tag=self.active_tag,
            current_page=self.current_page,
            total_pages=self.total_pages,
            page_size=self.page_size,
            prev_url=prev_url,
            next_url=next_url,
            page_links=page_links,
        )
        return HtmlContent(
            route=self.route,
            content=ctx.templates.render_layout(content, self.title, "blog"),
        )


def build_blog_list_pages(
    blog_root: str,
    title: str,
    posts: list[PostData],
    page_size: int = BLOG_PAGE_SIZE,
) -> list[BlogListPage]:
    root = blog_root.rstrip("/")
    all_tags = sorted({tag for post in posts for tag in (post.tags or [])})
    pages: list[BlogListPage] = []

    def add_paginated(
        base_route: str,
        page_title: str,
        filtered_posts: list[PostData],
        active_tag: Optional[str],
    ) -> None:
        total_pages = max(1, math.ceil(len(filtered_posts) / page_size))
        for page_num in range(1, total_pages + 1):
            start = (page_num - 1) * page_size
            chunk = filtered_posts[start : start + page_size]
            routes = (
                [base_route, f"{base_route}/1"]
                if page_num == 1
                else [f"{base_route}/{page_num}"]
            )
            for route in routes:
                pages.append(
                    BlogListPage(
                        route=route,
                        title=page_title,
                        posts=chunk,
                        all_tags=all_tags,
                        active_tag=active_tag,
                        current_page=page_num,
                        total_pages=total_pages,
                        page_size=page_size,
                        base_route=base_route,
                    )
                )

    add_paginated(root, title, posts, active_tag=None)
    for tag in all_tags:
        tag_posts = [p for p in posts if tag in (p.tags or [])]
        add_paginated(
            f"{root}/{tag}",
            f"{title} — {tag}",
            tag_posts,
            active_tag=tag,
        )
    return pages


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
        content = parser.parse(self.post.contents)
        gallery_json = json.dumps(parser.media).replace("</", "<\\/")
        entry_card = ctx.templates.render_template(
            "templ_blog_entry",
            title=self.post.title,
            subtitle=self.post.subtitle,
            date_created=datetime.fromtimestamp(self.post.created).strftime("%Y-%m-%d"),
            date_modified=datetime.fromtimestamp(self.post.modified).strftime(
                "%Y-%m-%d"
            ),
            tags=self.post.tags or [],
            content=content,
            gallery_count=len(parser.media),
            gallery_json=gallery_json,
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


class GalleryListPage:
    filename: str
    route: str
    title: str
    items: list[GalleryItem]
    all_tags: list[str]
    active_tag: Optional[str]
    current_page: int
    total_pages: int
    page_size: int
    base_route: str

    def __init__(
        self,
        route: str,
        title: str,
        items: list[GalleryItem],
        all_tags: list[str],
        active_tag: Optional[str] = None,
        current_page: int = 1,
        total_pages: int = 1,
        page_size: int = GALLERY_PAGE_SIZE,
        base_route: str = "/gallery",
    ):
        self.filename = "index.html"
        self.route = route
        self.title = title
        self.items = items
        self.all_tags = all_tags
        self.active_tag = active_tag
        self.current_page = current_page
        self.total_pages = total_pages
        self.page_size = page_size
        self.base_route = base_route.rstrip("/")

    def files(self) -> list[CopyFile]:
        return []

    def _page_url(self, page: int) -> str:
        if page == 1:
            return f"{self.base_route}/"
        return f"{self.base_route}/{page}/"

    def generate(self, ctx: BuildContext) -> HtmlContent:
        rendered_items = [
            {
                "title": item.title,
                "desc": item.desc,
                "tags": item.tags,
                "src": ctx.stash.store(item.image_path),
                "thumb": ctx.stash.store_thumbnail(item.image_path),
            }
            for item in self.items
        ]
        manifest = [
            {
                "src": item["src"],
                "type": "image",
                "mime": "",
                "title": item["title"],
                "desc": item["desc"],
                "tags": item["tags"],
                "alt": item["title"],
            }
            for item in rendered_items
        ]
        tag_items = [
            {
                "name": tag,
                "url": f"/gallery/{tag}/",
                "active": tag == self.active_tag,
            }
            for tag in self.all_tags
        ]
        page_links = [
            {
                "number": p,
                "url": self._page_url(p),
                "active": p == self.current_page,
            }
            for p in range(1, self.total_pages + 1)
        ]
        prev_url = (
            self._page_url(self.current_page - 1) if self.current_page > 1 else None
        )
        next_url = (
            self._page_url(self.current_page + 1)
            if self.current_page < self.total_pages
            else None
        )
        gallery_json = json.dumps(manifest).replace("</", "<\\/")
        content = ctx.templates.render_template(
            "page_gallery",
            gallery_items=rendered_items,
            all_tags=tag_items,
            active_tag=self.active_tag,
            current_page=self.current_page,
            total_pages=self.total_pages,
            page_size=self.page_size,
            prev_url=prev_url,
            next_url=next_url,
            page_links=page_links,
            gallery_json=gallery_json,
        )
        return HtmlContent(
            route=self.route,
            content=ctx.templates.render_layout(content, self.title, "gallery"),
        )


class GalleryApiPage:
    filename: str
    route: str
    items: list[GalleryItem]

    def __init__(self, route: str, filename: str, items: list[GalleryItem]):
        self.route = route
        self.filename = filename
        self.items = items

    def files(self) -> list[CopyFile]:
        return []

    def generate(self, ctx: BuildContext) -> HtmlContent:
        data = [
            {
                "title": item.title,
                "desc": item.desc,
                "tags": item.tags,
                "src": ctx.stash.store(item.image_path),
                "thumb": ctx.stash.store_thumbnail(item.image_path),
            }
            for item in self.items
        ]
        return HtmlContent(route=self.route, content=json.dumps(data))


def build_gallery_list_pages(
    gallery_root: str,
    title: str,
    items: list[GalleryItem],
    page_size: int = GALLERY_PAGE_SIZE,
) -> list[GalleryListPage]:
    root = gallery_root.rstrip("/")
    all_tags = sorted({tag for item in items for tag in (item.tags or [])})
    pages: list[GalleryListPage] = []

    def add_paginated(
        base_route: str,
        page_title: str,
        filtered_items: list[GalleryItem],
        active_tag: Optional[str],
    ) -> None:
        total_pages = max(1, math.ceil(len(filtered_items) / page_size))
        for page_num in range(1, total_pages + 1):
            start = (page_num - 1) * page_size
            chunk = filtered_items[start : start + page_size]
            routes = (
                [base_route, f"{base_route}/1"]
                if page_num == 1
                else [f"{base_route}/{page_num}"]
            )
            for route in routes:
                pages.append(
                    GalleryListPage(
                        route=route,
                        title=page_title,
                        items=chunk,
                        all_tags=all_tags,
                        active_tag=active_tag,
                        current_page=page_num,
                        total_pages=total_pages,
                        page_size=page_size,
                        base_route=base_route,
                    )
                )

    add_paginated(root, title, items, active_tag=None)
    for tag in all_tags:
        tag_items = [item for item in items if tag in (item.tags or [])]
        add_paginated(
            f"{root}/{tag}",
            f"{title} — {tag}",
            tag_items,
            active_tag=tag,
        )
    return pages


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
