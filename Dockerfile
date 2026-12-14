FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends wget ca-certificates \
 && wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb \
 && apt-get install -y /tmp/chrome.deb \
 && rm -rf /tmp/chrome.deb /var/lib/apt/lists/*
WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python -c "from selenium import webdriver; o = webdriver.ChromeOptions(); o.add_argument('--headless=new'); o.add_argument('--no-sandbox'); webdriver.Chrome(options=o).quit()"
COPY . .
CMD ["pytest", "-v", "--junitxml=results/report.xml"]
