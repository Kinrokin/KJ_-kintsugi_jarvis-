import tempfile
import unittest
from datetime import timedelta

from jarvis.common import Conflict, Refused, instant
from jarvis.household import Household


class HouseholdRecallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.h = Household(self.tmp.name)
        self.addCleanup(lambda: self.h.close())
        self.now = instant('2026-12-05T07:00:00Z')
        self.source = dict(title='Form', outcome='Return form', deadline=None)

    def reopen(self):
        self.h.close()
        self.h = Household(self.tmp.name)

    def test_cross_zone_day_matches_steps_and_recorded_completion(self):
        self.h.configure_routine(dict(id='west', version=1, title='Reset', anchor='event',
            event_name='returned', timezone='America/Los_Angeles', window_minutes=60,
            full_steps=['Clear', 'Wipe'], minimum_steps=['Clear'], max_nudges=0,
            quiet_start='01:00', quiet_end='05:00', kind='ordinary'), self.now)
        oid = self.h.record_anchor('west','arrived',self.now.isoformat(),self.now)
        self.h.command(dict(command_id='short',op='simplify'),self.now)
        self.reopen()
        view = self.h.snapshot(self.now)
        self.assertEqual((view['mode_date'],view['mode'],view['occurrences'][0]['display_variant']),
                         ('2026-12-05','minimum','minimum'))
        self.h.command(dict(command_id='done',op='done',object_id=oid,expected_revision=0),self.now)
        self.assertEqual(self.h.snapshot(self.now)['occurrences'][0]['completion_version'],'minimum')

    def test_changing_household_zone_keeps_original_tap_day_and_order(self):
        self.h.set_household_timezone('America/Los_Angeles')
        self.reopen()
        s = self.h.snapshot(self.now)
        ev = dict(version=1,source='user_report',occurred_at=self.now.isoformat(),household_instance=s['instance_id'])
        cmd = dict(command_id='delayed',op='simplify',timezone='America/Los_Angeles',client_event=ev)
        self.h.command(cmd,self.now+timedelta(days=1))
        self.assertEqual(self.h.snapshot(self.now)['mode_date'],'2026-12-04')
        self.assertEqual(self.h.snapshot(self.now)['mode'],'minimum')
        self.assertEqual(self.h.snapshot(self.now+timedelta(days=1))['mode'],'normal')
        self.h.set_household_timezone('America/Chicago')
        self.assertEqual(self.h.snapshot(self.now)['mode'],'minimum')
        self.h.command(dict(command_id='new',op='normal'),self.now+timedelta(minutes=5))
        self.h.command(dict(cmd,command_id='another-old'),self.now+timedelta(minutes=10))
        self.assertEqual(self.h.snapshot(self.now+timedelta(minutes=10))['mode'],'normal')
        self.reopen()
        self.assertEqual(self.h.household_timezone(),'America/Chicago')

    def test_reviewed_changes_redelivery_and_genuine_reversion(self):
        def deliver(claim,version=None):
            return self.h.import_email('demo','one',claim,self.now,source_revision=version)
        a=self.source
        b=dict(a,title='Updated form')
        c=dict(a,title='Final form')
        oid=deliver(a,'1')
        deliver(b,'2')
        deliver(b)
        deliver(c,'3')
        self.reopen()
        item=self.h.snapshot(self.now)['obligations'][0]
        self.assertEqual(item['contradictions'],[b,c])
        self.h.command(dict(command_id='choose',op='resolve_source',object_id=oid,
                            expected_revision=item['revision'],claim_index=1,resolution_note='Read updated form'),self.now)
        deliver(a,'1')
        deliver(a)
        self.assertFalse(self.h.snapshot(self.now)['obligations'][0]['needs_review'])
        with self.assertRaises(Conflict):
            deliver(c,'1')
        deliver(a,'4')
        self.assertEqual(self.h.snapshot(self.now)['obligations'][0]['contradictions'],[a])
