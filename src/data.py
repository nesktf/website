import os
import re
from tomllib import loads as toml_load
from dataclasses import dataclass
from enum import Enum


class PostCategory(Enum):
    DEFAULT = 1

@dataclass
class LinkData:
    url: str
    title: str
    image: str | None = None

@dataclass
class PostData:
    created: int
    modified: int
    title: str
    subtitle: str | None
    tags: list[str]
    slug: str
    category: PostCategory
    contents: str
    files: list[str]
    dir_path: str


class ProjectCategory(Enum):
    APPLICATION = "application"
    GAME = "game"
    LIBRARY = "library"


@dataclass
class ProjectImage:
    path: str
    desc: str | None


@dataclass
class ProjectData:
    category: ProjectCategory
    id: str
    name: str
    desc: str
    lang: list[str]
    lic: str | None
    repo: str | None
    website: str | None
    images: list[ProjectImage]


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

    def load_project_files(self) -> dict[ProjectCategory, list[ProjectData]]:
        proj_dir = os.path.join(self.data_root, "projects")
        category_files = [
            (ProjectCategory.APPLICATION, "proj_application.toml"),
            (ProjectCategory.GAME, "proj_game.toml"),
            (ProjectCategory.LIBRARY, "proj_library.toml"),
        ]

        ret: dict[ProjectCategory, list[ProjectData]] = {}
        for category, filename in category_files:
            path = os.path.join(proj_dir, filename)
            with open(path, "r", encoding="utf-8") as f:
                content = toml_load(f.read())

            entries = content[category.value]
            if not entries:
                raise ValueError(f"Project category '{category.value}' cannot be empty")

            parsed: list[ProjectData] = []
            for proj in entries:
                images = [
                    ProjectImage(
                        path=os.path.join(proj_dir, img["file"]),
                        desc=img.get("desc"),
                    )
                    for img in proj.get("images", [])
                ]
                parsed.append(
                    ProjectData(
                        category=category,
                        id=proj["id"],
                        name=proj["name"],
                        desc=proj["desc"],
                        lang=proj["lang"],
                        lic=proj.get("license"),
                        repo=proj.get("repo"),
                        website=proj.get("website"),
                        images=images,
                    )
                )
            ret[category] = parsed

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
        entries_path = os.path.join(gallery_dir, "entries.toml")

        with open(entries_path, "r", encoding="utf-8") as f:
            payload = toml_load(f.read())

        items: list[GalleryItem] = []
        for entry in payload["photo"]:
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
