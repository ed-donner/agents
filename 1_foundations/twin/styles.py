"""Styling constants for the digital twin Gradio app."""

GOLD = "#ecad0a"
BLUE = "#209dd7"
PURPLE = "#753991"

import base64
from pathlib import Path

OWNER_NAME = "Chana Blinder"
OWNER_FIRST = "Chana"
LINKEDIN_URL = "https://www.linkedin.com/in/hana-blinder/"

EXAMPLES = [
    "Tell me about your background",
    "What are you working on now?",
    "What are your strongest skills?",
    "How can I get in touch?",
]

_HERE = Path(__file__).parent
_MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


def _portrait_data_uri():
    """Embed portrait.(jpg|jpeg|png|webp) from this folder, if present."""
    for ext, mime in _MIME.items():
        f = _HERE / f"portrait{ext}"
        if f.exists():
            return f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode()
    return None


_PORTRAIT = _portrait_data_uri()
_INITIALS = "".join(part[0] for part in OWNER_NAME.split()[:2]).upper()
_FACE = (
    f'<img src="{_PORTRAIT}" alt="{OWNER_NAME}">'
    if _PORTRAIT
    else f'<span class="twin-initials">{_INITIALS}</span>'
)
_LINKEDIN_ICON = '<span class="twin-in">in</span>'

# Fixed top bar (passed to ChatInterface as `description`).
HEADER_HTML = (
    '<div class="twin-topbar">'
    '<div class="twin-brand">'
    f'<div class="twin-brand-icon">{_FACE}</div>'
    '<div><div class="twin-brand-title">Digital Twin</div>'
    f'<div class="twin-brand-sub">{OWNER_NAME} · AI digital twin</div></div>'
    '</div>'
    f'<a class="twin-link" href="{LINKEDIN_URL}" target="_blank" rel="noopener" aria-label="LinkedIn">'
    f'{_LINKEDIN_ICON}<span class="twin-link-text">LinkedIn</span></a>'
    '</div>'
)

# Hero shown in the empty chat (passed to gr.Chatbot as `placeholder`).
HERO_HTML = (
    '<div class="twin-hero">'
    f'<div class="twin-portrait">{_FACE}</div>'
    f'<h2 class="twin-hero-title">I\'m {OWNER_NAME}\'s <em>digital twin</em>.<br>'
    'Ask me anything about her work in quality engineering.</h2>'
    f'<p class="twin-hero-sub">I know {OWNER_FIRST}\'s background, experience and skills. '
    'I can also put you in touch with her directly.</p>'
    '</div>'
)

CSS = """
:root {
  --twin-gold: #ecad0a;
  --twin-blue: #209dd7;
  --twin-purple: #753991;
  --twin-bg: #04112a;
  --twin-topbar: rgba(7, 26, 56, .92);
  --twin-surface: #0a1d3b;
  --twin-surface-2: #0f2647;
  --twin-border: #1b3558;
  --twin-border-strong: #2c4c78;
  --twin-text: #e9eef7;
  --twin-muted: #8da2c0;
  --twin-accent: #3aa8e8;
  --twin-dot: rgba(140, 170, 220, .10);
  --twin-radius: 14px;
  --twin-radius-sm: 10px;
  --twin-shadow: 0 1px 2px rgba(0,0,0,.25), 0 8px 24px -12px rgba(0,0,0,.45);
  --twin-glow: radial-gradient(800px 420px at 50% 18%, rgba(58,168,232,.10), transparent 65%);
}

/* Light mode: Gradio adds `.dark` to <body> when dark; absence = light.
   Only the neutral palette flips — gold/blue/purple accents stay identical. */
body:not(.dark) {
  --twin-bg: #f4f7fc;
  --twin-topbar: rgba(255, 255, 255, .92);
  --twin-surface: #ffffff;
  --twin-surface-2: #eef3fa;
  --twin-border: #d9e2ef;
  --twin-border-strong: #b7c5d9;
  --twin-text: #0d1b33;
  --twin-muted: #5b6b85;
  --twin-accent: #1d8fd1;
  --twin-dot: rgba(30, 60, 110, .10);
  --twin-shadow: 0 1px 2px rgba(20,20,40,.05), 0 10px 30px -14px rgba(20,20,40,.18);
  --twin-glow: radial-gradient(800px 420px at 50% 18%, rgba(29,143,209,.08), transparent 65%);
}

footer, .built-with, .show-api, .api-docs { display: none !important; }

html, body, gradio-app { background: var(--twin-bg) !important; }
body {
  background-image: var(--twin-glow), radial-gradient(var(--twin-dot) 1.2px, transparent 1.3px) !important;
  background-size: auto, 26px 26px !important;
  background-attachment: fixed !important;
}
gradio-app { background: transparent !important; }

/* ---------- Stable layout ---------- */
.gradio-container {
  background: transparent !important;
  color: var(--twin-text) !important;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
  width: 100% !important;
  max-width: 860px !important;
  min-width: 0 !important;
  margin: 0 auto !important;
  padding: 88px clamp(14px, 4vw, 24px) clamp(20px, 4vw, 32px) !important;
}
.gradio-container .main, .gradio-container .contain, .gradio-container .wrap {
  width: 100% !important;
  max-width: 100% !important;
  min-width: 0 !important;
}
.gradio-container * { min-width: 0; }

/* ---------- Top bar (HEADER_HTML, rendered as the ChatInterface description) ---------- */
.twin-topbar {
  position: fixed; top: 0; left: 0; right: 0; z-index: 900;
  height: 64px;
  display: flex; align-items: center;
  padding: 0 clamp(14px, 3vw, 28px);
  background: var(--twin-topbar);
  border-bottom: 1px solid var(--twin-border);
  backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
}
.twin-brand { display: flex; align-items: center; gap: 12px; }
.gradio-container .twin-brand-icon {
  width: 36px; height: 36px; border-radius: 10px; overflow: hidden; flex: 0 0 auto;
  border: 1px solid var(--twin-border-strong);
  background: var(--twin-surface-2);
  display: flex; align-items: center; justify-content: center;
  color: var(--twin-accent); font: 600 13px 'Inter', sans-serif; letter-spacing: .02em;
}
.gradio-container .twin-brand-icon img { width: 100%; height: 100%; object-fit: cover; margin: 0 !important; }
.gradio-container .twin-brand-title {
  font-family: 'Newsreader', Georgia, serif !important;
  font-size: 22px !important; line-height: 1.1 !important; font-weight: 500 !important;
  color: var(--twin-text) !important; margin: 0 !important;
}
.gradio-container .twin-brand-sub {
  font-family: 'JetBrains Mono', 'SF Mono', Menlo, monospace !important;
  font-size: 10.5px !important; letter-spacing: .14em !important; text-transform: uppercase;
  color: var(--twin-muted) !important; margin: 3px 0 0 !important; line-height: 1.2 !important;
}

.gradio-container .twin-topbar .twin-link {
  margin-left: auto; margin-right: 56px;
  display: inline-flex; align-items: center; gap: 7px;
  font: 500 13px 'Inter', sans-serif !important;
  color: var(--twin-muted) !important; text-decoration: none !important;
  border: 1px solid var(--twin-border); border-radius: 10px; padding: 7px 12px;
}
.gradio-container .twin-topbar .twin-link:hover { color: var(--twin-text) !important; border-color: var(--twin-accent); }
.gradio-container .twin-topbar .twin-in {
  display: inline-flex; align-items: center; justify-content: center;
  width: 16px; height: 16px; border-radius: 3px;
  background: #0a66c2; color: #fff !important;
  font: 700 10.5px/1 'Inter', sans-serif; letter-spacing: -.02em;
}

/* ---------- Hero (HERO_HTML, shown inside the empty chat as its placeholder) ---------- */
.gradio-container .twin-hero {
  display: flex; flex-direction: column; align-items: center; text-align: center;
  padding: clamp(8px, 3vh, 28px) 8px 6px;
  max-width: 600px; margin: 0 auto;
}
.gradio-container .twin-portrait {
  width: 76px; height: 76px; border-radius: 50%; overflow: hidden;
  display: flex; align-items: center; justify-content: center;
  border: 2px solid rgba(58,168,232,.55);
  box-shadow: 0 0 0 5px rgba(58,168,232,.10), 0 0 34px rgba(58,168,232,.35);
  background: linear-gradient(135deg, #123a6b, #0a1d3b);
  margin: 0 0 20px !important;
}
.gradio-container .twin-portrait img { width: 100%; height: 100%; object-fit: cover; margin: 0 !important; display: block; }
.gradio-container .twin-portrait .twin-initials {
  font: 600 24px 'Newsreader', Georgia, serif; color: #e9eef7 !important; letter-spacing: .02em;
}
.gradio-container .twin-hero .twin-hero-title {
  font-family: 'Newsreader', Georgia, serif !important;
  font-weight: 400 !important;
  font-size: clamp(30px, 5.2vw, 44px) !important;
  line-height: 1.12 !important;
  letter-spacing: -0.015em !important;
  color: var(--twin-text) !important;
  margin: 0 0 16px !important; padding: 0 !important; border: 0 !important;
}
.gradio-container .twin-hero .twin-hero-title em {
  font-style: italic; color: var(--twin-accent) !important;
}
.gradio-container .twin-hero .twin-hero-sub {
  font-size: 15.5px !important; line-height: 1.6 !important;
  color: var(--twin-muted) !important; margin: 0 !important; max-width: 460px;
}

/* ---------- Rounded corners on structural pieces ---------- */
.chatbot:not(.md), .block, .form { border-radius: var(--twin-radius) !important; }
button, input, textarea { border-radius: var(--twin-radius-sm) !important; }

/* ---------- Block surfaces ---------- */
.block, .form { background: transparent !important; box-shadow: none !important; border-color: transparent !important; }

/* ---------- Hide the Chatbot label / header strip ---------- */
.chatbot > .block-label,
.chatbot > label,
.chatbot .label-wrap,
.chatbot .block-label,
.chatbot > .label-container {
  display: none !important;
}

/* ---------- Chatbot frame ---------- */
.chatbot:not(.md), .chatbot.block {
  background: transparent !important;
  border: 0 !important;
  min-height: min(460px, 60vh) !important;
  height: min(64vh, 680px) !important;
  box-shadow: var(--twin-shadow) !important;
  overflow: hidden !important;
}
/* Gradio 6 renders the chat area as a plain `.block` (no `.chatbot` class),
   so target it structurally: the block that directly holds the bubble wrapper. */
.gradio-container .block:has(> .wrapper > .bubble-wrap) {
  background: transparent !important;
  border: 0 !important;
  border-radius: 0 !important;
  min-height: min(460px, 60vh) !important;
  height: calc(100vh - 230px) !important;
  max-height: 760px !important;
  box-shadow: none !important;
  overflow: hidden !important;
}
.gradio-container .block:has(> .wrapper > .bubble-wrap) > .wrapper { height: 100% !important; }
.chatbot .bubble-wrap,
.gradio-container .block > .wrapper > .bubble-wrap { padding: 18px 18px 8px !important; }
.chatbot .placeholder, .chatbot .placeholder * { color: var(--twin-muted) !important; }

/* Grey group wrapper Gradio puts around the input row */
.gradio-container .gr-group:has(textarea),
.gradio-container .gr-group:has(textarea) .block {
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
}
.gradio-container .gr-group:has(textarea) .block.padded { padding: 0 !important; }
.gradio-container .gr-group:has(textarea) { margin-top: 4px !important; }

/* ---------- Message rows: strip parent backgrounds ---------- */
.message-row,
.message-row > div,
.message-row .role,
.message-wrap, .bubble-wrap {
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
}

/* ---------- Reset borders on every bubble variant first ---------- */
.message-row .message,
.message-row .message-bubble,
.message-row .bubble {
  border: 0 !important;
  box-shadow: none !important;
  padding: 10px 14px !important;
  border-radius: 14px !important;
}
/* Gradio 6 nests .message inside .message: only the outer one gets padding */
.message-row .message .message { padding: 0 !important; border-radius: 0 !important; }

/* ---------- Bubble backgrounds (broad to cover Gradio variants) ---------- */
.message-row.user-row .message,
.message-row.user-row .message-bubble,
.message-row.user-row .bubble,
.message-row[data-role="user"] .message,
.message-row[data-role="user"] .message-bubble {
  background: var(--twin-blue) !important;
  color: #ffffff !important;
}
.message-row.user-row > .role > .message,
.message-row.user-row .role > .message.user {
  border-bottom-right-radius: 4px !important;
}

.message-row.bot-row .message,
.message-row.bot-row .message-bubble,
.message-row.bot-row .bubble,
.message-row[data-role="assistant"] .message,
.message-row[data-role="assistant"] .message-bubble {
  background: var(--twin-surface-2) !important;
  color: var(--twin-text) !important;
}
.message-row.bot-row .role > .message.bot {
  border: 1px solid var(--twin-border) !important;
  border-left: 3px solid var(--twin-purple) !important;
  border-bottom-left-radius: 4px !important;
}
/* Inner nested bubbles stay transparent so the outer bubble shows once */
.message-row .message .message,
.message-row .message .message-bubble,
.message-row .message .bubble { background: transparent !important; }

/* ---------- Purple stripe ----------
   Apply to every common bubble class for assistant rows (we don't know which
   one the running Gradio uses), then suppress on any *nested* instance so the
   stripe lands on the outermost matching element only — exactly one stripe. */
.message-row.bot-row .message,
.message-row.bot-row .bubble,
.message-row.bot-row .message-bubble,
.message-row[data-role="assistant"] .message,
.message-row[data-role="assistant"] .bubble,
.message-row[data-role="assistant"] .message-bubble {
  border-left: 3px solid var(--twin-purple) !important;
}

.message-row.bot-row .message .message,
.message-row.bot-row .message .bubble,
.message-row.bot-row .message .message-bubble,
.message-row.bot-row .bubble .message,
.message-row.bot-row .bubble .bubble,
.message-row.bot-row .bubble .message-bubble,
.message-row.bot-row .message-bubble .message,
.message-row.bot-row .message-bubble .bubble,
.message-row.bot-row .message-bubble .message-bubble,
.message-row[data-role="assistant"] .message .message,
.message-row[data-role="assistant"] .message .bubble,
.message-row[data-role="assistant"] .message .message-bubble,
.message-row[data-role="assistant"] .bubble .message,
.message-row[data-role="assistant"] .bubble .bubble,
.message-row[data-role="assistant"] .bubble .message-bubble,
.message-row[data-role="assistant"] .message-bubble .message,
.message-row[data-role="assistant"] .message-bubble .bubble,
.message-row[data-role="assistant"] .message-bubble .message-bubble {
  border-left: 0 !important;
  border: 0 !important;
}

/* ---------- Uniform typography in bubbles ---------- */
.message-row .message,
.message-row .message-bubble,
.message-row .bubble {
  font-size: 14.5px !important;
  line-height: 1.6 !important;
}
.message-row .message p,
.message-row .message-bubble p,
.message-row .bubble p,
.message-row .prose p,
.message-row .message li,
.message-row .prose li {
  font-size: 14.5px !important;
  line-height: 1.6 !important;
  color: inherit !important;
}
.message-row .message p,
.message-row .message-bubble p,
.message-row .bubble p,
.message-row .prose p { margin: 0 0 10px !important; }
.message-row .message li, .message-row .prose li { margin: 2px 0 !important; }
.message-row .message ul, .message-row .message ol { margin: 4px 0 10px !important; padding-left: 20px !important; }
.message-row .message li::marker { color: var(--twin-gold) !important; }
.message-row .message h1, .message-row .message h2,
.message-row .message h3, .message-row .message h4 {
  font-size: 15.5px !important;
  font-weight: 700 !important;
  line-height: 1.4 !important;
  margin: 14px 0 6px !important;
  padding: 0 !important;
  border: 0 !important;
  color: inherit !important;
  display: block !important;
}
.message-row .message h1::before, .message-row .message h1::after { content: none !important; }
.message-row .message h1:first-child, .message-row .message h2:first-child,
.message-row .message h3:first-child, .message-row .message h4:first-child { margin-top: 2px !important; }
.message-row .message strong { font-weight: 650 !important; }
.message-row .message p:last-child,
.message-row .message-bubble p:last-child,
.message-row .bubble p:last-child,
.message-row .prose p:last-child,
.message-row .message ul:last-child,
.message-row .message ol:last-child { margin-bottom: 0 !important; }

/* Strip stray internal borders/backgrounds from anything inside a bubble */
.message-row .message *,
.message-row .message-bubble *,
.message-row .bubble * {
  background: transparent !important;
  border-color: transparent !important;
  box-shadow: none !important;
  color: inherit;
}
.message-row .message a,
.message-row .message-bubble a {
  color: var(--twin-gold) !important;
  text-decoration: underline;
  text-underline-offset: 2px;
}
.message-row.user-row .message a { color: #ffffff !important; }

/* ---------- Composer (input row) ---------- */
.gradio-container .styler {
  background: transparent !important;
  border: 0 !important;
  padding: 0 !important;
  gap: 0 !important;
}
.input-row,
.gr-input-row,
.chat-input-row,
form[class*="input"] { align-items: stretch !important; }

.input-container {
  background: var(--twin-surface) !important;
  border: 2px solid rgba(236,173,10,.55) !important;
  border-radius: 16px !important;
  padding: 8px !important;
  box-shadow: var(--twin-shadow) !important;
  align-items: center !important;
  gap: 6px !important;
  transition: border-color .15s ease, box-shadow .15s ease;
}
.input-container:focus-within {
  border-color: var(--twin-gold) !important;
  box-shadow: 0 0 0 4px rgba(236,173,10,.14), var(--twin-shadow) !important;
}
textarea, input[type="text"] {
  background: var(--twin-surface) !important;
  border: 1px solid var(--twin-border) !important;
  color: var(--twin-text) !important;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
  font-size: 14.5px !important;
  padding: 12px 14px !important;
  line-height: 1.4 !important;
  min-height: 48px !important;
}
.input-container textarea { font-size: 16px !important; }
.input-container textarea {
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
  padding: 10px 10px !important;
  min-height: 42px !important;
}
textarea:focus, input[type="text"]:focus {
  border-color: var(--twin-gold) !important;
  outline: none !important;
  box-shadow: 0 0 0 1px var(--twin-gold) !important;
}
.input-container textarea:focus { box-shadow: none !important; }
textarea::placeholder, input::placeholder { color: var(--twin-muted) !important; }

/* ---------- Buttons ---------- */
button {
  font-family: 'JetBrains Mono', 'SF Mono', Menlo, monospace !important;
  letter-spacing: 0.12em !important;
  text-transform: uppercase !important;
  font-size: 11px !important;
  font-weight: 600 !important;
  border: 1px solid var(--twin-border) !important;
  background: transparent !important;
  color: var(--twin-text) !important;
  padding: 0 16px !important;
  min-height: 48px !important;
  align-self: stretch !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease, transform 0.15s ease;
}
button:hover { border-color: var(--twin-gold) !important; color: var(--twin-gold) !important; }

button.primary,
button[variant="primary"],
button.submit,
button.submit-button,
.submit-button,
button.lg.primary {
  background: var(--twin-purple) !important;
  border: 1px solid var(--twin-purple) !important;
  color: #ffffff !important;
  min-height: 42px !important;
  min-width: 42px !important;
  align-self: center !important;
  padding: 0 12px !important;
  border-radius: 10px !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
}
button.primary:hover,
button.submit:hover,
.submit-button:hover,
button.lg.primary:hover {
  background: #8a47ab !important;
  border-color: #8a47ab !important;
  color: #ffffff !important;
  transform: translateY(-1px);
}
button.submit-button:disabled, .submit-button:disabled {
  opacity: .45 !important;
  transform: none !important;
}

/* ---------- Submit-button icon: center vertically and size correctly ---------- */
button.submit svg,
button.submit-button svg,
.submit-button svg,
button.primary svg,
button[variant="primary"] svg {
  width: 18px !important;
  height: 18px !important;
  margin: 0 auto !important;
  display: block !important;
  align-self: center !important;
  color: #ffffff !important;
  fill: currentColor !important;
  stroke: currentColor !important;
}

/* ---------- Examples (starter prompts) ---------- */
.placeholder-content { padding: 8px 4px !important; }
.examples, .examples-holder, [data-testid="examples"] {
  background: transparent !important;
  padding: 0 !important;
  margin-top: 22px !important;
  gap: 10px !important;
  display: flex !important;
  flex-wrap: wrap !important;
  justify-content: center !important;
}
.examples table, .examples-table { background: transparent !important; border: 0 !important; }
.examples button, .example, .examples td button, [data-testid="examples"] button {
  background: var(--twin-surface-2) !important;
  border: 1px solid var(--twin-border-strong) !important;
  border-radius: 999px !important;
  color: var(--twin-text) !important;
  text-transform: none !important;
  letter-spacing: 0 !important;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
  font-size: 13.5px !important;
  font-weight: 450 !important;
  line-height: 1.3 !important;
  padding: 8px 14px !important;
  width: auto !important;
  flex: 0 1 auto !important;
  text-align: left !important;
  min-height: 0 !important;
  align-self: auto !important;
  display: inline-block !important;
}
.examples button:hover, .example:hover, [data-testid="examples"] button:hover {
  border-color: var(--twin-blue) !important;
  color: var(--twin-text) !important;
  background: color-mix(in srgb, var(--twin-blue) 10%, var(--twin-surface-2)) !important;
  transform: translateY(-1px);
}

/* ---------- Icon buttons (clear, retry, copy) ---------- */
.icon-button, .chatbot .icon-button {
  color: var(--twin-muted) !important;
  background: transparent !important;
  border: 0 !important;
  min-height: 0 !important;
  align-self: auto !important;
  padding: 4px !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
}
.icon-button:hover, .chatbot .icon-button:hover { color: var(--twin-gold) !important; }
.icon-button-wrapper, .message-buttons, .icon-buttons {
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
}

/* ---------- Scrollbar ---------- */
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb {
  background: var(--twin-border-strong);
  border-radius: 999px;
  border: 3px solid transparent;
  background-clip: padding-box;
}
::-webkit-scrollbar-thumb:hover { background: var(--twin-purple); background-clip: padding-box; }

/* ---------- Selection ---------- */
::selection { background: var(--twin-gold); color: #111111; }

/* ---------- Light / dark switch (button added by JS, fixed top-right) ---------- */
button.twin-theme-toggle {
  position: fixed !important;
  top: 12px !important;
  right: clamp(14px, 3vw, 28px) !important;
  z-index: 1000 !important;
  width: 40px !important;
  height: 40px !important;
  min-height: 0 !important;
  padding: 0 !important;
  border-radius: 999px !important;
  border: 1px solid var(--twin-border) !important;
  background: var(--twin-surface) !important;
  color: var(--twin-muted) !important;
  box-shadow: var(--twin-shadow) !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  align-self: auto !important;
  letter-spacing: 0 !important;
}
button.twin-theme-toggle:hover {
  color: var(--twin-gold) !important;
  border-color: var(--twin-gold) !important;
}
button.twin-theme-toggle svg { width: 18px; height: 18px; display: block; }

/* Empty-chat hero: centre it, but never clip its top when it is taller than the area */
.placeholder-content { justify-content: safe center !important; overflow-y: auto !important; }

/* Phone tweaks. Media queries only work for elements inside `.contain`
   (Gradio prefixes selectors in @media with `.gradio-container… .contain`),
   which is true for the top bar and hero. */
@media (max-width: 640px) {
  .twin-link .twin-link-text { display: none; }
  .twin-topbar .twin-link { padding: 8px !important; }
  .twin-brand-sub { letter-spacing: .08em !important; font-size: 9.5px !important; }
  .twin-portrait { width: 60px !important; height: 60px !important; margin-bottom: 14px !important; }
  .twin-hero .twin-hero-title { font-size: 26px !important; margin-bottom: 10px !important; }
  .twin-hero .twin-hero-sub { font-size: 14px !important; }
  .twin-hero { padding-top: 4px !important; }
}

/* ---------- Small screens ----------
   No @media here: Gradio rewrites selectors inside @media blocks (prefixes them
   with `.gradio-container … .contain`), which breaks them. Sizes above use
   clamp() so they shrink fluidly on phones instead. */
"""

JS = """
() => {
  // Guard: this runs from <head> (see HEAD below); Gradio's own js= hook may
  // also call it, so make sure it only initialises once.
  if (window.__twinInit) return;
  window.__twinInit = true;

  // Gradio resets the tab title after load; keep ours.
  const TITLE = 'Chana Blinder · Digital Twin';
  const keepTitle = () => { if (document.title !== TITLE) document.title = TITLE; };
  keepTitle();
  new MutationObserver(keepTitle).observe(document.head, { childList: true, subtree: true, characterData: true });

  // ---- Theme: dark by default, with a light/dark switch ----
  // Order of precedence: ?__theme=light|dark in the URL, then the visitor's
  // last choice (saved in localStorage), then dark.
  const THEME_KEY = 'twin-theme';
  const SUN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>';
  const MOON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
  const readSaved = () => { try { return localStorage.getItem(THEME_KEY); } catch (e) { return null; } };
  const save = (m) => { try { localStorage.setItem(THEME_KEY, m); } catch (e) {} };
  const urlTheme = new URLSearchParams(location.search).get('__theme');
  let theme = (urlTheme === 'light' || urlTheme === 'dark') ? urlTheme
            : (readSaved() === 'light' ? 'light' : 'dark');

  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.className = 'twin-theme-toggle';
  document.body.appendChild(toggle);

  const applyTheme = () => {
    document.body.classList.toggle('dark', theme === 'dark');
    // Show the icon of the mode you'd switch TO.
    toggle.innerHTML = theme === 'dark' ? SUN : MOON;
    const label = theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode';
    toggle.title = label;
    toggle.setAttribute('aria-label', label);
  };
  toggle.addEventListener('click', () => {
    theme = theme === 'dark' ? 'light' : 'dark';
    save(theme);
    applyTheme();
  });
  applyTheme();
  // If Gradio flips the class itself (e.g. on an OS theme change), keep our choice.
  new MutationObserver(() => {
    if (document.body.classList.contains('dark') !== (theme === 'dark')) applyTheme();
  }).observe(document.body, { attributes: true, attributeFilter: ['class'] });

  const focusInput = () => {
    const areas = document.querySelectorAll('textarea');
    if (areas.length) areas[areas.length - 1].focus();
  };
  setTimeout(focusInput, 300);

  // Re-focus the message field whenever Gradio re-enables it
  // (i.e. after the assistant finishes responding).
  const watchTextarea = (area) => {
    if (area.dataset.twinWatched) return;
    area.dataset.twinWatched = '1';
    let wasDisabled = area.disabled || area.readOnly;
    new MutationObserver(() => {
      const isDisabled = area.disabled || area.readOnly;
      if (wasDisabled && !isDisabled) area.focus();
      wasDisabled = isDisabled;
    }).observe(area, { attributes: true, attributeFilter: ['disabled', 'readonly'] });
  };

  const scan = () => document.querySelectorAll('textarea').forEach(watchTextarea);
  setTimeout(scan, 500);
  new MutationObserver(scan).observe(document.body, { childList: true, subtree: true });
}
"""

# Gradio 6 does not reliably run the `js=` launch hook, so the same script is
# also injected via `head=`. It waits for <body> before touching the page.
_FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
    'family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600'
    '&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&display=swap">'
)

HEAD = (
    _FONTS
    + "<script>"
    "(function(){var run=" + JS.strip() + ";"
    "if(document.body){run();}else{document.addEventListener('DOMContentLoaded',run);}"
    "})();"
    "</script>"
)
