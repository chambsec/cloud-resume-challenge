"""Generates chris-chambers-resume.pdf.

Rebuilds the resume PDF from structured content below, replicating the
existing visual design (ReportLab canvas, red-accent section rules, red
bullet squares, bordered skill-tag pills) while enforcing:
  - double (2.0x) line spacing for summary, bullets, project descriptions,
    and skills text; headings, names, and the contact line keep their own
    (tighter) spacing
  - no overlap between project descriptions and their tag pills
  - minimum 9.5pt font size everywhere
  - 0.75in margins
  - 14pt above / 6pt below each section heading
  - at least 12pt between entries (jobs and projects)
  - page breaks only between sections/entries, never mid-entry
  - a footer (chamb.dev | github.com/chambsec | linkedin.com/in/chambsec)
    and "Page X of Y" on every page

Uses a two-pass render: the first pass runs the full layout against a
throwaway buffer purely to count total pages, then the second pass renders
the real file now that "Page X of Y" can be stamped on every page.
"""

import io

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase.pdfmetrics import stringWidth

PAGE_W, PAGE_H = letter  # 612 x 792
MARGIN = 54.0  # 0.75in
CONTENT_W = PAGE_W - 2 * MARGIN

HEADING_LINE_SPACING = 1.35  # headings, names, titles, meta lines, contact line
BODY_LINE_SPACING = 2.0  # summary, bullets, project descriptions, skills text

TEXT = (0x1F / 255, 0x23 / 255, 0x28 / 255)
MUTED = (0x63 / 255, 0x6C / 255, 0x76 / 255)
DIM = (0x81 / 255, 0x8B / 255, 0x98 / 255)
RED = (0xC8 / 255, 0x39 / 255, 0x1D / 255)
BORDER = (0xD0 / 255, 0xD7 / 255, 0xDE / 255)
WHITE = (1, 1, 1)

FONT = "Helvetica"
FONT_B = "Helvetica-Bold"

NAME_SIZE = 22
SUBTITLE_SIZE = 9.5
SECTION_HEADER_SIZE = 10
JOB_TITLE_SIZE = 11
META_SIZE = 9.5
BODY_SIZE = 9.5
PROJECT_NAME_SIZE = 11
TAG_SIZE = 9.5
EDU_DEGREE_SIZE = 11
CERT_NAME_SIZE = 11
SKILL_LABEL_SIZE = 9.5
FOOTER_SIZE = 9.5

SECTION_GAP_BEFORE = 14
SECTION_GAP_AFTER = 6
BULLET_GAP = 8
ENTRY_GAP = 12
PROJECT_DESC_TAGS_GAP = 8
BULLET_INDENT = 14
BULLET_SQUARE = 4

# Reserved strip at the bottom of every page for the divider + footer line +
# page-number line, kept clear of the main content margin.
FOOTER_BLOCK_H = 40

OUT_PATH = "chris-chambers-resume.pdf"


def wrap_text(text, font, size, max_width):
    words = text.split(" ")
    lines = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if stringWidth(trial, font, size) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def pdf_y(top_down_y):
    return PAGE_H - top_down_y


def draw_footer(c, page_num, total_pages):
    """Draws the divider, footer links, and page number for the page that is
    about to be finalized. Operates in absolute page coordinates, independent
    of wherever the Flow cursor ended up."""
    zone_top = PAGE_H - MARGIN - FOOTER_BLOCK_H
    line_y = zone_top + 10
    c.setStrokeColorRGB(*BORDER)
    c.setLineWidth(0.5)
    c.line(MARGIN, pdf_y(line_y), PAGE_W - MARGIN, pdf_y(line_y))

    footer_text = "chamb.dev  |  github.com/chambsec  |  linkedin.com/in/chambsec"
    text_y = line_y + 14
    total_w = stringWidth(footer_text, FONT, FOOTER_SIZE)
    fx = (PAGE_W - total_w) / 2
    c.setFont(FONT, FOOTER_SIZE)
    c.setFillColorRGB(*MUTED)
    c.drawString(fx, pdf_y(text_y + FOOTER_SIZE * 0.78), footer_text)

    footer_links = [
        ("chamb.dev", "https://chamb.dev"),
        ("github.com/chambsec", "https://github.com/chambsec"),
        ("linkedin.com/in/chambsec", "https://linkedin.com/in/chambsec"),
    ]
    sep = "  |  "
    cx = fx
    for i, (label, url) in enumerate(footer_links):
        w = stringWidth(label, FONT, FOOTER_SIZE)
        c.linkURL(
            url,
            (cx, pdf_y(text_y + 2), cx + w, pdf_y(text_y - FOOTER_SIZE)),
            relative=0,
            thickness=0,
        )
        cx += w
        if i < len(footer_links) - 1:
            cx += stringWidth(sep, FONT, FOOTER_SIZE)

    page_label = f"Page {page_num} of {total_pages}"
    page_y = text_y + 14
    pw = stringWidth(page_label, FONT, FOOTER_SIZE)
    px = (PAGE_W - pw) / 2
    c.setFont(FONT, FOOTER_SIZE)
    c.setFillColorRGB(*DIM)
    c.drawString(px, pdf_y(page_y + FOOTER_SIZE * 0.78), page_label)


class Flow:
    def __init__(self, c, total_pages):
        self.c = c
        self.total_pages = total_pages  # None during the counting pass
        self.y = MARGIN  # distance-from-top cursor, top-down
        self.page_has_content = False
        self.page_num = 1
        self.bottom_limit = PAGE_H - MARGIN - FOOTER_BLOCK_H

    def pdf_y(self, top_down_y):
        return PAGE_H - top_down_y

    def new_page(self):
        draw_footer(self.c, self.page_num, self.total_pages or self.page_num)
        self.c.showPage()
        self.page_num += 1
        self.y = MARGIN
        self.page_has_content = False

    def finish(self):
        draw_footer(self.c, self.page_num, self.total_pages or self.page_num)

    def ensure_room(self, height):
        if self.y + height > self.bottom_limit and self.page_has_content:
            self.new_page()

    def draw_text(self, x, size, text, font=FONT, color=TEXT):
        self.c.setFont(font, size)
        self.c.setFillColorRGB(*color)
        self.c.drawString(x, self.pdf_y(self.y + size * 0.78), text)

    def draw_text_right(self, right_x, size, text, font=FONT, color=TEXT):
        self.c.setFont(font, size)
        self.c.setFillColorRGB(*color)
        w = stringWidth(text, font, size)
        self.c.drawString(right_x - w, self.pdf_y(self.y + size * 0.78), text)

    def link(self, x0, y0_top_down, x1, y1_top_down, url):
        self.c.linkURL(
            url,
            (x0, self.pdf_y(y1_top_down), x1, self.pdf_y(y0_top_down)),
            relative=0,
            thickness=0,
        )

    def hline(self, color, width=0.75):
        self.c.setStrokeColorRGB(*color)
        self.c.setLineWidth(width)
        py = self.pdf_y(self.y)
        self.c.line(MARGIN, py, PAGE_W - MARGIN, py)


def entry_total_height(bullets_wrapped):
    h = JOB_TITLE_SIZE * HEADING_LINE_SPACING  # title/date row
    h += META_SIZE * HEADING_LINE_SPACING  # org row
    for lines in bullets_wrapped:
        h += len(lines) * BODY_SIZE * BODY_LINE_SPACING
        h += BULLET_GAP
    if bullets_wrapped:
        h -= BULLET_GAP  # no trailing gap after last bullet
    return h


def project_total_height(desc_lines, tag_rows):
    h = PROJECT_NAME_SIZE * HEADING_LINE_SPACING  # name/link row
    h += len(desc_lines) * BODY_SIZE * BODY_LINE_SPACING
    h += PROJECT_DESC_TAGS_GAP
    h += tag_rows * (TAG_SIZE + 7) + max(0, tag_rows - 1) * 4
    return h


def edu_total_height(detail_present):
    h = EDU_DEGREE_SIZE * HEADING_LINE_SPACING
    h += META_SIZE * HEADING_LINE_SPACING
    if detail_present:
        h += META_SIZE * HEADING_LINE_SPACING
    return h


def cert_total_height():
    return CERT_NAME_SIZE * HEADING_LINE_SPACING + META_SIZE * HEADING_LINE_SPACING


def render(total_pages, dest):
    """Runs the full resume layout. `dest` is a filename or file-like object.
    `total_pages` is None for the counting pass (page numbers are not yet
    known); returns the number of pages actually produced."""
    c = canvas.Canvas(dest, pagesize=letter)
    c.setTitle("Chris Chambers Resume")
    c.setAuthor("Chris Chambers")
    f = Flow(c, total_pages)

    # ---- Header ----
    f.draw_text(MARGIN, NAME_SIZE, "Chris Chambers", font=FONT_B, color=TEXT)
    f.y += NAME_SIZE * 1.15
    f.draw_text(
        MARGIN,
        SUBTITLE_SIZE,
        "Cloud Security Engineer  |  R.T.(R) ARRT  |  M.S. Cybersecurity",
        color=MUTED,
    )
    f.y += SUBTITLE_SIZE * 1.4
    contact = "chambersjamar@gmail.com  |  chamb.dev  |  linkedin.com/in/chambsec  |  github.com/chambsec"
    f.draw_text(MARGIN, SUBTITLE_SIZE, contact, color=RED)

    parts = [
        ("chambersjamar@gmail.com", "mailto:chambersjamar@gmail.com"),
        ("chamb.dev", "https://chamb.dev"),
        ("linkedin.com/in/chambsec", "https://linkedin.com/in/chambsec"),
        ("github.com/chambsec", "https://github.com/chambsec"),
    ]
    cx = MARGIN
    sep = "  |  "
    for i, (label, url) in enumerate(parts):
        w = stringWidth(label, FONT, SUBTITLE_SIZE)
        f.link(cx, f.y - SUBTITLE_SIZE, cx + w, f.y + 2, url)
        cx += w
        if i < len(parts) - 1:
            cx += stringWidth(sep, FONT, SUBTITLE_SIZE)

    f.y += SUBTITLE_SIZE * 1.6
    f.hline(TEXT, 1.5)
    f.y += SECTION_GAP_BEFORE
    f.page_has_content = True

    def section_heading(title, first_block_h=0):
        heading_h = SECTION_HEADER_SIZE * 1.1 + SECTION_GAP_AFTER
        f.ensure_room(heading_h + first_block_h)
        f.draw_text(MARGIN, SECTION_HEADER_SIZE, title, font=FONT_B, color=RED)
        f.y += SECTION_HEADER_SIZE * 1.1
        f.hline(RED, 0.75)
        f.y += SECTION_GAP_AFTER
        f.page_has_content = True

    def job_entry(title, dates, org, bullets):
        wrapped = [wrap_text(b, FONT, BODY_SIZE, CONTENT_W - BULLET_INDENT) for b in bullets]
        h = entry_total_height(wrapped)
        f.ensure_room(h)
        f.draw_text(MARGIN, JOB_TITLE_SIZE, title, font=FONT_B, color=TEXT)
        f.draw_text_right(PAGE_W - MARGIN, META_SIZE, dates, color=MUTED)
        f.y += JOB_TITLE_SIZE * HEADING_LINE_SPACING
        f.draw_text(MARGIN, META_SIZE, org, color=TEXT)
        f.y += META_SIZE * HEADING_LINE_SPACING
        for i, lines in enumerate(wrapped):
            for j, line in enumerate(lines):
                f.draw_text(MARGIN + BULLET_INDENT, BODY_SIZE, line, color=MUTED)
                if j == 0:
                    sq_y_top = f.y + (BODY_SIZE - BULLET_SQUARE) / 2
                    c.setFillColorRGB(*RED)
                    c.rect(
                        MARGIN + 2,
                        f.pdf_y(sq_y_top + BULLET_SQUARE),
                        BULLET_SQUARE,
                        BULLET_SQUARE,
                        fill=1,
                        stroke=0,
                    )
                f.y += BODY_SIZE * BODY_LINE_SPACING
            if i < len(wrapped) - 1:
                f.y += BULLET_GAP
        f.y += ENTRY_GAP

    def project_entry(name, link_label, link_url, desc, tags):
        desc_lines = wrap_text(desc, FONT, BODY_SIZE, CONTENT_W)
        rows = []
        row = []
        row_w = 0
        pad_x = 7
        gap = 5
        for tag in tags:
            tw = stringWidth(tag, FONT, TAG_SIZE) + 2 * pad_x
            if row and row_w + gap + tw > CONTENT_W:
                rows.append(row)
                row = []
                row_w = 0
            row.append((tag, tw))
            row_w += (gap if row_w else 0) + tw
        if row:
            rows.append(row)

        h = project_total_height(desc_lines, len(rows))
        f.ensure_room(h)

        f.draw_text(MARGIN, PROJECT_NAME_SIZE, name, font=FONT_B, color=TEXT)
        name_w = stringWidth(name, FONT_B, PROJECT_NAME_SIZE)
        link_x = MARGIN + name_w + 10
        f.draw_text(link_x, SUBTITLE_SIZE, link_label, color=RED)
        link_w = stringWidth(link_label, FONT, SUBTITLE_SIZE)
        f.link(link_x, f.y - SUBTITLE_SIZE, link_x + link_w, f.y + 2, link_url)
        f.y += PROJECT_NAME_SIZE * HEADING_LINE_SPACING

        for line in desc_lines:
            f.draw_text(MARGIN, BODY_SIZE, line, color=MUTED)
            f.y += BODY_SIZE * BODY_LINE_SPACING

        f.y += PROJECT_DESC_TAGS_GAP

        pill_h = TAG_SIZE + 7
        for row in rows:
            x = MARGIN
            for tag, tw in row:
                c.setFillColorRGB(*WHITE)
                c.setStrokeColorRGB(*BORDER)
                c.setLineWidth(0.5)
                c.roundRect(
                    x,
                    f.pdf_y(f.y + pill_h),
                    tw,
                    pill_h,
                    2,
                    fill=1,
                    stroke=1,
                )
                c.setFont(FONT, TAG_SIZE)
                c.setFillColorRGB(*MUTED)
                c.drawString(x + pad_x, f.pdf_y(f.y + pill_h - (pill_h - TAG_SIZE * 0.72)), tag)
                x += tw + gap
            f.y += pill_h + 4
        f.y += ENTRY_GAP - 4

    def edu_entry(degree, year, school, detail=None):
        h = edu_total_height(detail is not None)
        f.ensure_room(h + 8)
        f.draw_text(MARGIN, EDU_DEGREE_SIZE, degree, font=FONT_B, color=TEXT)
        f.draw_text_right(PAGE_W - MARGIN, META_SIZE, year, color=MUTED)
        f.y += EDU_DEGREE_SIZE * HEADING_LINE_SPACING
        f.draw_text(MARGIN, META_SIZE, school, color=MUTED)
        f.y += META_SIZE * HEADING_LINE_SPACING
        if detail:
            f.draw_text(MARGIN, META_SIZE, detail, color=DIM)
            f.y += META_SIZE * HEADING_LINE_SPACING
        f.y += 8

    def cert_entry(name, status, status_color, org):
        h = cert_total_height()
        f.ensure_room(h + 6)
        f.draw_text(MARGIN, CERT_NAME_SIZE, name, font=FONT_B, color=TEXT)
        status_x = MARGIN + stringWidth(name, FONT_B, CERT_NAME_SIZE) + 10
        f.draw_text(status_x, META_SIZE, status, color=status_color)
        f.draw_text_right(PAGE_W - MARGIN, META_SIZE, org, color=MUTED)
        f.y += CERT_NAME_SIZE * HEADING_LINE_SPACING
        f.y += 6

    # ---- Summary ----
    summary = (
        "Cybersecurity professional with 10+ years in healthcare technology and regulated environments. "
        "Combines GRC principles and compliance frameworks (HIPAA, NIST 800-53, ISO 27001) with hands-on AWS "
        "cloud infrastructure, automation, and security engineering. Clinical background across radiology, "
        "MRI, CT, and emergency departments informs a practitioner-level understanding of the data and "
        "systems these controls protect."
    )
    lines = wrap_text(summary, FONT, BODY_SIZE, CONTENT_W)
    section_heading("SUMMARY", len(lines) * BODY_SIZE * BODY_LINE_SPACING)
    for line in lines:
        f.draw_text(MARGIN, BODY_SIZE, line, color=MUTED)
        f.y += BODY_SIZE * BODY_LINE_SPACING
    f.y += SECTION_GAP_BEFORE - 8

    # ---- Experience ----
    preceptor_bullets = [
        "Supervise, instruct and evaluate radiography students at an assigned clinical affiliate site, teaching Clinical Education I and III (RAD 1127, RAD 2127).",
        "Conduct site orientation for new students, maintain the schedule of student assignments, and document competency levels on radiographic procedures.",
        "Lead image critique sessions, provide ongoing feedback, and deliver remediation when student performance requires it.",
        "Compile data and prepare periodic reports for the Clinical Coordinator, and take part in program meetings and accreditation and assessment activities.",
    ]
    preceptor_wrapped = [wrap_text(b, FONT, BODY_SIZE, CONTENT_W - BULLET_INDENT) for b in preceptor_bullets]
    section_heading("EXPERIENCE", entry_total_height(preceptor_wrapped))

    job_entry(
        "Clinical Preceptor, Radiologic Sciences Program (Part-Time)",
        "Sep 2026 - Present",
        "St. John's University, College of Pharmacy and Health Sciences · Clinical site: NYU Brooklyn Hospital",
        preceptor_bullets,
    )

    job_entry(
        "Radiologic Technologist, QA Lead, Epic Super User",
        "Jul 2023 - Present",
        "Memorial Sloan Kettering Cancer Center · New York, NY",
        [
            "Serve as Epic Super User governing clinical data access controls and driving system adoption across departments",
            "Document and enforce compliance procedures aligned with DOH, HIPAA, and ACR regulatory standards",
            "Maintain audit trails and logs for quality control supporting regulatory audits and compliance reporting",
            "Coordinate departmental policy updates to ensure adherence to risk and safety requirements",
            "Oversee governance of imaging software ensuring secure configurations and access controls",
        ],
    )

    job_entry(
        "Radiologic Technologist",
        "Nov 2016 - May 2022",
        "Englewood Hospital and Medical Center · Englewood, NJ",
        [
            "Supported compliance initiatives in intraoperative environments through policy adherence and technical documentation",
            "Maintained accurate patient data across imaging systems PACS and RIS in a regulated clinical environment",
            "Collaborated with IT and clinical teams on system downtime procedures and workflow continuity",
        ],
    )
    f.y += SECTION_GAP_BEFORE - ENTRY_GAP

    # ---- Projects ----
    first_project_desc = (
        "Five production systems with live interactive demos. Policy-as-code gates, automated audit evidence with "
        "Cosign signing and S3 Object Lock, HIPAA gap remediation on a live patient intake API, continuous "
        "security baseline monitoring, and zero trust credential elimination."
    )
    first_project_tags = ["OPA/Rego", "Cosign", "OSCAL", "GuardDuty", "OIDC", "Terraform", "NIST 800-53", "HIPAA"]
    fp_desc_lines = wrap_text(first_project_desc, FONT, BODY_SIZE, CONTENT_W)
    fp_rows = 1
    _row_w = 0
    for tag in first_project_tags:
        _tw = stringWidth(tag, FONT, TAG_SIZE) + 14
        if _row_w and _row_w + 5 + _tw > CONTENT_W:
            fp_rows += 1
            _row_w = 0
        _row_w += (5 if _row_w else 0) + _tw
    section_heading("PROJECTS", project_total_height(fp_desc_lines, fp_rows))

    project_entry(
        "Compliance Engineering Platform",
        "chamb.dev/projects/compliance-platform.html",
        "https://chamb.dev/projects/compliance-platform.html",
        first_project_desc,
        first_project_tags,
    )

    project_entry(
        "PACS / HL7 Interface Lab",
        "chamb.dev/projects/imaging-systems.html",
        "https://chamb.dev/projects/imaging-systems.html",
        "Real PACS and HL7 interface engine. Orthanc DICOM server, Mirth Connect interface engine, six interactive "
        "demos. Real undocumented Mirth 4.x failure diagnosed and documented in BREAKFIX.md.",
        ["PACS", "HL7", "DICOM", "Mirth Connect", "Orthanc", "Docker"],
    )

    project_entry(
        "GRC Engineering Capstone",
        "github.com/chambsec/grc-engineering-capstone",
        "https://github.com/chambsec/grc-engineering-capstone",
        "End-to-end compliance-as-code across AWS and GCP. Closed 7 of 8 HIPAA Security Rule control gaps with "
        "cryptographically signed OSCAL evidence bundles.",
        ["Terraform", "OPA", "OSCAL", "AWS", "GCP", "HIPAA"],
    )
    f.y += SECTION_GAP_BEFORE - ENTRY_GAP

    # ---- Education ----
    section_heading("EDUCATION", edu_total_height(True) + 8)
    edu_entry(
        "M.S. Cybersecurity",
        "2025",
        "Thomas Edison State University",
        "Cryptography · Forensics · Risk Management · Network Defense · Governance",
    )
    edu_entry(
        "B.S. Diagnostic Imaging Sciences",
        "2016",
        "Rutgers University",
        "PACS/RIS/HIM · HL7 · DICOM · Project Management",
    )
    edu_entry(
        "A.A.S. Radiologic Sciences",
        "2014",
        "Bergen Community College",
    )
    f.y += SECTION_GAP_BEFORE - 8

    # ---- Certifications ----
    section_heading("CERTIFICATIONS AND LICENSES", cert_total_height() + 6)
    cert_entry("R.T.(R) ARRT", "· Active", RED, "Registered Radiologic Technologist")
    cert_entry("AWS Cloud Practitioner", "· In Progress", MUTED, "Amazon Web Services")
    cert_entry("AWS Security Specialty", "· Planned", MUTED, "Amazon Web Services")
    f.y += SECTION_GAP_BEFORE - 6

    # ---- Skills ----
    col_w = (CONTENT_W - 20) / 2
    col2_x = MARGIN + col_w + 20

    left_groups = [
        ("Cloud:", "AWS Lambda · DynamoDB · CloudFront · EventBridge · API Gateway · Cognito · S3 · SES · Bedrock · GuardDuty · CloudTrail · Cost Explorer"),
        ("Security and Compliance:", "HIPAA · NIST 800-53 · ISO 27001 · Policy-as-code · Zero trust · Audit evidence automation"),
        ("Languages and Tools:", "Python · React · JavaScript · Git · Docker"),
    ]
    right_groups = [
        ("IaC and Automation:", "Terraform · OPA/Rego · OSCAL · GitHub Actions · Cosign · OIDC · Workload Identity Federation"),
        ("Healthcare IT:", "PACS · RIS · Epic · HL7 · DICOM · HIPAA compliance · Clinical workflow governance"),
    ]

    def render_skill_col(groups, x, width):
        start_y = f.y
        for label, text in groups:
            lines = wrap_text(text, FONT, SKILL_LABEL_SIZE, width)
            f.draw_text(x, SKILL_LABEL_SIZE, label, font=FONT_B, color=TEXT)
            f.y += SKILL_LABEL_SIZE * HEADING_LINE_SPACING
            for line in lines:
                f.draw_text(x, SKILL_LABEL_SIZE, line, color=MUTED)
                f.y += SKILL_LABEL_SIZE * BODY_LINE_SPACING
            f.y += 6
        end_y = f.y
        f.y = start_y
        return end_y

    def skill_col_height(groups, width):
        h = 0
        for _, text in groups:
            lines = wrap_text(text, FONT, SKILL_LABEL_SIZE, width)
            h += SKILL_LABEL_SIZE * HEADING_LINE_SPACING
            h += len(lines) * SKILL_LABEL_SIZE * BODY_LINE_SPACING
            h += 6
        return h

    est_h = max(
        skill_col_height(left_groups, col_w),
        skill_col_height(right_groups, col_w),
    )
    section_heading("TECHNICAL SKILLS", est_h)

    start_y = f.y
    end_left = render_skill_col(left_groups, MARGIN, col_w)
    f.y = start_y
    end_right = render_skill_col(right_groups, col2_x, col_w)
    f.y = max(end_left, end_right)

    f.finish()
    c.save()
    return f.page_num


def main():
    # Pass 1: count total pages (discard output).
    buf = io.BytesIO()
    total_pages = render(None, buf)

    # Pass 2: render the real file now that total page count is known.
    render(total_pages, OUT_PATH)
    print(f"Wrote {OUT_PATH} ({total_pages} pages)")


if __name__ == "__main__":
    main()
