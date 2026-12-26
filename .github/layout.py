"""Compose the generated cards for desktop and mobile without rasterizing them."""
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)
folder = Path("profile")
stats, languages, trophies = [
    ET.parse(folder / f"{name}.svg").getroot()
    for name in ("stats", "top-langs", "trophy")
]
for node in languages.iter():
    for attr in ("id", "aria-labelledby"):
        if node.get(attr) in ("titleId", "descId"):
            node.set(attr, "languages-" + node.get(attr))

palette = """
.header { fill: #3155ab }
.stat, .lang-name, .rank-text { fill: #34445d }
.icon { fill: #007b78 }
.rank-circle, .rank-circle-rim { stroke: #14857c }
text[fill="#000"] { fill: #243950 }
text[fill="#666"] { fill: #47566a }
@media (prefers-color-scheme: dark) {
  .header { fill: #9bbcff }
  .stat, .lang-name, .rank-text { fill: #d8e3f5 }
  .icon { fill: #7ce9d0 }
  .rank-circle, .rank-circle-rim { stroke: #67e2c6 }
  text[fill="#000"] { fill: #e1ebff }
  text[fill="#666"] { fill: #bbcae3 }
  rect[stroke="#e1e4e8"] { stroke: #374663 }
}
"""


def place(parent, source, x, y, width):
    node = deepcopy(source)
    height = round(width * float(node.get("height")) / float(node.get("width")))
    node.attrib.update(x=str(x), y=str(y), width=str(width), height=str(height))
    parent.append(node)
    return height


def compose(mobile):
    width = 420 if mobile else 860
    root = ET.Element("svg", width=str(width))
    # The upstream SVG includes extra trophies outside its visible viewBox.
    featured = list(trophies)[:6]
    if mobile:
        y = place(root, stats, 0, 0, width)
        y += place(root, languages, 25, y, 370)
        rows = [featured[:3], featured[3:]]
    else:
        lang_height = place(root, languages, 520, 0, 340)
        stats_height = round(520 * int(stats.get("height")) / int(stats.get("width")))
        y = max(lang_height, stats_height)
        place(root, stats, 0, (y - stats_height) // 2, 520)
        rows = [featured]

    size, gap = (134, 9) if mobile else (130, 16)
    assert all(len(row) * (size + gap) - gap <= width for row in rows)
    for row in rows:
        if not row:
            continue
        x = (width - len(row) * (size + gap) + gap) // 2
        for trophy in row:
            place(root, trophy, x, y, size)
            x += size + gap
        y += size + gap

    ET.SubElement(root, "style").text = palette
    root.attrib.update(height=str(y), viewBox=f"0 0 {width} {y}")
    filename = "overview-mobile.svg" if mobile else "overview.svg"
    (folder / filename).write_text(ET.tostring(root, encoding="unicode"), encoding="utf-8")


compose(False)
compose(True)
