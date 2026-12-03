"""Check that radiometry.py still agrees with config/params.yaml.

AGENTS.md Rule 6 says the default value of a parameter equals the value in params.yaml.
If the two drift apart, a notebook that passes the params value and a notebook that relies
on the default would compute different reflectance, and nobody would notice.
"""
import inspect

from shoreline import config
from shoreline import radiometry


def test_reflectance_constants_match_params():
    radiometry_params = config.load_params()["radiometry"]

    assert radiometry.LANDSAT_SCALE == radiometry_params["landsat_scale"]
    assert radiometry.LANDSAT_OFFSET == radiometry_params["landsat_offset"]
    assert radiometry.S2_QUANTIFICATION_VALUE == radiometry_params["s2_quantification"]
    assert radiometry.S2_OFFSET_DN == radiometry_params["s2_offset_dn"]


def test_function_defaults_match_params():
    params = config.load_params()

    # inspect.signature reads the default value that is written in the function definition.
    qa_signature = inspect.signature(radiometry.landsat_qa_mask)
    qa_default = qa_signature.parameters["bits_to_mask"].default

    scl_signature = inspect.signature(radiometry.s2_scl_mask)
    scl_default = scl_signature.parameters["invalid_classes"].default

    dilate_signature = inspect.signature(radiometry.dilate_mask)
    dilate_default = dilate_signature.parameters["grow_by_px"].default

    offset_signature = inspect.signature(radiometry.s2_offset_for_baseline)
    first_baseline_default = offset_signature.parameters["first_baseline_with_offset"].default

    assert list(qa_default) == params["masks"]["landsat_qa_bits"]
    assert list(scl_default) == params["masks"]["s2_scl_invalid"]
    assert dilate_default == params["masks"]["dilate_px"]
    assert first_baseline_default == params["radiometry"]["s2_offset_from_baseline"]
