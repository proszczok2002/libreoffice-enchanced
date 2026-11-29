"""Check failure recovery in the LibreOffice queue without a local COM server."""

import ast
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
from types import SimpleNamespace
import unittest
from unittest.mock import Mock


SOURCE_DIRECTORY = Path(__file__).resolve().parents[1] / "addon/appModules/libreofficeEnchanced"


def load_class(file_name, name, namespace):
    # Keep NVDA and COM out of unit tests while executing the production code.
    source = SOURCE_DIRECTORY / file_name
    parsed = ast.parse(source.read_text(encoding="utf-8"))
    parsed.body = [node for node in parsed.body if isinstance(node, ast.ClassDef) and node.name == name]
    exec(compile(parsed, str(source), "exec"), namespace)
    return namespace[name]


class OfficeWorkerTests(unittest.TestCase):
    def setUp(self):
        self.office = SimpleNamespace(close=Mock())
        self.connect = Mock(return_value=self.office)
        self.initialize = Mock()
        self.uninitialize = Mock()
        self.log = Mock()
        self.events = Queue()
        self.complete = Mock()

        self.namespace = {
            "OfficeConnection": self.connect,
            "CoInitialize": self.initialize,
            "CoUninitialize": self.uninitialize,
            "OFFICE_ERRORS": (AttributeError, LookupError, OSError, TypeError, ValueError),
            "Thread": Thread,
            "Queue": Queue,
            "log": self.log,
            "queueHandler": SimpleNamespace(
                eventQueue=self.events,
                queueFunction=lambda queue, callback, value: queue.put((callback, value)),
            ),
        }
        self.worker = load_class("office.py", "OfficeWorker", self.namespace)(1)
        self.addCleanup(self._shutdown)

    def _shutdown(self):
        self.worker.close()
        thread = self.worker._thread
        if thread is not None:
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())

    def _submit(self, action):
        self.worker.submit(action, lambda: True, self.complete)

    def _dispatch_result(self):
        callback, value = self.events.get(timeout=2)
        callback(value)
        return value

    def test_unexpected_request_error_delivers_failure_and_keeps_the_worker(self):
        self._submit(Mock(side_effect=RuntimeError("bad request")))
        self.assertIsNone(self._dispatch_result())
        thread = self.worker._thread
        self._submit(lambda _office: 17)
        self.assertEqual(self._dispatch_result(), 17)

        self.assertIs(self.worker._thread, thread)
        self.initialize.assert_called_once_with()
        self.connect.assert_called_once_with(1)
        self.log.exception.assert_called_once()
        self.assertEqual(self.complete.call_count, 2)

    def test_failed_com_initialization_delivers_failure_and_retries(self):
        self.initialize.side_effect = [RuntimeError("initialization failed"), None]
        first_action = Mock()
        self._submit(first_action)
        self.assertIsNone(self._dispatch_result())
        first_action.assert_not_called()

        self._submit(lambda _office: "ready")
        self.assertEqual(self._dispatch_result(), "ready")
        self.assertEqual(self.initialize.call_count, 2)
        self.connect.assert_called_once_with(1)

    def test_failed_connection_creation_does_not_reinitialize_com(self):
        self.connect.side_effect = [OSError("connection failed"), self.office]
        self._submit(Mock())
        self.assertIsNone(self._dispatch_result())

        self._submit(lambda office: office)
        self.assertIs(self._dispatch_result(), self.office)
        self.initialize.assert_called_once_with()
        self.assertEqual(self.connect.call_count, 2)

    def test_submitting_after_a_thread_stops_creates_a_fresh_worker(self):
        stopped = Thread(target=lambda: None)
        stopped.start()
        stopped.join(timeout=2)
        self.worker._thread = stopped

        self._submit(lambda _office: "ready")
        self.assertEqual(self._dispatch_result(), "ready")
        self.assertIsNot(self.worker._thread, stopped)

    def test_failed_thread_start_reports_failure_without_leaving_an_action_queued(self):
        broken_thread = SimpleNamespace(start=Mock(side_effect=RuntimeError("start failed")))
        self.namespace["Thread"] = Mock(side_effect=[broken_thread, Thread(target=self.worker._run, daemon=True)])
        first_action = Mock()
        self._submit(first_action)
        self.assertIsNone(self._dispatch_result())

        self._submit(lambda _office: "ready")
        self.assertEqual(self._dispatch_result(), "ready")
        first_action.assert_not_called()

    def test_canceled_failed_job_does_not_deliver_a_callback(self):
        canceled = Event()

        def cancel_then_fail(_office):
            canceled.set()
            raise RuntimeError("failure after cancellation")

        stale_result = Mock()
        self.worker.submit(cancel_then_fail, lambda: not canceled.is_set(), stale_result)
        self._submit(lambda _office: "ready")
        self.assertEqual(self._dispatch_result(), "ready")
        stale_result.assert_not_called()
        self.assertTrue(self.events.empty())

    def test_canceled_after_completion_is_queued_does_not_announce(self):
        canceled = Event()
        self.worker.submit(lambda _office: "old window", lambda: not canceled.is_set(), self.complete)

        delivery, value = self.events.get(timeout=2)
        canceled.set()
        delivery(value)

        self.complete.assert_not_called()


class FakeCOMError(Exception):
    pass


class FakePortableTransportError(OSError):
    pass


class OfficeConnectionTests(unittest.TestCase):
    def setUp(self):
        self.python = SimpleNamespace(is_file=Mock(return_value=True))
        self.executable = SimpleNamespace(with_name=Mock(return_value=self.python))
        self.profile_args = ()
        self.launch_info = Mock(return_value=(self.executable, self.profile_args, True))
        self.is_registered = Mock(return_value=True)
        self.model = object()
        self.private_desktop = SimpleNamespace(getCurrentComponent=Mock(return_value=self.model))
        self.private_bridge = SimpleNamespace(
            closed=False, desktop=Mock(return_value=self.private_desktop), close=Mock(),
        )
        self.create_private = Mock(return_value=self.private_bridge)
        self.com_desktop = SimpleNamespace(getCurrentComponent=Mock(return_value=self.model))
        self.manager = SimpleNamespace(createInstance=Mock(return_value=self.com_desktop))
        self.create_com = Mock(return_value=self.manager)
        self.connection = load_class("office.py", "OfficeConnection", {
            "CreateObject": self.create_com,
            "PortableUno": self.create_private,
            "process_launch_info": self.launch_info,
            "is_registered": self.is_registered,
            "COMError": FakeCOMError,
            "PortableTransportError": FakePortableTransportError,
            "log": Mock(),
        })
        self.writer_connection = load_class("writerModel.py", "WriterOfficeConnection", {
            "OfficeConnection": self.connection,
        })

    def test_writer_prefers_the_private_bridge_even_with_com_registration(self):
        writer = self.writer_connection(1)
        self.assertIs(writer.component(), self.model)

        self.executable.with_name.assert_called_once_with("python.exe")
        self.create_private.assert_called_once_with(1, self.executable, self.profile_args)
        self.create_com.assert_not_called()
        self.assertIs(writer.bridge, self.private_bridge)

    def test_writer_uses_com_for_a_registered_installation_without_bundled_python(self):
        self.python.is_file.return_value = False

        self.assertIs(self.writer_connection(1).component(), self.model)

        self.create_com.assert_called_once_with("com.sun.star.ServiceManager", dynamic=True)
        self.create_private.assert_not_called()

    def test_portable_writer_keeps_the_instance_profile_args(self):
        profile = ("-env:UserInstallation=file:///C:/private-test-profile",)
        self.launch_info.return_value = (self.executable, profile, True)

        self.assertIs(self.writer_connection(1).component(), self.model)

        self.create_private.assert_called_once_with(1, self.executable, profile)
        self.create_com.assert_not_called()

    def test_registered_view_with_python_prefers_private_uno(self):
        self.assertIs(self.connection(1).component(), self.model)

        self.create_private.assert_called_once_with(1, self.executable, self.profile_args)
        self.create_com.assert_not_called()

    def test_registered_view_without_python_uses_com(self):
        self.python.is_file.return_value = False
        self.assertIs(self.connection(1).component(), self.model)

        self.create_com.assert_called_once_with("com.sun.star.ServiceManager", dynamic=True)
        self.create_private.assert_not_called()

    def test_non_writer_reuses_expected_fallback_when_com_setup_fails(self):
        self.python.is_file.return_value = False
        self.manager.createInstance.side_effect = FakeCOMError("activation failed")
        connection = self.connection(1)

        self.assertIs(connection.component(), self.model)

        self.create_private.assert_called_once_with(1, self.executable, self.profile_args)
        self.assertIsNone(connection.manager)
        self.assertIs(connection.bridge, self.private_bridge)

    def test_transport_failure_closes_the_old_bridge_before_retry(self):
        writer = self.writer_connection(1)
        self.private_desktop.getCurrentComponent.side_effect = FakePortableTransportError("timeout")

        with self.assertRaises(FakePortableTransportError):
            writer.component()

        self.private_bridge.close.assert_called_once_with()
        self.assertIsNone(writer.bridge)
        self.assertIsNone(writer.desktop)
        replacement = SimpleNamespace(closed=False, desktop=Mock(return_value=self.com_desktop))
        self.create_private.return_value = replacement
        self.assertIs(writer.component(), self.model)
        self.assertIs(writer.bridge, replacement)


class PrivateBridgeStartupTests(unittest.TestCase):
    def setUp(self):
        bridge_class = load_class("portable.py", "PortableUno", {
            "Empty": Empty,
            "PortableTransportError": FakePortableTransportError,
        })
        self.bridge = bridge_class.__new__(bridge_class)
        self.bridge.closed = False
        self.bridge.process = SimpleNamespace(stdin=Mock())
        self.bridge.responses = Mock()

    def test_handshake_timeout_closes_the_private_bridge_once(self):
        self.bridge.responses.get.side_effect = Empty

        with self.assertRaises(FakePortableTransportError):
            self.bridge.desktop()

        self.bridge.responses.get.assert_called_once_with(timeout=9)
        self.bridge.process.stdin.close.assert_called_once_with()
        self.assertTrue(self.bridge.closed)

    def test_non_transport_handshake_failure_also_closes_the_private_bridge(self):
        self.bridge._response = Mock(side_effect=LookupError("no active Writer view"))

        with self.assertRaises(LookupError):
            self.bridge.desktop()

        self.bridge.process.stdin.close.assert_called_once_with()
        self.assertTrue(self.bridge.closed)


if __name__ == "__main__":
    unittest.main()
