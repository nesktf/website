import math
import json
from server import BuildContext, HtmlContent, CopyFile
from data import GalleryItem

GALLERY_PAGE_SIZE = 25


class GalleryListPage:
    filename: str
    route: str
    title: str
    items: list[GalleryItem]
    all_tags: list[str]
    active_tag: str | None
    current_page: int
    total_pages: int
    page_size: int
    base_route: str

    @classmethod
    def from_items(
        cls,
        gallery_root: str,
        title: str,
        items: list[GalleryItem],
        page_size: int = GALLERY_PAGE_SIZE,
    ) -> list["GalleryListPage"]:

        root = gallery_root.rstrip("/")
        all_tags = sorted({tag for item in items for tag in (item.tags or [])})
        pages: list[GalleryListPage] = []

        def add_paginated(
            base_route: str,
            page_title: str,
            filtered_items: list[GalleryItem],
            active_tag: str | None,
        ):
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

    def __init__(
        self,
        route: str,
        title: str,
        items: list[GalleryItem],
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
