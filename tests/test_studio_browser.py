from playwright.sync_api import sync_playwright
from pathlib import Path
import json, os, sys, tempfile
REPORT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/"studio/SentinelRT_Studio.html"
OUTPUT=Path(tempfile.mkdtemp(prefix="sentinelrt-studio-test-"))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,headless=True,args=['--no-sandbox']); page=b.new_page(viewport={'width':1450,'height':1000},accept_downloads=True); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content(REPORT.read_text(encoding='utf-8'));page.wait_for_selector('#workspace:visible');assert '60/60' in page.locator('#metrics').inner_text()
 page.get_by_role('button',name='10 ms deadline, 9 ms delay, 3 accepted of 10').click();assert '210/210' in page.locator('#metrics').inner_text();assert 'delay 9 ms' in page.locator('#run-info').inner_text()
 page.locator('#trial').select_option('3');page.locator('#timeline button').nth(3).click();assert 'Tick 4 / 8' in page.locator('#tick-heading').inner_text()
 with page.expect_download() as d:page.locator('#csv').click()
 assert len(Path(d.value.path()).read_text().splitlines())==9
 with page.expect_download() as d:page.locator('#summary').click()
 assert json.loads(Path(d.value.path()).read_text())['passed']==210
 page.locator('#overshoot').fill('0');page.locator('#budget').click();assert '133/133' in page.locator('#budget-result').inner_text()
 with page.expect_download() as d:page.locator('#budget-export').click()
 assert json.loads(Path(d.value.path()).read_text())['thresholds']['overshoot']==0
 page.locator('#dataset').select_option('1');assert 'posix-socketpair' in page.locator('#status').inner_text()
 page.locator('#dataset').select_option('0');page.locator('#suite').select_option('regression');page.locator('#condition').select_option(label='sensor_stall / 20 ms / delay 80 ms');page.locator('#timeline button').nth(3).click();assert 'timeout' in page.locator('#sensor').inner_text();assert 'skipped' in page.locator('#controller').inner_text();assert 'INHIBITED' in page.locator('#permission').inner_text()
 page.locator('#play').click();page.wait_for_timeout(850);assert 'Tick 5 / 8' in page.locator('#tick-heading').inner_text();page.locator('#play').click()
 page.locator('#cs').fill('5');page.locator('#contract').click();assert 'Invalid' in page.locator('#contract-status').inner_text();page.locator('#cs').fill('80')
 with page.expect_download() as d:page.locator('#contract').click()
 (OUTPUT/'studio_test.srt').write_bytes(Path(d.value.path()).read_bytes())
 assert 'contract studio_test 20 3 1 80' in (OUTPUT/'studio_test.srt').read_text()
 page.screenshot(path=str(OUTPUT/'preview.png'),full_page=True)
 page=b.new_page(viewport={'width':390,'height':844});page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(REPORT.read_text(encoding='utf-8'));assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
 assert not errors,errors
 b.close()
print(f'Generated test contract and preview in {OUTPUT}')
print('PASS browser: initial display, dataset switch, boundary selection, trial replay, CSV, JSON, budget export, contract validation and export, mobile overflow, zero JS exceptions')
