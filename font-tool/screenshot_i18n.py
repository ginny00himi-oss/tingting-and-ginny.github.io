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

checks = [
    (0, "i18n_01_title_zh"),
    (10, "i18n_11_q5_zh"),
    (16, "i18n_17_q6_zh"),
]

for idx, name in checks:
    driver.execute_script(f"showSlide({idx})")
    time.sleep(0.4)
    driver.save_screenshot(os.path.join(OUT, f"{name}.png"))
    print(f"Captured: {name}")

driver.execute_script("toggleLang()")
time.sleep(0.3)

checks_en = [
    (0, "i18n_01_title_en"),
    (10, "i18n_11_q5_en"),
    (16, "i18n_17_q6_en"),
    (17, "i18n_18_a6_en"),
]

for idx, name in checks_en:
    driver.execute_script(f"showSlide({idx})")
    time.sleep(0.4)
    driver.save_screenshot(os.path.join(OUT, f"{name}.png"))
    print(f"Captured: {name}")

driver.quit()
print("Done")
