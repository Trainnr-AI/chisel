from __future__ import annotations

import numpy as np

from chisel.bpy._math import fit_rigid

PADS = np.array([[0.0, 0.0, 1.6], [2.54, 0.0, 1.6], [0.0, 5.08, 1.6], [2.54, 5.08, 1.6], [1.27, 2.54, 21.6]])
TURN = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])


def test_recovers_a_rigid_placement() -> None:
    r, t, err = fit_rigid(PADS, PADS @ TURN.T + [5.0, 6.0, 7.0])
    assert np.allclose(r, TURN) and np.allclose(t, [5, 6, 7]) and err.max() < 1e-9


def test_mirror_only_fits_when_reflection_is_allowed() -> None:
    mirrored = PADS * [-1, 1, 1]
    assert fit_rigid(PADS, mirrored)[2].max() > 1
    assert fit_rigid(PADS, mirrored, allow_mirror=True)[2].max() < 1e-9
