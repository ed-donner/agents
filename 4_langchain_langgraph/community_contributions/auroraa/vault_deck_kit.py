"""Autobiography Publishing house-style deck builder (no classes).

Colors sampled from the Canva "White Red and Black Simple Professional
Minimalist Pitch Deck" template.
"""

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

OFF_WHITE = RGBColor(0xFA, 0xFA, 0xFA)   # slide background
BLACK = RGBColor(0x00, 0x00, 0x00)       # headings and body text
CORAL = RGBColor(0xFF, 0x52, 0x46)       # accent rule, bullets, numbers
BLUSH = RGBColor(0xFF, 0xC0, 0xC0)       # soft accent shape
GRAY = RGBColor(0x48, 0x48, 0x48)        # subtitles, footer, sources
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Arial"
WIDTH, HEIGHT = Inches(13.333), Inches(7.5)


def _background(slide, color=OFF_WHITE):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _text(slide, left, top, width, height, text, size, color, bold=False):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    run = frame.paragraphs[0].add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return frame


def _accent_rule(slide, left, top):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, Inches(0.9), Inches(0.07))
    bar.fill.solid()
    bar.fill.fore_color.rgb = CORAL
    bar.line.fill.background()


def _footer(slide, number, company):
    _text(slide, Inches(0.8), Inches(6.85), Inches(8), Inches(0.4), company, 10, GRAY)
    _text(slide, Inches(12.0), Inches(6.85), Inches(0.6), Inches(0.4), str(number), 10, CORAL, bold=True)


def _title_slide(prs, title, subtitle, company):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _background(slide)
    circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(8.6), Inches(0.9), Inches(6.2), Inches(6.2))
    circle.fill.solid()
    circle.fill.fore_color.rgb = BLUSH
    circle.line.fill.background()
    circle.shadow.inherit = False
    _text(slide, Inches(0.8), Inches(2.3), Inches(8), Inches(1.6), title, 48, BLACK, bold=True)
    _accent_rule(slide, Inches(0.85), Inches(4.0))
    _text(slide, Inches(0.8), Inches(4.25), Inches(7.5), Inches(0.6), subtitle, 18, GRAY)
    # _text(slide, Inches(0.8), Inches(4.8), Inches(7.5), Inches(0.5), company.upper(), 11, GRAY)


def _content_slide(prs, number, heading, bullets, source, company):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _background(slide)
    _text(slide, Inches(0.8), Inches(0.7), Inches(11.5), Inches(1.0), heading, 32, BLACK, bold=True)
    _accent_rule(slide, Inches(0.85), Inches(1.65))

    frame = slide.shapes.add_textbox(Inches(0.8), Inches(2.1), Inches(11.5), Inches(4.2)).text_frame
    frame.word_wrap = True
    for i, bullet in enumerate(bullets):
        para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        para.space_after = Pt(14)
        marker = para.add_run()
        marker.text = "—  "
        marker.font.name = FONT
        marker.font.size = Pt(20)
        marker.font.color.rgb = CORAL
        marker.font.bold = True
        body = para.add_run()
        body.text = bullet
        body.font.name = FONT
        body.font.size = Pt(20)
        body.font.color.rgb = BLACK

    if source:
        _text(slide, Inches(0.8), Inches(6.35), Inches(11.5), Inches(0.4), "Source: " + source, 10, GRAY)
    _footer(slide, number, company)


def _closing_slide(prs, number, recommendation, company):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _background(slide, BLACK)
    _text(slide, Inches(0.8), Inches(1.6), Inches(6), Inches(0.6), "Recommendation", 16, CORAL, bold=True)
    _text(slide, Inches(0.8), Inches(2.3), Inches(11.5), Inches(3.0), recommendation, 34, WHITE, bold=True)
    _text(slide, Inches(0.8), Inches(6.85), Inches(8), Inches(0.4), company, 10, GRAY)
    _text(slide, Inches(12.0), Inches(6.85), Inches(0.6), Inches(0.4), str(number), 10, CORAL, bold=True)


def build_deck(title, subtitle, slides, recommendation, path,
               company="Autobiography Publishing"):
    """Build a title slide, one slide per entry in `slides`, and a closing
    recommendation slide. Each entry in `slides` is a dict with
    "heading" (str), "bullets" (list[str]) and optional "source" (str)."""
    prs = Presentation()
    prs.slide_width, prs.slide_height = WIDTH, HEIGHT

    _title_slide(prs, title, subtitle, company)
    for number, item in enumerate(slides, start=2):
        _content_slide(prs, number, item["heading"], item["bullets"],
                       item.get("source", ""), company)
    _closing_slide(prs, len(slides) + 2, recommendation, company)

    prs.save(path)
    return path
