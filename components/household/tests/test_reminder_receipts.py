"""Public delivery and observation evidence. Only temporary databases and invented cues."""
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from jarvis.common import instant, iso
from jarvis.household import Household
from jarvis.notifications import ack, dispatch, queue_event, subscribe
from jarvis.service_store import ServiceStore
from jarvis.runtime import Worker
from test_runtime_operations import cfg, subscription

T = instant('2026-09-25T14:00:00Z')
def at(seconds):
    return T+timedelta(seconds=seconds)


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config = cfg(self.temp.name)
        self.home = Path(self.config['home'])
        self.store = ServiceStore(self.home/'operations')
        self.addCleanup(self.store.close)
        subscribe(self.store, subscription(), at(-120))

    def queue(self):
        queue_event(self.store, dict(id='cue', due_at=iso(at(-20)), created=iso(at(-5)),
                    expires=iso(at(1000))), T)
        return dict(self.store.db.execute('SELECT * FROM notifications').fetchone())

    def test_quick_display_then_provider_then_open_and_repeated_display(self):
        row = self.queue()
        store = self.store
        class FastBrowser:
            def send(self, _, payload, ttl):
                ack(store,row['id'],payload['ack_token'],'displayed',at(1))
                return 201
        dispatch(store,FastBrowser(),T,receipt_clock=lambda:at(2))
        ack(store,row['id'],row['ack_token'],'displayed',at(3))
        ack(store,row['id'],row['ack_token'],'opened',at(5))
        ack(store,row['id'],row['ack_token'],'displayed',at(6))
        with tempfile.TemporaryDirectory() as output:
            conf=Path(output)/'config.json'; conf.write_text(json.dumps(self.config))
            script=Path(__file__).resolve().parents[1]/'scripts/runtime_operator.py'
            proc=subprocess.run([sys.executable,str(script),'--config',str(conf),'reminder-receipts'],
                                capture_output=True,text=True,check=True)
        self.assertNotIn(row['ack_token'],proc.stdout)
        self.assertNotIn('fcm.googleapis.com',proc.stdout)
        recent=json.loads(proc.stdout)['recent']
        self.assertEqual(len(recent),1)
        self.assertEqual(recent[0]['observations'],dict(due=iso(at(-20)),cue_created=iso(at(-5)),
            PUSH_ACCEPTED=iso(at(2)),displayed=iso(at(1)),opened=iso(at(5))))
        self.assertEqual(recent[0]['status'],'CLIENT_REPORTED_OPENED')

    def test_legacy_no_phase_times_are_synthesized(self):
        row=self.queue()
        self.store.db.execute('DROP TABLE notification_receipts')
        self.store.db.execute("UPDATE notifications SET status='CLIENT_REPORTED_OPENED',client_report=?",(iso(at(1)),))
        reopened=ServiceStore(self.home/'operations')
        try:
            current=reopened.recent_notification_receipts()[0]
            self.assertEqual(current['observations'],{})
            self.assertEqual(current['status'],'CLIENT_REPORTED_OPENED')
            ack(reopened,row['id'],row['ack_token'],'displayed',at(100))
            self.assertEqual(reopened.recent_notification_receipts()[0]['observations'],{'displayed':iso(at(100))})
        finally:reopened.close()

    def test_runtime_retains_original_due_when_tick_is_late(self):
        h=Household(self.home/'household')
        try:
            spec=dict(id='pickup',version=1,title='Fictional pickup',anchor='event',event_name='arrived',
                      timezone='UTC',window_minutes=60,full_steps=['Check'],minimum_steps=['Check'],max_nudges=2,
                      quiet_start='01:00',quiet_end='05:00',kind='ordinary')
            h.configure_routine(spec,at(-90)); h.record_anchor('pickup','fictional-arrival',iso(at(-40)),at(-40))
            self.config.update(origin='https://phone.invalid:8765',tls_cert='fixture.crt',tls_key='fixture.key')
            self.config['push']['enabled']=True
            class ControlledProvider:
                def send(self,*args):return 201
            worker=Worker(self.config,push_sender=ControlledProvider())
            worker.cycle(T,lane='household')
            first=self.store.recent_notification_receipts()[0]['observations']
            self.assertEqual(first['due'],iso(at(-40)))
            self.assertEqual(first['cue_created'],iso(T))
            self.assertNotIn('displayed',first)
            self.assertEqual(h.snapshot(T)['occurrences'][0]['status'],'OPEN')
        finally:h.close()
