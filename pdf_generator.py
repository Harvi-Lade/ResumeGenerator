from playwright.sync_api import sync_playwright


def generate_pdf_from_html(url, pdf_path):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(url, wait_until="networkidle")
        page.pdf(path=pdf_path, format="A4", print_background=True)
        browser.close()