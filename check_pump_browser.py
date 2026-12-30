from playwright.sync_api import sync_playwright
import json,sys,os
sys.path.insert(0,os.getcwd())
from verify_pump import verify
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',args=['--no-sandbox'])
 for width in (390,1440):
  page=b.new_page(viewport={'width':width,'height':930})
  page.on('pageerror',lambda e:print(e))
  page.goto('http://127.0.0.1:8845/pump.html')
  page.wait_for_selector('#result',timeout=3000)
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  def save(path):
   with page.expect_download() as out:page.click('#download')
   out.value.save_as(path)
   return json.load(open(path))
  r=save('/tmp/actual-pump.json')
  print(width,verify(r),r['stats'])
  page.click('#own')
  page.fill('#train','1,99\n2,96\n3,91\n4,84')
  page.fill('#targets','5,77\n6,70')
  page.click('#lock')
  pin=page.inner_text('#pin')
  page.fill('#test','4,76\n6,64');page.click('#score');assert page.inner_text('#error')
  page.fill('#test','5,75\n6,64');page.click('#score')
  assert verify(save('/tmp/custom.json'),pin)=='Advance to review'
  page.fill('#test','5,71');assert page.is_hidden('#result')
  page.click('#reset');assert page.is_enabled('#train')
 b.close()
