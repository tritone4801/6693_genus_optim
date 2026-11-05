"""Install the exact budget runtime in each controller, helper and supervisor."""
import os
if os.environ.get('AUTO_VLSI_BUDGET_AMENDMENT_MANIFEST'):
    try:
        import runtime_patch
        runtime_patch.install()
    except BaseException:
        import traceback
        traceback.print_exc()
        os._exit(78)
