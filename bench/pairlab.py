"""Clock policy for an isolated pair of stepped guests. Host side only."""


def connection_round(first, second, elapsed_ms, deliver):
    """Step each guest once and forward its output immediately.

    elapsed_ms is measured from the common NET USE start, before this round.
    Call within the existing admission, watchdog and capture checks. Each
    endpoint must support step(milliseconds). deliver(src, dst) drains the
    existing private link. No network or process is opened by this module.
    """
    if first is second:
        raise ValueError("two different guests required")
    if type(elapsed_ms) is not int or elapsed_ms < 0:
        raise ValueError("expected a nonnegative integer guest clock delta")
    quantum = 1 if elapsed_ms < 1200 else 40
    first.step(quantum)
    deliver(first, second)
    second.step(quantum)
    deliver(second, first)
    return quantum
