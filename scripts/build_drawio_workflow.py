"""Create the editable, icon-led study workflow in diagrams.net format."""

import base64
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import requests
from PIL import Image

FIG = Path("paper/figures")
ASSETS = Path("data/interim/figure2_icons")
ICONS = [
    ("database", "9850812", "https://www.flaticon.com/free-icon/database_9850812"),
    (
        "neural-network",
        "8616587",
        "https://www.flaticon.com/free-icon/neural-network_8616587",
    ),
    (
        "data-analysis",
        "14254850",
        "https://www.flaticon.com/free-icon/data-analysis_14254850",
    ),
]
INK = "#243746"
BLUE = "#0072B2"
GREEN = "#00836C"
ORANGE = "#BC581D"


def counts():
    root = Path("outputs/public")
    d = pd.read_parquet(root / "sample.parquet")
    oa = pd.read_parquet(root / "openalex.parquet")
    d = d[~d.PMID.isin(oa.loc[oa.OpenAlex_Retracted.eq(True), "PMID"])]
    n = d.Corpus_Label.value_counts().to_dict() | d.Split.value_counts().to_dict()
    return {k: f"{v:,}" for k, v in n.items()} | {"first": d.Year.min(), "last": d.Year.max()}


def build():
    n = counts()
    ASSETS.mkdir(parents=True, exist_ok=True)
    assets = {}
    for name, number, page in ICONS:
        path = ASSETS / (name + ".png")
        if not path.exists():
            url = f"https://cdn-icons-png.flaticon.com/512/{int(number) // 1000}/{number}.png"
            response = requests.get(url, timeout=45)
            response.raise_for_status()
            path.write_bytes(response.content)
        with Image.open(path) as image:
            assert image.size == (512, 512)
        assets[name] = "data:image/png," + base64.b64encode(path.read_bytes()).decode(
            "ascii"
        )
    mxfile = ET.Element("mxfile", host="app.diagrams.net", type="device")
    page = ET.SubElement(
        mxfile, "diagram", name="BioContrastTM workflow", id="workflow"
    )
    model = ET.SubElement(
        page,
        "mxGraphModel",
        dx="1200",
        dy="1000",
        grid="1",
        gridSize="10",
        page="1",
        pageWidth="1000",
        pageHeight="850",
        math="1",
        background="#ffffff",
    )
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")
    counter = 0

    def cell(value, style, x, y, width, height):
        nonlocal counter
        counter += 1
        element = ET.SubElement(
            root,
            "mxCell",
            id=f"n{counter}",
            value=value,
            style=style,
            vertex="1",
            parent="1",
        )
        ET.SubElement(
            element,
            "mxGeometry",
            x=str(x),
            y=str(y),
            width=str(width),
            height=str(height),
            **{"as": "geometry"},
        )
        return element.get("id")

    def text(
        value, x, y, width, size=18, color=INK, bold=False, align="left", height=48
    ):
        size = max(size, 21)
        return cell(
            value,
            f"text;html=0;whiteSpace=wrap;overflow=hidden;align={align};verticalAlign=top;"
            f"fontFamily=Arial;fontSize={size};fontColor={color};fontStyle={1 if bold else 0};"
            "strokeColor=none;fillColor=none;spacing=0;",
            x,
            y,
            width,
            height,
        )

    def arrow(points, color=INK, dashed=False):
        nonlocal counter
        counter += 1
        edge = ET.SubElement(
            root,
            "mxCell",
            id=f"e{counter}",
            edge="1",
            parent="1",
            style=f"endArrow=block;endFill=1;strokeWidth=2;strokeColor={color};"
            f"dashed={1 if dashed else 0};rounded=1;",
        )
        geo = ET.SubElement(edge, "mxGeometry", relative="1", **{"as": "geometry"})
        for kind, (x, y) in [("sourcePoint", points[0]), ("targetPoint", points[-1])]:
            ET.SubElement(geo, "mxPoint", x=str(x), y=str(y), **{"as": kind})
        if len(points) > 2:
            arr = ET.SubElement(geo, "Array", **{"as": "points"})
            for x, y in points[1:-1]:
                ET.SubElement(arr, "mxPoint", x=str(x), y=str(y))

    def icon(name, x, y, size=72):
        return cell(
            "",
            f"shape=image;aspect=fixed;imageAspect=0;image={assets[name]};",
            x,
            y,
            size,
            size,
        )

    # Open composition with three icon anchors and one unboxed holdout lane.
    icon("database", 28, 32)
    text("Retrieve and match", 122, 34, 420, 24, bold=True)
    text(
        f"Europe PMC MED · {n['first']}–{n['last']}\nOpen-access, Scopus-indexed journal articles",
        122,
        72,
        530,
        18,
        height=62,
    )
    text("OpenAlex + NIH iCite", 715, 38, 245, 19, bold=True)
    text(
        "Bibliographic linkage and\narticle-level indicators",
        715,
        72,
        245,
        17,
        height=60,
    )
    text("Pharma only", 122, 164, 190, 21, BLUE, True)
    text(f"{n['Pharma']} articles", 122, 196, 190, 18)
    text("Natural only", 354, 164, 200, 21, ORANGE, True)
    text(f"{n['Natural']} articles", 354, 196, 200, 18)
    text("Bridge", 714, 164, 240, 21, GREEN, True)
    text(f"{n['Bridge']} articles · both searches", 714, 196, 260, 18)
    arrow([(370, 135), (370, 154)])
    arrow([(655, 104), (690, 104), (690, 178)], GREEN)
    arrow([(216, 238), (216, 268), (366, 268), (366, 304)], BLUE)
    arrow([(448, 238), (448, 268), (366, 268)], ORANGE)
    text("Fixed article split", 123, 314, 440, 22, bold=True)
    text(f"{n['train']} train  ·  {n['val']} validation  ·  {n['test']} test", 123, 350, 505, 18)
    text("Training and validation", 123, 418, 450, 22, bold=True)
    icon("neural-network", 28, 424)
    text(
        "Title + abstract → frozen vectors\nMeSH disease codes → training pairs\nContrastive head selected on validation",
        123,
        456,
        490,
        18,
        height=90,
    )
    arrow([(365, 382), (365, 410)], BLUE)
    text("Test papers", 656, 376, 200, 18, BLUE, True)
    arrow([(596, 365), (644, 365), (644, 593)], BLUE, True)
    text("Hold out from fitting", 714, 290, 260, 18, GREEN, True)
    text("Transform after selection", 714, 320, 260, 17, GREEN)
    arrow([(985, 238), (985, 582)], GREEN, True)
    arrow([(365, 555), (365, 588)], BLUE)
    icon("data-analysis", 28, 604)
    text("Assign topics and evaluate", 123, 602, 490, 24, bold=True)
    text(
        "Fitted UMAP + HDBSCAN → topic terms\nCoverage · coherence · corpus exclusivity",
        123,
        644,
        560,
        18,
        height=60,
    )
    arrow([(985, 593), (675, 593), (675, 626)], GREEN, True)
    text("Robustness and scientometric profiles", 123, 746, 760, 21, bold=True)
    text(
        "Matched topic counts · corpus-label control · lexical masking\nPubMedBERT sensitivity · citation and clinical indicators",
        123,
        783,
        790,
        18,
        height=64,
    )
    arrow([(365, 710), (365, 737)])
    ET.indent(mxfile)
    (FIG / "public_workflow.drawio").write_bytes(
        ET.tostring(mxfile, encoding="utf-8", xml_declaration=True)
    )
    credits = {
        "creator": "Freepik",
        "provider": "Flaticon",
        "license": "Flaticon Free License with attribution",
        "license_url": "https://media.flaticon.com/license/license.pdf",
        "assets": [
            {"name": name, "page": url, "id": number} for name, number, url in ICONS
        ],
        "attribution": "Icons designed by Freepik from Flaticon",
        "software": "draw.io / diagrams.net",
    }
    (FIG / "public_workflow_credits.json").write_text(
        json.dumps(credits, indent=2), encoding="utf8"
    )
    print(FIG / "public_workflow.drawio")


if __name__ == "__main__":
    build()
