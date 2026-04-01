import time, os
from selenium import webdriver
from selenium.webdriver.edge.options import Options

OUT = os.path.join(os.path.dirname(__file__), "screenshots")
os.makedirs(OUT, exist_ok=True)

opts = Options()
opts.add_argument("--headless=new")
opts.add_argument("--window-size=1440,900")
opts.add_argument("--disable-gpu")
opts.add_argument("--force-device-scale-factor=2")

driver = webdriver.Edge(options=opts)
driver.get("file:///D:/cursor/ginnycursor/font-tool/presentation.html")
time.sleep(2)

slides_to_capture = [0, 1, 3, 5, 6, 7, 10, 11, 15]
for i in slides_to_capture:
    driver.execute_script(f"showSlide({i})")
    time.sleep(0.5)
    driver.save_screenshot(os.path.join(OUT, f"pres_{str(i+1).zfill(2)}.png"))
    print(f"Captured slide {i+1}")

driver.quit()
print("Done")
