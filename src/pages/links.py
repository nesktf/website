from server import BuildContext, HtmlContent, CopyFile
from data import LinkData

LINKS: list[LinkData] = [
    LinkData(url="https://vkguide.dev/", title="Vulkan Guide"),
    LinkData(url="https://cs.gettysburg.edu/~duncjo01/archive/", title="Icons and image patterns archive"),
    LinkData(url="https://touhou.kuukunen.net/", title="Touhou music player"),
    LinkData(url="https://doujinstyle.com/?p=tlmc", title="TLMC"),
    LinkData(url="https://learnjapanese.moe/", title="Learn japanese"),
    LinkData(url="https://rwbyrocks.github.io/higurashify/", title="Higurashifier"),
    LinkData(url="https://web.archive.org/web/20250109100654/http://anime.en.utf8art.com/", title="Anime AA archive (rip)"),
    LinkData(url="https://9front.org/", title="9front"),
    LinkData(url="https://www.myabandonware.com/", title="MyAbandonware"),
    LinkData(url="https://www.shadertoy.com/", title="ShaderToy"),
    LinkData(url="https://catbox.moe/", title="CatBox"),
    LinkData(url="https://count.getloli.com/", title="MoeCounter"),
]

FRENS: list[LinkData] = [
    LinkData(url="https://sakuyasite.neocities.org", title="Yumu"),
    LinkData(url="https://x.com/Sonico360Y", title="Falni"),
    LinkData(url="https://counting-stars.neocities.org/", title="Lau"),
    LinkData(url="https://touhou-argentina.itch.io/", title="Touhou Arg"),
    LinkData(url="https://th-rl-web.vercel.app/", title="Touhou RL"),
]

class LinkPage:
    filename: str
    route: str
    title: str
    links: list[LinkData]
    frens: list[LinkData]

    @classmethod
    def make_page(cls, route: str, title: str) -> "LinkPage":
        return LinkPage(route=route, title=title, links=LINKS, frens=FRENS)

    def __init__(self, route: str, title: str, links: list[LinkData], frens: list[LinkData]):
        self.filename = "index.html"
        self.route = route
        self.title = title
        self.links = links
        self.frens = frens

    def files(self) -> list[CopyFile]:
        return []

    def generate(self, ctx: BuildContext) -> HtmlContent:
        page_content = ctx.templates.render_template("templ_links",
                                                     links=self.links, frens=self.frens)
        return HtmlContent(
            route=self.route,
            content=ctx.templates.render_layout(
                main_content=page_content,
                title=self.title,
                page_name="links",
            ),
        )
