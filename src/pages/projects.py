import os
from server import BuildContext, HtmlContent, CopyFile
from compiler import MarkdownParser
from data import ProjectCategory, ProjectData


class ProjectsPage:
    filename: str
    route: str
    title: str
    projects_by_category: dict[ProjectCategory, list[ProjectData]]

    CATEGORY_LABELS = [
        (ProjectCategory.APPLICATION, "Applications"),
        (ProjectCategory.GAME, "Games"),
        (ProjectCategory.LIBRARY, "Libraries"),
    ]

    def __init__(
        self,
        route: str,
        title: str,
        projects_by_category: dict[ProjectCategory, list[ProjectData]],
    ):
        self.filename = "index.html"
        self.route = route
        self.title = title
        self.projects_by_category = projects_by_category

    def files(self) -> list[CopyFile]:
        return []

    def generate(self, ctx: BuildContext) -> HtmlContent:
        parser = MarkdownParser()
        categories = []
        for cat, label in self.CATEGORY_LABELS:
            cat_projects = self.projects_by_category[cat]
            rendered = []
            for project in cat_projects:
                images = [
                    {
                        "src": ctx.stash.store(img.path),
                        "desc": img.desc,
                    }
                    for img in project.images
                ]
                rendered.append(
                    {
                        "id": project.id,
                        "name": project.name,
                        "desc": parser.parse(project.desc),
                        "repo": project.repo,
                        "website": project.website,
                        "lic": project.lic,
                        "langs": [
                            {
                                "name": lang,
                                "has_icon": os.path.isfile(
                                    os.path.join("static", "image", "svg", f"{lang}.svg")
                                ),
                            }
                            for lang in project.lang
                        ],
                        "images": images,
                    }
                )
            categories.append(
                {
                    "key": cat.value,
                    "label": label,
                    "projects": rendered,
                }
            )
        card = ctx.templates.render_template("templ_project", categories=categories)
        return HtmlContent(
            route=self.route,
            content=ctx.templates.render_layout(card, self.title, "projects"),
        )
