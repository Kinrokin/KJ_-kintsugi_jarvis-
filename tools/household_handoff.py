"""Trace a synthetic source across two local stores and an explicit household decision."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'components/household'), str(ROOT / 'components/bridge')]
from jarvis.common import instant
from jarvis.household import Household
from kintsugi_bridge.auth import FixtureIdentityVerifier, Identity
from kintsugi_bridge.common import FakeClock, canonical
from kintsugi_bridge.gateway import Gateway
from kintsugi_bridge.inbox import LocalInbox
from kintsugi_bridge.schema import example_candidate
from kintsugi_bridge.worker import ConsumerWorker


def trace(root, interruption):
    clock = FakeClock()
    auth = FixtureIdentityVerifier(clock)
    p = auth.issue(Identity('spark-demo','producer','demo_queue',
        frozenset({'candidate:submit','candidate:status'}),frozenset({('gmail','demo_mail')})))
    c = auth.issue(Identity('pi-demo','consumer','demo_queue',
        frozenset({'delivery:lease','delivery:ack','delivery:history'})))
    def open_transport():
        gateway = Gateway(root/'queue.sqlite',auth,clock)
        inbox = LocalInbox(root/'inbox.sqlite',gateway.gateway_id,'demo_queue','pi-demo',
            {('spark-demo','gmail','demo_mail'):'fictional-mail'},clock=clock)
        return gateway,inbox,ConsumerWorker(gateway,inbox,c,clock)
    gw,inbox,worker = open_transport()
    first = gw.submit_candidate(p,canonical(example_candidate()))
    sid = first['submission_id']
    assert worker.tick(fault=interruption)['errors'] == ['SIMULATED_PROCESS_LOSS']
    clock.advance(31)
    gw,inbox,worker = open_transport()
    recovered = worker.tick()
    assert recovered['acknowledged'] == 1
    with inbox.store.connection() as db:
        row = db.execute('SELECT payload FROM inbox WHERE submission_id=?',(sid,)).fetchone()
        assert db.execute('SELECT COUNT(*) FROM inbox').fetchone()[0] == 1
        assert db.execute('SELECT COUNT(*) FROM candidates').fetchone()[0] == 1
    delivered = json.loads(row[0])
    source = delivered['source_refs'][0]
    claim = delivered['claims']
    now = instant('2026-09-25T18:00:00Z')
    path = root/'household'
    h = Household(path)
    assert not h.snapshot(now)['obligations']
    # This is a simulated reviewer choosing one delivered source. The bridge itself
    # never acquires permission to insert obligations or mark work complete.
    oid = h.import_email('fictional-mail',source['object_id'],
        dict(title=claim['title'],outcome='Confirm revised pickup arrangement',deadline=claim['reported_instant']),now)
    def command(op,**fields):
        revision=h.snapshot(now)['obligations'][0]['revision']
        return h.command(dict(op=op,command_id='demo-'+op,object_id=oid,expected_revision=revision,**fields),now)
    initial = h.snapshot(now)['obligations'][0]['status']
    command('accept',criteria=['Arrange pickup'])
    h.record_automation(sid,{'submission_id':sid,'transport':gw.get_submission_status(p,sid)['status']},now)
    h.close()
    h = Household(path)
    try:
        state = h.snapshot(now)
        assert state['obligations'][0]['id'] == oid and state['obligations'][0]['status'] == 'OPEN'
        assert state['actions'][0]['status'] == 'REPORTED_UNVERIFIED'
        command('condition',condition='Arrange pickup',value=True)
        command('complete_obligation')
        completed = h.snapshot(now)['obligations'][0]['status']
        command('reopen_obligation')
        reopened = h.snapshot(now)['obligations'][0]['status']
        assert (initial,completed,reopened) == ('CANDIDATE','DONE','OPEN')
        return dict(interruption=interruption,recovered_acknowledgments=recovered['acknowledged'],
            staged_candidates=1,local_receipts=1,after_review=initial,after_handoff_and_reopen='OPEN',
            after_user_completion=completed,after_user_undo=reopened,live_provider_writes=0)
    finally:
        h.close()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as storage:
        print(json.dumps([trace(Path(storage)/fault,fault) for fault in
            ('before_local_commit','after_local_commit')],indent=2))
