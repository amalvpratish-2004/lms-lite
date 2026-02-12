import os
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

load_dotenv()
USERNAME = os.getenv("LMS_USERNAME")
PASSWORD = os.getenv("LMS_PASSWORD")

if not USERNAME or not PASSWORD:
    raise ValueError("Username or Password not found in .env file")


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    page.goto("https://lmsug23.iiitkottayam.ac.in/login/index.php")
    
    page.fill("#username", USERNAME)
    page.fill("#password", PASSWORD)
    
    page.click("#loginbtn")

    page.wait_for_load_state("networkidle")
    
    cards = page.locator('div.dashboard-card')
    count = cards.count()

    courses = []

    for i in range(count):
        card = cards.nth(i)

        name = card.locator(".coursename").inner_text()
        link = card.locator("a").first.get_attribute("href")

        courses.append((name, link))

    for name, link in courses:
        print("Opening:", name)

        page.goto(link)
        page.wait_for_load_state("networkidle")
        
        att = page.locator('a[href*="mod/attendance"]')
        if att.count() > 0:
            att.first.click()
            page.wait_for_load_state("networkidle")
            
            all_btn = page.locator('span.attbtn >> a:has-text("All")')

            if all_btn.count() > 0:
                all_btn.first.click()
                page.wait_for_load_state("networkidle")
                
                row = page.locator('tr:has-text("Percentage over all sessions")')
                percent = row.locator("td").nth(1).inner_text()

                print("Attendance %:", percent)
                
                points_row = page.locator('tr:has-text("Points over all sessions")')
                points = points_row.locator("td").nth(1).inner_text()

                print("Points:", points)
            else:
                print("All button not found")
        else:
            print("No attendance activity found")
            
    browser.close()