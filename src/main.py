from argparse import ArgumentParser
from data import DataManager


def main():
    parser = ArgumentParser(
        prog="website-compiler",
        description="Thing for compiling the website",
    )
    parser.add_argument("-d", "--data", default="data")

    args = parser.parse_args()
    data_path = args.data

    m = DataManager(data_path)
    versions = m.load_version_file()
    for v in versions.entries:
        print(f"Ver: {v.title} {v.version}")

    projects = m.load_project_files()
    for project in projects:
        print(f"Project: {project.name} {project.image_path}")

    posts = m.load_post_files()
    for post in posts:
        print(f"Post: {post.title}")


if __name__ == "__main__":
    main()
