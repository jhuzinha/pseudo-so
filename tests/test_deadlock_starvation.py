"""Deadlock and starvation tests for the pseudo-OS (standard library only).

Run from the project root:
    python3 -m unittest discover -s tests -v
"""
import contextlib
import io
import re
import sys
import threading
import unittest
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = PROJECT_DIR / "exemplos"
sys.path.insert(0, str(PROJECT_DIR))

from despachante import Despachante  # noqa: E402
from entrada import ler_processos, ler_strings_referencia  # noqa: E402
from filas import GerenciadorFilas  # noqa: E402
from recursos import CAPACIDADE_RECURSOS, GerenciadorRecursos  # noqa: E402

RUN_TIMEOUT_SECONDS = 20


def load_dispatcher(test_name, aging_limit=None):
    folder = EXAMPLES_DIR / test_name
    processes = ler_processos(str(folder / "processes.txt"))
    ler_strings_referencia(str(folder / "string.txt"), processes)
    dispatcher = Despachante(processes)
    if aging_limit is not None:
        dispatcher.filas = GerenciadorFilas(limite_envelhecimento=aging_limit)
    return dispatcher, processes


def run_dispatcher(dispatcher):
    """Runs the scheduler in a worker thread so a deadlock becomes a timeout, not a hang."""
    captured = io.StringIO()
    errors = []

    def target():
        try:
            dispatcher.executar_processos()
        except Exception as error:  # pragma: no cover - reported by the assertion below
            errors.append(error)

    with contextlib.redirect_stdout(captured):
        worker = threading.Thread(target=target, daemon=True)
        worker.start()
        worker.join(RUN_TIMEOUT_SECONDS)
    finished = not worker.is_alive()
    return finished, errors, captured.getvalue()


def execution_order(output):
    """List of PIDs in the order they used the CPU (one entry per tick)."""
    return [int(pid) for pid in re.findall(r"^P(\d+) instruction \d+$", output, re.MULTILINE)]


def finish_tick(order, pid):
    return len(order) - 1 - order[::-1].index(pid)


class DeadlockTests(unittest.TestCase):

    def test_naive_incremental_allocation_deadlocks(self):
        """Control experiment: WITHOUT all-or-nothing, crossed requests cause a deadlock.

        Thread A takes the scanner and then wants the modem; thread B takes the modem and
        then wants the scanner. The four Coffman conditions hold, so both wait forever
        (detected here with a timeout)."""
        scanner = threading.Semaphore(1)
        modem = threading.Semaphore(1)
        both_hold_one = threading.Barrier(2)
        got_second = {}

        def worker(name, first, second):
            first.acquire()
            both_hold_one.wait()
            got_second[name] = second.acquire(timeout=0.5)

        thread_a = threading.Thread(target=worker, args=("A", scanner, modem))
        thread_b = threading.Thread(target=worker, args=("B", modem, scanner))
        thread_a.start()
        thread_b.start()
        thread_a.join()
        thread_b.join()
        self.assertEqual(got_second, {"A": False, "B": False},
                         "both threads should be stuck waiting for each other")

    def test_failed_request_holds_nothing(self):
        """All-or-nothing breaks 'hold and wait': a refused request keeps no resource."""
        resources = GerenciadorRecursos()
        self.assertTrue(resources.alocar(0, {"scanner": 1}))
        self.assertFalse(resources.alocar(1, {"modem": 1, "scanner": 1}))
        self.assertTrue(resources.alocar(2, {"modem": 1}),
                        "process 1 must have returned the modem it had grabbed")

    def test_crossed_requests_all_finish(self):
        """teste9_deadlock: crossed and maximal requests; every process must finish."""
        dispatcher, processes = load_dispatcher("teste9_deadlock")
        finished, errors, output = run_dispatcher(dispatcher)
        self.assertTrue(finished, "dispatcher did not finish: possible deadlock")
        self.assertEqual(errors, [])
        for process in processes:
            self.assertIn(f"P{process.pid} return SIGINT", output)

    def test_all_resources_released_at_end(self):
        """After everything finishes, every device unit is free again (no leak)."""
        dispatcher, _ = load_dispatcher("teste9_deadlock")
        finished, _, _ = run_dispatcher(dispatcher)
        self.assertTrue(finished)
        for name, capacity in CAPACIDADE_RECURSOS.items():
            semaphore = dispatcher.recursos._semaforos[name]
            acquired = sum(semaphore.acquire(blocking=False) for _ in range(capacity))
            self.assertEqual(acquired, capacity, f"{name} was not fully released")


class StarvationTests(unittest.TestCase):
    STREAM_TEST = "teste10_starvation_cpu"
    LOW_PRIORITY_PID = 0

    def test_aging_prevents_cpu_starvation(self):
        """teste10: P0 (priority 3) competes with a new priority-1 process every tick.
        With aging it finishes while the stream is still arriving."""
        dispatcher, processes = load_dispatcher(self.STREAM_TEST)
        finished, _, output = run_dispatcher(dispatcher)
        self.assertTrue(finished)
        order = execution_order(output)
        last_stream_tick = max(finish_tick(order, p.pid) for p in processes if p.pid != self.LOW_PRIORITY_PID)
        self.assertLess(finish_tick(order, self.LOW_PRIORITY_PID), last_stream_tick)

    def test_without_aging_low_priority_waits_for_everyone(self):
        """Control experiment: same input with aging disabled. P0 only runs after the
        whole stream is gone, which is starvation for an unbounded stream."""
        dispatcher, processes = load_dispatcher(self.STREAM_TEST, aging_limit=10 ** 9)
        finished, _, output = run_dispatcher(dispatcher)
        self.assertTrue(finished)
        order = execution_order(output)
        stream_ticks = len(processes) - 1
        self.assertEqual(order.index(self.LOW_PRIORITY_PID), stream_ticks,
                         "without aging P0 should run only after all stream processes")

    @unittest.expectedFailure
    def test_large_process_admitted_while_small_ones_keep_arriving(self):
        """KNOWN LIMITATION (teste11): P0 needs all 12 user frames and small processes keep
        overlapping, so the global queue lets them pass ahead and P0 is admitted last.
        Remove @expectedFailure once admission gets an anti-starvation rule."""
        dispatcher, processes = load_dispatcher("teste11_starvation_admissao")
        finished, _, output = run_dispatcher(dispatcher)
        self.assertTrue(finished)
        order = execution_order(output)
        first_run_of_large = order.index(0)
        last_small_finish = max(finish_tick(order, p.pid) for p in processes if p.pid != 0)
        self.assertLess(first_run_of_large, last_small_finish)


if __name__ == "__main__":
    unittest.main()
