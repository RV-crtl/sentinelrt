"""Optional browser integration test: pip install playwright; install Chromium."""
from pathlib import Path
import os,tempfile
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parent
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,headless=True,args=['--no-sandbox']);page=b.new_page(accept_downloads=True,viewport={'width':1300,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content((ROOT/'SentinelRT_Workbench.html').read_text());expect(page.locator('#metrics')).to_contain_text('384');page.select_option('#filter','defect');page.get_by_role('button',name='Tick 4',exact=True).click();expect(page.locator('#controller')).to_have_text('bad_range');expect(page.locator('#permission')).to_have_text('INHIBITED')
    with page.expect_download() as d:page.click('#repro')
    f=Path(d.value.path());assert len(f.read_text().splitlines())==1;assert f.read_text().startswith('0 3 ')
    page.click('#clear');page.select_option('#preset','mixed');page.click('#apply');page.click('#pair');assert len(page.input_value('#plan').splitlines())==2
    with page.expect_download() as d:page.click('#download')
    data=Path(d.value.path()).read_bytes();assert len(data.splitlines())==2
    if os.environ.get('SRT_BROWSER_PLAN'):Path(os.environ['SRT_BROWSER_PLAN']).write_bytes(data)
    page.locator('#import').set_input_files(str(ROOT/'host-demo.json'));expect(page.locator('#evidenceStatus')).to_contain_text('posix-socketpair');expect(page.locator('#metrics')).to_contain_text('32');page.locator('#import').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'});expect(page.locator('#evidenceStatus')).to_contain_text('Import rejected');page.select_option('#dataset','native');page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.set_viewport_size({'width':1300,'height':900});
    if os.environ.get('SRT_SCREENSHOT'):page.screenshot(path=os.environ['SRT_SCREENSHOT'],full_page=True)
    assert not errors,errors;print('Chromium: replay, defect containment, reproduction, paired scenario export, valid/invalid import and mobile layout passed');b.close()
