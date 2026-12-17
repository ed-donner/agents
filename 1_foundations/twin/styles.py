"""Styling constants for the digital twin Gradio app."""

GOLD = "#ecad0a"
BLUE = "#209dd7"
PURPLE = "#753991"

EXAMPLES = [
    "Tell me about your background and experience.",
    "What kinds of projects are you working on now?",
    "What are your strongest technical skills?",
    "How can I get in touch with you?",
]

CSS = """
:root {
  --twin-gold: #ecad0a;
  --twin-blue: #209dd7;
  --twin-purple: #753991;
  --twin-bg: #0b0b0f;
  --twin-surface: #15151b;
  --twin-surface-2: #1d1d25;
  --twin-border: #26262f;
  --twin-border-strong: #3a3a46;
  --twin-text: #ececf1;
  --twin-muted: #8b8b97;
  --twin-radius: 14px;
  --twin-radius-sm: 10px;
  --twin-shadow: 0 1px 2px rgba(0,0,0,.25), 0 8px 24px -12px rgba(0,0,0,.45);
  --twin-glow: radial-gradient(900px 420px at 15% -10%, rgba(117,57,145,.22), transparent 60%),
               radial-gradient(700px 380px at 100% 0%, rgba(32,157,215,.12), transparent 60%);
}

/* Light mode: Gradio adds `.dark` to <body> when dark; absence = light.
   Only the neutral palette flips — gold/blue/purple accents stay identical. */
body:not(.dark) {
  --twin-bg: #f6f6f9;
  --twin-surface: #ffffff;
  --twin-surface-2: #f0f0f4;
  --twin-border: #e3e3ea;
  --twin-border-strong: #c4c4cf;
  --twin-text: #17171d;
  --twin-muted: #6b6b76;
  --twin-shadow: 0 1px 2px rgba(20,20,40,.05), 0 10px 30px -14px rgba(20,20,40,.18);
  --twin-glow: radial-gradient(900px 420px at 15% -10%, rgba(117,57,145,.10), transparent 60%),
               radial-gradient(700px 380px at 100% 0%, rgba(32,157,215,.08), transparent 60%);
}

footer, .built-with, .show-api, .api-docs { display: none !important; }

html, body, gradio-app { background: var(--twin-bg) !important; }
body { background-image: var(--twin-glow) !important; background-attachment: fixed !important; }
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
  padding: clamp(22px, 5vw, 40px) clamp(14px, 4vw, 24px) clamp(28px, 5vw, 40px) !important;
}
.gradio-container .main, .gradio-container .contain, .gradio-container .wrap {
  width: 100% !important;
  max-width: 100% !important;
  min-width: 0 !important;
}
.gradio-container * { min-width: 0; }

/* ---------- Title ---------- */
.gradio-container h1 {
  display: flex !important;
  align-items: center !important;
  gap: 12px !important;
  color: var(--twin-text) !important;
  font-size: clamp(22px, 4vw, 28px) !important;
  font-weight: 700 !important;
  letter-spacing: -0.025em !important;
  margin: 0 0 6px !important;
  padding: 0 !important;
  text-align: left !important;
  border: 0 !important;
}
/* Gradient "avatar" mark before the title */
.gradio-container h1::before {
  content: "";
  flex: 0 0 auto;
  width: clamp(28px, 5vw, 34px);
  height: clamp(28px, 5vw, 34px);
  border-radius: 10px;
  background: linear-gradient(135deg, var(--twin-gold) 0%, var(--twin-purple) 55%, var(--twin-blue) 100%);
  box-shadow: 0 6px 18px -6px rgba(117,57,145,.65);
}
/* "AI" pill after the title */
.gradio-container h1::after {
  content: "AI";
  font-family: 'JetBrains Mono', 'SF Mono', Menlo, monospace;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.14em;
  color: var(--twin-gold);
  border: 1px solid rgba(236,173,10,.45);
  background: rgba(236,173,10,.08);
  padding: 3px 8px;
  border-radius: 999px;
}
/* Description line under the title (its own markdown block) */
.gradio-container .block.hide-container:not(.chatbot) .prose > .md > p:only-child {
  color: var(--twin-muted) !important;
  font-size: 15px !important;
  margin: 0 0 18px 46px !important;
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
  background: var(--twin-surface) !important;
  border: 1px solid var(--twin-border) !important;
  min-height: min(460px, 60vh) !important;
  height: min(64vh, 680px) !important;
  box-shadow: var(--twin-shadow) !important;
  overflow: hidden !important;
}
/* Gradio 6 renders the chat area as a plain `.block` (no `.chatbot` class),
   so target it structurally: the block that directly holds the bubble wrapper. */
.gradio-container .block:has(> .wrapper > .bubble-wrap) {
  background: var(--twin-surface) !important;
  border: 1px solid var(--twin-border) !important;
  border-radius: var(--twin-radius) !important;
  min-height: min(460px, 60vh) !important;
  height: min(64vh, 680px) !important;
  box-shadow: var(--twin-shadow) !important;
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
  border: 1px solid var(--twin-border) !important;
  border-radius: var(--twin-radius) !important;
  padding: 6px !important;
  box-shadow: var(--twin-shadow) !important;
  align-items: center !important;
  gap: 6px !important;
  transition: border-color .15s ease, box-shadow .15s ease;
}
.input-container:focus-within {
  border-color: var(--twin-gold) !important;
  box-shadow: 0 0 0 3px rgba(236,173,10,.18), var(--twin-shadow) !important;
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
  background: var(--twin-gold) !important;
  border: 1px solid var(--twin-gold) !important;
  color: #111111 !important;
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
  background: #ffc320 !important;
  border-color: #ffc320 !important;
  color: #111111 !important;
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
  color: #111111 !important;
  fill: currentColor !important;
  stroke: currentColor !important;
}

/* ---------- Examples (starter prompts) ---------- */
.placeholder-content { padding: 8px 4px !important; }
.examples, .examples-holder, [data-testid="examples"] {
  background: transparent !important;
  padding: 0 !important;
  margin-top: 6px !important;
  gap: 10px !important;
}
.examples table, .examples-table { background: transparent !important; border: 0 !important; }
.examples button, .example, .examples td button, [data-testid="examples"] button {
  background: var(--twin-surface-2) !important;
  border: 1px solid var(--twin-border) !important;
  border-radius: 12px !important;
  color: var(--twin-text) !important;
  text-transform: none !important;
  letter-spacing: 0 !important;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
  font-size: 13.5px !important;
  font-weight: 450 !important;
  line-height: 1.45 !important;
  padding: 12px 14px !important;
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
  top: 16px !important;
  right: 16px !important;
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

  document.title = 'Digital Twin';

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
HEAD = (
    "<script>"
    "(function(){var run=" + JS.strip() + ";"
    "if(document.body){run();}else{document.addEventListener('DOMContentLoaded',run);}"
    "})();"
    "</script>"
)
