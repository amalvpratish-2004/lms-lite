import os
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from datetime import datetime
from zoneinfo import ZoneInfo

import json

import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime

load_dotenv()
USERNAME = os.getenv("LMS_USERNAME")
PASSWORD = os.getenv("LMS_PASSWORD")

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

creds_dict = json.loads(os.environ["GOOGLE_CREDS_JSON"])
creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)

gc = gspread.authorize(creds)
sheet = gc.open("LMS details").sheet1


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

    results = []
    for name, link in courses:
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
                
                points_row = page.locator('tr:has-text("Points over all sessions")')
                points = points_row.locator("td").nth(1).inner_text()

                pct_value = float(percent.replace("%", ""))

                attended, total = points.split("/")
                attended = int(attended.strip())
                total = int(total.strip())

                if pct_value < 75:
                    status = "DO NOT MISS"
                elif pct_value < 85:
                    status = "WATCH"
                else:
                    status = "SAFE"

                results.append([
                    name,
                    percent,
                    points,
                    attended,
                    total,
                    status,
                    datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M")
                ])

            else:
                print("All button not found")
        else:
            print("No attendance activity found")
            
    browser.close()
    
sheet.clear()

sheet.append_row([
    "Course",
    "Attendance %",
    "Points",
    "Attended",
    "Total",
    "Status",
    "Updated"
])

for row in results:
    sheet.append_row(row)
