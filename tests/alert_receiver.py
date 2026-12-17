"""Test durable alert receipts, identity isolation and recovery from a failed write."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lockbox.alert_receiver import AlertReceiver
from lockbox.core import Lockbox, Sensors


EXIT_CODES = {'before_commit': 81, 'after_commit_before_ack': 82}
interruption_evidence = {}


def interrupt_receipt(path, stage):
    """Child process only. Exit without running SQLite or Python cleanup."""
    sender = Lockbox(auto_ack=False, secure_mode=True, state_path=path.with_suffix('.json'))
    sender.tick(1, Sensors(impact=True))
    alert, = sender.pending
    receiver = AlertReceiver(path)
    if stage == 'before_commit':
        # The row has been inserted but SQLite has not finished the statement.
        receiver.connection.create_function('interrupt_write', 0, lambda: os._exit(81))
        receiver.connection.execute("""
            CREATE TEMP TRIGGER interrupt AFTER INSERT ON receipts
            BEGIN SELECT interrupt_write(); END
        """)
    receiver.receive(alert, lambda session, event_id: os._exit(82))
    raise AssertionError('The requested interruption did not occur')


class AlertReceiverTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        directory = temp.name
        self.path = Path(directory) / 'receiver.sqlite3'
        self.alert = {'session': 'box-a', 'id': 1, 'kind': 'tamper'}

    def open_receiver(self):
        receiver = AlertReceiver(self.path)
        self.addCleanup(receiver.close)
        return receiver

    def test_retry_after_reopen_preserves_first_receipt_and_payload(self):
        with closing(AlertReceiver(self.path)) as first:
            self.assertTrue(first.record(self.alert))
        receiver = self.open_receiver()
        self.assertFalse(receiver.record({**self.alert, 'kind': 'different'}))
        self.assertEqual(receiver.sessions(), {'box-a': [1]})
        with closing(sqlite3.connect(self.path)) as connection:
            rows = connection.execute('SELECT event_json FROM receipts').fetchall()
        self.assertEqual([json.loads(payload) for payload, in rows], [self.alert])

    def test_live_receivers_share_identity_without_confusing_sessions(self):
        first = self.open_receiver()
        second = self.open_receiver()
        self.assertTrue(first.record(self.alert))
        self.assertFalse(second.record(self.alert))
        self.assertTrue(second.record({**self.alert, 'session': 'box-b'}))
        self.assertEqual(first.sessions(), {'box-a': [1], 'box-b': [1]})

    def test_storage_failure_does_not_report_acceptance(self):
        receiver = self.open_receiver()
        with closing(sqlite3.connect(self.path)) as other_writer:
            other_writer.execute('BEGIN IMMEDIATE')
            with self.assertRaises(sqlite3.OperationalError):
                receiver.record(self.alert)
            other_writer.rollback()
        self.assertEqual(receiver.sessions(), {})
        self.assertTrue(receiver.record(self.alert))

    def test_commit_failure_withholds_ack_until_retry(self):
        receiver = self.open_receiver()
        acknowledge = Mock()
        # In rollback-journal mode a reader permits the INSERT but blocks COMMIT.
        receiver.connection.execute('PRAGMA journal_mode=DELETE')
        with closing(sqlite3.connect(self.path)) as reader:
            reader.execute('BEGIN')
            reader.execute('SELECT * FROM receipts').fetchall()
            with self.assertRaises(sqlite3.OperationalError):
                receiver.receive(self.alert, acknowledge)
        acknowledge.assert_not_called()
        self.assertEqual(receiver.sessions(), {})
        self.assertTrue(receiver.receive(self.alert, acknowledge))
        acknowledge.assert_called_once_with('box-a', 1)

    def test_conflicting_payload_never_acknowledged(self):
        receiver = self.open_receiver()
        receiver.record(self.alert)
        acknowledge = Mock()
        with self.assertRaisesRegex(ValueError, 'conflicts'):
            receiver.receive({**self.alert, 'kind': 'different'}, acknowledge)
        acknowledge.assert_not_called()
        # JSON key order may change during retransmission.
        self.assertFalse(receiver.receive(dict(reversed(self.alert.items())), acknowledge))
        acknowledge.assert_called_once_with('box-a', 1)

    def check_interruption(self, stage, expected_receipts):
        child = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), '--interrupt', stage, str(self.path)],
            cwd=ROOT, timeout=15,
        )
        self.assertEqual(child.returncode, EXIT_CODES[stage])
        sender = Lockbox(auto_ack=False, secure_mode=True, state_path=self.path.with_suffix('.json'),
                         start_time=2)
        self.assertTrue(sender.recovered and sender.security.lockdown)
        alert, = [event for event in sender.pending if event['kind'] == 'tamper']
        self.assertEqual(sender.delivered, [])
        receiver = self.open_receiver()
        before = receiver.sessions().get(sender.session, []).count(alert['id'])
        self.assertEqual(before, expected_receipts)
        # Replay the original alert, then drain the recovery event as Webots does.
        created = receiver.receive(alert, sender.acknowledge)
        self.assertEqual(created, expected_receipts == 0)
        self.assertNotIn(alert, sender.pending)
        for event in sender.pending.copy():
            receiver.receive(event, sender.acknowledge)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone(), ('ok',))
            rows = db.execute('SELECT event_json FROM receipts WHERE session=? AND event_id=?',
                              (sender.session, alert['id'])).fetchall()
        self.assertEqual([json.loads(row[0]) for row in rows], [alert])
        self.assertEqual(sender.delivered.count(alert), 1)
        self.assertEqual(sender.pending, [])
        interruption_evidence[stage] = {
            'receipts_before_retry': before,
            'receipts_after_retry': len(rows),
            'tamper_acknowledgments': sender.delivered.count(alert),
            'sender_queue': len(sender.pending),
            'lockdown_restored': sender.security.lockdown,
        }

    def test_interruption_before_commit(self):
        self.check_interruption('before_commit', 0)

    def test_interruption_after_commit_before_ack(self):
        self.check_interruption('after_commit_before_ack', 1)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--interrupt']:
        interrupt_receipt(Path(sys.argv[3]), sys.argv[2])
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(AlertReceiverTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {
        'passed': result.wasSuccessful(),
        'tests_run': result.testsRun,
        'failures': [str(test) for test, _ in result.failures],
        'errors': [str(test) for test, _ in result.errors],
        'process_interruptions': interruption_evidence,
    }
    (ROOT/'results/alert_receiver.json').write_text(json.dumps(report, indent=2) + '\n')
    raise SystemExit(0 if report['passed'] else 1)
