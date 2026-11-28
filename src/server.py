import hashlib
import os
import shutil
from dataclasses import dataclass
from typing import Optional, Protocol

from PIL import Image, ImageOps

from templ import TemplateRenderer


@dataclass
class CopyFile:
    path: str


@dataclass
class HtmlContent:
    route: str
    content: str


@dataclass
class ImageEntry:
    path: str
    url: str


class ImageStash:
    url_prefix: str
    stash_dir: str
    thumbs_prefix: str
    thumbs_dir: str
    images: dict[str, ImageEntry]
    thumbs: dict[str, ImageEntry]

    def __init__(
        self,
        output_root: str,
        url_prefix: str = "/image/stash",
        thumbs_prefix: str = "/thumbs",
    ):
        self.url_prefix = url_prefix
        self.stash_dir = os.path.join(output_root, url_prefix.lstrip("/"))
        self.thumbs_prefix = thumbs_prefix
        self.thumbs_dir = os.path.join(output_root, thumbs_prefix.lstrip("/"))
        self.images: dict[str, ImageEntry] = {}
        self.thumbs: dict[str, ImageEntry] = {}
        os.makedirs(self.stash_dir, exist_ok=True)
        os.makedirs(self.thumbs_dir, exist_ok=True)

    def _hash_file(self, path: str) -> str:
        digest = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def store(self, path: str) -> str:
        key = os.path.abspath(path)
        if key in self.images:
            return self.images[key].url

        hex_digest = self._hash_file(path)
        name = f"{hex_digest}{os.path.splitext(path)[1].lower()}"
        dest = os.path.join(self.stash_dir, name)
        if not os.path.exists(dest):
            shutil.copyfile(path, dest)

        url = f"{self.url_prefix}/{name}"
        self.images[key] = ImageEntry(path=path, url=url)
        return url

    def store_thumbnail(
        self, path: str, max_size: tuple[int, int] = (320, 320)
    ) -> str:
        key = os.path.abspath(path)
        if key in self.thumbs:
            return self.thumbs[key].url

        hex_digest = self._hash_file(path)
        name = f"{hex_digest}.webp"
        dest = os.path.join(self.thumbs_dir, name)
        if not os.path.exists(dest):
            with Image.open(path) as im:
                im = ImageOps.exif_transpose(im)
                im.thumbnail(max_size, Image.Resampling.LANCZOS)
                im.save(dest, format="WEBP", quality=82, method=4)

        url = f"{self.thumbs_prefix}/{name}"
        self.thumbs[key] = ImageEntry(path=path, url=url)
        return url


@dataclass
class BuildContext:
    templates: TemplateRenderer
    stash: ImageStash


class PageGenerator(Protocol):
    route: str
    filename: str

    def files(self) -> list[CopyFile]: ...

    def generate(self, ctx: BuildContext) -> HtmlContent: ...


def route_to_path(output_root: str, route: str, filename: str = "index.html") -> str:
    route = "/" + route.strip("/")
    if ".." in route.split("/"):
        raise ValueError(f"Unsafe route: {route}")
    if os.path.isabs(filename) or ".." in filename.split("/"):
        raise ValueError(f"Unsafe output filename: {filename}")
    if route == "/":
        return os.path.join(output_root, filename)
    return os.path.join(output_root, route.lstrip("/"), filename)


class ServerBuilder:
    generators: list[PageGenerator]
    template_dir: Optional[str]

    def __init__(self, template_dir: Optional[str] = None):
        self.generators: list[PageGenerator] = []
        self.template_dir = template_dir

    def add_generator(self, gen: PageGenerator) -> ServerBuilder:
        self.generators.append(gen)
        return self

    def build(self, output_path: str, static_dir: Optional[str] = None) -> None:
        if static_dir and os.path.isdir(static_dir):
            shutil.copytree(static_dir, output_path, dirs_exist_ok=True)

        ctx = BuildContext(
            templates=TemplateRenderer(template_dir=self.template_dir),
            stash=ImageStash(output_path),
        )

        plans: list[tuple[PageGenerator, str]] = []
        routes: dict[str, str] = {}
        for gen in self.generators:
            out_path = route_to_path(output_path, gen.route, gen.filename)
            if out_path in routes:
                raise ValueError(
                    f"Route collision: '{gen.route}' and "
                    f"'{routes[out_path]}' both write '{out_path}'"
                )
            routes[out_path] = gen.route
            plans.append((gen, out_path))

        for gen, out_path in plans:
            print(f"Writing route '{gen.route}'")
            content = gen.generate(ctx)
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(content.content)
            for file in gen.files():
                dest = os.path.join(
                    os.path.dirname(out_path), os.path.basename(file.path)
                )
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copyfile(file.path, dest)
