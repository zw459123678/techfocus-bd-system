from app.common.run_stats import attach_run_stats_lock, increment_run_stat


def test_increment_run_stat_updates_locked_dict():
    stats = attach_run_stats_lock({'go_candidates': 0})

    increment_run_stat(stats, 'go_candidates')
    increment_run_stat(stats, 'go_candidates', 2)

    assert stats['go_candidates'] == 3


def test_increment_run_stat_initializes_missing_key_without_lock():
    stats = {}

    increment_run_stat(stats, 'watches')

    assert stats['watches'] == 1


def test_increment_run_stat_tracks_processing_errors():
    stats = attach_run_stats_lock({'processing_errors': 0})

    increment_run_stat(stats, 'processing_errors')

    assert stats['processing_errors'] == 1
