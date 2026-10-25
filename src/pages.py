from compiler import MarkdownParser
from datetime import datetime
from server import HtmlContent, CopyFile


class StaticPage:
    route: str
    title: str
    page: str
    args: dict[str, any]

    def __init__(self, route: str, title: str, page: str, args: dict[str, any] = {}):
        self.route = route
        self.title = title
        self.page = page
        self.args = args

    def query_files(self) -> list[CopyFile]:
        return []

    def generate(self, t: TemplateRenderer) -> str:
        page_content = t.render_template(self.page, **self.args)
        return (t.render_layout(main_content=page_content, title=self.title),)
        return HtmlContent(
            route=self.route,
        )

    def query_route(self) -> str:
        return self.route


class MetaPage:
    route: str
    title: str
    data: VersionData

    def __init__(self, route: str, title: str, data: VersionData):
        self.route = route
        self.title = title
        self.data = data

    def query_files(self) -> list[CopyFile]:
        return []

    def generate(self, t: TemplateRenderer) -> HtmlContent:
        @dataclass
        class MetaVersion:
            date: str
            number: str
            title: str
            changes: list[str]

        def map_version(v: VersionEntry):
            return MetaVersion(
                date=datetime.fromtimestamp(v.timestamp).strftime("%Y-%m-%d"),
                number=v.version,
                title=v.title,
                changes=map(lambda c: parser.parse(c), v.changes),
            )

        m = MarkdownParser()
        todo = None
        if len(data.todo) > 0:
            todo = map(lambda t: m.parse(t), data.todo)

        card_content = t.render_template(
            "templ_meta", todo=todo, versions=map(map_versions, data.entries)
        )
        return HtmlContent(
            route=self.route,
            content=t.render_layout(main_content=card_content, title=self.title),
        )


class BlogListPage:
    route: str
    title: str
    posts: list[PostData]

    def __init__(self, route: str, title: str, posts: list[PostData]):
        self.route = route
        self.title = title
        self.posts = posts

    def query_files(self) -> list[CopyFile]:
        return []

    def generate(self, t: TemplateRenderer) -> HtmlContent:
        return HtmlContent(
            route=self.route,
            content="",
        )


class BlogPostPage:
    blog_root: str
    post: PostData

    def __init__(self, blog_root: str, post: PostData):
        self.blog_root = blog_root
        self.post = post

    def query_files(self) -> list[CopyFile]:
        return map(lambda p: CopyFile(path=p), self.post.files)

    def generate(self, t: TemplateRenderer) -> HtmlContent:
        m = MarkdownParser(dir_path="")
        entry_card = t.render_template(
            "templ_blog_entry",
            title=self.post.title,
            subtitle=self.post.subtitle,
            date_created=datetime.fromtimestamp(self.post.created).strftime("%Y-%m-%d"),
            date_modified=datetime.fromtimestamp(self.post.modified).strftime(
                "%Y-%m-%d"
            ),
            tags=(post.tags if post.tags else []),
            content=m.parse(self.post.contents),
        )
        return HmlContent(
            route=f"{self.blog_root}/{self.post.slug}",
            content=t.render_layout(main_content=entry_card, title=self.post.title),
        )


class ProjectsPage:
    route: str
    title: str
    projects: list[ProjectData]

    def __init__(self, route: str, title: str, projects: list[ProjectData]):
        self.route = route
        self.title = title
        self.projects = projects

    def query_files(self) -> list[CopyFile]:
        return []

    def generate(self, t: TemplateRenderer) -> HtmlContent:
        @dataclass(frozen=True)
        class PageProject:
            proj_id: str
            proj_name: str
            desc: str
            repo: Optional[str]
            lic: Optional[str]
            langs: list[str]
            image_src: Optional[str]
            image_desc: Optional[str]

        def map_project(data: ProjectData) -> PageProject:
            return PageProject(
                proj_id=data.id,
                proj_name=data.name,
                desc=parser.parse(data.desc),
                repo=data.repo,
                lic=data.lic,
                langs=data.lang,
                image_src=data.image_path,
                image_desc=data.image_desc,
            )

        cards = t.render_template(
            "page_projects", projects=map(map_project, self.projects)
        )
        return HtmlContent(
            route=self.route,
            content=t.render_layout(main_content=cards, title=self.title),
        )
