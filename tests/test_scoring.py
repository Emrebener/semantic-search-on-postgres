import pytest

from scoring import interval, ndcg, recall


def test_a_perfect_ranking_scores_one():
    assert ndcg([7, 8, 1, 2], {7, 8}) == 1.0


def test_a_match_lower_down_scores_less():
    # One match at position 3: 1 / log2(4)
    assert ndcg([1, 2, 7], {7}) == pytest.approx(0.5)


def test_matches_below_the_cutoff_do_not_count():
    ranked = list(range(10)) + [99]
    assert ndcg(ranked, {99}) == 0.0
    assert recall(ranked, {99}) == 0.0


def test_more_matches_than_fit_can_still_score_one():
    ranked = list(range(10))
    assert ndcg(ranked, set(range(12))) == 1.0


def test_an_empty_result_scores_zero():
    assert ndcg([], {1}) == 0.0
    assert recall([], {1}) == 0.0


def test_recall_is_a_share_of_the_known_matches():
    assert recall([1, 2, 3], {1, 2, 50, 51}) == 0.5


def test_interval_excludes_zero_for_a_clear_difference_and_not_for_noise():
    low, high = interval([0.1, 0.12, 0.09, 0.11] * 50)
    assert 0 < low < high
    low, high = interval([0.5, -0.5] * 100)
    assert low < 0 < high
