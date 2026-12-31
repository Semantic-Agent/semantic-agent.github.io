"""Makes source/static/preview.png, the picture that shows when a page of the site is shared as a link.

    uv run build.py
    uv run --with playwright make_preview.py

It is the opening of the home page, as built into docs/, with the headline and
the timeline alone and in larger letters: such a picture is often shown half as
wide as it is. So make it again when one of these two changes, and build again.
Needs Google Chrome.
"""
import functools
import http.server
import threading

from playwright.sync_api import sync_playwright

SIZE = {"width": 1200, "height": 630}  # what the sites that show such pictures ask for

STYLE = """
  .skip, .menu, #menu, .top, .intro > :not(h1), .chat, .life:not(.for-describe), .bridge, .hero ~ *, .foot { display: none !important; }
  .home .hero { display: block; height: 630px; padding: 35px 64px 0; overflow: hidden; }
  .home .hero .intro { width: auto; max-width: none; margin: 0; padding: 0; }
  .home .hero h1 { width: auto; max-width: none; font-size: 80px; line-height: 1.03; }
  .home .life { --start: 192px; --events: 226px; margin: 28px 0 0; }
  .home .life > p b { font-size: 36px; }
  .home .life > p small { max-width: 9rem; }
  .home .life li:nth-child(n) { padding-top: 62px; }
  .home .life li::before { border-width: 3px 3px 0 0; }
  .home .life .event { font-size: 42px; line-height: 1.2; }
  .home .life li b { font-size: 25px; }
  .home .life small, .home .life .event small { font-size: 21px; }
  .home .life .link small { margin-top: 4px; }
"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_: object) -> None:
        pass


if __name__ == "__main__":
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory="docs"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome")
        page = browser.new_page(viewport=SIZE, reduced_motion="reduce", color_scheme="light")
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.add_style_tag(content=STYLE)
        page.evaluate("document.fonts.ready")
        page.screenshot(path="source/static/preview.png")
        browser.close()
    print("made source/static/preview.png")
