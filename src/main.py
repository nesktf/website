from argparse import ArgumentParser
from datetime import datetime

from data import DataLoader
from pages import (
    BlogListPage,
    BlogPostPage,
    JsonPage,
    MetaPage,
    ProjectsPage,
    StaticPage,
)
from server import PageGenerator, ServerBuilder


def init_routes(l: DataLoader) -> list[PageGenerator]:
    posts = l.load_post_files()
    projects = l.load_project_files()
    versions = l.load_version_file()

    index_versions = [
        {
            "ver": v.version,
            "title": v.title,
            "date": datetime.fromtimestamp(v.timestamp).strftime("%Y/%m/%d"),
        }
        for v in versions.entries[:5]
    ]

    blog_api = [
        {
            "name": post.title,
            "subtitle": post.subtitle,
            "tags": post.tags,
            "url": f"/blog/{post.slug}",
            "date": post.created * 1000,
        }
        for post in posts
    ]
    projects_api = [
        {
            "name": project.name,
            "lang": project.lang,
            "license": project.lic,
            "repo": project.repo,
            "url": f"/projects#{project.id}",
        }
        for project in projects
    ]

    routes: list[PageGenerator] = [
        StaticPage(
            route="/",
            title="nesktf's website",
            page="page_index",
            args={"versions": index_versions},
            page_name="index",
        ),
        StaticPage(
            route="/",
            title="Page not found",
            page="page_404",
            filename="not_found.html",
            page_name="not-found",
        ),
        StaticPage(
            route="/about", title="About me", page="page_about", page_name="about"
        ),
        StaticPage(
            route="/pages", title="Other pages", page="page_rand", page_name="pages"
        ),
        MetaPage(route="/meta", title="Website info", data=versions),
        ProjectsPage(route="/projects", title="Projects", projects=projects),
        BlogListPage(route="/blog", title="Blog entries", posts=posts),
        JsonPage(route="/api", filename="blog.json", data=blog_api),
        JsonPage(route="/api", filename="projects.json", data=projects_api),
    ]
    for post in posts:
        routes.append(BlogPostPage(blog_root="/blog", post=post))
    return routes


def main():
    parser = ArgumentParser(
        prog="website-compiler",
        description="Thing for compiling the website",
    )
    parser.add_argument("-d", "--datadir", default="data")
    parser.add_argument("-o", "--output", default="build/site")
    parser.add_argument("-s", "--static", default="static")

    args = parser.parse_args()

    loader = DataLoader(args.datadir)
    builder = ServerBuilder()
    for generator in init_routes(loader):
        builder.add_generator(generator)
    builder.build(args.output, static_dir=args.static)


if __name__ == "__main__":
    main()
