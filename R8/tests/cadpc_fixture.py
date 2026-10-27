"""Explicit synthetic A return for software-only owner cost boundary tests."""
from genus_random.cadpc_protocol import REPAIR

def a_return(charge=100.):
    return dict(schema='r5_A_observed_clock_v1',protocol=REPAIR,owner='A',
        status='synthetic_completed',wall_cap_s=7200,goal_observed_start_utc=1000.,
        started_utc=1010.,started_monotonic=20.,prestart_measured_charge_s=10.,
        deadline_utc=8200.,deadline_monotonic=7210.,ended_utc=1000.+charge,
        ended_monotonic=10.+charge,charged_s=charge,unused_s=7200.-charge,
        boot='SYNTHETIC_SAME_BOOT_ONLY',pid=123,birth='SYNTHETIC_BIRTH',
        native_EDA_allowed=False,software_fixture_only=True)
