from ml.data import (AGG, FEATURE_SETS, FIT_STEPS, FORBIDDEN, LOCAL, TEST_STEPS,
                     TRAIN_STEPS, VAL_STEPS)


def test_no_feature_set_contains_ids_labels_or_time():
    for name, cols in FEATURE_SETS.items():
        assert not FORBIDDEN & set(cols), f"{name} leaks {FORBIDDEN & set(cols)}"


def test_model_b_sets_extend_model_a():
    a_all = set(FEATURE_SETS["A_all"])
    for name in ("B_struct", "B_risk", "B_full"):
        assert a_all < set(FEATURE_SETS[name]), f"{name} must contain all A_all features"


def test_time_splits_do_not_overlap_and_test_is_last():
    assert set(TRAIN_STEPS).isdisjoint(TEST_STEPS)
    assert set(FIT_STEPS).isdisjoint(VAL_STEPS)
    assert set(FIT_STEPS) | set(VAL_STEPS) == set(TRAIN_STEPS)
    assert max(TRAIN_STEPS) < min(TEST_STEPS), "test period must come after training"
    assert set(TRAIN_STEPS) | set(TEST_STEPS) == set(range(1, 50))


def test_feature_groups_have_expected_sizes():
    assert len(LOCAL) == 93 and len(AGG) == 72