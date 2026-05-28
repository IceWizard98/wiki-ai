import os
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET

_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
ET.register_namespace("", _NS)


class XmlSitemapWriter:
    def __init__(self, sitemap_path: Path, base_url: str) -> None:
        self._path = sitemap_path
        self._base_url = base_url.rstrip("/")
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._write_empty()

    def _write_empty(self) -> None:
        root = ET.Element(f"{{{_NS}}}urlset")
        self._atomic_write(root)

    def _load(self) -> ET.Element:
        if not self._path.exists():
            return ET.Element(f"{{{_NS}}}urlset")
        tree = ET.parse(self._path)
        return tree.getroot()

    def _atomic_write(self, root: ET.Element) -> None:
        tree = ET.ElementTree(root)
        ET.indent(tree, space="  ")
        tmp = self._path.with_suffix(".tmp")
        tree.write(tmp, encoding="utf-8", xml_declaration=True)
        os.replace(tmp, self._path)

    def _loc(self, slug: str) -> str:
        return f"{self._base_url}/wiki/{slug}"

    def add(self, slug: str, title: str, last_mod: datetime) -> None:
        root = self._load()
        loc = self._loc(slug)

        # Rimuovi eventuale entry esistente per lo stesso slug
        for url in root.findall(f"{{{_NS}}}url"):
            loc_el = url.find(f"{{{_NS}}}loc")
            if loc_el is not None and loc_el.text == loc:
                root.remove(url)
                break

        url_el = ET.SubElement(root, f"{{{_NS}}}url")
        ET.SubElement(url_el, f"{{{_NS}}}loc").text = loc
        ET.SubElement(url_el, f"{{{_NS}}}lastmod").text = last_mod.date().isoformat()
        ET.SubElement(url_el, f"{{{_NS}}}changefreq").text = "monthly"
        ET.SubElement(url_el, f"{{{_NS}}}priority").text = "0.8"

        self._atomic_write(root)

    def remove(self, slug: str) -> None:
        root = self._load()
        loc = self._loc(slug)
        for url in root.findall(f"{{{_NS}}}url"):
            loc_el = url.find(f"{{{_NS}}}loc")
            if loc_el is not None and loc_el.text == loc:
                root.remove(url)
                break
        self._atomic_write(root)
