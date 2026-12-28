"""The CUDA allocation cap is not an admission reading."""

import measure_cuda as bench
import pytest


@pytest.mark.parametrize("free_mib", [31743, 31744, 32110])
def test_measure_before_context(monkeypatch, free_mib):
    trace = []
    fake = bench.torch.cuda
    monkeypatch.setattr(fake, "is_initialized", lambda: False)
    monkeypatch.setattr(bench, "check", lambda: trace.append("lease"))

    def driver(*_, **kw):
        trace.append("driver")
        return str(free_mib)

    def initialize():
        trace.append("initialize")
        return 31604 * bench.MIB, 32 * bench.GIB

    monkeypatch.setattr(bench.subprocess, "check_output", driver)
    monkeypatch.setattr(fake, "mem_get_info", initialize)
    monkeypatch.setattr(fake, "set_per_process_memory_fraction", lambda cap: trace.append(cap))
    if free_mib < 31 * 1024:
        with pytest.raises(ValueError, match="Idle CUDA"):
            bench.admit_cuda()
        assert trace == ["lease", "driver"]
    else:
        assert bench.admit_cuda()["before_free_mib"] == free_mib
        assert trace == ["lease", "driver", "initialize", "lease", 1 / 8]
