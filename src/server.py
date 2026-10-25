from templ import TemplateRenderer
from dataclasses import dataclass
from typing import Protocol


class PageGenerator(Protocol):
    def get_route(self) -> str: ...
    def get_files(self) -> list[CopyFile]: ...
    def generate(self, t: TemplateRenderer) -> HtmlContent: ...

@dataclass
class ImageEntry:
    path: str

class ImageStash:
    images: dict[str, ImageEntry]

    def __init__(self):
        self.images = {}

    def store(path: str):
    

class ServerBuilder:
    generators: list[PageGenerator]
    template_dir: Optional[str]

    def __init__(self, template_Dir: Optional[str] = None):
        self.generators = []

    def add_generator(self, gen: PageGenerator):
        self.generators.append(gen)
        return self
    

    def build(self, output_path: str):
        tr = TemplateRenderer(template_dir=self.template_dir)
        images = ImageStash()

        pages = {}
        for gen in generators:
            route = gen.get_route()
            print(f"Writting route '{route}'")
            files = gen.get_files()
            for path in files:
                if (is_image_file(path)):
                    images.store(path)

