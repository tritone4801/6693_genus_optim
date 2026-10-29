"""Nested local work keeps its original UTC/monotonic deadline.

Chunk guards cover hashing/copies; SIGALRM also interrupts blocking Python work.
Callers still run in the existing owned process supervisor for hard tree cleanup.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import signal
import threading
import time

_LIMIT = ContextVar('sha256_local_deadline', default=None)

def tighten_deadline(deadline_utc):
    """Shorten an existing scope after sealing; it can never extend that scope."""
    check_deadline(deadline_utc)
    old=_LIMIT.get()
    if old is None:raise ValueError('An active deadline scope is required')
    new=(min(old[0],deadline_utc),min(old[1],time.monotonic()+deadline_utc-time.time()))
    _LIMIT.set(new)
    if hasattr(signal,'setitimer') and threading.current_thread() is threading.main_thread():
        timer=signal.getitimer(signal.ITIMER_REAL)
        if timer[0]>0:signal.setitimer(signal.ITIMER_REAL,min(timer[0],max(.000001,new[1]-time.monotonic())))

def check_deadline(deadline_utc=None):
    bound=_LIMIT.get()
    if ((deadline_utc is not None and time.time()>=deadline_utc)
            or (bound is not None and (time.time()>=bound[0] or time.monotonic()>=bound[1]))):
        raise TimeoutError('Original owner deadline exhausted during local work')

@contextmanager
def deadline_scope(deadline_utc):
    if deadline_utc is None:
        check_deadline();yield;check_deadline();return
    check_deadline(deadline_utc)
    now,mono=time.time(),time.monotonic()
    previous=_LIMIT.get()
    bound=(deadline_utc,mono+deadline_utc-now)
    if previous is not None:bound=(min(bound[0],previous[0]),min(bound[1],previous[1]))
    token=_LIMIT.set(bound)
    alarm=(hasattr(signal,'setitimer') and threading.current_thread() is threading.main_thread())
    old_handler=old_timer=None
    if alarm:
        old_handler=signal.getsignal(signal.SIGALRM)
        old_timer=signal.getitimer(signal.ITIMER_REAL)
        def expired(*_):raise TimeoutError('Original owner deadline interrupted local work')
        signal.signal(signal.SIGALRM,expired)
        remaining=max(.000001,bound[1]-time.monotonic())
        if old_timer[0]>0:remaining=min(remaining,old_timer[0])
        signal.setitimer(signal.ITIMER_REAL,remaining)
    try:
        yield
        check_deadline()
    finally:
        if alarm:
            signal.setitimer(signal.ITIMER_REAL,0)
            signal.signal(signal.SIGALRM,old_handler)
            if old_timer[0]>0:
                signal.setitimer(signal.ITIMER_REAL,max(.000001,old_timer[0]-(time.monotonic()-mono)),old_timer[1])
        _LIMIT.reset(token)
