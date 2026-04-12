from app.common.run_stats import increment_run_stat


def update_run_stats_for_recommendation(run_stats, recommendation, result_tuple, is_new_or_upgraded_go=False, is_material_go_update=False):
    if recommendation == 'GO':
        increment_run_stat(run_stats, 'go_candidates')
        if is_new_or_upgraded_go:
            increment_run_stat(run_stats, 'new_goes')
        elif is_material_go_update:
            increment_run_stat(run_stats, 'updated_goes')
        else:
            increment_run_stat(run_stats, 'unchanged_goes')
        return result_tuple
    if recommendation == 'WATCH':
        increment_run_stat(run_stats, 'watches')
    else:
        increment_run_stat(run_stats, 'no_gos')
    return None
