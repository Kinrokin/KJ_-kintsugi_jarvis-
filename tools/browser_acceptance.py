"""Optional desktop Chromium acceptance. No handset or provider connection is used."""
from pathlib import Path
import argparse,tempfile,threading,sys,json
from unittest.mock import patch
from playwright.sync_api import sync_playwright,expect
ap=argparse.ArgumentParser(description="Exercise the local household UI on disposable synthetic records at 390 x 844.")
ap.add_argument('--chromium',required=True,type=Path,help='Path to an installed Chromium executable')
args=ap.parse_args()
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'components/household'))
from jarvis.web import LocalUI
from jarvis.household import Household
from jarvis.common import instant
now=instant('2026-12-05T07:00:00Z')
with tempfile.TemporaryDirectory() as temp,patch('jarvis.household.now_utc',return_value=now):
 h=Household(temp)
 for i in range(13):
  h.configure_routine(dict(id=f'r{i:02}',version=1,title=f'Routine {i:02}',anchor='event',event_name='arrived',
   timezone='America/Los_Angeles',window_minutes=60,full_steps=['Clear','Wipe'],minimum_steps=['Clear'],max_nudges=0,
   quiet_start='01:00',quiet_end='05:00',kind='ordinary'),now)
  h.record_anchor(f'r{i:02}',f'event-{i}',now.isoformat(),now)
 for i in range(21):h.command(dict(command_id=f'cap{i}',op='capture',text=f'Capture {i:02}'),now)
 h.close()
 server=LocalUI(temp,0,'synthetic-browser-login');thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 try:
  with sync_playwright() as pw:
   b=pw.chromium.launch(executable_path=str(args.chromium.resolve()),args=['--no-sandbox'])
   page=b.new_page(viewport={'width':390,'height':844})
   page.clock.install(time=now)
   page.goto('http://127.0.0.1:'+str(server.server_port))
   page.locator('#token').fill('synthetic-browser-login');page.get_by_role('button',name='Open today').click()
   page.wait_for_selector('#workspace:visible')
   page.get_by_role('button',name='Simplify today').click()
   expect(page.locator('#mode')).to_have_text('Minimum day')
   expect(page.locator('#queueStatus')).to_have_text('No queued changes.')
   expect(page.locator('#routines article')).to_have_count(12)
   assert set(page.locator('#routines .steps').all_text_contents())=={'Clear'}
   page.locator('#moreRoutines').focus();page.keyboard.press('Enter')
   expect(page.locator('#routines article')).to_have_count(13)
   assert page.evaluate("document.activeElement===document.querySelectorAll('#routines article')[12]")
   name=page.locator('#routines article').last.locator('h3').inner_text()
   page.locator('#routines article').last.get_by_role('button',name='Done',exact=True).click()
   page.wait_for_selector('#routines .completed')
   page.locator('#moreCaptures').focus();page.keyboard.press('Enter')
   expect(page.locator('#captures article')).to_have_count(21)
   assert page.evaluate("document.activeElement===document.querySelectorAll('#captures article')[20]")
   page.locator('#captures article').filter(has_text='Capture 00').get_by_role('button').click()
   expect(page.locator('#obligations h3')).to_have_text('Capture 00')
   page.reload();page.wait_for_selector('#workspace:visible')
   expect(page.locator('#obligations h3')).to_have_text('Capture 00')
   assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
   h=Household(temp)
   try:
    snapshot=h.snapshot(now);done=[r for r in snapshot['occurrences'] if r['status']=='DONE']
    assert len(done)==1 and done[0]['title']==name and done[0]['completion_version']=='minimum'
    print(json.dumps(dict(browser=b.version,viewport=[390,844],time_household=snapshot['mode_date'],
      routine_zone=done[0]['timezone'],banner=page.locator('#mode').inner_text(),revealed_routines=13,
      revealed_captures=21,completion=done[0]['completion_version'],oldest_capture_converted='Capture 00',
      keyboard_focus=True,after_reload=True,overflow=False,transport='live loopback HTTP and SQLite; all household data and login synthetic'),indent=2))
   finally:h.close()
   b.close()
 finally:server.shutdown();server.server_close();thread.join()
