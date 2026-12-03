import re

import bs4
import pytest
from markdown import Markdown

from markdown_callouts.callouts import CalloutsExtension
from markdown_callouts.github_callouts import GitHubCalloutsExtension

extension_styles = {
    "callouts": CalloutsExtension,
    "github": GitHubCalloutsExtension,
}


@pytest.mark.golden_test("callouts/**/*.yml", "github/**/*.yml", "all/**/*.yml")
def test_extension(request, golden):
    config = {k: golden[k] for k in ["strip_period"] if golden.get(k) is not None}
    extensions = [
        extension(**config)
        for key, extension in extension_styles.items()
        if f"{key}/" in request.node.name or "all/" in request.node.name
    ]
    md = Markdown(extensions=extensions)
    output = md.convert(golden["input"])
    soup = bs4.BeautifulSoup(output, features="html.parser")
    html = soup.prettify().rstrip("\n")
    html = re.sub(r"^( *)", r"\1\1", html, flags=re.MULTILINE)
    assert html == golden.out["output"]


@pytest.mark.parametrize(
    ("config", "caution_class"),
    [
        ({}, "danger"),
        ({"caution_as_danger": True}, "danger"),
        ({"caution_as_danger": False}, "caution"),
    ],
)
def test_github_caution_class(config, caution_class):
    md = Markdown(
        extensions=["github-callouts", "admonition"],
        extension_configs={"github-callouts": config},
    )
    html = md.convert(
        "> [!CAUTION]\n> Keep a separate copy.\n\n!!! Danger\n\n    This is a danger."
    )
    soup = bs4.BeautifulSoup(html, features="html.parser")
    assert [block["class"] for block in soup.select("div.admonition")] == [
        ["admonition", caution_class],
        ["admonition", "danger"],
    ]
    assert [title.get_text() for title in soup.select(".admonition-title")] == ["Caution", "Danger"]
