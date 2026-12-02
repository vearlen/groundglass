"""Pydantic models for external groundglass data."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ThemeColors(StrictModel):
    background: str = "#474747"
    text: str = "#f5f5f5"
    accent: str = "#ffffff"


class Theme(StrictModel):
    name: str = "default"
    font: str = "roboto"
    colors: ThemeColors


class Slideshow(StrictModel):
    autoplay_seconds: int = 4


class Footer(StrictModel):
    show_credit: bool = True


class Publish(StrictModel):
    strict: bool = False


class Image(StrictModel):
    sizes: list[int] = Field(default_factory=lambda: [400, 800, 1600, 2500])
    quality: int = 82
    max_edge: int = 2500


class Deploy(StrictModel):
    repo: str | None = None
    branch: str = "gh-pages"
    base_url: str = "/"
    cname: str | None = None


class GalleryMenuItem(StrictModel):
    type: Literal["gallery"]
    slug: str


class PageMenuItem(StrictModel):
    type: Literal["page"]
    page: str


class LinkMenuItem(StrictModel):
    type: Literal["link"]
    label: str
    url: str


MenuItem = GalleryMenuItem | PageMenuItem | LinkMenuItem


class Config(StrictModel):
    schema_version: int = 1
    title: str = "My Photography"
    tagline: str | None = None
    copyright: str | None = None
    favicon: str | None = None
    logo: str | None = None
    home_gallery: str
    menu: list[Annotated[MenuItem, Field(discriminator="type")]] = Field(default_factory=list)
    theme: Theme
    slideshow: Slideshow = Field(default_factory=Slideshow)
    footer: Footer = Field(default_factory=Footer)
    publish: Publish = Field(default_factory=Publish)
    originals_dir: str = "./originals"
    image: Image = Field(default_factory=Image)
    deploy: Deploy = Field(default_factory=Deploy)


class Photo(StrictModel):
    id: str
    file: str
    width: int
    height: int
    title: str = ""
    caption: str = ""
    alt: str = ""
    hidden: bool = False
    keywords: list[str] = Field(default_factory=list)


class Gallery(StrictModel):
    slug: str
    folder: str
    title: str
    description: str | None = None
    published: bool = False
    view: str
    cover: str | None = None
    photos: list[Photo] = Field(default_factory=list)


class AboutPage(StrictModel):
    title: str
    body: str = ""
    image: str | None = None
    image_alt: str = ""


class LinkItem(StrictModel):
    label: str
    url: str
    network: str | None = None
    in_sidebar: bool = False


class LinksPage(StrictModel):
    title: str
    intro: str = ""
    items: list[LinkItem] = Field(default_factory=list)


class ContactPage(StrictModel):
    title: str
    body: str = ""
    email: str = ""
