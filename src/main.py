from argparse import ArgumentParser
from data import DataLoader
from templ import TemplateRenderer


def main():
    parser = ArgumentParser(
        prog="website-compiler",
        description="Thing for compiling the website",
    )
    parser.add_argument("-d", "--datadir", default="data")

    args = parser.parse_args()
    data_path = args.datadir

    m = DataLoader(data_path)
    r = TemplateRenderer()
    # posts = m.load_post_files()
    # print(r.render_post("/blog/", posts[3]), "title")
    # versions = m.load_version_file()
    # print(r.render_meta(versions))
    # proj = m.load_project_files()
    # print(r.render_project(proj[0]))


if __name__ == "__main__":
    main()
