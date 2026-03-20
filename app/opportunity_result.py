def update_run_stats_for_recommendation(run_stats, recommendation, result_tuple, is_new_or_upgraded_go=False, is_material_go_update=False):
    if recommendation == 'GO':
        run_stats['go_candidates'] += 1
        if is_new_or_upgraded_go:
            run_stats['new_goes'] += 1
        elif is_material_go_update:
            run_stats['updated_goes'] += 1
        else:
            run_stats['unchanged_goes'] += 1
        return result_tuple
    if recommendation == 'WATCH':
        run_stats['watches'] += 1
    else:
        run_stats['no_gos'] += 1
    return None
