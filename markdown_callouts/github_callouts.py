from __future__ import annotations

import re
import xml.etree.ElementTree as etree
from typing import TYPE_CHECKING

from markdown import Markdown, util
from markdown.blockprocessors import BlockQuoteProcessor
from markdown.extensions import Extension

if TYPE_CHECKING:
    from markdown.blockparser import BlockParser


# Based on https://github.com/Python-Markdown/markdown/blob/4acb949256adc535d6e6cd84c4fb47db8dda2f46/markdown/blockprocessors.py#L277
class _GitHubCalloutsBlockProcessor(BlockQuoteProcessor):
    REGEX = re.compile(
        r"((?:^|\n) *(?:[^>].*)?(?:^|\n)) {0,3}> *\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\] *\n(?: *> *\n)*() *(?:> *[^\s\n]|[^\s\n>])",
        flags=re.IGNORECASE,
    )

    def __init__(self, parser: BlockParser, *, caution_class: str) -> None:
        super().__init__(parser)
        self.caution_class = caution_class

    def test(self, parent, block):
        return (
            bool(self.REGEX.search(block))
            and not self.parser.state.isstate("blockquote")
            and not util.nearing_recursion_limit()
        )

    def run(self, parent: etree.Element, blocks: list[str]) -> None:
        block = blocks.pop(0)
        m = self.REGEX.search(block)
        assert m

        before = block[: m.end(1)]
        block = "\n".join(self.clean(line) for line in block[m.end(3) :].split("\n"))
        self.parser.parseBlocks(parent, [before])
        kind = m[2]

        css_class = kind.lower()
        if css_class == "caution":
            css_class = self.caution_class
        admon = etree.SubElement(parent, "div", {"class": "admonition " + css_class})
        title = etree.SubElement(admon, "p", {"class": "admonition-title"})
        title.text = kind.title()

        self.parser.state.set("blockquote")
        self.parser.parseChunk(admon, block)
        self.parser.state.reset()


class GitHubCalloutsExtension(Extension):
    def __init__(self, **kwargs) -> None:
        self.config = {
            "caution_as_danger": [True, "Use the 'danger' CSS class for GitHub Caution alerts"],
        }
        super().__init__(**kwargs)

    def extendMarkdown(self, md: Markdown) -> None:
        parser = md.parser
        caution_class = "danger" if self.getConfig("caution_as_danger") else "caution"
        parser.blockprocessors.register(
            _GitHubCalloutsBlockProcessor(parser, caution_class=caution_class),
            "github-callouts",
            21.1,  # Right before blockquote
        )


makeExtension = GitHubCalloutsExtension  # noqa: N816
