import json
import os
import re
from tomllib import loads as toml_load
from dataclasses import dataclass
from typing import Optional
from enum import Enum

IMAGE_EXTS = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}


def is_image_file(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in IMAGE_EXTS


class PostCategory(Enum):
    DEFAULT = 1


@dataclass
class PostData:
    created: int
    modified: int
    title: str
    subtitle: Optional[str]
    tags: list[str]
    slug: str
    category: PostCategory
    contents: str
    files: list[str]
    dir_path: str


@dataclass
class ProjectData:
    priority: int
    id: str
    name: str
    desc: str
    lang: list[str]
    lic: Optional[str]
    repo: Optional[str]
    image_path: Optional[str]
    image_desc: Optional[str]


@dataclass
class VersionEntry:
    timestamp: int
    version: str
    title: str
    changes: list[str]


@dataclass
class VersionData:
    todo: list[str]
    entries: list[VersionEntry]


@dataclass
class GalleryItem:
    title: str
    desc: str
    image_path: str
    tags: list[str]


class DataLoader:
    POST_HEADER_MATCH = re.compile(r"^\+\+\+(.*?)^\+\+\+(.*)", re.MULTILINE | re.DOTALL)
    data_root: str

    def __init__(self, data_root: str):
        self.data_root = data_root

    def load_post_files(self) -> list[PostData]:
        def filter_files(content: str, root: str, paths: list[str]) -> list[str]:
            ret = []
            for path in paths:
                if path in content:
                    ret.append(os.path.join(root, path))
            return ret

        def parse_post(root: str, dir_files: list[str]) -> PostData:
            raw_content = ""
            post_files = []
            modified_date = None
            for filename in dir_files:
                path = os.path.join(root, filename)
                if filename == "index.md":
                    modified_date = int(os.path.getmtime(path))
                    with open(path, "r") as f:
                        raw_content = f.read()
                else:
                    post_files.append(filename)
            header_raw = self.POST_HEADER_MATCH.match(raw_content)
            assert header_raw
            header = toml_load(header_raw.group(1))["BLOG_ENTRY"]
            created = header["timestamp"]
            contents = header_raw.group(2).strip()
            return PostData(
                created=created,
                modified=(modified_date if modified_date else created),
                title=header["title"],
                subtitle=header["subtitle"],
                tags=header["tags"],
                slug=header["slug"],
                category=PostCategory.DEFAULT,
                contents=contents,
                files=filter_files(contents, root, post_files),
                dir_path=root,
            )

        ret = []
        post_dir = os.path.join(self.data_root, "blog")
        for root, dirs, _ in os.walk(post_dir):
            if root != post_dir:
                continue
            for dir_path in dirs:
                root = os.path.join(post_dir, dir_path)
                for _, _, files in os.walk(root):
                    ret.append(parse_post(root, files))

        ret.sort(key=lambda x: x.created, reverse=True)
        return ret

    def load_project_files(self) -> list[ProjectData]:
        proj_dir = os.path.join(self.data_root, "projects")

        def parse_project(
            dir_path: str, filename: str, siblings: list[str]
        ) -> ProjectData:
            path = os.path.join(dir_path, filename)
            stem = os.path.splitext(filename)[0]
            name = filename.split("-")
            image = next(
                (
                    os.path.join(dir_path, f)
                    for f in siblings
                    if os.path.splitext(f)[0] == stem and is_image_file(f)
                ),
                None,
            )
            with open(path, "r") as f:
                content = toml_load(f.read())
                proj = content["PROJECT"]
            return ProjectData(
                priority=int(name[0]),
                id=name[1].split(".")[0],
                name=proj["name"],
                desc=proj["desc"],
                lang=proj["lang"],
                lic=proj.get("license"),
                repo=proj.get("repo"),
                image_desc=proj.get("image_desc"),
                image_path=image,
            )

        ret = []
        for root, dirs, files in os.walk(proj_dir):
            for f in files:
                if f.endswith("toml"):
                    ret.append(parse_project(proj_dir, f, files))
        ret.sort(key=lambda x: x.priority)
        return ret

    def load_version_file(self) -> VersionData:
        todo = []
        entries = []

        def append_entry(k, v):
            entries.append(
                VersionEntry(
                    timestamp=v["timestamp"],
                    version=k,
                    title=v["title"],
                    changes=v["changes"],
                )
            )

        with open(os.path.join(self.data_root, "version.toml"), "r") as f:
            data = toml_load(f.read())
            for k, v in data.items():
                if k == "TODO":
                    todo = v["todo"].copy()
                    # for item in v["todo"]:
                    #    todo.append(item)
                else:
                    append_entry(k, v)

        return VersionData(todo=todo, entries=entries)

    def load_gallery_files(self) -> list[GalleryItem]:
        gallery_dir = os.path.join(self.data_root, "gallery")
        entries_path = os.path.join(gallery_dir, "entries.json")
        if not os.path.isfile(entries_path):
            return []

        with open(entries_path, "r", encoding="utf-8") as f:
            raw = f.read()
        # Allow trailing commas in hand-edited JSON
        cleaned = re.sub(r",\s*([\]}])", r"\1", raw)
        payload = json.loads(cleaned)

        items: list[GalleryItem] = []
        for entry in payload.get("data", []):
            filename = entry["file"]
            items.append(
                GalleryItem(
                    title=entry.get("title", "").strip() or "Untitled",
                    desc=entry.get("desc", "").strip(),
                    image_path=os.path.join(gallery_dir, filename),
                    tags=list(entry.get("tags", [])),
                )
            )
        return items
