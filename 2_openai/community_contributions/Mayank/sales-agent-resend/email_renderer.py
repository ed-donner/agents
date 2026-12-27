def render_email_html(body_text: str) -> str:
    paragraphs = [p.strip() for p in body_text.strip().split("\n\n") if p.strip()]
    html_paragraphs = "".join(
        f"<p>{p.replace(chr(10), '<br>')}</p>" for p in paragraphs
    )
    return f"""
<div style="font-family: Arial, sans-serif; font-size: 15px; line-height: 1.6; color: #222;">
    {html_paragraphs}
</div>
""".strip()