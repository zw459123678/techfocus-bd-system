from app.reporting_pkg.report_outputs import partition_rows


def test_partition_rows_groups_recommendations_and_rule_watchs():
    rows = [
        [None, None, None, "GO Title", None, None, None, None, None, None, None, None, None, None, None, None, "ACTIVE", None, None, None, None, None, None, None, None, None, 90, 5, "GO"],
        [None, None, None, "WATCH Title", None, None, None, None, None, None, None, None, None, None, None, None, "ACTIVE", None, None, None, None, None, None, None, None, None, 70, 4, "WATCH"],
        [None, None, None, "RULE WATCH", None, None, None, None, None, None, None, None, None, None, None, None, "Rule-Watch", None, None, None, None, None, None, None, None, None, 20, 1, None],
        [None, None, None, "NO GO", None, None, None, None, None, None, None, None, None, None, None, None, "ACTIVE", None, None, None, None, None, None, None, None, None, 10, 1, "NO-GO"],
    ]

    grouped = partition_rows(rows)

    assert [row[3] for row in grouped["goes"]] == ["GO Title"]
    assert [row[3] for row in grouped["watches"]] == ["WATCH Title"]
    assert [row[3] for row in grouped["rule_watches"]] == ["RULE WATCH"]
    assert [row[3] for row in grouped["no_goes"]] == ["NO GO"]
