import subprocess
import traceback

import pytest

from training_suspend.controller import CudaBackend


def test_cuda_action_failure_includes_bounded_output(tmp_path):
    exe = tmp_path / "fake"
    exe.write_text("#!/bin/sh\necho 'driver detail'\nprintf '%05000d diagnostic' 0 >&2\nexit 1\n")
    exe.chmod(0o700)
    with pytest.raises(subprocess.CalledProcessError) as failure:
        CudaBackend(str(exe)).action(123, "checkpoint")
    message = "".join(traceback.format_exception(failure.value))
    assert "driver detail" in message and "diagnostic" in message
    assert "0" * 3001 not in message
