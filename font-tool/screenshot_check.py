import time, os
from selenium import webdriver
from selenium.webdriver.edge.options import Options

OUT = os.path.join(os.path.dirname(__file__), "screenshots")
opts = Options()
opts.add_argument("--headless=new")
opts.add_argument("--window-size=1440,900")
opts.add_argument("--disable-gpu")
opts.add_argument("--force-device-scale-factor=2")

driver = webdriver.Edge(options=opts)
driver.get("file:///D:/cursor/ginnycursor/font-tool/presentation.html")
time.sleep(2)

for idx, name in [(13, "fix_14_demo"), (17, "fix_18_ux")]:
    driver.execute_script(f"showSlide({idx})")
    time.sleep(0.5)
    driver.save_screenshot(os.path.join(OUT, f"{name}.png"))
    print(f"Captured slide {idx+1}: {name}")

driver.quit()
print("Done")
