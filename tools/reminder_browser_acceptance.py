"""Exercise the real local worker through desktop Chromium with provider delivery simulated."""
from pathlib import Path
import argparse, base64, json, sys, tempfile, threading, time
from datetime import timedelta
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'components/household'))
from jarvis.common import iso, now_utc
from jarvis.notifications import dispatch, queue_event, subscribe
from jarvis.service_store import ServiceStore
from jarvis.web import LocalUI


def wait_for(page, test):
    end = time.monotonic() + 8
    while time.monotonic() < end:
        if test():
            return
        page.wait_for_timeout(50)
    raise AssertionError('Timed out waiting for the browser or receipt')


def run(chromium):
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        root = Path(temp)
        store = ServiceStore(root/'operations')
        def key(raw):
            return base64.urlsafe_b64encode(raw).decode().rstrip('=')
        subscribe(store, {'endpoint':'https://fcm.googleapis.com/fcm/send/fixture',
                          'keys':{'p256dh':key(b'\x04'+bytes(64)), 'auth':key(bytes(16))}},
                  now_utc()-timedelta(minutes=1))
        server = LocalUI(root/'household', 0, 'fictional-login', operations_config={'home':temp})
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        origin = 'http://127.0.0.1:'+str(server.server_port)
        try:
            with pw.chromium.launch_persistent_context(root/'browser', executable_path=str(chromium),
                    args=['--no-sandbox','--disable-background-networking']) as ctx:
                ctx.grant_permissions(['notifications'],origin=origin)
                main = ctx.pages[0]
                dev = ctx.new_cdp_session(main)
                registrations = []
                dev.on('ServiceWorker.workerRegistrationUpdated',
                       lambda event: registrations.extend(event['registrations']))
                dev.send('ServiceWorker.enable')
                main.goto(origin)
                main.evaluate("async () => {await navigator.serviceWorker.ready}")
                wait_for(main,lambda: any(r['scopeURL']==origin+'/' and not r['isDeleted'] for r in registrations))
                reg_id = next(r['registrationId'] for r in registrations if r['scopeURL']==origin+'/' and not r['isDeleted'])

                class ControlledProvider:
                    def send(self, _subscription, payload, _ttl):
                        self.payload=payload
                        return 201
                def issue(label):
                    dt=now_utc()
                    queue_event(store,{'id':label,'created':iso(dt),'due_at':iso(dt-timedelta(seconds=3)),
                                       'expires':iso(dt+timedelta(minutes=3))},dt)
                    provider=ControlledProvider()
                    dispatch(store,provider,dt)
                    return provider.payload
                def deliver(payload):
                    dev.send('ServiceWorker.deliverPushMessage',
                             {'origin':origin, 'registrationId':reg_id, 'data':json.dumps(payload)})
                def observed(p):
                    return next(x for x in store.recent_notification_receipts() if x['id']==p['id'])['observations']
                def native_list():
                    return main.evaluate("""async()=> (await (await navigator.serviceWorker.ready).getNotifications())
                        .map(n=>({tag:n.tag, title:n.title,body:n.body}))""")
                dev.send('Browser.setPermission',{'permission':{'name':'notifications'},'setting':'granted','origin':origin})
                if main.evaluate('Notification.permission')!='granted':
                    blocked=issue('refused-by-browser')
                    deliver(blocked)
                    wait_for(main,lambda:'display_failed' in observed(blocked))
                    assert 'displayed' not in observed(blocked)
                    assert native_list()==[]
                    return dict(browser=ctx.browser.version,scope='Desktop Chromium refused notification display.',
                                phase_checks=['real worker reported native showNotification failure','no displayed or opened receipt'],
                                foreground_display='NOT_EXERCISED',handset_observed=False,human_observed=False,real_provider=False)
                first=issue('foreground')
                deliver(first)
                wait_for(main,lambda: 'displayed' in observed(first))
                before=observed(first)['displayed']
                wait_for(main,lambda:any(n['tag']==first['id'] for n in native_list()))
                deliver(first)
                main.wait_for_timeout(250)
                assert observed(first)['displayed']==before
                bits=native_list()
                assert len([n for n in bits if n['tag']==first['id']])==1
                assert all(n['title']=='JARVIS — private reminder' for n in bits)
                background=issue('no-household-window')
                main.goto('about:blank')
                deliver(background)
                wait_for(main,lambda:'displayed' in observed(background))
                main.goto(origin)
                main.evaluate("async()=>await navigator.serviceWorker.ready.then(()=>true)")
                assert len([n for n in native_list() if n['tag']==background['id']])==1
                denied=issue('denied')
                dev.send('Browser.setPermission',{'permission':{'name':'notifications'},'setting':'denied','origin':origin})
                assert main.evaluate("Notification.permission")=='denied'
                deliver(denied)
                wait_for(main,lambda:'display_failed' in observed(denied))
                assert 'displayed' not in observed(denied)
                assert all('opened' not in observed(p) for p in (first,background,denied))
                return dict(browser=ctx.browser.version,scope='Desktop Chromium, disposable profile, local HTTP/SQLite, injected push events and controlled provider returns.',
                            phase_checks=['foreground display','duplicate retained first receipt and one OS-service listing',
                                'no household document open','denied permission makes no display claim'],
                            handset_observed=False, human_observed=False, real_provider=False)
        finally:
            server.shutdown();server.server_close();thread.join();store.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chromium',required=True,type=Path)
    print(json.dumps(run(parser.parse_args().chromium.resolve()),indent=2))
