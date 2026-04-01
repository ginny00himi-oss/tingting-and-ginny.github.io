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

captures = [
    (0, "qa_01_title"),
    (1, "qa_02_q1"),
    (2, "qa_03_a1"),
    (3, "qa_04_q2"),
    (4, "qa_05_a2"),
    (5, "qa_06_q3"),
    (8, "qa_09_q4"),
    (10, "qa_11_q5"),
    (14, "qa_15_q6"),
    (16, "qa_17_q7"),
    (20, "qa_21_closing"),
]

for idx, name in captures:
    driver.execute_script(f"showSlide({idx})")
    time.sleep(0.4)
    driver.save_screenshot(os.path.join(OUT, f"{name}.png"))
    print(f"Captured {name} (slide {idx+1})")

driver.quit()
print("Done")
