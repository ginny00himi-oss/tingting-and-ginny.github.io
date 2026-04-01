import time, os
from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

OUT = os.path.join(os.path.dirname(__file__), "screenshots")
os.makedirs(OUT, exist_ok=True)

opts = Options()
opts.add_argument("--headless=new")
opts.add_argument("--window-size=1440,900")
opts.add_argument("--disable-gpu")
opts.add_argument("--force-device-scale-factor=2")
opts.use_chromium = True

driver = webdriver.Edge(options=opts)
driver.get("http://localhost:8000")
time.sleep(3)

driver.save_screenshot(os.path.join(OUT, "01_identify_light.png"))
print("1/6 Identify (light)")

driver.execute_script("document.querySelector('[data-tab=\"explore\"]').click()")
time.sleep(2)
driver.save_screenshot(os.path.join(OUT, "02_library_light.png"))
print("2/6 Library (light)")

driver.execute_script("document.querySelector('[data-tab=\"recommend\"]').click()")
time.sleep(1)
driver.save_screenshot(os.path.join(OUT, "03_recommend_light.png"))
print("3/6 Recommend (light)")

driver.execute_script("document.getElementById('btn-theme').click()")
time.sleep(0.5)

driver.execute_script("document.querySelector('[data-tab=\"recognize\"]').click()")
time.sleep(1)
driver.save_screenshot(os.path.join(OUT, "04_identify_dark.png"))
print("4/6 Identify (dark)")

driver.execute_script("document.querySelector('[data-tab=\"explore\"]').click()")
time.sleep(2)
driver.save_screenshot(os.path.join(OUT, "05_library_dark.png"))
print("5/6 Library (dark)")

driver.execute_script("document.querySelector('[data-tab=\"recommend\"]').click()")
time.sleep(1)
driver.save_screenshot(os.path.join(OUT, "06_recommend_dark.png"))
print("6/6 Recommend (dark)")

driver.quit()
print("Done — screenshots saved to", OUT)
