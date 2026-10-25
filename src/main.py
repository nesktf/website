from argparse import ArgumentParser
from data import DataLoader, VersionEntry
from templ import TemplateRenderer, ContentParser
from server import PageGenerator, StaticPage, MetaPage, ProjectsPage, BlogListPage, BlogPostPage

from dataclasses import dataclass
from typing import Protocol

def init_routes(l: DataLoader) -> list[PageGenerator]:
    posts = l.load_post_files()
    routes = [
        StaticPage(route="/", title="nesktf's website", page="page_index"),
        StaticPage(route="/not_found", title="Page not found", page="page_404"),
        StaticPage(route="/about", title="About me", page="page_about"),
        MetaPage(route="/meta", title="Website info", data=l.load_version_file()),
        ProjectsPage(route="/projects", title="Projects", projects=l.load_project_files()),
        BlogListPage(route="/blog", title="Blog entries", posts),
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

    args = parser.parse_args()
    data_path = args.datadir

    l = DataLoader(data_path)

    r = TemplateRenderer()

    # posts = m.load_post_files()
    # print(r.render_post("/blog/", posts[3]), "title")
    # versions = m.load_version_file()
    # print(r.render_meta(versions))
    # proj = m.load_project_files()
    # print(r.render_project(proj[0]))


if __name__ == "__main__":
    main()
