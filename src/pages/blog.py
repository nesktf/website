import os
import json
import math
from server import BuildContext, HtmlContent, CopyFile
from compiler import MarkdownParser
from data import PostData
from util import format_date, is_image_file

BLOG_PAGE_SIZE = 10


class BlogListPage:
    filename: str
    route: str
    title: str
    posts: list[PostData]
    all_tags: list[str]
    active_tag: str | None
    current_page: int
    total_pages: int
    page_size: int
    base_route: str

    @classmethod
    def from_posts(
        cls,
        blog_root: str,
        title: str,
        posts: list[PostData],
        page_size: int = BLOG_PAGE_SIZE,
    ) -> list["BlogListPage"]:
        root = blog_root.rstrip("/")
        all_tags = sorted({tag for post in posts for tag in (post.tags or [])})
        pages: list[BlogListPage] = []

        def add_paginated(
            base_route: str,
            page_title: str,
            filtered_posts: list[PostData],
            active_tag: str | None,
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

    def __init__(
        self,
        route: str,
        title: str,
        posts: list[PostData],
        all_tags: list[str],
        active_tag: str | None,
        current_page: int,
        total_pages: int,
        page_size: int,
        base_route: str,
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
                "date": format_date(post.created),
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


class BlogPostPage:
    filename: str
    blog_root: str
    post: PostData
    route: str

    @classmethod
    def from_posts(cls, blog_root: str, posts: list[PostData]) -> list["BlogPostPage"]:
        pages = []
        for post in posts:
            pages.append(BlogPostPage(blog_root=blog_root, post=post))
        return pages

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
            date_created=format_date(self.post.created),
            date_modified=format_date(self.post.modified),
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
