from server import BuildContext, HtmlContent, CopyFile
from compiler import MarkdownParser
from data import ProjectData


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
