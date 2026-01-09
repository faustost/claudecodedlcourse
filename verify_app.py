import asyncio
from playwright.async_api import async_playwright
import os

async def verify_app():
    async with async_playwright() as p:
        # Launch browser
        browser = await p.chromium.launch()
        page = await browser.new_page()
        
        try:
            # Navigate to the app
            print("Navigating to http://127.0.0.1:8000...")
            await page.goto("http://127.0.0.1:8000")
            
            # Wait for the app to load (look for specific elements)
            print("Waiting for chat input...")
            await page.wait_for_selector("#chatInput", state="visible")
            
            # Take a screenshot
            print("Taking screenshot...")
            if not os.path.exists("debug_screenshots"):
                os.makedirs("debug_screenshots")
            await page.screenshot(path="debug_screenshots/app_view.png", full_page=True)
            
            # Interact: Try to ask a question
            print("Sending a test query...")
            await page.fill("#chatInput", "What is the MCP course about?")
            await page.click("#sendButton")
            
            # Wait for response (look for assistant message)
            print("Waiting for response...")
            # Wait for the loading indicator to appear first (optional but good practice)
            try:
                await page.wait_for_selector(".loading", timeout=2000)
            except:
                pass # Loading might have been too fast
            
            # Now wait for the loading indicator to DISAPPEAR
            await page.wait_for_selector(".loading", state="hidden", timeout=30000)
            
            # Wait a bit more for rendering
            await asyncio.sleep(2)
            
            # Take another screenshot of the response
            print("Taking response screenshot...")
            await page.screenshot(path="debug_screenshots/app_response.png", full_page=True)
            
            # Extract sources to verify links
            sources = await page.evaluate("""() => {
                const links = Array.from(document.querySelectorAll('.source-link'));
                return links.map(link => ({
                    text: link.innerText,
                    href: link.href
                }));
            }""")
            
            print(f"\nFound {len(sources)} clickable sources:")
            for source in sources:
                print(f"- {source['text']} -> {source['href']}")
                
        except Exception as e:
            print(f"Error: {e}")
            # Take error screenshot
            await page.screenshot(path="debug_screenshots/error.png")
            
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(verify_app())
