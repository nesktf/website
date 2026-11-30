from argparse import ArgumentParser
from data import DataLoader
from server import PageGenerator, ServerBuilder
from pages import (
    AtomPage,
    BlogPostPage,
    BlogListPage,
    GalleryListPage,
    JsonPage,
    LinkPage,
    MetaPage,
    ProjectsPage,
    StaticPage,
)
from util import format_date

WEBSITE_URL = "https://nesktf.neocities.org"
WEBMASTER_MAIL = "nesktf@proton.me"


def init_routes(l: DataLoader) -> list[PageGenerator]:
    posts = l.load_post_files()
    projects = l.load_project_files()
    versions = l.load_version_file()
    gallery_items = l.load_gallery_files()

    index_versions = [
        {
            "ver": v.version,
            "title": v.title,
            "date": format_date(v.timestamp),
        }
        for v in versions.entries[:5]
    ]

    routes: list[PageGenerator] = [
        StaticPage(
            route="/",
            title="nesktf's website",
            page="page_index",
            args={"versions": index_versions,
                  "article": {
                      "url": f"/blog/{posts[0].slug}",
                      "title": posts[0].title,
                      "subtitle": posts[0].subtitle or "I'm lazy and didn't put a subtitle here :p",
                      "date": format_date(posts[0].created),
                      },
                  },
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
        #StaticPage(
        #    route="/pages", title="Other pages", page="page_rand", page_name="pages"
        #),
        LinkPage.make_page(route="/links", title="Links"),
        MetaPage(route="/meta", title="Website info", data=versions),
        ProjectsPage(route="/projects", title="Projects", projects_by_category=projects),
        JsonPage.blog_api(route="/api", filename="blog.json", posts=posts),
        JsonPage.blog_tags_api(route="/api", filename="tags.json", posts=posts),
        JsonPage.gallery_api(
            route="/api", filename="gallery.json", items=gallery_items
        ),
        JsonPage.gallery_tags_api(
            route="/api", filename="gallery-tags.json", items=gallery_items
        ),
        JsonPage.projects_api(
            route="/api", filename="projects.json", projects=projects
        ),
        AtomPage.blog_rss_feed(
            route="/",
            filename="rss.xml",
            url=WEBSITE_URL,
            mail=WEBMASTER_MAIL,
            blog_root="/blog",
            posts=posts,
        ),
    ]
    routes.extend(BlogListPage.from_posts(blog_root="/blog", title="Blog", posts=posts))
    routes.extend(
        GalleryListPage.from_items(
            gallery_root="/gallery", title="Gallery", items=gallery_items
        )
    )
    routes.extend(BlogPostPage.from_posts(blog_root="/blog", posts=posts))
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
