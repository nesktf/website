import os
from jinja2 import Environment, BaseLoader, TemplateNotFound, select_autoescape
from data import PostData, ProjectData, VersionData, VersionEntry
from compiler import MarkdownParser
from datetime import datetime
from typing import Optional
from dataclasses import dataclass


class TemplateLoader(BaseLoader):
    path: str

    def __init__(self, path: str):
        self.path = path

    def get_source(self, env, template):
        path = os.path.join(self.path, template) + ".html"
        if not os.path.exists(path):
            raise TemplateNotFound(path)
        mtime = os.path.getmtime(path)
        with open(path, "r") as f:
            source = f.read()
        return source, path, lambda: mtime == os.path.getmtime(path)


def sanitize_prefix(url_prefix: str) -> str:
    ret = "" + url_prefix
    if not url_prefix.startswith("/"):
        ret = "/" + url_prefix
    if url_prefix.endswith("/"):
        ret = ret[:-1]
    return ret


class TemplateRenderer:
    TEMPLATE_DIR: str
    env: Environment

    def __init__(self, template_dir: Optional[str] = None):
        self.TEMPLATE_DIR = (
            template_dir
            if template_dir
            else os.path.dirname(os.path.realpath(__file__))
        )
        self.env = Environment(
            loader=TemplateLoader(self.TEMPLATE_DIR),
            autoescape=select_autoescape(),
        )

    def render_template(self, name: str, **kwargs) -> str:
        template = self.env.get_template(name)
        return template.render(**kwargs)

    def render_layout(self, main_content: str, title: str) -> str:
        return self.render_template(
            "templ_layout", main_content=main_content, title=title
        )

    def render_post(self, url_prefix: str, post: PostData) -> str:
        prefix = sanitize_prefix(url_prefix)
        m = MarkdownParser(dir_path=f"{prefix}/{post.slug}")
        date_created = datetime.fromtimestamp(post.created)
        date_modified = datetime.fromtimestamp(post.modified)
        content = m.parse(post.contents)
        return self.render_template(
            "templ_blog_entry",
            title=post.title,
            subtitle=post.subtitle,
            date_created=date_created.strftime("%Y-%m-%d"),
            date_modified=date_modified.strftime("%Y-%m-%d"),
            tags=(post.tags if post.tags else []),
            content=content,
        )

    def render_meta(self, data: VersionData) -> str:
        m = MarkdownParser()

        @dataclass
        class MetaVersion:
            date: str
            number: str
            title: str
            changes: list[str]

        def map_versions(v: VersionEntry) -> MetaVersion:
            return MetaVersion(
                date=datetime.fromtimestamp(v.timestamp).strftime("%Y-%m-%d"),
                number=v.version,
                title=v.title,
                changes=map(lambda c: m.parse(c), v.changes),
            )

        todo = None
        if len(data.todo) > 0:
            todo = map(lambda t: m.parse(t), data.todo)

        return self.render_template(
            "templ_meta", todo=todo, versions=map(map_versions, data.entries)
        )

    def render_project(self, data: ProjectData) -> str:
        m = MarkdownParser()
        return self.render_template(
            "templ_project",
            proj_id=data.id,
            proj_name=data.name,
            desc=m.parse(data.desc),
            repo=data.repo,
            lic=data.lic,
            langs=data.lang,
            image_src=data.image_path,
            image_desc=data.image_desc,
        )
