"""Trace a synthetic source across two local stores and an explicit household decision."""
import json
import sys
import socket
from contextlib import ExitStack
from unittest.mock import Mock, patch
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


def check(label, observed, expected):
    if observed != expected:
        raise RuntimeError(f"{label}: expected {expected!r}, observed {observed!r}")


def trace(root, interruption):
    # This is a single-threaded, in-process demonstration with no provider SDK.
    # Refuse any socket transport attempt in its fixture instead of asserting a write count.
    blocked = Mock(side_effect=RuntimeError("The handoff fixture attempted a network write"))
    with ExitStack() as stack:
        for method in ("connect", "connect_ex", "send", "sendall", "sendto", "sendmsg", "sendfile"):
            if hasattr(socket.socket, method):
                stack.enter_context(patch.object(socket.socket, method, blocked))
        result = trace_local(root, interruption)
        check("network transport attempts", blocked.call_count, 0)
        result["live_provider_writes"] = blocked.call_count
        return result


def trace_local(root, interruption):
    if interruption not in ("before_local_commit", "after_local_commit"):
        raise ValueError("Choose before_local_commit or after_local_commit")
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
    interrupted = worker.tick(fault=interruption)
    check("interruption reached", interrupted['errors'], ['SIMULATED_PROCESS_LOSS'])
    check("acknowledgments before recovery", interrupted['acknowledged'], 0)
    saved = inbox.summary()
    expected_saved = int(interruption == 'after_local_commit')
    check("receipts at interruption", saved['receipts'], expected_saved)
    check("candidates at interruption", saved['candidates'], expected_saved)
    check("transport before recovery", gw.get_submission_status(p,sid)['status'], 'stored')
    clock.advance(31)
    gw,inbox,worker = open_transport()
    recovered = worker.tick()
    check("recovery errors", recovered['errors'], [])
    check("acknowledgments on recovery", recovered['acknowledged'], 1)
    check("new candidates on recovery", recovered['staged'], 1 - expected_saved)
    check("duplicates recognized on recovery", recovered['duplicates'], expected_saved)
    transport = gw.get_submission_status(p,sid)['status']
    check("persisted acknowledgment", transport, 'locally_received')
    settled = inbox.summary()
    check("final receipt count", settled['receipts'], 1)
    check("final candidate count", settled['candidates'], 1)
    with inbox.store.connection() as db:
        row = db.execute('SELECT i.payload FROM inbox i JOIN candidates c ON c.id=i.candidate_id '
                         'WHERE i.submission_id=?',(sid,)).fetchone()
        if row is None:
            raise RuntimeError("The stored receipt has no matching staged candidate")
    delivered = json.loads(row[0])
    source = delivered['source_refs'][0]
    claim = delivered['claims']
    now = instant('2026-09-25T18:00:00Z')
    path = root/'household'
    h = Household(path)
    check("obligations before explicit selection", h.snapshot(now)['obligations'], [])
    # This is a simulated reviewer choosing one delivered source. The bridge itself
    # never acquires permission to insert obligations or mark work complete.
    oid = h.import_email('fictional-mail',source['object_id'],
        dict(title=claim['title'],outcome='Confirm revised pickup arrangement',deadline=claim['reported_instant']),now)
    def command(op,**fields):
        revision=h.snapshot(now)['obligations'][0]['revision']
        return h.command(dict(op=op,command_id='demo-'+op,object_id=oid,expected_revision=revision,**fields),now)
    initial = h.snapshot(now)['obligations'][0]['status']
    command('accept',criteria=['Arrange pickup'])
    h.record_automation(sid,{'submission_id':sid,'transport':transport},now)
    h.close()
    h = Household(path)
    try:
        state = h.snapshot(now)
        handoff_status = state['obligations'][0]['status']
        check("retained household identity", state['obligations'][0]['id'], oid)
        check("household state after transport", handoff_status, 'OPEN')
        check("transport report attribution", state['actions'][0]['status'], 'REPORTED_UNVERIFIED')
        command('condition',condition='Arrange pickup',value=True)
        command('complete_obligation')
        completed = h.snapshot(now)['obligations'][0]['status']
        command('reopen_obligation')
        reopened = h.snapshot(now)['obligations'][0]['status']
        check("household decision history", (initial,completed,reopened), ('CANDIDATE','DONE','OPEN'))
        return dict(interruption=interruption,recovered_acknowledgments=recovered['acknowledged'],
            staged_candidates=settled['candidates'],local_receipts=settled['receipts'],after_review=initial,
            after_handoff_and_reopen=handoff_status,after_user_completion=completed,after_user_undo=reopened,
            receipts_at_interruption=saved['receipts'],candidates_at_interruption=saved['candidates'],
            new_candidates_on_recovery=recovered['staged'],duplicates_on_recovery=recovered['duplicates'],
            persisted_transport=transport)
    finally:
        h.close()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as storage:
        print(json.dumps([trace(Path(storage)/fault,fault) for fault in
            ('before_local_commit','after_local_commit')],indent=2))
