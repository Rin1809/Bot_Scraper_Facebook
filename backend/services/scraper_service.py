import os
import asyncio
from pyppeteer import launch
from pymongo import MongoClient
from dotenv import load_dotenv
import random
import certifi

# Fix loi EventLoop cua Pyppeteer tren Windows
import nest_asyncio
nest_asyncio.apply()

# Load .env tu thu muc cha (backend/)
dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path=dotenv_path)

# --- CONFIG ---
MONGO_URI = os.getenv('MONGO_URI')
MONGO_DB_NAME = os.getenv('MONGO_DB_NAME')
FACEBOOK_EMAIL = os.getenv('FACEBOOK_EMAIL')
FACEBOOK_PASSWORD = os.getenv('FACEBOOK_PASSWORD')
FACEBOOK_GROUPS = os.getenv('FACEBOOK_GROUPS', '').split(',')
CHROME_PATH = os.getenv('CHROME_EXECUTABLE_PATH')

# Su dung certifi de dam bao ket noi SSL on dinh
ca = certifi.where()
client = MongoClient(MONGO_URI, tlsCAFile=ca)
db = client[MONGO_DB_NAME]
posts_collection = db.posts

async def scrape_group(browser, group_url):
    page = await browser.newPage()
    try:
        print(f"- Dang vao group: {group_url[:50]}...")
        await page.goto(group_url, {'waitUntil': 'networkidle2', 'timeout': 60000})
        await asyncio.sleep(5) # Cho them thoi gian de popup hien ra


        try:
            # Tim va dong popup neu no ton tai
            close_button_selector = 'div[aria-label="Close"]'
            await page.waitForSelector(close_button_selector, timeout=5000)
            await page.click(close_button_selector)
            print("  -> Da dong popup dang nhap phu.")
            await asyncio.sleep(2) # Cho popup bien mat
        except Exception:
            # Bo qua neu khong tim thay popup
            print("  -> Khong co popup dang nhap phu.")

        # scroll down vai lan
        for i in range(3):
            await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await asyncio.sleep(2 + random.uniform(0, 1))
        
        articles = await page.evaluate('''() => {
            const postElements = Array.from(document.querySelectorAll('div[role="article"]'));
            return postElements.map(post => {
                const contentEl = post.querySelector('[data-ad-preview="message"]');
                const authorEl = post.querySelector('h3 strong a, h2 strong a');
                const linkEl = post.querySelector('a[href*="/posts/"], a[href*="/videos/"], a[href*="/photo"]');
                
                if (!contentEl || !linkEl) return null;

                const postIdMatch = linkEl.href.match(/(\\d{10,})/);
                if (!postIdMatch) return null;

                return {
                    postId: postIdMatch[0],
                    postUrl: linkEl.href,
                    content: contentEl.innerText,
                    author: authorEl ? authorEl.innerText : 'N/A'
                };
            }).filter(Boolean);
        }''')

        print(f"  -> Tim thay {len(articles)} bai viet.")
        new_count = 0
        for article in articles:
            existing_post = posts_collection.find_one({'postId': article['postId']})
            if not existing_post:
                posts_collection.insert_one({
                    **article,
                    'sourceGroup': group_url,
                    'status': 'NEW',
                    'leadScore': 0,
                    'aiAnalysis': {},
                    'createdAt': asyncio.get_event_loop().time(),
                    'updatedAt': asyncio.get_event_loop().time()
                })
                new_count += 1
        print(f"  -> Them moi {new_count} bai viet vao DB.")

    except Exception as e:
        print(f"  -> Loi khi scrape group: {e}")
    finally:
        await page.close()

async def main():
    print('Bat dau scrape...')
    if not CHROME_PATH or not os.path.exists(CHROME_PATH):
        print("!!! LOI: Vui long cau hinh CHROME_EXECUTABLE_PATH trong file .env")
        print(f"Duong dan hien tai: '{CHROME_PATH}' khong hop le.")
        return

    browser = await launch(
        executablePath=CHROME_PATH,
        headless=False,
        args=['--no-sandbox', '--disable-setuid-sandbox', '--disable-notifications']
    )

    page = await browser.newPage()
    await page.goto('https://www.facebook.com', {'waitUntil': 'networkidle2'})
    
    if await page.querySelector('input[name="email"]'):
        print('Login...')
        await page.type('#email', FACEBOOK_EMAIL)
        await page.type('#pass', FACEBOOK_PASSWORD)
        await page.click('button[name="login"]')
        await page.waitForNavigation({'waitUntil': 'networkidle2'})
        print('Login OK.')
    else:
        print('Da login.')
    await page.close()

    for url in FACEBOOK_GROUPS:
        if url:
            await scrape_group(browser, url.strip())

    await browser.close()
    client.close()
    print('Scrape hoan tat.')

if __name__ == '__main__':
    print(f"Ket noi den DB: {MONGO_DB_NAME}")
    asyncio.run(main())