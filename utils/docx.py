import zipfile
from io import BytesIO
from typing import TypedDict

from defusedxml import ElementTree


class Article(TypedDict):
    main_para: str
    main_para_intro: str
    transitions: list[str]


def extract_articles_from_docx(docx_bytes: bytes) -> list[Article]:
    with (
        zipfile.ZipFile(BytesIO(docx_bytes)) as docx_zip,
        docx_zip.open("word/document.xml") as doc_xml_file,
    ):
        tree = ElementTree.parse(doc_xml_file)  # type: ignore[]
        root = tree.getroot()

    if root is None:
        raise ValueError("The document is empty or malformed.")

    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}

    articles: list[Article] = []
    prev_para = ""
    current_article: Article | None = None
    collecting_transitions = False

    for p in root.findall(".//w:body/w:p", ns):
        text = "".join(t.text or "" for t in p.findall(".//w:t", ns)).strip()

        # with this setup, if an article doesn't include "Transitions :" or
        # "Transitions", it will be skipped
        if text in {"Transitions :", "Transitions"}:
            current_article = Article(
                main_para=prev_para,
                main_para_intro=prev_para[:100] + "...",
                transitions=[],
            )
            collecting_transitions = True
        elif collecting_transitions and current_article is not None:
            current_article["transitions"].append(text)
        else:
            prev_para = text

        if p.find(".//w:pPr/w:pBdr", ns) is not None:
            if current_article is not None:
                articles.append(current_article)
            current_article = None

    if current_article is not None:
        articles.append(current_article)

    return articles
