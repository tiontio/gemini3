import os
import sys
import time
import argparse
import platform
from playwright.sync_api import sync_playwright


def get_chrome_user_data_dir():
    system = platform.system()
    if system == "Darwin":
        return os.path.expanduser("~/Library/Application Support/Google/Chrome")
    elif system == "Windows":
        return os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data")
    else:
        for path in [
            os.path.expanduser("~/.config/google-chrome"),
            os.path.expanduser("~/.config/chromium"),
        ]:
            if os.path.exists(path):
                return path
    return None


def run_lovart_automation(prompt, output_dir="output", headless=False):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    print(f"🚀 正在启动 Lovart 自动化流程...")
    print(f"📝 核心指令: {prompt}")

    user_data_dir = get_chrome_user_data_dir()
    if user_data_dir and os.path.exists(user_data_dir):
        print(f"🔑 使用本地 Chrome 登录态: {user_data_dir}")
    else:
        user_data_dir = os.path.join(os.path.dirname(__file__), "lovart_profile")
        print(f"⚠️  未找到系统 Chrome，使用独立 profile: {user_data_dir}")
        print("    首次运行请在弹出的浏览器中手动登录 Lovart，之后会自动保持登录态。")
        headless = False

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=headless,
            channel="chrome",
            args=["--profile-directory=Default"],
            viewport={"width": 1440, "height": 900},
        )
        page = context.pages[0] if context.pages else context.new_page()

        try:
            print("🌐 正在打开 Lovart 工作台...")
            page.goto("https://www.lovart.ai/r/new", wait_until="domcontentloaded")
            page.wait_for_load_state("networkidle", timeout=20000)

            print("🔍 正在定位输入框...")
            input_selector = (
                "textarea[placeholder], "
                "[contenteditable='true'][role='textbox'], "
                "[contenteditable='true']"
            )
            page.wait_for_selector(input_selector, timeout=20000)

            input_el = page.locator(input_selector).first
            input_el.click()
            input_el.fill(prompt)
            time.sleep(0.5)

            print("⚡ 正在提交设计需求...")
            send_selector = (
                "button[aria-label*='send' i], "
                "button[aria-label*='发送' i], "
                "button[aria-label*='生成' i], "
                "button:has-text('生成'), "
                "button:has-text('发送'), "
                "button[type='submit']"
            )
            try:
                page.wait_for_selector(send_selector, timeout=5000)
                page.click(send_selector)
            except Exception:
                input_el.press("Enter")

            print("⏳ Lovart 正在生成设计，最长等待 90 秒...")
            result_selector = "img[src*='lovart'], canvas, .canvas-container, [class*='result'], [class*='output']"
            try:
                page.wait_for_selector(result_selector, timeout=90000)
                print("✅ 检测到生成结果！")
            except Exception:
                print("⚠️  未检测到结果元素，将直接截图当前页面。")

            time.sleep(2)

            output_path = os.path.join(output_dir, f"lovart_{int(time.time())}.png")
            page.screenshot(path=output_path, full_page=True)
            print(f"✨ 已保存截图至: {output_path}")

        except Exception as e:
            print(f"❌ 执行出错: {str(e)}")
            err_path = os.path.join(output_dir, "error_screenshot.png")
            page.screenshot(path=err_path)
            print(f"   错误截图已保存至: {err_path}")
        finally:
            context.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Claude Code X Lovart 自动化桥接工具")
    parser.add_argument("--prompt", type=str, required=True, help="传递给 Lovart 的设计提示词")
    parser.add_argument("--output-dir", type=str, default="output", help="输出目录（默认 output）")
    parser.add_argument("--headless", action="store_true", help="无头模式运行（默认显示浏览器）")
    args = parser.parse_args()

    run_lovart_automation(args.prompt, output_dir=args.output_dir, headless=args.headless)
