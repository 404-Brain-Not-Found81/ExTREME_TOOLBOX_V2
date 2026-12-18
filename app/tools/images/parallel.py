"""Per-image work: never schedule another image in this executor."""
import os
from concurrent.futures import ThreadPoolExecutor


def cpu_threads():
    return max(1, getattr(os, 'process_cpu_count', os.cpu_count)() or 1)


def parallel_results(function, tasks, cancel, thread_limit=None):
    """Use all available worker slots when independent codec jobs exist.

    Running native calls cannot be interrupted. Pending calls are cancelled
    on exit; results are yielded in order for deterministic output selection.
    """
    from .quality import check_cancel
    tasks = tuple(tasks)
    if not tasks:
        return
    limit = max(1, thread_limit or cpu_threads())
    with ThreadPoolExecutor(max_workers=limit, thread_name_prefix='image-codec') as pool:
        futures = [pool.submit(function, task) for task in tasks]
        try:
            for future in futures:
                check_cancel(cancel)
                yield future.result()
        finally:
            for future in futures:
                future.cancel()
