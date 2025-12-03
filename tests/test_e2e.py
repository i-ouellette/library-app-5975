import time
import random
from playwright.sync_api import sync_playwright


def unique_isbn():
    # produce a 13-digit numeric string starting with 9
    return '9' + str(random.randint(10**11, 10**12 - 1))


def test_add_book_and_borrow(flask_server):
    base = flask_server
    isbn = unique_isbn()
    title = 'E2E Test Book'
    author = 'E2E Author'

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        # Navigate to add book page
        page.goto(f'{base}/add_book')
        # Fill the add form
        page.fill('input[name="title"]', title)
        page.fill('input[name="author"]', author)
        page.fill('input[name="isbn"]', isbn)
        page.fill('input[name="total_copies"]', '1')
        page.click('button[type="submit"]')

        # Wait for redirect to catalog
        page.wait_for_url(f'{base}/catalog')
        # Verify the book appears in the catalog table
        assert page.is_visible(f'text={title}')
        assert page.is_visible(f'text={author}')
        assert page.is_visible(f'text={isbn}')

        # Borrow the book using the inline borrow form (find the book row and submit)
        # Fill patron id and click Borrow for the newly added book row
        # Find the row by ISBN
        row = page.locator(f"tr:has-text('{isbn}')")
        assert row.count() > 0
        # Fill patron id in the row's input
        row.locator('input[name="patron_id"]').fill('123456')
        row.locator('button:has-text("Borrow")').click()

        # After borrowing, there should be a flash message on the catalog page
        page.wait_for_selector('.flash-success')
        assert page.locator('.flash-success').inner_text().lower().find('successfully borrowed') != -1 or page.locator('.flash-success').inner_text().lower().find('due date') != -1

        browser.close()
