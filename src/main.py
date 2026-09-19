import os
import re
from argparse import ArgumentParser
from typing import Optional
from compiler import compile_markdown
from markdown import Markdown
from datetime import date
from enum import Enum

from tomllib import loads as toml_load

from dataclasses import dataclass

class PostCategory(Enum):
    DEFAULT = 1

@dataclass
class PostData:
    created: date
    modified: date
    title: str
    subtitle: Optional[str]
    tags: list[string]
    slug: str
    contents: string
    category: PostCategory

class CompileContext:
    root_path: str

    def __init__(self, root_path: str):
        self.root_path = root_path

    def md_compile(self, path: str) -> str:
        with open(os.path.join(self.root_path, path), "r") as f:
            return compile_markdown(f.read())

class PostDiscoverer:
    HEADER_MATCH = re.compile(
        r'^\+\+\+([a-zA-Z0-9_\-\+]+)?\n(.*?)^\+\+\+',
        re.MULTILINE | re.DOTALL
    )
    root_path: str
    ctx: CompileContext

    def __init__(self, root_path: str):
        self.root_path = root_path
        self.ctx = CompileContext(self.root_path)

    def read_stream(self, path: str) -> Optional[PostData]:
        meta = {}
        def extract_header(match) -> str:
            meta = toml_load(match.group(2))
            return ""

        with open(os.path.join(self.root_path, path), "r") as f:
            c = f.read()
            content = self.HEADER_MATCH.sub(extract_header, c)
        print(meta)

        return None

    def discover(self) -> list[PostData]:
        ret = []
        return ret


def main():
    parser = ArgumentParser(
        prog='website-compiler',
        description='Thing for compiling the website',
    )
    parser.add_argument("-d", "--data", default="data")

    args = parser.parse_args()
    data_path = args.data

    d = PostDiscoverer("./")
    d.read_stream("index.md")

if __name__ == "__main__":
    main()
