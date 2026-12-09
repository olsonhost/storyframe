import os
import sys
import yaml
import re
import argparse
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.shared import Pt
try:
    import pypdf
    from pypdf import PdfWriter, PdfReader, Transformation
except ImportError:
    pypdf = None

# --- Model ---

@dataclass
class Metadata:
    id: str
    title: str
    series: str
    series_number: int
    series_label: str
    language: str
    author: str
    story_by: List[str]
    copyright_year: int
    copyright_holder: str
    publisher_imprint: str
    cover: Optional[str] = None
    next_book: Optional[Dict[str, Any]] = None

@dataclass
class Block:
    pass

@dataclass
class Paragraph(Block):
    text: str

@dataclass
class SceneBreak(Block):
    pass

@dataclass
class Intertitle(Block):
    text: str

@dataclass
class Subheading(Block):
    text: str

@dataclass
class Section:
    type: str  # PROLOGUE, CHAPTER, EPILOGUE, INTERTITLE_SECTION
    title: str
    subtitle: Optional[str] = None
    blocks: List[Block] = field(default_factory=list)

@dataclass
class Book:
    metadata: Metadata
    sections: List[Section]

# --- Parser ---

class BookParser:
    def __init__(self, md_content: str, metadata: Metadata):
        self.md_content = md_content
        self.metadata = metadata
        self.sections = []

    def parse(self) -> Book:
        # Remove HTML comments
        content = re.sub(r'<!--.*?-->', '', self.md_content, flags=re.DOTALL)
        
        lines = content.splitlines()
        current_section = None
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            if not line:
                i += 1
                continue
            
            # Check for unsupported headings
            if line.startswith("###"):
                print(f"Warning: Unsupported heading level: {line}", file=sys.stderr)
            
            # H1 Headers
            if line.startswith("# "):
                header_text = line[2:].strip()
                
                # Check for subtitle in next line(s)
                subtitle = None
                j = i + 1
                while j < len(lines) and not lines[j].strip():
                    j += 1
                if j < len(lines) and lines[j].strip().startswith("## "):
                    subtitle = lines[j].strip()[3:].strip()
                    i = j
                
                upper_header = header_text.upper()
                if upper_header == "PROLOGUE":
                    current_section = Section(type="PROLOGUE", title=header_text, subtitle=subtitle)
                    self.sections.append(current_section)
                elif upper_header == "EPILOGUE":
                    current_section = Section(type="EPILOGUE", title=header_text, subtitle=subtitle)
                    self.sections.append(current_section)
                elif upper_header.startswith("CHAPTER"):
                    current_section = Section(type="CHAPTER", title=header_text, subtitle=subtitle)
                    self.sections.append(current_section)
                else:
                    # Intertitle
                    intertitle = Intertitle(text=header_text)
                    if not current_section:
                         current_section = Section(type="INTERTITLE_SECTION", title="Front Matter")
                         self.sections.append(current_section)
                    current_section.blocks.append(intertitle)
            
            # Scene break
            elif line == "***":
                if current_section:
                    current_section.blocks.append(SceneBreak())
            
            # Subheading
            elif line.startswith("## "):
                text = line[3:].strip()
                if not current_section:
                     current_section = Section(type="INTERTITLE_SECTION", title="Intro")
                     self.sections.append(current_section)
                current_section.blocks.append(Subheading(text=text))
            
            # Paragraph
            else:
                # Accumulate paragraph
                text_parts = [line]
                j = i + 1
                while j < len(lines) and lines[j].strip() and not lines[j].strip().startswith("#") and lines[j].strip() != "***":
                    text_parts.append(lines[j].strip())
                    j += 1
                i = j - 1
                
                if not current_section:
                    current_section = Section(type="INTERTITLE_SECTION", title="Intro")
                    self.sections.append(current_section)
                
                current_section.blocks.append(Paragraph(text=" ".join(text_parts)))

            i += 1
        
        return Book(metadata=self.metadata, sections=self.sections)

# --- Renderer ---

class DocxRenderer:
    def __init__(self, book: Book):
        self.book = book
        self.document = Document()
        self._setup_styles()

    def _setup_styles(self):
        styles = self.document.styles
        
        def get_or_create_style(name, base_style='Normal', font_name='Times New Roman', font_size=12, bold=False, italic=False, alignment=None, space_before=0, space_after=0):
            try:
                style = styles[name]
                if style.type != WD_STYLE_TYPE.PARAGRAPH:
                    # If it exists but isn't a paragraph style, we have a problem.
                    # For this tool, we'll just try to use it anyway or rename it, 
                    # but let's just assume we can add a suffix if needed.
                    name = name + " (Pub)"
                    style = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            except KeyError:
                style = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            
            style.base_style = styles[base_style]
            font = style.font
            font.name = font_name
            font.size = Pt(font_size)
            font.bold = bold
            font.italic = italic
            
            pf = style.paragraph_format
            if alignment is not None:
                pf.alignment = alignment
            pf.space_before = Pt(space_before)
            pf.space_after = Pt(space_after)
            return style

        get_or_create_style('Manuscript Title', font_size=24, bold=True, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=24)
        get_or_create_style('Manuscript Series', font_size=16, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
        get_or_create_style('Manuscript Author', font_size=14, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=48)
        get_or_create_style('Manuscript Section', font_size=18, bold=True, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_before=24, space_after=12)
        get_or_create_style('Manuscript Chapter Title', font_size=16, italic=True, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=24)
        get_or_create_style('Manuscript Intertitle', font_size=14, bold=True, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_before=24, space_after=24)
        get_or_create_style('Manuscript Subheading', font_size=12, bold=True, alignment=WD_ALIGN_PARAGRAPH.LEFT, space_before=12, space_after=6)
        get_or_create_style('Manuscript Body', font_size=12, space_after=12)
        get_or_create_style('Manuscript Scene Break', font_size=12, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_before=12, space_after=12)
        get_or_create_style('Manuscript Copyright', font_size=10, space_after=6)

    def render(self, output_path: str):
        self._render_title_page()
        self._render_copyright_page()
        
        for section in self.book.sections:
            self.document.add_page_break()
            
            # Skip placeholder section titles for intertitle-only sections if they don't have a real title
            if section.type != "INTERTITLE_SECTION":
                self.document.add_paragraph(section.title.upper(), style='Manuscript Section')
                if section.subtitle:
                    self.document.add_paragraph(section.subtitle, style='Manuscript Chapter Title')
            
            for block in section.blocks:
                if isinstance(block, Paragraph):
                    self.document.add_paragraph(block.text, style='Manuscript Body')
                elif isinstance(block, SceneBreak):
                    self.document.add_paragraph("* * *", style='Manuscript Scene Break')
                elif isinstance(block, Intertitle):
                    self.document.add_paragraph(block.text.upper(), style='Manuscript Intertitle')
                elif isinstance(block, Subheading):
                    self.document.add_paragraph(block.text, style='Manuscript Subheading')
        
        if self.book.metadata.next_book:
            self._render_end_page()

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        self.document.save(output_path)

    def _render_title_page(self):
        meta = self.book.metadata
        self.document.add_paragraph(meta.series, style='Manuscript Series')
        self.document.add_paragraph(meta.title, style='Manuscript Title')
        
        series_info = f"{meta.series_label} / Book {self._number_to_word(meta.series_number)}"
        self.document.add_paragraph(series_info, style='Manuscript Series')
        
        self.document.add_paragraph(meta.author, style='Manuscript Author')

    def _render_copyright_page(self):
        self.document.add_page_break()
        meta = self.book.metadata
        self.document.add_paragraph(f"Copyright © {meta.copyright_year} by {meta.copyright_holder}", style='Manuscript Copyright')
        self.document.add_paragraph(f"Published by {meta.publisher_imprint}", style='Manuscript Copyright')
        
        if meta.story_by:
            story_text = "Story by " + ", ".join(meta.story_by)
            self.document.add_paragraph(story_text, style='Manuscript Copyright')

    def _render_end_page(self):
        self.document.add_page_break()
        next_b = self.book.metadata.next_book
        # Safely handle next_book which might be from YAML
        title = next_b.get('title', 'Next Book')
        s_num = next_b.get('series_number', '?')
        text = f"Continued in {self.book.metadata.series} Book {s_num}: {title}"
        p = self.document.add_paragraph(text, style='Manuscript Body')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def _number_to_word(self, n):
        words = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}
        return words.get(int(n), str(n))

class HtmlRenderer:
    def __init__(self, book: Book):
        self.book = book

    def render(self, output_path: str):
        meta = self.book.metadata
        html = [
            "<!DOCTYPE html>",
            f"<html lang='{meta.language}'>",
            "<head>",
            "<meta charset='utf-8'>",
            f"<title>{meta.title} - {meta.series}</title>",
            "<style>",
            "body { font-family: 'Times New Roman', serif; line-height: 1.6; max-width: 800px; margin: 40px auto; padding: 20px; color: #333; }",
            ".title-page { text-align: center; margin-bottom: 100px; }",
            ".title-page h1 { font-size: 32pt; font-weight: bold; margin-bottom: 10px; text-transform: none; }",
            ".title-page .series { font-size: 18pt; margin-bottom: 20px; }",
            ".title-page .author { font-size: 16pt; margin-top: 40px; }",
            ".copyright-page { margin-bottom: 50px; font-size: 10pt; border-top: 1px solid #eee; padding-top: 20px; }",
            "section { margin-top: 50px; border-top: 1px solid #eee; padding-top: 30px; }",
            "h1 { text-align: center; font-size: 24pt; margin-top: 50px; text-transform: uppercase; }",
            "h2 { text-align: center; font-size: 18pt; font-style: italic; margin-bottom: 30px; font-weight: normal; }",
            ".intertitle { text-align: center; font-size: 16pt; font-weight: bold; margin: 40px 0; text-transform: uppercase; }",
            ".subheading { text-align: left; font-size: 12pt; font-weight: bold; margin: 24px 0 12px 0; }",
            ".scene-break { text-align: center; margin: 30px 0; font-size: 18pt; }",
            "p { margin-bottom: 1.2em; }",
            ".end-page { text-align: center; margin-top: 100px; font-style: italic; border-top: 1px solid #eee; padding-top: 20px; }",
            "@media print {",
            "  body { max-width: none; margin: 0; padding: 0.5in; }",
            "  .title-page, section, .copyright-page, .end-page { page-break-after: always; }",
            "  section { border-top: none; }",
            "}",
            "</style>",
            "</head>",
            "<body>"
        ]

        # Title Page
        html.append("<div class='title-page'>")
        html.append(f"<div class='series'>{meta.series}</div>")
        html.append(f"<h1>{meta.title}</h1>")
        series_info = f"{meta.series_label} / Book {self._number_to_word(meta.series_number)}"
        html.append(f"<div class='series'>{series_info}</div>")
        html.append(f"<div class='author'>{meta.author}</div>")
        html.append("</div>")

        # Copyright Page
        html.append("<div class='copyright-page'>")
        html.append(f"<p>Copyright © {meta.copyright_year} by {meta.copyright_holder}</p>")
        html.append(f"<p>Published by {meta.publisher_imprint}</p>")
        if meta.story_by:
            html.append(f"<p>Story by {', '.join(meta.story_by)}</p>")
        html.append("</div>")

        # Sections
        for section in self.book.sections:
            html.append("<section>")
            if section.type != "INTERTITLE_SECTION":
                html.append(f"<h1>{section.title}</h1>")
                if section.subtitle:
                    html.append(f"<h2>{section.subtitle}</h2>")
            
            for block in section.blocks:
                if isinstance(block, Paragraph):
                    html.append(f"<p>{block.text}</p>")
                elif isinstance(block, SceneBreak):
                    html.append("<div class='scene-break'>* * *</div>")
                elif isinstance(block, Intertitle):
                    html.append(f"<div class='intertitle'>{block.text}</div>")
                elif isinstance(block, Subheading):
                    html.append(f"<div class='subheading'>{block.text}</div>")
            html.append("</section>")

        # End Page
        if meta.next_book:
            next_b = meta.next_book
            title = next_b.get('title', 'Next Book')
            s_num = next_b.get('series_number', '?')
            html.append("<div class='end-page'>")
            html.append(f"<p>Continued in {meta.series} Book {s_num}: {title}</p>")
            html.append("</div>")

        html.append("</body></html>")

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(html))

    def _number_to_word(self, n):
        words = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}
        return words.get(int(n), str(n))

class PdfRenderer:
    def __init__(self, html_path: str):
        self.html_path = html_path

    def render(self, output_path: str):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            abs_path = os.path.abspath(self.html_path)
            # Use file:/// for absolute paths, and handle Windows backslashes
            file_url = f"file:///{abs_path.replace(os.sep, '/')}"
            page.goto(file_url)
            page.pdf(path=output_path, format="A4", print_background=True,
                     margin={"top": "1in", "bottom": "1in", "left": "1in", "right": "1in"})
            browser.close()

class EpubRenderer:
    def __init__(self, book: Book):
        self.book = book

    def render(self, output_path: str):
        from ebooklib import epub
        meta = self.book.metadata
        epub_book = epub.EpubBook()

        # Set Metadata
        epub_book.set_identifier(meta.id)
        epub_book.set_title(meta.title)
        epub_book.set_language(meta.language)
        epub_book.add_author(meta.author)
        
        # Add Styles
        style = '''
            body { font-family: serif; margin: 5%; }
            h1 { text-align: center; text-transform: uppercase; margin-top: 2em; }
            h2 { text-align: center; font-style: italic; font-weight: normal; margin-bottom: 2em; }
            .intertitle { text-align: center; font-weight: bold; margin: 2em 0; text-transform: uppercase; }
            .subheading { text-align: left; font-weight: bold; margin: 1.5em 0 0.5em 0; }
            .scene-break { text-align: center; margin: 1.5em 0; }
            p { margin: 0; text-indent: 1.5em; margin-bottom: 0.5em; }
            p:first-of-type { text-indent: 0; }
            .copyright-page { font-size: 0.9em; }
            .title-page { text-align: center; margin-top: 3em; }
            .series { font-size: 1.2em; margin-bottom: 0.5em; }
            .author { font-size: 1.1em; margin-top: 2em; }
            .end-page { text-align: center; margin-top: 2em; font-style: italic; }
        '''
        nav_css = epub.EpubItem(uid="style_nav", file_name="style/nav.css", 
                                media_type="text/css", content=style)
        epub_book.add_item(nav_css)

        # Title Page
        title_page_content = f'''
            <div class="title-page">
                <div class="series">{meta.series}</div>
                <h1>{meta.title}</h1>
                <div class="series">{meta.series_label} / Book {self._number_to_word(meta.series_number)}</div>
                <div class="author">{meta.author}</div>
            </div>
        '''
        title_page = epub.EpubHtml(title='Title Page', file_name='title.xhtml', lang=meta.language)
        title_page.content = title_page_content
        title_page.add_item(nav_css)
        epub_book.add_item(title_page)

        # Copyright Page
        copy_content = f'''
            <div class="copyright-page">
                <p>Copyright © {meta.copyright_year} by {meta.copyright_holder}</p>
                <p>Published by {meta.publisher_imprint}</p>
        '''
        if meta.story_by:
            copy_content += f"<p>Story by {', '.join(meta.story_by)}</p>"
        copy_content += "</div>"
        
        copyright_page = epub.EpubHtml(title='Copyright', file_name='copyright.xhtml', lang=meta.language)
        copyright_page.content = copy_content
        copyright_page.add_item(nav_css)
        epub_book.add_item(copyright_page)

        # Handle Cover
        if meta.cover:
            try:
                with open(meta.cover, 'rb') as f:
                    epub_book.set_cover("cover.jpg", f.read())
            except Exception as e:
                print(f"Warning: Could not load cover image {meta.cover}: {e}", file=sys.stderr)

        # Create Chapter Items
        spine = [title_page, copyright_page]
        toc = []
        
        for i, section in enumerate(self.book.sections):
            chapter = epub.EpubHtml(title=section.title, 
                                   file_name=f'chap_{i:03d}.xhtml', lang=meta.language)
            
            html_parts = []
            if section.type != "INTERTITLE_SECTION":
                html_parts.append(f"<h1>{section.title}</h1>")
                if section.subtitle:
                    html_parts.append(f"<h2>{section.subtitle}</h2>")
            
            for block in section.blocks:
                if isinstance(block, Paragraph):
                    html_parts.append(f"<p>{block.text}</p>")
                elif isinstance(block, SceneBreak):
                    html_parts.append("<div class='scene-break'>* * *</div>")
                elif isinstance(block, Intertitle):
                    html_parts.append(f"<div class='intertitle'>{block.text}</div>")
                elif isinstance(block, Subheading):
                    html_parts.append(f"<div class='subheading'>{block.text}</div>")
            
            chapter.content = "".join(html_parts)
            chapter.add_item(nav_css)
            epub_book.add_item(chapter)
            spine.append(chapter)
            if section.type != "INTERTITLE_SECTION":
                toc.append(chapter)

        # End Page
        if meta.next_book:
            next_b = meta.next_book
            title = next_b.get('title', 'Next Book')
            s_num = next_b.get('series_number', '?')
            end_content = f"<div class='end-page'><p>Continued in {meta.series} Book {s_num}: {title}</p></div>"
            end_page = epub.EpubHtml(title='End', file_name='end.xhtml', lang=meta.language)
            end_page.content = end_content
            end_page.add_item(nav_css)
            epub_book.add_item(end_page)
            spine.append(end_page)

        # Finalize
        epub_book.toc = toc
        epub_book.add_item(epub.EpubNav())
        epub_book.add_item(epub.EpubNcx())
        epub_book.spine = spine
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        epub.write_epub(output_path, epub_book, {})

    def _number_to_word(self, n):
        words = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}
        return words.get(int(n), str(n))

# --- Main/CLI ---

def validate_metadata(data: Dict[str, Any], yaml_path: Path) -> Metadata:
    errors = []
    
    if data.get('schema_version') != 1:
        errors.append(f"Unsupported schema_version: {data.get('schema_version')}")
    
    required_fields = ['id', 'title', 'series', 'series_number']
    for field in required_fields:
        if not data.get(field):
            errors.append(f"Missing required field: {field}")
            
    credits = data.get('credits', {})
    author = credits.get('author')
    if not author:
        errors.append("Missing primary author in credits")
        
    copyright = data.get('copyright', {})
    year = copyright.get('year')
    holder = copyright.get('holder')
    if not year:
        errors.append("Missing copyright year")
    if not holder:
        errors.append("Missing copyright holder")
        
    cover = data.get('cover')
    if cover:
        # Resolve cover path relative to yaml file
        cover_path = yaml_path.parent / cover
        if not cover_path.exists():
             print(f"Warning: Cover image not found: {cover_path}", file=sys.stderr)
             cover = None
        else:
             cover = str(cover_path)
             
    if errors:
        print(f"Validation errors in {yaml_path}:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)
        
    return Metadata(
        id=data['id'],
        title=data['title'],
        series=data['series'],
        series_number=data['series_number'],
        series_label=data.get('series_label', ''),
        language=data.get('language', 'en-US'),
        author=author,
        story_by=credits.get('story_by', []),
        copyright_year=year,
        copyright_holder=holder,
        publisher_imprint=data.get('publisher', {}).get('imprint', holder),
        cover=cover,
        next_book=data.get('next_book')
    )


class BookletPdfRenderer:
    def __init__(self, input_pdf_path: str):
        self.input_pdf_path = input_pdf_path

    def render(self, output_path: str):
        if pypdf is None:
            print('Error: pypdf is not installed. Booklet generation failed.', file=sys.stderr)
            return

        reader = PdfReader(self.input_pdf_path)
        writer = PdfWriter()
        num_pages = len(reader.pages)
        booklet_pages = ((num_pages + 3) // 4) * 4
        first_page = reader.pages[0]
        orig_w = float(first_page.mediabox.width)
        orig_h = float(first_page.mediabox.height)
        new_w = orig_h
        new_h = orig_w
        scale = new_h / orig_h
        for s in range(1, (booklet_pages // 4) + 1):
            front_page = writer.add_blank_page(width=new_w, height=new_h)
            idx_left = booklet_pages - 2*(s-1) - 1
            idx_right = 1 + 2*(s-1) - 1
            self._add_page_to_layout(front_page, reader, idx_left, 0, scale, orig_w)
            self._add_page_to_layout(front_page, reader, idx_right, new_w/2, scale, orig_w)
            back_page = writer.add_blank_page(width=new_w, height=new_h)
            idx_left_b = 2 + 2*(s-1) - 1
            idx_right_b = booklet_pages - 1 - 2*(s-1) - 1
            self._add_page_to_layout(back_page, reader, idx_left_b, 0, scale, orig_w)
            self._add_page_to_layout(back_page, reader, idx_right_b, new_w/2, scale, orig_w)
        with open(output_path, 'wb') as f:
            writer.write(f)

    def _add_page_to_layout(self, target_page, reader, src_idx, x_offset, scale, orig_w):
        if src_idx < len(reader.pages):
            src_page = reader.pages[src_idx]
            op = Transformation().scale(scale).translate(tx=x_offset, ty=0)
            target_page.merge_transformed_page(src_page, op)

def main():
    parser = argparse.ArgumentParser(description="Lorelei Book Publication Tool")
    parser.add_argument("stem", help="Book stem (e.g. ep1) or path to .md file")
    parser.add_argument("--validate", action="store_true", help="Validate source without generating outputs")
    parser.add_argument("--force", action="store_true", help="Overwrite existing output")
    parser.add_argument("--output", help="Explicit output path (base name)")
    parser.add_argument("--format", default="all", help="Output format(s), comma-separated: docx,html,pdf,epub or 'all' (default: all)")
    
    args = parser.parse_args()
    
    try:
        md_path, yaml_path = resolve_paths(args.stem)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
        
    # Load YAML
    try:
        with open(yaml_path, 'r', encoding='utf-8') as f:
            meta_data = yaml.safe_load(f)
    except Exception as e:
        print(f"Error parsing YAML {yaml_path}: {e}", file=sys.stderr)
        sys.exit(1)
        
    metadata = validate_metadata(meta_data, yaml_path)
    
    # Load MD
    try:
        with open(md_path, 'r', encoding='utf-8') as f:
            md_content = f.read()
    except Exception as e:
        print(f"Error reading Markdown {md_path}: {e}", file=sys.stderr)
        sys.exit(1)
        
    if not md_content.strip():
        print(f"Error: Markdown source {md_path} is empty", file=sys.stderr)
        sys.exit(1)
        
    # Parse
    book_parser = BookParser(md_content, metadata)
    book = book_parser.parse()
    
    if not book.sections:
        print(f"Error: No recognizable literary content found in {md_path}", file=sys.stderr)
        sys.exit(1)
        
    if args.validate:
        print(f"Source {args.stem} validated successfully.")
        return

    # Determine output base
    stem = md_path.stem
    output_dir = os.path.join("text", "lorelei", "book", "build", "publish", "lorelei", stem)
    
    if args.output:
        output_base = Path(args.output).with_suffix('')
        output_dir = output_base.parent
        stem = output_base.name
    
    requested_formats = args.format.split(',')
    if 'all' in requested_formats:
        formats = ['docx', 'html', 'pdf', 'epub', 'booklet']
    else:
        formats = [f.strip().lower() for f in requested_formats]
        
    outputs = {}
    for fmt in formats:
        outputs[fmt] = os.path.join(output_dir, f"{stem}_booklet.pdf" if fmt == "booklet" else f"{stem}.{fmt}")
        
    for fmt, path in outputs.items():
        if os.path.exists(path) and not args.force:
            print(f"Error: Output file already exists: {path}. Use --force to overwrite.", file=sys.stderr)
            sys.exit(1)
            
    # Render DOCX
    if 'docx' in outputs:
        print(f"Generating DOCX: {outputs['docx']}")
        renderer = DocxRenderer(book)
        renderer.render(outputs['docx'])
        
    # Render HTML (required for PDF as well)
    if 'html' in outputs or 'pdf' in outputs:
        # Determine where to put HTML even if only PDF is requested
        html_path = outputs.get('html', os.path.join(output_dir, f"{stem}.html"))
        print(f"Generating HTML: {html_path}")
        html_renderer = HtmlRenderer(book)
        html_renderer.render(html_path)
        
        # Render PDF
        if 'pdf' in outputs:
            print(f"Generating PDF: {outputs['pdf']}")
            pdf_renderer = PdfRenderer(html_path)
            pdf_renderer.render(outputs['pdf'])
            
        # Cleanup HTML if it wasn't explicitly requested
        if 'html' not in outputs and os.path.exists(html_path):
            os.remove(html_path)
            
    # Render EPUB
    if 'epub' in outputs:
        print(f"Generating EPUB: {outputs['epub']}")
        epub_renderer = EpubRenderer(book)
        epub_renderer.render(outputs['epub'])
    
    if 'booklet' in outputs:
        pdf_path = outputs.get('pdf', os.path.join(output_dir, f'{stem}.pdf'))
        if not os.path.exists(pdf_path):
             html_path = outputs.get('html', os.path.join(output_dir, f'{stem}.html'))
             if not os.path.exists(html_path):
                  html_renderer = HtmlRenderer(book)
                  html_renderer.render(html_path)
             pdf_renderer = PdfRenderer(html_path)
             pdf_renderer.render(pdf_path)
        print(f"Generating Booklet PDF: {outputs.get('booklet')}")
        booklet_renderer = BookletPdfRenderer(pdf_path)
        booklet_renderer.render(outputs.get('booklet'))
        if 'pdf' not in outputs and os.path.exists(pdf_path):
            os.remove(pdf_path)
    
    print("Done.")

def resolve_paths(stem: str) -> tuple[Path, Path]:
    # Try as stem in default location
    base_dir = Path("text/lorelei/book")
    
    md_path = base_dir / f"{stem}.md"
    yaml_path = base_dir / f"{stem}.yaml"
    
    if md_path.exists() and yaml_path.exists():
        return md_path, yaml_path
        
    # Try as explicit path
    p = Path(stem)
    if p.suffix == '.md':
        md_path = p
        yaml_path = p.with_suffix('.yaml')
    elif p.suffix == '.yaml':
        yaml_path = p
        md_path = p.with_suffix('.md')
    else:
        # Check if stem is just filename without extension in current dir? 
        # No, stick to stem in default dir or explicit path.
        pass
        
    if md_path.exists() and yaml_path.exists():
        return md_path, yaml_path
        
    raise FileNotFoundError(f"Could not resolve book source for '{stem}'. Checked {base_dir} and explicit paths.")

if __name__ == "__main__":
    main()
