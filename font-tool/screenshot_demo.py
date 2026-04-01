import time, os
from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By

OUT = os.path.join(os.path.dirname(__file__), "screenshots")
POSTER = os.path.join(OUT, "giselle_poster.png")

opts = Options()
opts.add_argument("--headless=new")
opts.add_argument("--window-size=1440,900")
opts.add_argument("--disable-gpu")
opts.add_argument("--force-device-scale-factor=2")

driver = webdriver.Edge(options=opts)
driver.get("http://localhost:8000")
time.sleep(3)

file_input = driver.find_element(By.ID, "file-input")
file_input.send_keys(POSTER)
print("Image uploaded")
time.sleep(1)
driver.save_screenshot(os.path.join(OUT, "demo_01_recognizing.png"))
print("1 - Recognizing state")

time.sleep(5)
try:
    alert = driver.switch_to.alert
    alert.accept()
    print("Alert dismissed")
except:
    pass

time.sleep(1)

manual_input = driver.find_element(By.ID, "manual-font-input")
manual_input.clear()
manual_input.send_keys("Akzidenz-Grotesk")
driver.find_element(By.ID, "btn-manual-search").click()
print("Manual search triggered")
time.sleep(2)
driver.save_screenshot(os.path.join(OUT, "demo_02_result.png"))
print("2 - Search result")

time.sleep(10)
driver.save_screenshot(os.path.join(OUT, "demo_03_knowledge.png"))
print("3 - Knowledge card loaded")

driver.execute_script("window.scrollTo(0, 400)")
time.sleep(1)
driver.save_screenshot(os.path.join(OUT, "demo_04_knowledge_mid.png"))
print("4 - Knowledge mid scroll")

driver.execute_script("window.scrollTo(0, 800)")
time.sleep(1)
driver.save_screenshot(os.path.join(OUT, "demo_05_knowledge_bottom.png"))
print("5 - Knowledge bottom")

driver.quit()
print("Done")
