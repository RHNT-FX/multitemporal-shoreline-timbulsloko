"""Unit tests for shoreline.descriptors and contour."""
import numpy as np

from shoreline import descriptors


def test_freeman_chain_code_and_invariance():
    # Simple rectangle path clockwise: east(0), east(0), south(6), west(4), west(4), north(2)
    pts = np.array([
        [0, 0],
        [0, 1],
        [0, 2],
        [1, 2],
        [1, 1],
        [1, 0],
        [0, 0],
    ], dtype=np.int32)
    code = descriptors.freeman_chain_code(pts)
    assert list(code) == [0, 0, 6, 4, 4, 2]
    assert abs(descriptors.chain_length(code, pixel_size_m=10.0) - 60.0) < 1e-6

    # Rotate 90 deg counter-clockwise: +2 mod 8 on every direction
    rot_code = (code + 2) % 8
    diff_orig = descriptors.chain_first_difference(code, is_closed=True)
    diff_rot = descriptors.chain_first_difference(rot_code, is_closed=True)
    assert list(diff_orig) == list(diff_rot)

    shares, entropy = descriptors.chain_histogram(code)
    assert abs(float(np.sum(shares)) - 1.0) < 1e-9
    assert entropy > 0.0


def test_fourier_descriptors_invariance_and_reconstruction():
    t = np.linspace(0.0, 1.0, 100)
    x = 1000.0 * t
    y = 80.0 * np.sin(2.0 * np.pi * t) + 25.0 * np.cos(6.0 * np.pi * t)
    pts = np.column_stack([x, y])

    invariance = descriptors.fd_invariance_check(pts, number_of_points=256, number_of_harmonics=10)
    assert invariance["max_diff_translation"] < 1e-3
    assert invariance["max_diff_scale"] < 1e-3
    assert invariance["max_diff_rotation"] < 1e-3

    coeff = descriptors.fourier_descriptors(pts, number_of_points=256, close_by_mirroring=True)
    err_low = descriptors.fd_reconstruction_error(pts, coeff, number_of_harmonics=4)
    err_high = descriptors.fd_reconstruction_error(pts, coeff, number_of_harmonics=32)
    assert err_high["mean_error_m"] < err_low["mean_error_m"]
    assert err_high["mean_error_m"] < 5.0
